"""Ölçüm router — `docs/03-API_SPEC.md` §4.

- `POST /api/measure`            — aktif (veya istenen) reçeteyle tek ölçüm turu
- `POST /api/measurement/manual` — iki nokta arası mesafe

Sürekli/canlı ölçüm döngüsü yoktur: vizör yalnızca görüntüdür, ölçüm operatörün
"Ölç" komutuyla tetiklenir.
"""

from __future__ import annotations

import asyncio
import base64
import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app import error_messages as errmsg
from app.config_loader import load_config
from app.models.schemas import (
    ManualMeasurementRequest,
    ManualMeasurementResponse,
    MeasureRequest,
)
from app.recipes.base import MeasurementFailedError
from app.recipes.registry import RecipeNotFoundError
from app.services.measurement_service import (
    CameraUnavailableError,
    measurement_service,
)
from app.services.scale_service import ScaleNotSetError, scale_service
from app.units import InvalidUnitError, normalize_unit, px_to_unit
from app.vision.aggregate import InsufficientValidFramesError

logger = logging.getLogger(__name__)

router = APIRouter()


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status, content={"error": True, "code": code, "message": message}
    )


@router.post("/measure")
async def measure(body: MeasureRequest | None = None):
    """Reçeteyi N kare üzerinde çalıştırır, medyan sonucu ve adımları döner."""
    request = body or MeasureRequest()
    try:
        run = await asyncio.to_thread(
            measurement_service.run, request.recipe, request.include_steps
        )
    except RecipeNotFoundError as exc:
        name = str(exc).strip("'\"")
        return _error(404, "RECIPE_NOT_FOUND", errmsg.RECIPE_NOT_FOUND.format(name=name))
    except ScaleNotSetError:
        return _error(400, "SCALE_NOT_SET", errmsg.SCALE_NOT_SET)
    except InvalidUnitError:
        return _error(400, "INVALID_UNIT", errmsg.INVALID_UNIT)
    except CameraUnavailableError:
        return _error(503, "CAMERA_NOT_AVAILABLE", errmsg.CAMERA_NOT_AVAILABLE)
    except InsufficientValidFramesError as exc:
        return _error(
            422,
            "INSUFFICIENT_VALID_FRAMES",
            errmsg.INSUFFICIENT_VALID_FRAMES.format(
                valid=exc.valid, required=exc.required, captured=exc.captured
            ),
        )
    except MeasurementFailedError as exc:
        detail = str(exc) or errmsg.NO_OBJECT_DETECTED
        return _error(404, "NO_OBJECT_DETECTED", f"{detail} {errmsg.NO_OBJECT_DETECTED}")

    return {
        "recipe": run.recipe,
        "unit": run.unit,
        "measurements": run.measurement_dicts(),
        "photo_base64": base64.b64encode(run.photo_jpeg).decode("ascii"),
        "steps": run.steps,
        "quality": run.quality,
        "scale": run.scale,
        "notes": run.notes,
    }


@router.post("/measurement/manual", response_model=ManualMeasurementResponse)
async def measurement_manual(body: ManualMeasurementRequest):
    """İki nokta arası mesafe — aynı ölçek, aynı birim."""
    try:
        mm_per_px = scale_service.require_mm_per_px()
    except ScaleNotSetError:
        return _error(400, "SCALE_NOT_SET", errmsg.SCALE_NOT_SET)

    try:
        unit = normalize_unit(load_config().get("settings", {}).get("unit"))
    except InvalidUnitError:
        return _error(400, "INVALID_UNIT", errmsg.INVALID_UNIT)

    ax, ay = float(body.point_a_px[0]), float(body.point_a_px[1])
    bx, by = float(body.point_b_px[0]), float(body.point_b_px[1])
    distance_px = float(((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5)
    distance_value = round(px_to_unit(distance_px, mm_per_px, unit), 3)
    logger.info(
        "measurement.manual: distance_px=%.3f distance_value=%.3f unit=%s",
        distance_px,
        distance_value,
        unit,
    )
    return {
        "distance_px": distance_px,
        "distance_value": distance_value,
        "unit": unit,
    }
