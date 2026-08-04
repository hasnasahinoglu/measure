"""
Kalibrasyon router — docs/03-API_SPEC.md §2

Kalibrasyon canlı/vizör akışı üzerinden DEĞİL, `POST /calibration/capture` ile
alınan tek bir ham (4K) fotoğraf üzerinden yapılır — burst ölçümle aynı
çözünürlük uzayında olması (pixels_per_mm tutarlılığı) için (docs/02-ARCHITECTURE.md).
"""

from __future__ import annotations

import base64

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app import error_messages as errmsg
from app.models.schemas import (
    CalibrationCaptureResponse,
    CalibrationSetRequest,
    CalibrationSetResponse,
    CalibrationStatusResponse,
)
from app.services.calibration_service import calibration_service
from app.services.camera_service import camera_service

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
