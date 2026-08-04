"""
RecipeService — Cisim/Reçete CRUD + aktifleştirme.

docs/02-ARCHITECTURE.md, docs/03-API_SPEC.md §6, docs/04-CV_PIPELINE.md §6.1.

Bir reçete = {name, reference_object, reference_real_diameter_mm,
pixels_per_mm, cv_pipeline}. `pixels_per_mm` KASITLI OLARAK reçetenin bir
parçasıdır (optik perspektif hatası — farklı cisim/fikstür farklı çalışma
mesafesi demektir, dolayısıyla farklı piksel/mm oranı). Aktifleştirme,
cv_pipeline + kalibrasyon oranını TEK adımda canlı `config.json`'a yazar;
operatörden yeniden kalibrasyon istenmez.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Optional

from app.models.schemas import FullConfigModel, RecipeSavePayload
from app.recipes_loader import load_recipes, save_recipes
from app.services import settings_service
from app.services.calibration_service import calibration_service


class RecipeNotFoundError(Exception):
    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"Reçete bulunamadı: {name}")


class RecipeAlreadyExistsError(Exception):
    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"Reçete zaten var: {name}")


def _find(recipes: list[dict[str, Any]], name: str) -> Optional[dict[str, Any]]:
    return next((r for r in recipes if r.get("name") == name), None)


def list_recipes() -> dict[str, Any]:
    data = load_recipes()
    return {
        "active_recipe_name": data.get("active_recipe_name"),
        "recipes": data.get("recipes", []),
    }


def create_recipe(name: str, payload: RecipeSavePayload) -> dict[str, Any]:
    data = load_recipes()
    recipes = data.setdefault("recipes", [])
    if _find(recipes, name) is not None:
        raise RecipeAlreadyExistsError(name)
    record = {"name": name, **payload.model_dump(mode="json")}
    recipes.append(record)
    save_recipes(data)
    return list_recipes()


def overwrite_recipe(name: str, payload: RecipeSavePayload) -> dict[str, Any]:
    data = load_recipes()
    recipes = data.setdefault("recipes", [])
    existing = _find(recipes, name)
    if existing is None:
        raise RecipeNotFoundError(name)
    existing.update(payload.model_dump(mode="json"))
    save_recipes(data)
    return list_recipes()


def delete_recipe(name: str) -> dict[str, Any]:
    data = load_recipes()
    recipes = data.setdefault("recipes", [])
    if _find(recipes, name) is None:
        raise RecipeNotFoundError(name)
    data["recipes"] = [r for r in recipes if r.get("name") != name]
    if data.get("active_recipe_name") == name:
        data["active_recipe_name"] = None
    save_recipes(data)
    return list_recipes()


def activate_recipe(name: str) -> dict[str, Any]:
    """cv_pipeline + pixels_per_mm + referans bilgisini canlı config'e uygular."""
    data = load_recipes()
    recipes = data.get("recipes", [])
    recipe = _find(recipes, name)
    if recipe is None:
        raise RecipeNotFoundError(name)

    recipe = deepcopy(recipe)
    settings_service.update_full_config({"cv_pipeline": recipe["cv_pipeline"]})
    calibration_service.apply_recipe_calibration(
        pixels_per_mm=float(recipe["pixels_per_mm"]),
        reference_object=str(recipe["reference_object"]),
        reference_real_diameter_mm=float(recipe["reference_real_diameter_mm"]),
    )

    data["active_recipe_name"] = name
    save_recipes(data)

    config = FullConfigModel.model_validate(settings_service.get_full_config())
    return {"config": config.model_dump(mode="json"), "active_recipe_name": name}
