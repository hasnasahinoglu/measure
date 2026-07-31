"""Manuel ölçüm mesafe hesabı — docs/03-API_SPEC.md §4."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.services.cv_pipeline import px_to_unit  # noqa: E402


def test_manual_distance_px_to_mm():
    # 360 px, 15.774 px/mm → ~22.83 mm (API örneği)
    distance_px = 360.0
    pixels_per_mm = 15.774
    value = round(px_to_unit(distance_px, pixels_per_mm, "mm"), 2)
    assert abs(value - 22.83) < 0.02


def test_manual_distance_unit_cm():
    # 254 px / 10 px/mm = 25.4 mm = 2.54 cm
    value = round(px_to_unit(254.0, 10.0, "cm"), 2)
    assert abs(value - 2.54) < 0.01
