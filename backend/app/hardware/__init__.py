"""Donanım katmanı — port (arayüz) ve adapter (sürücü) ayrımı.

Üst katmanlar (reçeteler, servisler, router'lar) yalnızca `interfaces.py`
içindeki protokolleri bilir; `pypylon` / `fairino` / `pyserial` gibi somut
sürücüler bu paketin dışına sızmaz (bkz. `.cursorrules` KURAL 2).
"""

from app.hardware.interfaces import (  # noqa: F401
    FrameSource,
    HardwareError,
    HardwareUnavailableError,
    LaserReading,
    LaserSensor,
    Pose,
    RobotArm,
)
