"""
CV pipeline birim testleri — sentetik görüntüler.
docs/06-TASKS.md Milestone 3 (+ iç/dış eşleşme, sınır filtre)
"""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.config_loader import load_config, save_config  # noqa: E402
from app.services import cv_pipeline  # noqa: E402


def _default_cv_cfg(**overrides):
    base = {
        "circularity_threshold": 0.85,
        "approx_epsilon_ratio": 0.01,
        "min_contour_area": 200,
        "max_contour_area": 0,
        "min_edge_length_px": 15,
        "gaussian_blur_ksize": 5,
        "morph_kernel_size": 5,
        "morph_close_iterations": 1,
        "threshold_method": "otsu",
        "adaptive_block_size": 11,
        "adaptive_c": 2,
        "use_canny": False,
        "canny_low": 50,
        "canny_high": 150,
        "invert_binary": False,
        "use_clahe": False,
        "clahe_clip_limit": 2.0,
        "clahe_tile_grid": 8,
        "exclude_border_contours": True,
        "border_margin_px": 5,
        "object_selection": "largest",
        "pipeline_hz": 8,
        "overlay_smoothing_window": 3,
    }
    base.update(overrides)
    return base


@pytest.fixture()
def ensure_cv_config():
    config = load_config()
    original = config.get("cv_pipeline")
    config["cv_pipeline"] = _default_cv_cfg()
    save_config(config)
    yield
    config = load_config()
    if original is None:
        config.pop("cv_pipeline", None)
    else:
        config["cv_pipeline"] = original
    save_config(config)


def _blank(w: int = 640, h: int = 480) -> np.ndarray:
    return np.zeros((h, w, 3), dtype=np.uint8)


def test_circle_diameter_mm(ensure_cv_config):
    frame = _blank()
    center = (320, 240)
    radius = 100
    cv2.circle(frame, center, radius, (255, 255, 255), -1)

    pixels_per_mm = 10.0
    measurements = cv_pipeline.process_frame(frame, pixels_per_mm, "mm")

    circles = [m for m in measurements if m["contour_type"] == "circle"]
    assert len(circles) >= 1
    outer = next(m for m in circles if m["id"] == "outer")
    assert abs(outer["diameter_px"] - 200.0) < 4.0
    assert abs(outer["diameter_value"] - 20.0) < 0.5
    assert abs(outer["center_px"][0] - 320) < 3
    assert abs(outer["center_px"][1] - 240) < 3


def test_rectangle_perpendicular_dimensions(ensure_cv_config):
    frame = _blank()
    x1, y1, x2, y2 = 220, 190, 420, 290
    cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 255, 255), -1)

    pixels_per_mm = 10.0
    measurements = cv_pipeline.process_frame(frame, pixels_per_mm, "mm")

    lines = [m for m in measurements if m["contour_type"] == "line"]
    assert len(lines) >= 2
    lengths = sorted(m["length_px"] for m in lines)
    assert any(abs(L - 100.0) < 8.0 for L in lengths)
    assert any(abs(L - 200.0) < 8.0 for L in lengths)


def test_concentric_washer_inner_outer_match(ensure_cv_config):
    """İki eş merkezli daire (rondela): RETR_CCOMP iç/dış eşleşmesi."""
    frame = _blank()
    center = (320, 240)
    outer_r, inner_r = 120, 60
    cv2.circle(frame, center, outer_r, (255, 255, 255), -1)
    cv2.circle(frame, center, inner_r, (0, 0, 0), -1)

    measurements = cv_pipeline.process_frame(frame, 10.0, "mm")
    circles = {m["id"]: m for m in measurements if m["contour_type"] == "circle"}
    assert "outer" in circles
    assert "inner" in circles

    assert abs(circles["outer"]["diameter_px"] - outer_r * 2) < 6.0
    assert abs(circles["inner"]["diameter_px"] - inner_r * 2) < 6.0
    assert abs(circles["outer"]["center_px"][0] - center[0]) < 4
    assert abs(circles["outer"]["center_px"][1] - center[1]) < 4
    assert abs(circles["inner"]["center_px"][0] - center[0]) < 4
    assert abs(circles["inner"]["center_px"][1] - center[1]) < 4


def test_border_contour_excluded(ensure_cv_config):
    frame = _blank()
    # Kenara yapışık büyük beyaz blok — border filtresiyle elenmeli
    cv2.rectangle(frame, (0, 0), (200, 480), (255, 255, 255), -1)
    with pytest.raises(cv_pipeline.NoObjectDetectedError):
        cv_pipeline.process_frame(frame, 10.0, "mm")


def test_calibration_not_set(ensure_cv_config):
    frame = _blank()
    cv2.circle(frame, (320, 240), 50, (255, 255, 255), -1)
    with pytest.raises(cv_pipeline.CalibrationNotSetError):
        cv_pipeline.process_frame(frame, None, "mm")


def test_no_object(ensure_cv_config):
    frame = _blank()
    with pytest.raises(cv_pipeline.NoObjectDetectedError):
        cv_pipeline.process_frame(frame, 10.0, "mm")


def test_unit_conversion_cm(ensure_cv_config):
    frame = _blank()
    cv2.circle(frame, (320, 240), 100, (255, 255, 255), -1)
    measurements = cv_pipeline.process_frame(frame, 10.0, "cm")
    outer = next(m for m in measurements if m["id"] == "outer")
    assert abs(outer["diameter_value"] - 2.0) < 0.1
