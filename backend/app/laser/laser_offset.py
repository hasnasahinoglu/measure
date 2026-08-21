"""Lazer Z ofseti — tek giriş noktası.

`get_laser_offset()`, ölçüm düzlemine göre parça üst yüzeyinin yükseklik ofsetini
(mm) döner. Bugün bu değer `config.json` → `laser.static_offset_mm` içindeki
**statik** değerdir; sensör güvenilir okuma yapmaya başladığında yalnızca bu
modül canlı okumaya geçer, çağıran kod (ölçek/yükseklik telafisi, reçeteler)
hiç değişmez.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional

from app.config_loader import load_config
from app.hardware.interfaces import LaserSensor

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LaserOffset:
    """Z ofseti ve kaynağı.

    `is_live=False` → değer manuel/statik girişten geldi (şu anki durum).
    """

    value_mm: float
    is_live: bool
    source: str

    def as_dict(self) -> dict[str, Any]:
        return {"value_mm": self.value_mm, "is_live": self.is_live, "source": self.source}


def _laser_config(cfg: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    if cfg is not None:
        return cfg
    return load_config().get("laser", {})


def get_laser_offset(cfg: Optional[dict[str, Any]] = None) -> float:
    """Kullanılacak Z ofseti (mm) — şimdilik statik config değeri."""
    return resolve_laser_offset(cfg=cfg).value_mm


def resolve_laser_offset(
    sensor: Optional[LaserSensor] = None,
    cfg: Optional[dict[str, Any]] = None,
) -> LaserOffset:
    """Ofseti kaynağıyla birlikte çözer.

    Sensör verilmişse ve canlı okuma yapabiliyorsa onun değeri kullanılır;
    aksi halde statik config değeri döner. Bu yüzden çağıran taraf, lazer
    devreye girdiğinde hiçbir değişiklik yapmak zorunda kalmaz.
    """
    laser_cfg = _laser_config(cfg)
    static_value = float(laser_cfg.get("static_offset_mm", 0.0) or 0.0)

    if sensor is not None:
        try:
            reading = sensor.read_distance_mm()
        except Exception as exc:  # pragma: no cover — donanıma bağlı
            logger.warning("Lazer okunamadı, statik ofset kullanılıyor: %s", exc)
            reading = None
        if reading is not None and reading.is_live and reading.distance_mm is not None:
            return LaserOffset(
                value_mm=float(reading.distance_mm),
                is_live=True,
                source=reading.source,
            )

    return LaserOffset(value_mm=static_value, is_live=False, source="config.static_offset_mm")
