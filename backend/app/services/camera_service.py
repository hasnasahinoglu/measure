"""Kamera servisi — tek okuma thread'i, çok tüketici.

Sorumluluğu **yalnızca** kare tedarik etmektir: sürücüyle konuşmayı
`FrameSource` adapter'ına devreder, kareyi thread-safe tamponda tutar ve üç
tüketiciye sunar:

- **Vizör** — `get_viewfinder_frame()`: ham kare vizör çözünürlüğüne indirilir.
  Üzerinde hiçbir görüntü işleme yapılmaz, sadece yeniden boyutlandırma.
- **Ölçüm** — `capture_burst()`: arka arkaya N ham (tam çözünürlük) kare.
- **Anlık kare** — `get_latest_frame()`: manuel ölçüm / kalibrasyon.

Görüntü işleme veya ölçüm mantığı burada yoktur (SRP).
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any, Optional

import cv2
import numpy as np

from app.config_loader import load_config
from app.hardware.camera_sources import create_frame_source
from app.hardware.interfaces import FrameSource, HardwareUnavailableError

logger = logging.getLogger(__name__)


class CameraService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._frame: Optional[np.ndarray] = None
        self._source: Optional[FrameSource] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._available = False
        self._cam_cfg: dict[str, Any] = {}
        self._restarting = False
        self._restart_lock = threading.Lock()
        self._last_error: Optional[str] = None

    # ------------------------------------------------------------- config
    def _apply_config(self) -> None:
        self._cam_cfg = dict(load_config()["camera"])

    def _cfg(self) -> dict[str, Any]:
        if not self._cam_cfg:
            self._apply_config()
        return self._cam_cfg

    @property
    def viewfinder_jpeg_quality(self) -> int:
        return int(self._cfg().get("viewfinder_jpeg_quality", 80))

    @property
    def capture_jpeg_quality(self) -> int:
        return int(self._cfg().get("capture_jpeg_quality", 95))

    @property
    def viewfinder_target_fps(self) -> float:
        return float(self._cfg().get("viewfinder_target_fps", 20))

    @property
    def viewfinder_size(self) -> tuple[int, int]:
        cfg = self._cfg()
        return (
            int(cfg.get("viewfinder_width", 1280)),
            int(cfg.get("viewfinder_height", 1280)),
        )

    # ------------------------------------------------------------- yaşam döngüsü
    def is_available(self) -> bool:
        return self._available

    def is_restarting(self) -> bool:
        return self._restarting

    def start(self) -> None:
        if self._running:
            return
        self._apply_config()
        source = create_frame_source(self._cam_cfg)
        try:
            source.open()
        except HardwareUnavailableError as exc:
            self._last_error = str(exc)
            self._available = False
            logger.warning("Kamera açılamadı: %s", exc)
            return
        except Exception as exc:  # pragma: no cover — sürücüye bağlı
            self._last_error = str(exc)
            self._available = False
            logger.exception("Kamera açılırken beklenmeyen hata")
            return

        self._source = source
        self._last_error = None
        self._available = True
        self._running = True
        self._thread = threading.Thread(
            target=self._capture_loop, name="camera-capture", daemon=True
        )
        self._thread.start()
        logger.info("Kamera başlatıldı: %s", source.describe())

    def stop(self) -> None:
        self._running = False
        thread, self._thread = self._thread, None
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)
        source, self._source = self._source, None
        if source is not None:
            source.close()
        with self._lock:
            self._frame = None
        self._available = False

    def restart(self) -> None:
        self.stop()
        self.start()

    def restart_async(self) -> bool:
        """Arka planda yeniden bağlan — ayar kaydetme isteğini bloklamaz."""
        with self._restart_lock:
            if self._restarting:
                return False
            self._restarting = True

        def _job() -> None:
            try:
                self.restart()
            finally:
                with self._restart_lock:
                    self._restarting = False

        threading.Thread(target=_job, name="camera-restart", daemon=True).start()
        return True

    def _capture_loop(self) -> None:
        while self._running and self._source is not None:
            try:
                frame = self._source.read()
            except Exception as exc:  # pragma: no cover — sürücüye bağlı
                self._last_error = str(exc)
                logger.warning("Kare okunamadı: %s", exc)
                frame = None
            if frame is None:
                self._available = False
                time.sleep(0.05)
                continue
            self._available = True
            with self._lock:
                self._frame = frame

    # ------------------------------------------------------------- kare erişimi
    def get_latest_frame(self) -> Optional[np.ndarray]:
        """Son ham (tam çözünürlük) kare."""
        with self._lock:
            if self._frame is None:
                return None
            return self._frame.copy()

    def get_viewfinder_frame(self) -> Optional[np.ndarray]:
        """Ham kareyi vizör çözünürlüğüne indirger — görüntü işleme YOK."""
        frame = self.get_latest_frame()
        if frame is None:
            return None
        target_w, target_h = self.viewfinder_size
        height, width = frame.shape[:2]
        if width == target_w and height == target_h:
            return frame
        return cv2.resize(frame, (target_w, target_h), interpolation=cv2.INTER_AREA)

    def capture_burst(self, count: int, interval_ms: int) -> list[np.ndarray]:
        """Arka arkaya `count` ham kare.

        Kareler arası kısa bekleme sensörden taze kare gelmesini sağlar; aksi
        halde tampondaki aynı kare birkaç kez okunur ve medyanın gürültü eleme
        etkisi kaybolur.
        """
        frames: list[np.ndarray] = []
        total = max(1, int(count))
        for index in range(total):
            frame = self.get_latest_frame()
            if frame is not None:
                frames.append(frame)
            if index < total - 1 and interval_ms > 0:
                time.sleep(interval_ms / 1000.0)
        return frames

    def encode_jpeg(self, frame: np.ndarray, quality: int) -> Optional[bytes]:
        ok, buffer = cv2.imencode(
            ".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)]
        )
        if not ok:
            return None
        return buffer.tobytes()

    # ------------------------------------------------------------------ tanı
    def get_diagnostics(self) -> dict[str, Any]:
        cfg = self._cfg()
        source_info: dict[str, Any] = {}
        if self._source is not None:
            source_info = self._source.describe()
        viewfinder_w, viewfinder_h = self.viewfinder_size
        frame = self.get_latest_frame()
        return {
            "is_available": self._available,
            "is_restarting": self._restarting,
            "source": str(cfg.get("source", "opencv")),
            "device": source_info,
            "capture_resolution": {
                "width": int(source_info.get("width") or cfg.get("capture_width", 0) or 0),
                "height": int(source_info.get("height") or cfg.get("capture_height", 0) or 0),
            },
            "viewfinder_resolution": {"width": viewfinder_w, "height": viewfinder_h},
            "last_frame_resolution": (
                {"width": int(frame.shape[1]), "height": int(frame.shape[0])}
                if frame is not None
                else None
            ),
            "fps": source_info.get("fps") or float(cfg.get("requested_fps", 0) or 0) or None,
            "last_error": self._last_error,
        }


camera_service = CameraService()
