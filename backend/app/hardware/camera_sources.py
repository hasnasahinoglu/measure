"""Kamera adapter'ları — `FrameSource` portunun somut uygulamaları.

- `BaslerFrameSource`  : Basler a2A2840-14gc BAS (pypylon / GigE). Üretim kaynağı.
- `OpenCvFrameSource`  : `cv2.VideoCapture` — USB kamera veya geliştirme için
                         tek görüntü / video dosyası.

Hangisinin kullanılacağı `config.json` → `camera.source` ile seçilir. Sürücü
kütüphanesi (pypylon) kurulu değilse `HardwareUnavailableError` fırlatılır;
uygulama ayakta kalır, kamera "unavailable" raporlanır.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Optional, Union

import cv2
import numpy as np

from app.config_loader import BACKEND_ROOT
from app.hardware.interfaces import FrameSource, HardwareUnavailableError

logger = logging.getLogger(__name__)

_CAPTURE_BACKENDS: dict[str, int] = {
    "dshow": cv2.CAP_DSHOW,
    "msmf": cv2.CAP_MSMF,
    "v4l2": cv2.CAP_V4L2,
}


def resolve_capture_backend(name: str) -> Optional[int]:
    """`capture_backend` adına göre OpenCV flag; 'auto'/bilinmeyen → None."""
    key = (name or "auto").strip().lower()
    if key == "auto":
        return None
    return _CAPTURE_BACKENDS.get(key)


def resolve_capture_source(raw: Any) -> Union[int, str]:
    """`device_index` → int kamera index'i veya dosya/stream yolu.

    Göreli dosya yolları backend köküne göre çözülür; böylece sunucu hangi
    dizinden başlatılırsa başlatılsın `config.json`'daki yol geçerli olur.
    """
    if isinstance(raw, bool):
        raise ValueError("Geçersiz camera.device_index")
    if isinstance(raw, int):
        return raw
    text = str(raw).strip()
    if text.isdigit() or (text.startswith("-") and text[1:].isdigit()):
        return int(text)
    if "://" in text:
        return text
    path = Path(text)
    return text if path.is_absolute() else str(BACKEND_ROOT / path)


class OpenCvFrameSource:
    """`cv2.VideoCapture` tabanlı kaynak (USB kamera / dosya).

    Dosya kaynağı geliştirme kolaylığı içindir: sona gelindiğinde başa sarar,
    böylece kamerasız bir PC'de de vizör ve ölçüm akışı test edilebilir.
    """

    name = "opencv"

    def __init__(self, cfg: dict[str, Any]) -> None:
        self._cfg = dict(cfg)
        self._cap: Optional[cv2.VideoCapture] = None
        self._is_file = False

    def open(self) -> None:
        source = resolve_capture_source(self._cfg.get("device_index", 0))
        self._is_file = isinstance(source, str)
        if self._is_file and not Path(str(source)).exists():
            raise HardwareUnavailableError(f"Kaynak bulunamadı: {source}")

        backend = resolve_capture_backend(str(self._cfg.get("capture_backend", "auto")))
        cap = (
            cv2.VideoCapture(source)
            if self._is_file or backend is None
            else cv2.VideoCapture(source, backend)
        )
        if not cap.isOpened():
            cap.release()
            raise HardwareUnavailableError(f"Kamera açılamadı: {source}")

        if not self._is_file:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(self._cfg.get("capture_width", 0) or 0))
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(self._cfg.get("capture_height", 0) or 0))
            fps = float(self._cfg.get("requested_fps", 0) or 0)
            if fps > 0:
                cap.set(cv2.CAP_PROP_FPS, fps)
        self._cap = cap

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
        self._cap = None

    def is_open(self) -> bool:
        return self._cap is not None and self._cap.isOpened()

    def read(self) -> Optional[np.ndarray]:
        if self._cap is None:
            return None
        ok, frame = self._cap.read()
        if (not ok or frame is None) and self._is_file:
            self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self._cap.read()
        if not ok or frame is None:
            return None
        return frame

    def describe(self) -> dict[str, Any]:
        info: dict[str, Any] = {
            "source": self.name,
            "device_index": self._cfg.get("device_index"),
            "capture_backend": str(self._cfg.get("capture_backend", "auto")),
            "is_file_source": self._is_file,
            "width": int(self._cfg.get("capture_width", 0) or 0),
            "height": int(self._cfg.get("capture_height", 0) or 0),
            "fps": float(self._cfg.get("requested_fps", 0) or 0) or None,
        }
        if self._cap is not None:
            width = self._cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            height = self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            fps = self._cap.get(cv2.CAP_PROP_FPS)
            if width and width > 0:
                info["width"] = int(round(width))
            if height and height > 0:
                info["height"] = int(round(height))
            if fps and fps > 0:
                info["fps"] = float(fps)
        return info


class BaslerFrameSource:
    """Basler a2A2840-14gc BAS — pypylon (GigE Vision) adapter'ı.

    Kare alma stratejisi `LatestImageOnly`: ölçüm her zaman en güncel kareyi
    kullanır, kuyrukta biriken eski kareleri değil. Bayer → BGR8 dönüşümü
    `ImageFormatConverter` ile yapılır, böylece üst katman her kaynaktan aynı
    BGR diziyi görür.
    """

    name = "basler"

    def __init__(self, cfg: dict[str, Any]) -> None:
        self._cfg = dict(cfg)
        self._camera: Any = None
        self._converter: Any = None
        self._pylon: Any = None
        self._model: Optional[str] = None
        self._serial: Optional[str] = None

    def _import_pylon(self) -> Any:
        try:
            from pypylon import pylon  # type: ignore import-not-found
        except Exception as exc:  # pragma: no cover — kurulum ortamına bağlı
            raise HardwareUnavailableError(
                "pypylon kurulu değil — Basler kamera kullanılamıyor "
                "(pip install pypylon)."
            ) from exc
        return pylon

    def _create_device(self, pylon: Any) -> Any:
        factory = pylon.TlFactory.GetInstance()
        wanted_serial = str(self._cfg.get("serial_number") or "").strip()
        devices = factory.EnumerateDevices()
        if not devices:
            raise HardwareUnavailableError("Basler kamera bulunamadı (cihaz listesi boş).")
        if wanted_serial:
            for device in devices:
                if str(device.GetSerialNumber()) == wanted_serial:
                    return factory.CreateDevice(device)
            raise HardwareUnavailableError(
                f"Seri numarası {wanted_serial} olan Basler kamera bulunamadı."
            )
        return factory.CreateDevice(devices[0])

    def _try_set(self, node_name: str, value: Any) -> None:
        """GenICam düğümü varsa yazar; modele göre düğüm adları değişebilir."""
        node = getattr(self._camera, node_name, None)
        if node is None:
            return
        try:
            node.SetValue(value)
        except Exception as exc:  # pragma: no cover — donanıma bağlı
            logger.warning("Basler düğümü ayarlanamadı: %s=%s (%s)", node_name, value, exc)

    def _try_set_path(self, path: str, value: Any) -> None:
        """`StreamGrabber.MaxNumBuffer` gibi noktalı yolları yazar."""
        target: Any = self._camera
        for attribute in path.split(".")[:-1]:
            target = getattr(target, attribute, None)
            if target is None:
                return
        node = getattr(target, path.rsplit(".", 1)[-1], None)
        if node is None:
            return
        try:
            node.SetValue(value)
        except Exception as exc:  # pragma: no cover — donanıma bağlı
            logger.warning("Basler düğümü ayarlanamadı: %s=%s (%s)", path, value, exc)

    def _try_set_stream_node(self, node_name: str, value: Any) -> None:
        """Stream grabber düğüm haritasındaki (kamera dışı) düğümleri yazar."""
        camera = self._camera
        if camera is None:
            return
        try:
            node_map = camera.GetStreamGrabberNodeMap()
            node = node_map.GetNode(node_name)
            if node is None:
                return
            node.SetValue(value)
        except Exception as exc:  # pragma: no cover — donanıma bağlı
            logger.warning(
                "Basler stream düğümü ayarlanamadı: %s=%s (%s)", node_name, value, exc
            )

    def _apply_transport_settings(self) -> None:
        """GigE aktarım ayarları — paket kaybını ve "kare alınamadı" hatalarını azaltır.

        Değerlerin tamamı `config.json` → `camera` altındadır; ağ/anahtar
        donanımına göre değiştirilmesi gereken makineye özgü ayarlardır.
        Düğümlerin bir kısmı modele/sürücüye göre bulunmayabilir; bulunmayan
        düğüm sessizce atlanır (kamera yine çalışır, sadece varsayılanla).
        """
        packet_size = int(self._cfg.get("packet_size_bytes", 0) or 0)
        if packet_size > 0:
            self._try_set("GevSCPSPacketSize", packet_size)

        inter_packet_delay = int(self._cfg.get("inter_packet_delay", 0) or 0)
        if inter_packet_delay > 0:
            self._try_set("GevSCPD", inter_packet_delay)

        max_num_buffer = int(self._cfg.get("max_num_buffer", 0) or 0)
        if max_num_buffer > 0:
            self._try_set_path("StreamGrabber.MaxNumBuffer", max_num_buffer)

        if bool(self._cfg.get("enable_resend_request", True)):
            self._try_set_stream_node("ResendRequestEnable", True)

        max_transfer_size = int(self._cfg.get("max_transfer_size", 0) or 0)
        if max_transfer_size > 0:
            self._try_set_path("StreamGrabber.MaximumTransferSize", max_transfer_size)

        frame_retention_us = int(self._cfg.get("frame_retention_us", 0) or 0)
        if frame_retention_us > 0:
            self._try_set_stream_node("FrameRetention", frame_retention_us)

    def open(self) -> None:
        pylon = self._import_pylon()
        self._pylon = pylon
        camera = pylon.InstantCamera(self._create_device(pylon))
        camera.Open()
        self._camera = camera

        info = camera.GetDeviceInfo()
        self._model = str(info.GetModelName())
        self._serial = str(info.GetSerialNumber())

        # Aktarım ayarları görüntü ayarlarından ÖNCE yazılır: paket boyutu ve
        # tampon sayısı, ilk kare alınmadan önce geçerli olmak zorundadır.
        self._apply_transport_settings()

        width = int(self._cfg.get("capture_width", 0) or 0)
        height = int(self._cfg.get("capture_height", 0) or 0)
        if width > 0:
            self._try_set("Width", width)
        if height > 0:
            self._try_set("Height", height)
        self._try_set("CenterX", True)
        self._try_set("CenterY", True)

        exposure_us = float(self._cfg.get("exposure_time_us", 0) or 0)
        if exposure_us > 0:
            self._try_set("ExposureAuto", "Off")
            self._try_set("ExposureTime", exposure_us)

        gain = float(self._cfg.get("gain_db", 0) or 0)
        if gain > 0:
            self._try_set("GainAuto", "Off")
            self._try_set("Gain", gain)

        fps = float(self._cfg.get("requested_fps", 0) or 0)
        if fps > 0:
            self._try_set("AcquisitionFrameRateEnable", True)
            self._try_set("AcquisitionFrameRate", fps)

        converter = pylon.ImageFormatConverter()
        converter.OutputPixelFormat = pylon.PixelType_BGR8packed
        converter.OutputBitAlignment = pylon.OutputBitAlignment_MsbAligned
        self._converter = converter

        camera.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)

    def close(self) -> None:
        camera, self._camera = self._camera, None
        self._converter = None
        if camera is None:
            return
        try:
            if camera.IsGrabbing():
                camera.StopGrabbing()
            if camera.IsOpen():
                camera.Close()
        except Exception as exc:  # pragma: no cover — donanıma bağlı
            logger.warning("Basler kamera kapatılırken hata: %s", exc)

    def is_open(self) -> bool:
        camera = self._camera
        if camera is None:
            return False
        try:
            return bool(camera.IsOpen() and camera.IsGrabbing())
        except Exception:  # pragma: no cover
            return False

    def read(self) -> Optional[np.ndarray]:
        camera, pylon = self._camera, self._pylon
        if camera is None or pylon is None or self._converter is None:
            return None
        timeout_ms = int(self._cfg.get("grab_timeout_ms", 15000) or 15000)
        result = camera.RetrieveResult(timeout_ms, pylon.TimeoutHandling_Return)
        if result is None:
            return None
        try:
            if not result.GrabSucceeded():
                return None
            return self._converter.Convert(result).GetArray()
        finally:
            result.Release()

    def describe(self) -> dict[str, Any]:
        info: dict[str, Any] = {
            "source": self.name,
            "model": self._model,
            "serial_number": self._serial or self._cfg.get("serial_number"),
            "width": int(self._cfg.get("capture_width", 0) or 0),
            "height": int(self._cfg.get("capture_height", 0) or 0),
            "fps": float(self._cfg.get("requested_fps", 0) or 0) or None,
            "exposure_time_us": float(self._cfg.get("exposure_time_us", 0) or 0) or None,
            "transport": {
                "packet_size_bytes": int(self._cfg.get("packet_size_bytes", 0) or 0),
                "inter_packet_delay": int(self._cfg.get("inter_packet_delay", 0) or 0),
                "max_num_buffer": int(self._cfg.get("max_num_buffer", 0) or 0),
                "max_transfer_size": int(self._cfg.get("max_transfer_size", 0) or 0),
                "frame_retention_us": int(self._cfg.get("frame_retention_us", 0) or 0),
                "enable_resend_request": bool(self._cfg.get("enable_resend_request", True)),
            },
        }
        camera = self._camera
        if camera is not None:
            for node_name, key in (("Width", "width"), ("Height", "height")):
                node = getattr(camera, node_name, None)
                try:
                    if node is not None:
                        info[key] = int(node.GetValue())
                except Exception:  # pragma: no cover — donanıma bağlı
                    pass
        return info


_SOURCE_FACTORIES = {
    "basler": BaslerFrameSource,
    "opencv": OpenCvFrameSource,
}


def create_frame_source(cfg: dict[str, Any]) -> FrameSource:
    """`camera.source` değerine göre uygun adapter'ı üretir (Factory).

    Bilinmeyen değer, geliştirme ortamını kilitlemek yerine OpenCV'ye düşer ve
    uyarı loglar.
    """
    key = str(cfg.get("source", "opencv")).strip().lower()
    factory = _SOURCE_FACTORIES.get(key)
    if factory is None:
        logger.warning("Bilinmeyen camera.source=%r — 'opencv' kullanılıyor.", key)
        factory = OpenCvFrameSource
    return factory(cfg)
