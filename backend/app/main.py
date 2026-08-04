"""
Kumpas — FastAPI giriş noktası.

CORS / host / port: config.json → server (docs/02-ARCHITECTURE.md §3–4)
Router include: docs/02-ARCHITECTURE.md §2
Opsiyonel API-key: docs/02-ARCHITECTURE.md §3 (şu an no-op)
"""

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config_loader import load_config
from app.routers import (
    calibration,
    camera,
    diagnostics,
    measurement,
    pipeline_debug,
    recipes,
    settings,
)
from app.services.camera_service import camera_service

# M9: ölçüm/pipeline INFO logları terminalde görünsün
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    camera_service.start()
    try:
        yield
    finally:
        camera_service.stop()


def create_app() -> FastAPI:
    server_cfg = load_config()["server"]
    application = FastAPI(
        title="Kumpas API",
        version="0.1.0",
        lifespan=lifespan,
    )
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
    """Opsiyonel API-key kontrolü — şu an no-op (docs/02-ARCHITECTURE.md §3)."""
    return None


app.include_router(
    camera.router,
    prefix="/api/camera",
    tags=["camera"],
    dependencies=[Depends(verify_api_key)],
)
app.include_router(
    calibration.router,
    prefix="/api/calibration",
    tags=["calibration"],
    dependencies=[Depends(verify_api_key)],
)
app.include_router(
    measurement.router,
    prefix="/api",
    tags=["measurement"],
    dependencies=[Depends(verify_api_key)],
)
app.include_router(
    settings.router,
    prefix="/api/settings",
    tags=["settings"],
    dependencies=[Depends(verify_api_key)],
)
app.include_router(
    diagnostics.router,
    prefix="/api",
    tags=["diagnostics"],
    dependencies=[Depends(verify_api_key)],
)
app.include_router(
    recipes.router,
    prefix="/api/recipes",
    tags=["recipes"],
    dependencies=[Depends(verify_api_key)],
)
app.include_router(
    pipeline_debug.router,
    prefix="/api",
    tags=["pipeline_debug"],
    dependencies=[Depends(verify_api_key)],
)


@app.get("/api/health")
async def health():
    """Basit sağlık kontrolü — iskeletin ayakta olduğunu doğrulamak için."""
    return {
        "status": "ok",
        "service": "kumpas-backend",
        "camera_available": camera_service.is_available(),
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
