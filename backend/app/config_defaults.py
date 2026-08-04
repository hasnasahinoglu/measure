"""config.json varsayılanları — Ayarlar paneli sıfırlama + validasyon referansı.

Mimari (docs/02-ARCHITECTURE.md): Vizör + Burst Ölçüm. Canlı/Foto modu ayrımı yok.
"""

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
        "capture_width": 3840,
        "capture_height": 2160,
        "requested_fps": 15,
        "viewfinder_width": 1920,
        "viewfinder_height": 1080,
        "viewfinder_target_fps": 20,
        "viewfinder_jpeg_quality": 80,
        "capture_jpeg_quality": 95,
    },
    "calibration": {
        "pixels_per_mm": None,
        "reference_object": "1 TL",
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
    },
    "measurement": {
        "burst_frame_count": 3,
        "burst_capture_interval_ms": 80,
        "burst_min_valid_frames": 2,
    },
    "manual_measure": {
        "snap_origin_tolerance_px": 10,
        "snap_axis_tolerance_deg": 3,
        "line_hit_tolerance_px": 8,
    },
    "settings": {
        "unit": "mm",
    },
    "pipeline_debug": {
        "preview_width_px": 1080,
        "preview_jpeg_quality": 80,
    },
}


def get_default_config() -> dict[str, Any]:
    return deepcopy(DEFAULT_CONFIG)
