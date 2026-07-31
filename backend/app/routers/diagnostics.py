"""
GET /api/diagnostics — M9 uçtan uca test için anlık sistem durumu.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter

from app.config_loader import load_config
from app.models.schemas import DiagnosticsResponse
from app.routers.measurement import get_measurements_ws_count
from app.services.camera_service import camera_service
from app.services.calibration_service import calibration_service

router = APIRouter()


def _now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _cv_pipeline_summary(pipe: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "invert_binary",
        "threshold_method",
        "circularity_threshold",
        "approx_epsilon_ratio",
        "min_contour_area",
        "max_contour_area",
        "min_edge_length_px",
        "gaussian_blur_ksize",
        "morph_kernel_size",
        "morph_close_iterations",
        "use_canny",
        "use_clahe",
        "exclude_border_contours",
        "border_margin_px",
        "object_selection",
        "pipeline_hz",
        "overlay_smoothing_window",
        "adaptive_block_size",
        "adaptive_c",
    )
    return {k: pipe.get(k) for k in keys if k in pipe}


def _photo_mode_summary(config: dict[str, Any]) -> dict[str, Any]:
    pipe = config.get("cv_pipeline", {})
    ui = config.get("settings", {}).get("photo_mode", {})
    return {
        "ui_average_frame_count": ui.get("average_frame_count"),
        "ui_result_display": ui.get("result_display"),
        "ui_result_display_seconds": ui.get("result_display_seconds"),
        "photo_mode_frame_count": pipe.get("photo_mode_frame_count"),
        "photo_mode_capture_interval_ms": pipe.get("photo_mode_capture_interval_ms"),
        "photo_mode_aggregation": pipe.get("photo_mode_aggregation"),
        "photo_mode_outlier_reject_ratio": pipe.get("photo_mode_outlier_reject_ratio"),
        "photo_mode_min_valid_frames": pipe.get("photo_mode_min_valid_frames"),
        "effective_frame_count": ui.get("average_frame_count")
        or pipe.get("photo_mode_frame_count"),
    }


@router.get("/diagnostics", response_model=DiagnosticsResponse)
async def diagnostics():
    """Tek bakışta kamera / kalibrasyon / config özeti / WS bağlantı sayısı."""
    config = load_config()
    cal = calibration_service.get_calibration_block()
    ppm = cal.get("pixels_per_mm")
    return {
        "timestamp": _now_iso(),
        "camera": camera_service.get_diagnostics(),
        "calibration": {
            "is_calibrated": ppm is not None,
            "pixels_per_mm": ppm,
            "last_calibrated_at": cal.get("last_calibrated_at"),
            "reference_real_diameter_mm": cal.get("reference_real_diameter_mm"),
        },
        "cv_pipeline": _cv_pipeline_summary(config.get("cv_pipeline", {})),
        "photo_mode": _photo_mode_summary(config),
        "manual_measure": dict(config.get("manual_measure", {})),
        "websocket": {
            "measurements_active_connections": get_measurements_ws_count(),
        },
    }
