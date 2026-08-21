"""Reçete servisi — hangi reçetenin aktif olduğunu yönetir.

Reçeteler kod modülüdür (`app/recipes/parts/`), veri değildir: eklenmez,
silinmez, düzenlenmez. Arayüzün yaptığı tek şey listeden birini **seçmektir**;
seçim `config.json` → `measurement.active_recipe` içinde saklanır.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from app.config_loader import load_config, update_config_section
from app.recipes.base import MeasurementRecipe
from app.recipes.registry import RecipeNotFoundError, registry

logger = logging.getLogger(__name__)

SECTION = "measurement"
KEY = "active_recipe"


def available_recipes() -> list[dict[str, Any]]:
    """Açılır liste için kayıtlı tüm reçetelerin üst verisi."""
    return registry.describe_all()


def get_active_name() -> Optional[str]:
    """Config'teki aktif reçete adı; kayıtlı değilse ilk reçeteye düşer."""
    configured = str(load_config().get(SECTION, {}).get(KEY) or "").strip()
    names = registry.names()
    if configured and configured in names:
        return configured
    if configured:
        logger.warning(
            "Aktif reçete '%s' kayıtlı değil — %s kullanılacak.",
            configured,
            names[0] if names else "(yok)",
        )
    return names[0] if names else None


def get_active_recipe() -> MeasurementRecipe:
    """Aktif reçete örneği; hiç reçete yoksa `RecipeNotFoundError`."""
    name = get_active_name()
    if name is None:
        raise RecipeNotFoundError("kayıtlı reçete yok")
    return registry.get(name)


def resolve_recipe(name: Optional[str] = None) -> MeasurementRecipe:
    """Verilen adı çözer; ad yoksa aktif reçeteyi döner."""
    if name:
        return registry.get(name)
    return get_active_recipe()


def activate(name: str) -> dict[str, Any]:
    """Aktif reçeteyi değiştirir ve yeni durumu döner."""
    recipe = registry.get(name)
    update_config_section(SECTION, {KEY: recipe.name})
    logger.info("Aktif reçete: %s (%s)", recipe.name, recipe.display_name)
    return state()


def state() -> dict[str, Any]:
    """`GET /api/recipes` gövdesi."""
    return {
        "active_recipe": get_active_name(),
        "recipes": available_recipes(),
    }
