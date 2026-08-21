"""Lazer servisi — `LaserSensor` örneğinin yaşam döngüsü ve Z ofseti.

`laser.enabled` kapalıyken de bir sensör vardır: manuel değeri döneni
(`ManualLaserSensor`). Böylece ölçüm akışı "lazer var mı yok mu" sorusunu hiç
sormaz, yalnızca `get_offset_mm()` çağırır.
"""

from __future__ import annotations

import logging
import threading
from typing import Any, Optional

from app.config_loader import load_config
from app.hardware.interfaces import HardwareUnavailableError, LaserSensor
from app.laser.driver import create_laser_sensor
from app.laser.laser_offset import LaserOffset, resolve_laser_offset

logger = logging.getLogger(__name__)


class LaserService:
    def __init__(self) -> None:
        self._sensor: Optional[LaserSensor] = None
        self._sensor_key: Optional[tuple] = None
        self._lock = threading.Lock()
        self._last_error: Optional[str] = None

    def _config(self) -> dict[str, Any]:
        return dict(load_config().get("laser", {}))

    def get_sensor(self) -> LaserSensor:
        """Config'e uygun sensör; ayarlar değişirse yeniden oluşturulur."""
        cfg = self._config()
        key = (
            bool(cfg.get("enabled", False)),
            str(cfg.get("port", "")),
            int(cfg.get("baudrate", 0) or 0),
            cfg.get("manual_distance_mm"),
        )
        with self._lock:
            if self._sensor is None or self._sensor_key != key:
                if self._sensor is not None:
                    self._safe_disconnect(self._sensor)
                self._sensor = create_laser_sensor(cfg)
                self._sensor_key = key
                if bool(cfg.get("enabled", False)):
                    try:
                        self._sensor.connect()
                        self._last_error = None
                    except HardwareUnavailableError as exc:
                        self._last_error = str(exc)
                        logger.warning("Lazer bağlanamadı: %s", exc)
            return self._sensor

    @staticmethod
    def _safe_disconnect(sensor: LaserSensor) -> None:
        try:
            sensor.disconnect()
        except Exception as exc:  # pragma: no cover — donanıma bağlı
            logger.warning("Lazer kapatılırken hata: %s", exc)

    def get_offset(self) -> LaserOffset:
        """Z ofseti — canlı okuma varsa ondan, yoksa statik config değerinden."""
        return resolve_laser_offset(sensor=self.get_sensor(), cfg=self._config())

    def get_offset_mm(self) -> float:
        return self.get_offset().value_mm

    def shutdown(self) -> None:
        with self._lock:
            sensor, self._sensor = self._sensor, None
            self._sensor_key = None
        if sensor is not None:
            self._safe_disconnect(sensor)

    def status(self) -> dict[str, Any]:
        sensor = self.get_sensor()
        info = dict(sensor.describe())
        info["enabled"] = bool(self._config().get("enabled", False))
        info["offset"] = self.get_offset().as_dict()
        if self._last_error:
            info.setdefault("last_error", self._last_error)
        return info


laser_service = LaserService()
