"""
Kalibrasyon router — docs/03-API_SPEC.md §2
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.models.schemas import (
    CalibrationSetRequest,
    CalibrationSetResponse,
    CalibrationStatusResponse,
)
from app.services.calibration_service import calibration_service

router = APIRouter()


@router.get("/status", response_model=CalibrationStatusResponse)
async def calibration_status():
    return calibration_service.get_status()


@router.post("/set", response_model=CalibrationSetResponse)
async def calibration_set(body: CalibrationSetRequest):
    try:
        result = calibration_service.set_calibration(
            pixel_diameter=body.pixel_diameter,
            real_value=body.real_value,
            unit=body.unit,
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
