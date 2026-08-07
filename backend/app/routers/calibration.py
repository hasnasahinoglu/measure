"""
Kalibrasyon router — docs/03-API_SPEC.md §2

Kalibrasyon canlı/vizör akışı üzerinden DEĞİL, `POST /calibration/capture` ile
alınan tek bir ham (4K) fotoğraf üzerinden yapılır — burst ölçümle aynı
çözünürlük uzayında olması (pixels_per_mm tutarlılığı) için (docs/02-ARCHITECTURE.md).

`auto-fit`, capture ile AYNI kareyi kullanır (`calibration_capture_state`) —
aksi halde ekranda görünen fotoğraf ile analiz edilen kare farklı olur ve
çember nesneye oturmaz.
"""

from __future__ import annotations

import asyncio
import base64
from typing import Optional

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
from app.services import calibration_capture_state
from app.services.calibration_service import calibration_service
from app.services.camera_service import camera_service
from app.services.cv_pipeline import to_grayscale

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
    return JSONResponse(
        status_code=status, content={"error": True, "code": code, "message": message}
    )


def _best_contour_on_binary(
    binary: np.ndarray,
) -> Optional[tuple[float, float, float, float]]:
    """Tek bir binary maskede en mantıklı dış konturu seçer.

    Dönüş: (cx, cy, r, area) veya None. Tam kareyi kaplayan / çok küçük
    konturlar elenir (Otsu polaritesi yanlışsa sık görülen hata).
    """
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    h, w = binary.shape[:2]
    frame_area = float(h * w)
    min_area = max(100.0, frame_area * 0.0005)  # ~%0.05 — gürültü
    max_area = frame_area * 0.92  # neredeyse tüm kare = zemin/kenar, nesne değil

    best: Optional[tuple[float, float, float, float]] = None
    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area < min_area or area > max_area:
            continue
        (cx, cy), r = cv2.minEnclosingCircle(contour)
        if r <= 1.0:
            continue
        if best is None or area > best[3]:
            best = (float(cx), float(cy), float(r), area)
    return best


def _largest_enclosing_circle_otsu(
    frame: np.ndarray,
) -> Optional[tuple[float, float, float]]:
    """Kalibrasyon için bağımsız, deterministik nesne tespiti.

    1. grayscale
    2. hafif blur
    3. KESİN Otsu eşikleme
    4. her iki polaritede (normal + ters) kontur ara — hangisinde daha
       mantıklı (kareyi doldurmayan, en büyük alanlı) nesne varsa onu seç
    5. cv2.minEnclosingCircle
    """
    gray = to_grayscale(frame) if frame.ndim == 3 else frame
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    candidates = []
    for mask in (binary, cv2.bitwise_not(binary)):
        hit = _best_contour_on_binary(mask)
        if hit is not None:
            candidates.append(hit)

    if not candidates:
        return None

    # En büyük alanlı aday (her iki polariteden)
    cx, cy, r, _area = max(candidates, key=lambda c: c[3])
    return cx, cy, r


def _resolve_auto_fit_frame() -> Optional[np.ndarray]:
    """Önce son capture karesi; yoksa kameradan anlık kare."""
    frame = calibration_capture_state.get_capture_frame()
    if frame is not None:
        return frame
    if not camera_service.is_available():
        return None
    return camera_service.get_latest_frame()


@router.get("/status", response_model=CalibrationStatusResponse)
async def calibration_status():
    return calibration_service.get_status()


@router.post("/capture", response_model=CalibrationCaptureResponse)
async def calibration_capture():
    """Kalibrasyon ekranı için ham/tam çözünürlük (4K) fotoğraf yakalar.

    Yakalanan kare bellekte saklanır — hemen ardından çağrılan auto-fit AYNI
    fotoğraf üzerinde çalışır (yeni kamera karesi değil).
    """
    if not camera_service.is_available():
        return _camera_unavailable()
    frame = await asyncio.to_thread(camera_service.get_latest_frame)
    if frame is None:
        return _camera_unavailable()

    calibration_capture_state.set_capture_frame(frame)

    jpeg = await asyncio.to_thread(
        camera_service.encode_jpeg, frame, camera_service.capture_jpeg_quality
    )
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

    Otsu + findContours + minEnclosingCircle. Analiz, mümkünse son
    `/capture` karesi üzerindedir (ekrandaki fotoğrafla birebir). Yanıtta
    `raw_width`/`raw_height` zorunludur — frontend ölçeklemesi için.
    """
    frame = await asyncio.to_thread(_resolve_auto_fit_frame)
    if frame is None:
        return _camera_unavailable()

    height, width = frame.shape[:2]
    result = await asyncio.to_thread(_largest_enclosing_circle_otsu, frame)
    if result is None:
        return _error(404, "NO_OBJECT_DETECTED", errmsg.CALIBRATION_AUTO_FIT_NO_OBJECT)

    cx, cy, r = result
    return {
        "cx": cx,
        "cy": cy,
        "r": r,
        "raw_width": int(width),
        "raw_height": int(height),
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
