"""
Ölçüm router — docs/03-API_SPEC.md §4

- POST /measurement/photo
- POST /measurement/manual
- POST /measurement/debug
- WS /ws/measurements (ws_router, prefix'siz mount)
"""

from __future__ import annotations

import asyncio
import base64
import logging
import statistics
from collections import deque
from datetime import datetime, timezone
from typing import Any, Optional

import cv2
import numpy as np
from fastapi import APIRouter, File, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

from app import error_messages as errmsg
from app.config_loader import load_config
from app.models.schemas import (
    ManualMeasurementRequest,
    ManualMeasurementResponse,
    PhotoMeasurementResponse,
)
from app.services.calibration_service import MM_PER_UNIT, calibration_service
from app.services.camera_service import camera_service
from app.services.cv_pipeline import (
    CalibrationNotSetError,
    NoObjectDetectedError,
    process_frame,
    process_frame_debug,
    px_to_unit,
)
from app.services.photo_mode import (
    InsufficientValidFramesError,
    combine_photo_samples,
)

logger = logging.getLogger(__name__)

router = APIRouter()
ws_router = APIRouter()

_ws_active_connections = 0


def get_measurements_ws_count() -> int:
    """Aktif /ws/measurements istemci sayısı (diagnostics)."""
    return _ws_active_connections


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": True, "code": code, "message": message},
    )


def _settings() -> dict[str, Any]:
    return load_config()["settings"]


def _pipeline_cfg() -> dict[str, Any]:
    return load_config()["cv_pipeline"]


def _now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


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


class MeasurementSmoother:
    """Son N ölçüm sonucunun id bazlı hareketli ortalaması."""

    def __init__(self, window: int) -> None:
        self.window = max(1, int(window))
        self._history: deque[list[dict[str, Any]]] = deque(maxlen=self.window)

    def reset(self) -> None:
        self._history.clear()

    def push(self, measurements: list[dict[str, Any]]) -> list[dict[str, Any]]:
        self._history.append(measurements)
        if self.window <= 1 or len(self._history) == 1:
            return measurements

        by_id: dict[str, list[dict[str, Any]]] = {}
        for sample in self._history:
            for m in sample:
                mid = m.get("id")
                if mid is None:
                    continue
                by_id.setdefault(str(mid), []).append(m)

        smoothed: list[dict[str, Any]] = []
        for mid, items in by_id.items():
            base = dict(items[-1])
            ctype = base.get("contour_type")
            if ctype == "circle":
                base["center_px"] = [
                    statistics.fmean(i["center_px"][0] for i in items),
                    statistics.fmean(i["center_px"][1] for i in items),
                ]
                base["diameter_px"] = statistics.fmean(i["diameter_px"] for i in items)
                base["diameter_value"] = round(
                    statistics.fmean(i["diameter_value"] for i in items), 3
                )
            elif ctype == "line":
                base["from_px"] = [
                    statistics.fmean(i["from_px"][0] for i in items),
                    statistics.fmean(i["from_px"][1] for i in items),
                ]
                base["to_px"] = [
                    statistics.fmean(i["to_px"][0] for i in items),
                    statistics.fmean(i["to_px"][1] for i in items),
                ]
                base["length_px"] = statistics.fmean(i["length_px"] for i in items)
                base["length_value"] = round(
                    statistics.fmean(i["length_value"] for i in items), 3
                )
            smoothed.append(base)
        return smoothed


