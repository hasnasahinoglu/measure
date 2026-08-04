"""
Ölçüm router — docs/03-API_SPEC.md §4

- POST /measure           — Burst ölçüm (3x4K, medyan) — "Ölç" butonu
- POST /measurement/manual
- POST /measurement/debug

Not: Sürekli/canlı ölçüm döngüsü (WS) yoktur — mimari "Vizör + Burst Ölçüm"
(docs/02-ARCHITECTURE.md). Vizör akışı sadece görüntüdür, CV içermez.
"""

from __future__ import annotations

import asyncio
import base64
import logging
from typing import Any, Optional

import cv2
import numpy as np
from fastapi import APIRouter, File, UploadFile
from fastapi.responses import JSONResponse

from app import error_messages as errmsg
from app.config_loader import load_config
from app.models.schemas import ManualMeasurementRequest, ManualMeasurementResponse
from app.services.burst_measure import InsufficientValidFramesError, combine_burst_samples
from app.services.calibration_service import MM_PER_UNIT, calibration_service
from app.services.camera_service import camera_service
from app.services.cv_pipeline import (
    CalibrationNotSetError,
    NoObjectDetectedError,
    annotate_measurements,
    process_frame,
    process_frame_debug,
    px_to_unit,
)

logger = logging.getLogger(__name__)

router = APIRouter()


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": True, "code": code, "message": message},
    )


def _settings() -> dict[str, Any]:
    return load_config()["settings"]


def _pipeline_cfg() -> dict[str, Any]:
    return load_config()["cv_pipeline"]


def _measurement_cfg() -> dict[str, Any]:
    return load_config()["measurement"]


def _encode_png_b64(image) -> str:
    ok, buf = cv2.imencode(".png", image)
    if not ok:
        raise RuntimeError("PNG encode failed")
    return base64.b64encode(buf.tobytes()).decode("ascii")


def _log_measurement_config(context: str, pipe: dict[str, Any], **extra: Any) -> None:
    logger.info(
        "%s config: invert_binary=%s circularity_threshold=%s "
        "threshold_method=%s min_contour_area=%s max_contour_area=%s %s",
        context,
        pipe.get("invert_binary"),
        pipe.get("circularity_threshold"),
        pipe.get("threshold_method"),
        pipe.get("min_contour_area"),
        pipe.get("max_contour_area"),
        " ".join(f"{k}={v}" for k, v in extra.items()),
    )


@router.post("/measure")
async def measure():
    """Burst ölçüm: 3x4K kare bağımsız işlenir, medyan alınır, tek annotated foto döner.

    docs/04-CV_PIPELINE.md §6, docs/02-ARCHITECTURE.md.
    """
    pixels_per_mm = calibration_service.get_pixels_per_mm()
    if pixels_per_mm is None:
        return _error(400, "CALIBRATION_NOT_SET", errmsg.CALIBRATION_NOT_SET)

    if not camera_service.is_available():
        return _error(503, "CAMERA_NOT_AVAILABLE", errmsg.CAMERA_NOT_AVAILABLE)

    settings = _settings()
    unit = settings.get("unit", "mm")
    if unit not in MM_PER_UNIT:
        return _error(400, "INVALID_UNIT", errmsg.INVALID_UNIT)

    pipe = _pipeline_cfg()
    mcfg = _measurement_cfg()
    frame_count = max(1, int(mcfg.get("burst_frame_count", 3)))
    interval_ms = max(0, int(mcfg.get("burst_capture_interval_ms", 80)))
    min_valid = max(1, min(int(mcfg.get("burst_min_valid_frames", 2)), frame_count))

    _log_measurement_config(
        "measure",
        pipe,
        burst_frame_count=frame_count,
        burst_capture_interval_ms=interval_ms,
        burst_min_valid_frames=min_valid,
        unit=unit,
    )

    raw_frames = await asyncio.to_thread(
        camera_service.capture_burst, frame_count, interval_ms
    )
    frames_captured = len(raw_frames)
    if frames_captured == 0:
        return _error(503, "CAMERA_NOT_AVAILABLE", errmsg.CAMERA_NOT_AVAILABLE)

    samples: list[tuple[Any, list[dict[str, Any]]]] = []
    last_error: Exception | None = None
    for frame in raw_frames:
        try:
            measurements = await asyncio.to_thread(
                process_frame, frame, float(pixels_per_mm), unit
            )
            samples.append((frame, measurements))
        except (CalibrationNotSetError, NoObjectDetectedError, ValueError) as exc:
            last_error = exc

    if not samples:
        if isinstance(last_error, CalibrationNotSetError):
            return _error(400, "CALIBRATION_NOT_SET", errmsg.CALIBRATION_NOT_SET)
        if isinstance(last_error, ValueError) and str(last_error) == "INVALID_UNIT":
            return _error(400, "INVALID_UNIT", errmsg.INVALID_UNIT)
        logger.info(
            "measure: NO_OBJECT_DETECTED (geçerli kare yok, captured=%s)",
            frames_captured,
        )
        return _error(404, "NO_OBJECT_DETECTED", errmsg.NO_OBJECT_DETECTED_PHOTO)

    try:
        combined = combine_burst_samples(
            samples,
            min_valid_frames=min_valid,
            frames_captured=frames_captured,
        )
    except InsufficientValidFramesError as exc:
        return _error(
            422,
            "INSUFFICIENT_VALID_FRAMES",
            errmsg.INSUFFICIENT_VALID_FRAMES.format(
                valid=exc.valid,
                required=exc.required,
                captured=exc.captured,
            ),
        )

    annotated = annotate_measurements(combined["frame"], combined["measurements"], unit)
    jpeg = await asyncio.to_thread(
        camera_service.encode_jpeg, annotated, camera_service.capture_jpeg_quality
    )
    if jpeg is None:
        return _error(503, "CAMERA_NOT_AVAILABLE", errmsg.CAMERA_NOT_AVAILABLE)

    return {
        "photo_base64": base64.b64encode(jpeg).decode("ascii"),
        "unit": unit,
        "measurements": combined["measurements"],
        "quality": combined["quality"],
    }


