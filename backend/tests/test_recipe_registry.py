"""Reçete kayıt defteri — keşif, çözümleme ve hata davranışı."""

from __future__ import annotations

import pytest

from app.recipes.base import MeasurementRecipe, RecipeContext, RecipeResult
from app.recipes.registry import (
    DuplicateRecipeError,
    RecipeNotFoundError,
    RecipeRegistry,
    registry,
)


class DummyRecipe(MeasurementRecipe):
    name = "dummy_part"
    display_name = "Deneme Parçası"
    part_thickness_mm = 2.5

    def measure(self, ctx: RecipeContext) -> RecipeResult:  # pragma: no cover
        return RecipeResult(measurements=[])


def test_parts_package_is_discovered():
    names = registry.names()
    assert {"round_disk", "stepped_ring", "rect_plate"} <= set(names)


def test_describe_all_exposes_dropdown_metadata():
    entries = {item["name"]: item for item in registry.describe_all()}
    disk = entries["round_disk"]
    assert disk["display_name"]
    assert disk["part_thickness_mm"] >= 0
    assert set(disk) == {
        "name",
        "display_name",
        "description",
        "part_thickness_mm",
        "requires_robot",
        "requires_laser",
    }


def test_get_returns_cached_singleton():
    assert registry.get("round_disk") is registry.get("round_disk")


def test_unknown_recipe_raises():
    with pytest.raises(RecipeNotFoundError):
        registry.get("mevcut_olmayan")


def test_resolve_falls_back_to_first_recipe():
    assert registry.resolve(None).name == registry.names()[0]


def test_registering_the_same_name_twice_is_rejected():
    local = RecipeRegistry(parts_package="app.recipes.parts")
    local.register(DummyRecipe)

    class Clashing(DummyRecipe):
        pass

    with pytest.raises(DuplicateRecipeError):
        local.register(Clashing)


def test_recipe_without_name_is_rejected():
    local = RecipeRegistry()

    class Nameless(MeasurementRecipe):
        def measure(self, ctx: RecipeContext) -> RecipeResult:  # pragma: no cover
            return RecipeResult(measurements=[])

    with pytest.raises(ValueError):
        local.register(Nameless)


def test_broken_recipe_module_does_not_break_discovery():
    # Var olmayan paket: keşif uyarı verip boş listeyle devam eder.
    local = RecipeRegistry(parts_package="app.recipes.olmayan_paket")
    assert local.names() == []
