"""Ölçek servisi — `pixel_to_mm` (mm/px) değerinin tek sahibi.

Ölçek iki yolla oluşur:

1. **Kinematik kalibrasyon** (hedef): kamera sabitken robot X/Y'de bilinen bir
   mesafe kaydırılır, piksel kayması ölçülür
   (`app.camera_robot_calibration.pixel_to_mm`). Akış henüz uygulanmadı.
2. **Manuel giriş** (bugün): operatör mm/px değerini Ölçek sekmesinden girer.

Her iki durumda da değer `config.json` → `scale` bölümünde yaşar; ölçüm tarafı
kaynağı bilmek zorunda değildir.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

from app.camera_robot_calibration.pixel_to_mm import KinematicScale
from app.config_loader import load_config, update_config_section

logger = logging.getLogger(__name__)

SECTION = "scale"


class ScaleNotSetError(RuntimeError):
    """Ölçek tanımlı değil — API'de SCALE_NOT_SET."""


def _now_iso() -> str:
    return (
        datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    )


@dataclass(frozen=True)
class ScaleInfo:
    """Ölçek durumu — API ve tanı çıktılarının kaynağı."""

    mm_per_px: Optional[float]
    source: str
    camera_height_mm: Optional[float] = None
    reference_distance_mm: Optional[float] = None
    updated_at: Optional[str] = None

    @property
    def is_set(self) -> bool:
        return self.mm_per_px is not None and self.mm_per_px > 0

    def as_dict(self) -> dict[str, Any]:
        return {
            "is_set": self.is_set,
            "pixel_to_mm": self.mm_per_px,
            "source": self.source,
            "camera_height_mm": self.camera_height_mm,
            "reference_distance_mm": self.reference_distance_mm,
            "updated_at": self.updated_at,
        }


class ScaleService:
    def get_block(self) -> dict[str, Any]:
        return dict(load_config().get(SECTION, {}))

    def get_info(self) -> ScaleInfo:
        block = self.get_block()
        raw = block.get("pixel_to_mm")
        try:
            mm_per_px = float(raw) if raw not in (None, "") else None
        except (TypeError, ValueError):
            logger.warning("scale.pixel_to_mm sayıya çevrilemedi: %r", raw)
            mm_per_px = None
        if mm_per_px is not None and mm_per_px <= 0:
            mm_per_px = None
        return ScaleInfo(
            mm_per_px=mm_per_px,
            source=str(block.get("source", "manual")),
            camera_height_mm=_optional_float(block.get("camera_height_mm")),
            reference_distance_mm=_optional_float(block.get("reference_distance_mm")),
            updated_at=block.get("updated_at"),
        )

    def require_mm_per_px(self) -> float:
        info = self.get_info()
        if not info.is_set:
            raise ScaleNotSetError("scale.pixel_to_mm tanımlı değil.")
        assert info.mm_per_px is not None
        return info.mm_per_px

    def set_manual(
        self,
        mm_per_px: float,
        camera_height_mm: Optional[float] = None,
        reference_distance_mm: Optional[float] = None,
    ) -> ScaleInfo:
        """Operatörün girdiği ölçeği kaydeder."""
        if mm_per_px <= 0:
            raise ValueError("pixel_to_mm pozitif olmalı.")
        updates: dict[str, Any] = {
            "pixel_to_mm": float(mm_per_px),
            "source": "manual",
            "updated_at": _now_iso(),
        }
        if camera_height_mm is not None:
            updates["camera_height_mm"] = float(camera_height_mm)
        if reference_distance_mm is not None:
            updates["reference_distance_mm"] = float(reference_distance_mm)
        update_config_section(SECTION, updates)
        logger.info("Ölçek manuel güncellendi: %.6f mm/px", mm_per_px)
        return self.get_info()

    def apply_kinematic(self, scale: KinematicScale) -> ScaleInfo:
        """Kinematik kalibrasyon sonucunu kaydeder (akış uygulandığında kullanılacak)."""
        updates = dict(scale.as_config_patch())
        updates["updated_at"] = _now_iso()
        update_config_section(SECTION, updates)
        logger.info(
            "Ölçek kinematik kalibrasyondan güncellendi: %.6f mm/px (anizotropi %.3f)",
            scale.mm_per_px,
            scale.anisotropy,
        )
        return self.get_info()


def _optional_float(raw: Any) -> Optional[float]:
    if raw in (None, ""):
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


scale_service = ScaleService()
