"""
CalibrationService — docs/02-ARCHITECTURE.md §3, docs/04-CV_PIPELINE.md §5
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Optional

from app.config_loader import load_config, save_config

# Fiziksel birim dönüşümleri (makineye özgü değil; AGENTS.md Konfigürasyon Kuralı istisnası)
MM_PER_UNIT = {
    "mm": 1.0,
    "cm": 10.0,
    "inç": 25.4,
}


class CalibrationService:
    def get_calibration_block(self) -> dict[str, Any]:
        return deepcopy(load_config().get("calibration", {}))

    def get_status(self) -> dict[str, Any]:
        cal = self.get_calibration_block()
        pixels_per_mm = cal.get("pixels_per_mm")
        return {
            "is_calibrated": pixels_per_mm is not None,
            "pixels_per_mm": pixels_per_mm,
            "reference_object": str(cal.get("reference_object", "1 TL")),
            "reference_real_diameter_mm": float(cal.get("reference_real_diameter_mm", 26.15)),
            "calibrated_at": cal.get("last_calibrated_at"),
            "ui_circle_diameter_px": float(cal.get("ui_circle_diameter_px", 300)),
            "ui_circle_step_px": float(cal.get("ui_circle_step_px", 2)),
            "ui_circle_move_step_px": float(cal.get("ui_circle_move_step_px", 5)),
        }

    def calculate_pixels_per_mm(
        self, pixel_diameter: float, real_value: float, unit: str
    ) -> float:
        if unit not in MM_PER_UNIT:
            raise ValueError("INVALID_UNIT")
        real_mm = real_value * MM_PER_UNIT[unit]
        if real_mm <= 0 or pixel_diameter <= 0:
            raise ValueError("INVALID_UNIT")
        return pixel_diameter / real_mm

    def set_calibration(
        self,
        pixel_diameter: float,
        real_value: float,
        unit: str,
        reference_object: Optional[str] = None,
    ) -> dict[str, Any]:
        if unit not in MM_PER_UNIT:
            raise ValueError("INVALID_UNIT")

        pixels_per_mm = self.calculate_pixels_per_mm(pixel_diameter, real_value, unit)
        real_mm = real_value * MM_PER_UNIT[unit]
        calibrated_at = datetime.now(timezone.utc).replace(microsecond=0)

        config = load_config()
        cal = deepcopy(config.get("calibration", {}))
        cal["pixels_per_mm"] = pixels_per_mm
        cal["reference_real_diameter_mm"] = real_mm
        cal["last_calibrated_at"] = calibrated_at.isoformat().replace("+00:00", "Z")
        name = (reference_object or "").strip()
        if name:
            cal["reference_object"] = name
        config["calibration"] = cal
        save_config(config)

        return {
            "pixels_per_mm": pixels_per_mm,
            "unit": unit,
            "reference_object": cal.get("reference_object", "1 TL"),
            "calibrated_at": calibrated_at,
        }

    def get_pixels_per_mm(self) -> Optional[float]:
        return self.get_calibration_block().get("pixels_per_mm")

    def apply_recipe_calibration(
        self,
        pixels_per_mm: float,
        reference_object: str,
        reference_real_diameter_mm: float,
    ) -> None:
        """Bir reçete aktifleştirildiğinde canlı kalibrasyonu doğrudan yazar.

        `pixels_per_mm`, endüstriyel kameralarda optik perspektif (paraksiyel)
        hatası nedeniyle fikstür/mesafeye bağlıdır — her reçete kendi ölçüm
        oranını taşır (docs/04-CV_PIPELINE.md §6.1). `set_calibration` gibi
        `calibration.pixels_per_mm`/`last_calibrated_at` alanları normal
        `PUT /api/settings` yolunda salt-okunurdur (bkz. `settings_service.py`
        `_CALIBRATION_READONLY`); reçete aktivasyonu bu ikinci meşru
        yazıcıdır ve `config_loader` üzerinden doğrudan yazar. Operatörden
        yeniden kalibrasyon istenmez — reçetenin kendi oranı anında geçerli
        olur.
        """
        config = load_config()
        cal = deepcopy(config.get("calibration", {}))
        cal["pixels_per_mm"] = float(pixels_per_mm)
        cal["reference_object"] = reference_object
        cal["reference_real_diameter_mm"] = float(reference_real_diameter_mm)
        config["calibration"] = cal
        save_config(config)


calibration_service = CalibrationService()
