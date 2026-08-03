"""Burst ölçüm medyan birleştirme unit testleri — sentetik ölçüm listeleri."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.services.burst_measure import (  # noqa: E402
    InsufficientValidFramesError,
    combine_burst_samples,
    median_by_id,
)


def _circle(diameter_px: float, diameter_value: float | None = None) -> list[dict]:
    if diameter_value is None:
        diameter_value = diameter_px / 10.0
    return [
        {
            "id": "outer",
            "contour_type": "circle",
            "center_px": [320.0, 240.0],
            "diameter_px": diameter_px,
            "diameter_value": diameter_value,
        }
    ]


def test_median_by_id_rejects_outlier_naturally():
    # 3 kareden biri parlama/gürültü yüzünden çok sapmış (300) — medyan bunu eler.
    samples = [_circle(100), _circle(102), _circle(300)]
    med, stddevs = median_by_id(samples)
    assert abs(med[0]["diameter_px"] - 102.0) < 1e-6
    assert stddevs["outer"] > 0


def test_combine_burst_samples_picks_representative_frame():
    packed = [
        ("frame_a", _circle(100)),
        ("frame_b", _circle(102)),
        ("frame_c", _circle(300)),
    ]
    result = combine_burst_samples(packed, min_valid_frames=2, frames_captured=3)
    assert abs(result["measurements"][0]["diameter_px"] - 102.0) < 1e-6
    # Medyana en yakın ölçüm frame_b'den geldiği için o seçilmeli.
    assert result["frame"] == "frame_b"
    assert result["quality"]["frames_captured"] == 3
    assert result["quality"]["frames_valid"] == 3
    assert result["quality"]["frames_no_detection"] == 0


def test_insufficient_valid_frames():
    packed = [("frame_a", _circle(100))]
    with pytest.raises(InsufficientValidFramesError):
        combine_burst_samples(packed, min_valid_frames=2, frames_captured=3)
