"""Robot servisi — `RobotArm` örneğinin yaşam döngüsü.

Robot varsayılan olarak **kapalıdır** (`config.json` → `robot.enabled`). Kapalıysa
`get_arm()` `None` döner ve çağıran taraf robotsuz çalışmaya devam eder; ölçüm
akışı robota bağımlı değildir.
"""

from __future__ import annotations

import logging
import threading
from typing import Any, Optional

from app.config_loader import load_config
from app.hardware.interfaces import HardwareError, HardwareUnavailableError, RobotArm
from app.robot.client import create_robot_arm

logger = logging.getLogger(__name__)


class RobotService:
    def __init__(self) -> None:
        self._arm: Optional[RobotArm] = None
        self._lock = threading.Lock()
        self._last_error: Optional[str] = None

    def _config(self) -> dict[str, Any]:
        return dict(load_config().get("robot", {}))

    @property
    def enabled(self) -> bool:
        return bool(self._config().get("enabled", False))

    def get_arm(self, connect: bool = True) -> Optional[RobotArm]:
        """Bağlı robot kolunu döner; devre dışı/bağlanamıyorsa `None`."""
        if not self.enabled:
            return None
        with self._lock:
            if self._arm is None:
                self._arm = create_robot_arm(self._config())
            arm = self._arm
        if not connect:
            return arm
        try:
            if not arm.is_connected():
                arm.connect()
            self._last_error = None
            return arm
        except (HardwareUnavailableError, HardwareError) as exc:
            self._last_error = str(exc)
            logger.warning("Robot bağlantısı kurulamadı: %s", exc)
            return None

    def shutdown(self) -> None:
        with self._lock:
            arm, self._arm = self._arm, None
        if arm is not None:
            try:
                arm.disconnect()
            except Exception as exc:  # pragma: no cover — donanıma bağlı
                logger.warning("Robot kapatılırken hata: %s", exc)

    def status(self) -> dict[str, Any]:
        cfg = self._config()
        if not self.enabled:
            return {
                "enabled": False,
                "is_connected": False,
                "ip": cfg.get("ip"),
                "detail": "config.json → robot.enabled = false",
            }
        arm = self.get_arm(connect=bool(cfg.get("auto_connect", False)))
        if arm is None:
            return {
                "enabled": True,
                "is_connected": False,
                "ip": cfg.get("ip"),
                "last_error": self._last_error,
            }
        info = arm.describe()
        info["enabled"] = True
        if self._last_error:
            info.setdefault("last_error", self._last_error)
        return info


robot_service = RobotService()
