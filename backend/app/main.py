"""Kumpas — FastAPI giriş noktası.

Katmanlar: `routers/` → `services/` → (`recipes/`, `vision/`) → `hardware/`.
Donanım yaşam döngüsü burada yönetilir: kamera başlatılır, reçeteler keşfedilir;
kapanışta kamera/robot/lazer bağlantıları serbest bırakılır.

Sunucu adresi ve CORS: `config.json` → `server`.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config_loader import load_config
from app.recipes.registry import registry
from app.routers import calibration, camera, diagnostics, measurement, recipes, settings
from app.services.camera_service import camera_service
from app.services.laser_service import laser_service
from app.services.robot_service import robot_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    registry.discover()
    logger.info("Kayıtlı reçeteler: %s", registry.names())
    camera_service.start()
    try:
        yield
    finally:
        camera_service.stop()
        robot_service.shutdown()
        laser_service.shutdown()


def create_app() -> FastAPI:
    server_cfg = load_config()["server"]
    application = FastAPI(title="Kumpas API", version="1.0.0", lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(server_cfg.get("allowed_origins", ["*"])),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    return application


app = create_app()


async def verify_api_key() -> None:
    """Opsiyonel API-key kontrolü — şu an no-op (kapalı ağda çalışıyor)."""
    return None


_AUTH = [Depends(verify_api_key)]

app.include_router(camera.router, prefix="/api/camera", tags=["camera"], dependencies=_AUTH)
app.include_router(
    calibration.router, prefix="/api/calibration", tags=["calibration"], dependencies=_AUTH
)
app.include_router(measurement.router, prefix="/api", tags=["measurement"], dependencies=_AUTH)
app.include_router(recipes.router, prefix="/api/recipes", tags=["recipes"], dependencies=_AUTH)
app.include_router(settings.router, prefix="/api/settings", tags=["settings"], dependencies=_AUTH)
app.include_router(diagnostics.router, prefix="/api", tags=["diagnostics"], dependencies=_AUTH)


@app.get("/api/health")
async def health():
    """Hızlı sağlık kontrolü."""
    return {
        "status": "ok",
        "service": "kumpas-backend",
        "camera_available": camera_service.is_available(),
        "recipe_count": len(registry.names()),
    }


if __name__ == "__main__":
    import uvicorn

    server = load_config()["server"]
    uvicorn.run(
        "app.main:app",
        host=server["host"],
        port=int(server["port"]),
        reload=True,
    )
