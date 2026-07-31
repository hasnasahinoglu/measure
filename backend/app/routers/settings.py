"""
Ayarlar router — docs/03-API_SPEC.md §3
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body
from fastapi.responses import JSONResponse

from app.models.schemas import FullConfigModel, SettingsUpdateResponse
from app.services.settings_service import (
    SettingsValidationError,
    get_full_config,
    reset_to_defaults,
    update_full_config,
)

router = APIRouter()


def _validation_error(exc: SettingsValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error": True,
            "code": "SETTINGS_VALIDATION_ERROR",
            "message": exc.message,
            "details": exc.details,
        },
    )


@router.get("", response_model=FullConfigModel)
async def get_settings():
    return get_full_config()


@router.put("", response_model=SettingsUpdateResponse)
async def put_settings(body: dict[str, Any] = Body(...)):
    try:
        return update_full_config(body)
    except SettingsValidationError as exc:
        return _validation_error(exc)


@router.post("/reset", response_model=SettingsUpdateResponse)
async def reset_settings():
    try:
        return reset_to_defaults(preserve_calibration_result=True)
    except SettingsValidationError as exc:
        return _validation_error(exc)
