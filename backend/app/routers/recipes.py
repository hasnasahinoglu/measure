"""
Reçete (Recipe) router — docs/03-API_SPEC.md §6.

Cisim başına cv_pipeline + pixels_per_mm + referans bilgisini `recipes.json`
içinde saklar (DB değil). Aktifleştirme, canlı `config.json`'u tek adımda
günceller (docs/04-CV_PIPELINE.md §6.1 — pixels_per_mm reçeteye özeldir).
"""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app import error_messages as errmsg
from app.models.schemas import (
    RecipeActivateResponse,
    RecipeCreateRequest,
    RecipeListResponse,
    RecipeSavePayload,
)
from app.services.recipe_service import (
    RecipeAlreadyExistsError,
    RecipeNotFoundError,
    activate_recipe,
    create_recipe,
    delete_recipe,
    list_recipes,
    overwrite_recipe,
)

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


def _already_exists(name: str) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={
            "error": True,
            "code": "RECIPE_ALREADY_EXISTS",
            "message": errmsg.RECIPE_ALREADY_EXISTS.format(name=name),
        },
    )


@router.get("", response_model=RecipeListResponse)
async def get_recipes():
    return list_recipes()


@router.post("", response_model=RecipeListResponse)
async def post_recipe(body: RecipeCreateRequest):
    try:
        payload = RecipeSavePayload(
            reference_object=body.reference_object,
            reference_real_diameter_mm=body.reference_real_diameter_mm,
            pixels_per_mm=body.pixels_per_mm,
            cv_pipeline=body.cv_pipeline,
        )
        return create_recipe(body.name, payload)
    except RecipeAlreadyExistsError:
        return _already_exists(body.name)


@router.put("/{name}", response_model=RecipeListResponse)
async def put_recipe(name: str, body: RecipeSavePayload):
    try:
        return overwrite_recipe(name, body)
    except RecipeNotFoundError:
        return _not_found(name)


@router.delete("/{name}", response_model=RecipeListResponse)
async def delete_recipe_endpoint(name: str):
    try:
        return delete_recipe(name)
    except RecipeNotFoundError:
        return _not_found(name)


@router.post("/{name}/activate", response_model=RecipeActivateResponse)
async def activate_recipe_endpoint(name: str):
    try:
        return activate_recipe(name)
    except RecipeNotFoundError:
        return _not_found(name)
