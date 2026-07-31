"""Foto modu aggregation unit testleri — sentetik ölçüm listeleri."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.services.photo_mode import (  # noqa: E402
    InsufficientValidFramesError,
    aggregate_measurement_lists,
    combine_photo_samples,
    reject_outlier_samples,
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


def test_aggregate_median_and_mean():
    samples = [
        _circle(100),
        _circle(110),
        _circle(200),  # aykırı ama aggregation'da henüz elenmez
    ]
    med, _ = aggregate_measurement_lists(samples, "median")
    assert abs(med[0]["diameter_px"] - 110.0) < 1e-6

    mean, std = aggregate_measurement_lists(samples, "mean")
    assert abs(mean[0]["diameter_px"] - (100 + 110 + 200) / 3) < 1e-6
    assert std["outer"] > 0


def test_outlier_reject_then_median():
    # 100 civarı + bir aşırı aykırı 300
    packed = [
        (None, _circle(100)),
        (None, _circle(102)),
        (None, _circle(98)),
        (None, _circle(101)),
        (None, _circle(300)),
    ]
    kept, rejected = reject_outlier_samples(packed, reject_ratio=0.25)
    assert rejected >= 1
    for _, measurements in kept:
        assert abs(measurements[0]["diameter_px"] - 100) < 10

    result = combine_photo_samples(
        packed,
        aggregation="median",
        outlier_reject_ratio=0.25,
        min_valid_frames=3,
        frames_captured=5,
    )
    assert result["quality"]["frames_used"] >= 3
    assert result["quality"]["frames_rejected"] >= 1
    assert abs(result["measurements"][0]["diameter_px"] - 100) < 5


def test_insufficient_valid_frames():
    packed = [(None, _circle(100)), (None, _circle(101))]
    with pytest.raises(InsufficientValidFramesError):
        combine_photo_samples(
            packed,
            aggregation="median",
            outlier_reject_ratio=0,
            min_valid_frames=5,
            frames_captured=5,
        )
