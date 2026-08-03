"""
GET /api/diagnostics — M9 uçtan uca test için anlık sistem durumu.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter

from app.config_loader import load_config
from app.models.schemas import DiagnosticsResponse
from app.services.calibration_service import calibration_service
from app.services.camera_service import camera_service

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
        "adaptive_block_size",
        "adaptive_c",
    )
    return {k: pipe.get(k) for k in keys if k in pipe}


@router.get("/diagnostics", response_model=DiagnosticsResponse)
async def diagnostics():
    """Tek bakışta kamera / kalibrasyon / config özeti (vizör + burst ölçüm mimarisi)."""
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
        "measurement": dict(config.get("measurement", {})),
        "manual_measure": dict(config.get("manual_measure", {})),
    }
