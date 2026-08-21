"""Reçete router — `docs/03-API_SPEC.md` §5.

- `GET  /api/recipes`                  — kayıtlı reçeteler + aktif olan
- `POST /api/recipes/{name}/activate`  — aktif reçeteyi değiştir

Reçeteler kod modülüdür: oluşturma/güncelleme/silme uç noktası **yoktur**.
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app import error_messages as errmsg
from app.models.schemas import RecipeListResponse
from app.recipes.registry import RecipeNotFoundError
from app.services import recipe_service

router = APIRouter()


def _not_found(name: str) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={
            "error": True,
            "code": "RECIPE_NOT_FOUND",
            "message": errmsg.RECIPE_NOT_FOUND.format(name=name),
        },
    )


@router.get("", response_model=RecipeListResponse)
async def get_recipes():
    return recipe_service.state()


@router.post("/{name}/activate", response_model=RecipeListResponse)
async def activate_recipe(name: str):
    try:
        return recipe_service.activate(name)
    except RecipeNotFoundError:
        return _not_found(name)
