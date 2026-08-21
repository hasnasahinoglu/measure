"""Lazer sürücüleri — `LaserSensor` portunun uygulamaları.

- `ManualLaserSensor`      : değer `config.json` → `laser.manual_distance_mm`'den
                             gelir (`is_live=False`). **Şu anki varsayılan.**
- `PanasonicHgF13aSensor`  : HG-F13A-A-P seri port okuması. Sensör hattı henüz
                             kararlı veri vermediği için okuma başarısız
                             olduğunda sessizce manuel değere düşer ve bunu
                             `is_live=False` ile bildirir.

Bu ayrım sayesinde üst katman (reçete / kalibrasyon) kodu "lazerden okuyormuş
gibi" yazılır; donanım düzeldiğinde yalnızca `config.json` → `laser.enabled`
açılır, çağıran kod değişmez.
"""

from __future__ import annotations

import logging
import re
import threading
from typing import Any, Optional

from app.hardware.interfaces import HardwareUnavailableError, LaserReading

logger = logging.getLogger(__name__)

_NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")


def _manual_distance(cfg: dict[str, Any]) -> Optional[float]:
    raw = cfg.get("manual_distance_mm")
    if raw is None or raw == "":
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        logger.warning("laser.manual_distance_mm sayıya çevrilemedi: %r", raw)
        return None


class ManualLaserSensor:
    """Operatörün girdiği sabit mesafeyi döner — donanım kullanmaz."""

    name = "manual"

    def __init__(self, cfg: dict[str, Any]) -> None:
        self._cfg = dict(cfg)

    def connect(self) -> None:
        return None

    def disconnect(self) -> None:
        return None

    def is_connected(self) -> bool:
        return True

    def read_distance_mm(self) -> LaserReading:
        return LaserReading(
            distance_mm=_manual_distance(self._cfg),
            is_live=False,
            source="manual",
        )

    def describe(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "model": "manuel giriş",
            "is_connected": True,
            "is_live": False,
            "manual_distance_mm": _manual_distance(self._cfg),
        }


class PanasonicHgF13aSensor:
    """Panasonic HG-F13A-A-P — seri port (RS-232/USB) okuması.

    Protokol notu: cihaz, ölçüm değerini ASCII satır olarak yayınlar; satırdaki
    ilk sayı mm cinsinden mesafedir. Saha koşullarında bu hat henüz kararlı veri
    üretmediği için okuma hatası ölümcül sayılmaz — manuel değere düşülür.
    """

    name = "panasonic_hg_f13a"

    def __init__(self, cfg: dict[str, Any]) -> None:
        self._cfg = dict(cfg)
        self._serial: Any = None
        self._lock = threading.Lock()
        self._last_error: Optional[str] = None

    @property
    def port(self) -> str:
        return str(self._cfg.get("port", "COM3"))

    def connect(self) -> None:
        try:
            import serial  # type: ignore import-not-found
        except Exception as exc:
            raise HardwareUnavailableError(
                "pyserial kurulu değil — lazer seri portu kullanılamıyor "
                "(pip install pyserial)."
            ) from exc
        try:
            self._serial = serial.Serial(
                port=self.port,
                baudrate=int(self._cfg.get("baudrate", 9600)),
                timeout=float(self._cfg.get("read_timeout_s", 0.5)),
            )
        except Exception as exc:
            raise HardwareUnavailableError(
                f"Lazer seri portu açılamadı ({self.port}): {exc}"
            ) from exc
        logger.info("Panasonic lazer bağlandı: %s", self.port)

    def disconnect(self) -> None:
        with self._lock:
            handle, self._serial = self._serial, None
        if handle is None:
            return
        try:
            handle.close()
        except Exception as exc:  # pragma: no cover — donanıma bağlı
            logger.warning("Lazer portu kapatılırken hata: %s", exc)

    def is_connected(self) -> bool:
        handle = self._serial
        return handle is not None and bool(getattr(handle, "is_open", False))

    def _read_line(self) -> Optional[str]:
        handle = self._serial
        if handle is None:
            return None
        with self._lock:
            raw = handle.readline()
        if not raw:
            return None
        return raw.decode("ascii", errors="ignore").strip()

    def read_distance_mm(self) -> LaserReading:
        fallback = LaserReading(
            distance_mm=_manual_distance(self._cfg),
            is_live=False,
            source="manual_fallback",
            detail={"reason": self._last_error or "sensör okuması yok"},
        )
        if not self.is_connected():
            return fallback
        try:
            line = self._read_line()
        except Exception as exc:  # pragma: no cover — donanıma bağlı
            self._last_error = str(exc)
            logger.warning("Lazer okunamadı: %s", exc)
            return fallback
        if not line:
            self._last_error = "boş yanıt"
            return fallback
        match = _NUMBER_RE.search(line)
        if match is None:
            self._last_error = f"çözümlenemeyen yanıt: {line!r}"
            return fallback
        self._last_error = None
        return LaserReading(
            distance_mm=float(match.group()),
            is_live=True,
            source=self.name,
            detail={"raw": line},
        )

    def describe(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "model": "Panasonic HG-F13A-A-P",
            "port": self.port,
            "baudrate": int(self._cfg.get("baudrate", 9600)),
            "is_connected": self.is_connected(),
            "is_live": self.is_connected() and self._last_error is None,
            "last_error": self._last_error,
            "manual_distance_mm": _manual_distance(self._cfg),
        }


def create_laser_sensor(cfg: dict[str, Any]):
    """`laser.enabled` true ise fiziksel sensör, değilse manuel kaynak."""
    if bool(cfg.get("enabled", False)):
        return PanasonicHgF13aSensor(cfg)
    return ManualLaserSensor(cfg)
