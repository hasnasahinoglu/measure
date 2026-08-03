"""
Kamera router — docs/03-API_SPEC.md §1

/stream: SADECE vizör (düşük çözünürlük, CV yok) — parçayı yerleştirmek içindir.
/snapshot: ham/tam çözünürlük (4K) tek kare — manuel ölçüm + genel amaçlı kullanım.
"""

from __future__ import annotations

import time

from fastapi import APIRouter
from fastapi.responses import JSONResponse, Response, StreamingResponse

from app import error_messages as errmsg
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


def _mjpeg_generator():
    """Sadece vizör: ham frame düşük çözünürlüğe indirgenir, CV/overlay YOK."""
    target_fps = camera_service.viewfinder_target_fps
    interval = 1.0 / target_fps if target_fps > 0 else 0.05
    quality = camera_service.viewfinder_jpeg_quality

    while True:
        if not camera_service.is_available():
            break
        frame = camera_service.get_viewfinder_frame()
        if frame is None:
            time.sleep(interval)
            continue
        jpeg = camera_service.encode_jpeg(frame, quality)
        if jpeg is None:
            time.sleep(interval)
            continue
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
        )
        time.sleep(interval)


@router.get("/stream")
async def stream():
    if not camera_service.is_available():
        return _camera_unavailable()
    return StreamingResponse(
        _mjpeg_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@router.get("/snapshot")
async def snapshot():
    """Ham/tam çözünürlük (ör. 4K) tek kare — manuel ölçüm ekranı bunu kullanır."""
    if not camera_service.is_available():
        return _camera_unavailable()
    frame = camera_service.get_latest_frame()
    if frame is None:
        return _camera_unavailable()
    jpeg = camera_service.encode_jpeg(frame, camera_service.capture_jpeg_quality)
    if jpeg is None:
        return _camera_unavailable()
    return Response(content=jpeg, media_type="image/jpeg")
