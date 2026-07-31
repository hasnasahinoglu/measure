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
        self, pixel_diameter: float, real_value: float, unit: str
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
        config["calibration"] = cal
        save_config(config)

        return {
            "pixels_per_mm": pixels_per_mm,
            "unit": unit,
            "calibrated_at": calibrated_at,
        }

    def get_pixels_per_mm(self) -> Optional[float]:
        return self.get_calibration_block().get("pixels_per_mm")


calibration_service = CalibrationService()
