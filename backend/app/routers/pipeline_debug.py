"""
Reçete/Pipeline şelale (waterfall) debug router — docs/04-CV_PIPELINE.md §8.

Operatör "Reçete / Pipeline" sayfasında bir eşiği değiştirdiğinde bu endpoint
tetiklenir: KAYDEDİLMEMİŞ taslak `cv_pipeline` ayarlarıyla, bellekteki (veya
yeni yakalanan) TEK bir 4K test karesi baştan sona işlenir; her adımın
görüntüsü + süresi (ms) döner. Asıl ölçüm motoru her zaman 4K çalışır — sadece
dönen önizleme görüntüleri `pipeline_debug.preview_width_px`'e küçültülür.
"""

from __future__ import annotations

import asyncio
import base64
import logging
from typing import Any

import cv2
import numpy as np
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app import error_messages as errmsg
from app.config_loader import load_config
from app.models.schemas import PipelineDebugRequest, PipelineDebugResponse
from app.services import pipeline_debug_state
from app.services.calibration_service import calibration_service
from app.services.camera_service import camera_service
from app.services.cv_pipeline import build_waterfall

logger = logging.getLogger(__name__)

router = APIRouter()


def _camera_unavailable() -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={
            "error": True,
            "code": "CAMERA_NOT_AVAILABLE",
            "message": errmsg.CAMERA_NOT_AVAILABLE,
        },
    )


def _resize_for_preview(image: np.ndarray, target_width: int) -> np.ndarray:
    h, w = image.shape[:2]
    if w <= target_width or target_width <= 0:
        return image
    scale = target_width / float(w)
    new_size = (target_width, max(1, int(round(h * scale))))
    return cv2.resize(image, new_size, interpolation=cv2.INTER_AREA)


def _encode_step_image(image: np.ndarray, width: int, quality: int) -> str:
    preview = _resize_for_preview(image, width)
    jpeg = camera_service.encode_jpeg(preview, quality)
    if jpeg is None:
        raise RuntimeError("JPEG encode failed")
    return base64.b64encode(jpeg).decode("ascii")


@router.post("/debug-pipeline/capture")
async def capture_test_frame():
    """Reçete sayfası için yeni bir 4K test karesi yakalar (bellekte tutulur)."""
    if not camera_service.is_available():
        return _camera_unavailable()
    frame = await asyncio.to_thread(camera_service.get_latest_frame)
    if frame is None:
        return _camera_unavailable()
    pipeline_debug_state.set_test_frame(frame)
    height, width = frame.shape[:2]
    return {"width": int(width), "height": int(height)}


@router.post("/debug-pipeline", response_model=PipelineDebugResponse)
async def debug_pipeline(body: PipelineDebugRequest):
    frame = pipeline_debug_state.get_test_frame()
    if frame is None:
        # Henüz test karesi yok — kameradan biri lazy olarak yakalanır.
        if not camera_service.is_available():
            return _camera_unavailable()
        frame = await asyncio.to_thread(camera_service.get_latest_frame)
        if frame is None:
            return _camera_unavailable()
        pipeline_debug_state.set_test_frame(frame)

    config = load_config()
    unit = config.get("settings", {}).get("unit", "mm")
    pixels_per_mm = calibration_service.get_pixels_per_mm()
    debug_cfg = config.get("pipeline_debug", {})
    preview_width = int(debug_cfg.get("preview_width_px", 1080))
    preview_quality = int(debug_cfg.get("preview_jpeg_quality", 80))

    cv_cfg: dict[str, Any] = body.cv_pipeline.model_dump()

    result = await asyncio.to_thread(build_waterfall, frame, cv_cfg, pixels_per_mm, unit)

    steps = [
        {
            "step": s["step"],
            "time_ms": round(float(s["time_ms"]), 3),
            "image_base64": _encode_step_image(s["image"], preview_width, preview_quality),
        }
        for s in result["steps"]
    ]
    return {
        "steps": steps,
        "detected": result["detected"],
        "measurements": result["measurements"],
    }