@router.post("/measurement/photo", response_model=PhotoMeasurementResponse)
async def measurement_photo():
    """N-frame foto ölçümü — cv_pipeline.photo_mode_* + settings.photo_mode."""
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
    ui_photo = settings.get("photo_mode", {})
    n = max(
        1,
        int(
            ui_photo.get("average_frame_count")
            or pipe.get("photo_mode_frame_count", 10)
        ),
    )
    interval_ms = max(0, int(pipe.get("photo_mode_capture_interval_ms", 50)))
    aggregation = str(pipe.get("photo_mode_aggregation", "median")).lower()
    if aggregation not in ("mean", "median"):
        aggregation = "median"
    outlier_ratio = float(pipe.get("photo_mode_outlier_reject_ratio", 0))
    min_valid = int(pipe.get("photo_mode_min_valid_frames", max(1, n // 2)))
    min_valid = max(1, min(min_valid, n))

    display_mode = ui_photo.get("result_display", "duration")
    display_seconds = int(ui_photo.get("result_display_seconds", 5))

    _log_measurement_config(
        "measurement.photo",
        pipe,
        n=n,
        interval_ms=interval_ms,
        aggregation=aggregation,
        outlier_ratio=outlier_ratio,
        min_valid=min_valid,
        unit=unit,
    )

    samples: list[tuple[Any, list[dict[str, Any]]]] = []
    last_error: Exception | None = None
    frames_captured = 0

    for i in range(n):
        frame = await asyncio.to_thread(camera_service.get_latest_frame)
        frames_captured += 1
        if frame is None:
            await asyncio.sleep(max(interval_ms, 50) / 1000.0)
            continue
        try:
            measurements = await asyncio.to_thread(
                process_frame, frame, float(pixels_per_mm), unit
            )
            samples.append((frame.copy(), measurements))
        except (CalibrationNotSetError, NoObjectDetectedError, ValueError) as exc:
            last_error = exc
        if i < n - 1 and interval_ms > 0:
            await asyncio.sleep(interval_ms / 1000.0)

    if not samples:
        if isinstance(last_error, CalibrationNotSetError):
            return _error(400, "CALIBRATION_NOT_SET", errmsg.CALIBRATION_NOT_SET)
        if isinstance(last_error, ValueError) and str(last_error) == "INVALID_UNIT":
            return _error(400, "INVALID_UNIT", errmsg.INVALID_UNIT)
        logger.info(
            "measurement.photo: NO_OBJECT_DETECTED (geçerli frame yok, captured=%s)",
            frames_captured,
        )
        return _error(404, "NO_OBJECT_DETECTED", errmsg.NO_OBJECT_DETECTED_PHOTO)

    try:
        combined = combine_photo_samples(
            samples,
            aggregation=aggregation,
            outlier_reject_ratio=outlier_ratio,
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

    frame = combined["frame"]
    jpeg = await asyncio.to_thread(
        camera_service.encode_jpeg, frame, camera_service.snapshot_jpeg_quality
    )
    if jpeg is None:
        return _error(503, "CAMERA_NOT_AVAILABLE", errmsg.CAMERA_NOT_AVAILABLE)

    return {
        "photo_base64": base64.b64encode(jpeg).decode("ascii"),
        "unit": unit,
        "measurements": combined["measurements"],
        "display": {
            "mode": display_mode,
            "seconds": display_seconds if display_mode == "duration" else None,
        },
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


@ws_router.websocket("/ws/measurements")
async def measurements_ws(websocket: WebSocket):
    global _ws_active_connections
    await websocket.accept()
    _ws_active_connections += 1
    logger.info(
        "ws/measurements: client connected (active=%s)", _ws_active_connections
    )
    smoother: Optional[MeasurementSmoother] = None
    last_window = -1

    try:
        while True:
            cfg = _pipeline_cfg()
            hz = float(cfg.get("pipeline_hz", 8))
            interval = 1.0 / hz if hz > 0 else 0.125
            window = int(cfg.get("overlay_smoothing_window", 3))
            if smoother is None or window != last_window:
                smoother = MeasurementSmoother(window)
                last_window = window

            settings = _settings()
            unit = settings.get("unit", "mm")
            if unit not in MM_PER_UNIT:
                unit = "mm"

            if not camera_service.is_available():
                smoother.reset()
                await websocket.send_json(
                    {
                        "timestamp": _now_iso(),
                        "unit": unit,
                        "status": "camera_unavailable",
                        "code": "CAMERA_NOT_AVAILABLE",
                        "message": errmsg.CAMERA_NOT_AVAILABLE,
                        "measurements": [],
                    }
                )
                await asyncio.sleep(interval)
                continue

            pixels_per_mm = calibration_service.get_pixels_per_mm()
            if pixels_per_mm is None:
                smoother.reset()
                await websocket.send_json(
                    {
                        "timestamp": _now_iso(),
                        "unit": unit,
                        "status": "calibration_not_set",
                        "code": "CALIBRATION_NOT_SET",
                        "message": errmsg.CALIBRATION_NOT_SET,
                        "measurements": [],
                    }
                )
                await asyncio.sleep(interval)
                continue

            frame = camera_service.get_latest_frame()
            if frame is None:
                await websocket.send_json(
                    {
                        "timestamp": _now_iso(),
                        "unit": unit,
                        "status": "camera_unavailable",
                        "code": "CAMERA_NOT_AVAILABLE",
                        "message": errmsg.CAMERA_FRAME_UNAVAILABLE,
                        "measurements": [],
                    }
                )
                await asyncio.sleep(interval)
                continue

            try:
                measurements = process_frame(frame, float(pixels_per_mm), unit)
                measurements = smoother.push(measurements)
                await websocket.send_json(
                    {
                        "timestamp": _now_iso(),
                        "unit": unit,
                        "status": "ok",
                        "measurements": measurements,
                    }
                )
            except NoObjectDetectedError:
                smoother.reset()
                await websocket.send_json(
                    {
                        "timestamp": _now_iso(),
                        "unit": unit,
                        "status": "no_object_detected",
                        "code": "NO_OBJECT_DETECTED",
                        "message": errmsg.NO_OBJECT_DETECTED,
                        "measurements": [],
                    }
                )
            except CalibrationNotSetError:
                smoother.reset()
                await websocket.send_json(
                    {
                        "timestamp": _now_iso(),
                        "unit": unit,
                        "status": "calibration_not_set",
                        "code": "CALIBRATION_NOT_SET",
                        "message": errmsg.CALIBRATION_NOT_SET,
                        "measurements": [],
                    }
                )

            await asyncio.sleep(interval)
    except WebSocketDisconnect:
        return
    finally:
        _ws_active_connections = max(0, _ws_active_connections - 1)
        logger.info(
            "ws/measurements: client disconnected (active=%s)",
            _ws_active_connections,
        )
