"""Kalibrasyon router — `docs/03-API_SPEC.md` §2.

Tek geçerli yöntem **kinematik kalibrasyondur**: kamera sabitken robot X ve Y
ekseninde bilinen bir mesafe kaydırılır, görüntüdeki piksel kaymasından
`pixel_to_mm` bulunur. Bu akış henüz uygulanmadı; hesaplama çekirdeği
`app/camera_robot_calibration/` içinde hazır ve testlidir.

Bugün geçerli uçlar:

- `GET  /api/calibration/status` — güncel ölçek durumu
- `POST /api/calibration/scale`  — ölçeği elle gir (geçici çözüm)
- `POST /api/calibration/kinematic` — 501, sözleşmesi belgelenmiş yer tutucu

Eski "referans nesne / hedef kağıdı / ekrandaki daireyi elle oturt" akışı
kaldırılmıştır.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app import error_messages as errmsg
from app.models.schemas import ScaleSetRequest, ScaleStatusResponse
from app.services.scale_service import scale_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/status", response_model=ScaleStatusResponse)
async def calibration_status():
    return scale_service.get_info().as_dict()


@router.post("/scale", response_model=ScaleStatusResponse)
async def set_scale(body: ScaleSetRequest):
    """Ölçeği manuel ayarlar (kinematik kalibrasyon gelene kadar)."""
    info = scale_service.set_manual(
        mm_per_px=body.pixel_to_mm,
        camera_height_mm=body.camera_height_mm,
        reference_distance_mm=body.reference_distance_mm,
    )
    return info.as_dict()


@router.post("/kinematic")
async def run_kinematic_calibration():
    """Robot kaydırmalı otomatik kalibrasyon — henüz uygulanmadı."""
    return JSONResponse(
        status_code=501,
        content={
            "error": True,
            "code": "NOT_IMPLEMENTED",
            "message": errmsg.KINEMATIC_CALIBRATION_NOT_IMPLEMENTED,
        },
    )
