"""config.json varsayılanları — Ayarlar paneli sıfırlama + validasyon referansı."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

DEFAULT_CONFIG: dict[str, Any] = {
    "server": {
        "host": "0.0.0.0",
        "port": 8000,
        "allowed_origins": ["*"],
    },
    "camera": {
        "device_index": 0,
        "capture_backend": "auto",
        "width": 1920,
        "height": 1080,
        "requested_fps": 30,
        "stream_target_fps": 20,
        "stream_jpeg_quality": 80,
        "snapshot_jpeg_quality": 95,
    },
    "calibration": {
        "pixels_per_mm": None,
        "reference_object": "1_try_coin",
        "reference_real_diameter_mm": 26.15,
        "last_calibrated_at": None,
        "ui_circle_diameter_px": 300,
        "ui_circle_step_px": 2,
        "ui_circle_move_step_px": 5,
    },
    "cv_pipeline": {
        "circularity_threshold": 0.85,
        "approx_epsilon_ratio": 0.01,
        "min_contour_area": 500,
        "max_contour_area": 0,
        "min_edge_length_px": 20,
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
        "photo_mode_frame_count": 10,
        "photo_mode_capture_interval_ms": 50,
        "photo_mode_aggregation": "median",
        "photo_mode_outlier_reject_ratio": 0,
        "photo_mode_min_valid_frames": 5,
    },
    "manual_measure": {
        "snap_origin_tolerance_px": 10,
        "snap_axis_tolerance_deg": 3,
        "line_hit_tolerance_px": 8,
    },
    "settings": {
        "unit": "mm",
        "display_mode": "live",
        "photo_mode": {
            "average_frame_count": 5,
            "result_display": "duration",
            "result_display_seconds": 5,
        },
    },
}


def get_default_config() -> dict[str, Any]:
    return deepcopy(DEFAULT_CONFIG)
