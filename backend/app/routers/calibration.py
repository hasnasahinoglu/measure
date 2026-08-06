"""
Kalibrasyon router — docs/03-API_SPEC.md §2

Kalibrasyon canlı/vizör akışı üzerinden DEĞİL, `POST /calibration/capture` ile
alınan tek bir ham (4K) fotoğraf üzerinden yapılır — burst ölçümle aynı
çözünürlük uzayında olması (pixels_per_mm tutarlılığı) için (docs/02-ARCHITECTURE.md).
"""

from __future__ import annotations

import asyncio
import base64
from typing import Any, Optional

import cv2
import numpy as np
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app import error_messages as errmsg
from app.models.schemas import (
    CalibrationAutoFitResponse,
    CalibrationCaptureResponse,
    CalibrationSetRequest,
    CalibrationSetResponse,
    CalibrationStatusResponse,
)
from app.services.calibration_service import calibration_service
from app.services.camera_service import camera_service
from app.services.cv_pipeline import _pipeline_config, find_objects, preprocess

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


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": True, "code": code, "message": message})


def _largest_enclosing_circle(
    frame: np.ndarray, cfg: dict[str, Any]
) -> Optional[tuple[float, float, float]]:
    """Standart pipeline (preprocess + find_objects) ile en büyük dış konturun
    minEnclosingCircle'ı — sıfırdan CV mantığı yazılmaz, mevcut altyapı kullanılır.
    """
    binary = preprocess(frame, cfg)
    objects = find_objects(binary, cfg)
    if not objects:
        return None
    outer, _inners = max(objects, key=lambda obj: cv2.contourArea(obj[0]))
    (cx, cy), r = cv2.minEnclosingCircle(outer)
    return float(cx), float(cy), float(r)


@router.get("/status", response_model=CalibrationStatusResponse)
async def calibration_status():
    return calibration_service.get_status()


@router.post("/capture", response_model=CalibrationCaptureResponse)
async def calibration_capture():
    """Kalibrasyon ekranı için ham/tam çözünürlük (4K) fotoğraf yakalar."""
    if not camera_service.is_available():
        return _camera_unavailable()
    frame = camera_service.get_latest_frame()
    if frame is None:
        return _camera_unavailable()
    jpeg = camera_service.encode_jpeg(frame, camera_service.capture_jpeg_quality)
    if jpeg is None:
        return _camera_unavailable()
    height, width = frame.shape[:2]
    return {
        "photo_base64": base64.b64encode(jpeg).decode("ascii"),
        "width": int(width),
        "height": int(height),
    }


@router.post("/auto-fit", response_model=CalibrationAutoFitResponse)
async def calibration_auto_fit():
    """Kalibrasyon çemberini nesnenin dış çeperine otomatik oturtur.

    Sıfırdan bir CV mantığı yazılmaz: standart `cv_pipeline` altyapısı
    (`_pipeline_config`, `preprocess`, `find_objects` — aynı gürültü eleme/
    eşikleme ayarları) kullanılır. En büyük (alan) dış kontur için
    `cv2.minEnclosingCircle` çalıştırılır; ölçüm/birim dönüşümü YAPILMAZ,
    sadece ham piksel merkez/yarıçap döner (docs/03-API_SPEC.md §2).
    """
    if not camera_service.is_available():
        return _camera_unavailable()
    frame = await asyncio.to_thread(camera_service.get_latest_frame)
    if frame is None:
        return _camera_unavailable()

    cfg = _pipeline_config()
    result = await asyncio.to_thread(_largest_enclosing_circle, frame, cfg)
    if result is None:
        return _error(404, "NO_OBJECT_DETECTED", errmsg.NO_OBJECT_DETECTED)

    cx, cy, r = result
    return {"cx": cx, "cy": cy, "r": r}


@router.post("/set", response_model=CalibrationSetResponse)
async def calibration_set(body: CalibrationSetRequest):
    try:
        result = calibration_service.set_calibration(
            pixel_diameter=body.pixel_diameter,
            real_value=body.real_value,
            unit=body.unit,
            reference_object=body.reference_object,
        )
    except ValueError:
        return JSONResponse(
            status_code=400,
            content={
                "error": True,
                "code": "INVALID_UNIT",
                "message": "Desteklenmeyen birim değeri gönderildi.",
            },
        )
    return result
