"""`GET /api/diagnostics` — tek bakışta sistem durumu.

Kamera, ölçek, robot, lazer, reçeteler ve ölçüm ayarları; saha kurulumunda
"neyi yanlış bağladım" sorusunun tek adresi.
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from app.config_loader import load_config
from app.models.schemas import DiagnosticsResponse
from app.services import recipe_service
from app.services.camera_service import camera_service
from app.services.laser_service import laser_service
from app.services.robot_service import robot_service
from app.services.scale_service import scale_service

router = APIRouter()


def _now_iso() -> str:
    return (
        datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    )


@router.get("/diagnostics", response_model=DiagnosticsResponse)
async def diagnostics():
    config = load_config()
    return {
        "timestamp": _now_iso(),
        "camera": camera_service.get_diagnostics(),
        "scale": scale_service.get_info().as_dict(),
        "robot": robot_service.status(),
        "laser": laser_service.status(),
        "recipes": recipe_service.state(),
        "measurement": dict(config.get("measurement", {})),
        "manual_measure": dict(config.get("manual_measure", {})),
    }
