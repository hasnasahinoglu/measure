"""
CameraService — docs/02-ARCHITECTURE.md §3, docs/03-API_SPEC.md §1

Kamera parametreleri config.json → camera bölümünden okunur (hardcode yok).
device_index: tamsayı kamera index'i veya video dosya yolu (string).
"""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any, Optional, Union

import cv2
import numpy as np

from app.config_loader import load_config

_CAPTURE_BACKENDS: dict[str, int] = {
    "dshow": cv2.CAP_DSHOW,
    "msmf": cv2.CAP_MSMF,
    "v4l2": cv2.CAP_V4L2,
}


def resolve_capture_backend(name: str) -> Optional[int]:
    """capture_backend adına göre OpenCV flag; 'auto' veya bilinmeyen → None (flag yok)."""
    key = (name or "auto").strip().lower()
    if key == "auto":
        return None
    return _CAPTURE_BACKENDS.get(key)


def resolve_capture_source(raw: Any) -> Union[int, str]:
    """device_index → int kamera index veya video dosya yolu."""
    if isinstance(raw, bool):
        raise ValueError("Geçersiz camera.device_index")
    if isinstance(raw, int):
        return raw
    text = str(raw).strip()
    if text.isdigit() or (text.startswith("-") and text[1:].isdigit()):
        return int(text)
    return text


class CameraService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._frame: Optional[np.ndarray] = None
        self._cap: Optional[cv2.VideoCapture] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._available = False
        self._cam_cfg: dict[str, Any] = {}
        self._is_file_source = False
        self._restarting = False
        self._restart_lock = threading.Lock()

    def _apply_config(self) -> None:
        self._cam_cfg = load_config()["camera"]

    @property
    def stream_jpeg_quality(self) -> int:
        return int(self._cam_cfg["stream_jpeg_quality"])

    @property
    def snapshot_jpeg_quality(self) -> int:
        return int(self._cam_cfg["snapshot_jpeg_quality"])

    @property
    def stream_target_fps(self) -> float:
        return float(self._cam_cfg["stream_target_fps"])

    def is_available(self) -> bool:
        return self._available

    def is_restarting(self) -> bool:
        return self._restarting

    def get_diagnostics(self) -> dict[str, Any]:
        """M9 — /api/diagnostics için kamera özeti (ölçüm mantığını değiştirmez)."""
        if not self._cam_cfg:
            self._apply_config()
        cfg = self._cam_cfg
        width = int(cfg.get("width", 0))
        height = int(cfg.get("height", 0))
        fps: float | None = float(cfg.get("requested_fps", 0)) or None
        if self._cap is not None:
            aw = self._cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            ah = self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            af = self._cap.get(cv2.CAP_PROP_FPS)
            if aw and aw > 0:
                width = int(round(aw))
            if ah and ah > 0:
                height = int(round(ah))
            if af and af > 0:
                fps = float(af)
        return {
            "is_available": self._available,
            "is_restarting": self._restarting,
            "device_index": cfg.get("device_index"),
            "capture_backend": str(cfg.get("capture_backend", "auto")),
            "resolution": {"width": width, "height": height},
            "fps": fps,
            "requested_fps": float(cfg.get("requested_fps", 0)),
            "stream_target_fps": float(cfg.get("stream_target_fps", 0)),
        }

    def start(self) -> None:
        if self._running:
            return
        self._apply_config()
        cfg = self._cam_cfg
        source = resolve_capture_source(cfg["device_index"])
        self._is_file_source = isinstance(source, str)

        if self._is_file_source and not Path(str(source)).exists():
            self._available = False
            return

        backend = resolve_capture_backend(str(cfg.get("capture_backend", "auto")))
        if self._is_file_source or backend is None:
            self._cap = cv2.VideoCapture(source)
        else:
            self._cap = cv2.VideoCapture(source, backend)

        if not self._cap.isOpened():
            self._available = False
            self._cap.release()
            self._cap = None
            return

        if not self._is_file_source:
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(cfg["width"]))
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(cfg["height"]))
            self._cap.set(cv2.CAP_PROP_FPS, float(cfg["requested_fps"]))

        self._available = True
        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._thread = None
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        with self._lock:
            self._frame = None
        self._available = False

    def restart(self) -> None:
        """Senkron yeniden bağlanma."""
        self.stop()
        self.start()

    def restart_async(self) -> bool:
        """Arka planda yeniden bağlan; PUT'u bloklamaz (docs/02-ARCHITECTURE.md)."""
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
        while self._running and self._cap is not None:
            ok, frame = self._cap.read()
            if not ok or frame is None:
                if self._is_file_source:
                    self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    time.sleep(0.01)
                    continue
                self._available = False
                time.sleep(0.05)
                continue
            self._available = True
            with self._lock:
                self._frame = frame

    def get_latest_frame(self) -> Optional[np.ndarray]:
        with self._lock:
            if self._frame is None:
                return None
            return self._frame.copy()

    def encode_jpeg(self, frame: np.ndarray, quality: int) -> Optional[bytes]:
        ok, buf = cv2.imencode(
            ".jpg",
            frame,
            [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)],
        )
        if not ok:
            return None
        return buf.tobytes()


camera_service = CameraService()