@router.post("/measurement/manual", response_model=ManualMeasurementResponse)
async def measurement_manual(body: ManualMeasurementRequest):
    pixels_per_mm = calibration_service.get_pixels_per_mm()
    if pixels_per_mm is None:
        return _error(400, "CALIBRATION_NOT_SET", errmsg.CALIBRATION_NOT_SET)

    settings = _settings()
    unit = settings.get("unit", "mm")
    if unit not in MM_PER_UNIT:
        return _error(400, "INVALID_UNIT", errmsg.INVALID_UNIT)

    ax, ay = float(body.point_a_px[0]), float(body.point_a_px[1])
    bx, by = float(body.point_b_px[0]), float(body.point_b_px[1])
    distance_px = float(((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5)
    distance_value = round(px_to_unit(distance_px, float(pixels_per_mm), unit), 3)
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


@router.post("/measurement/debug")
async def measurement_debug(
    file: UploadFile = File(...),
    unit: Optional[str] = None,
):
    """Kameradan bağımsız debug: yüklenen görüntüde pipeline + maske + annotated."""
    pixels_per_mm = calibration_service.get_pixels_per_mm()
    if pixels_per_mm is None:
        return _error(400, "CALIBRATION_NOT_SET", errmsg.CALIBRATION_NOT_SET)

    settings = _settings()
    use_unit = unit or settings.get("unit", "mm")
    if use_unit not in MM_PER_UNIT:
        return _error(400, "INVALID_UNIT", errmsg.INVALID_UNIT)

    pipe = _pipeline_cfg()
    _log_measurement_config("measurement.debug", pipe, unit=use_unit)

    raw = await file.read()
    if not raw:
        return _error(400, "NO_OBJECT_DETECTED", errmsg.EMPTY_IMAGE)

    arr = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
    if arr is None:
        return _error(400, "NO_OBJECT_DETECTED", errmsg.UNREADABLE_IMAGE)

    try:
        result = process_frame_debug(arr, float(pixels_per_mm), use_unit)
    except CalibrationNotSetError:
        return _error(400, "CALIBRATION_NOT_SET", errmsg.CALIBRATION_NOT_SET)
    except NoObjectDetectedError:
        return _error(404, "NO_OBJECT_DETECTED", errmsg.NO_OBJECT_DETECTED)
    except ValueError as exc:
        if str(exc) == "INVALID_UNIT":
            return _error(400, "INVALID_UNIT", errmsg.INVALID_UNIT)
        raise

    return {
        "unit": use_unit,
        "measurements": result["measurements"],
        "binary_mask_png_base64": _encode_png_b64(result["binary"]),
        "annotated_png_base64": _encode_png_b64(result["annotated"]),
    }
