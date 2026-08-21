"""Reçete kayıt defteri — açık/kapalı ilkesi (OCP) sınırı.

`parts/` altındaki modüller içe aktarıldığında `@register` dekoratörü kendini
buraya yazar. Yeni parça eklemek için burada veya servis/router/UI katmanında
hiçbir şey değişmez.
"""

from __future__ import annotations

import importlib
import logging
import pkgutil
import threading
from typing import Any, Iterable, Type

from app.recipes.base import MeasurementRecipe

logger = logging.getLogger(__name__)

PARTS_PACKAGE = "app.recipes.parts"


class RecipeNotFoundError(KeyError):
    """İstenen reçete kayıtlı değil."""


class DuplicateRecipeError(ValueError):
    """Aynı `name` ile iki reçete kaydedilmiş."""


class RecipeRegistry:
    """Reçete sınıflarını adlarıyla tutar ve tek örnek (singleton) üretir."""

    def __init__(self, parts_package: str = PARTS_PACKAGE) -> None:
        self._parts_package = parts_package
        self._classes: dict[str, Type[MeasurementRecipe]] = {}
        self._instances: dict[str, MeasurementRecipe] = {}
        self._discovered = False
        self._lock = threading.Lock()

    # ------------------------------------------------------------- kayıt
    def register(self, recipe_cls: Type[MeasurementRecipe]) -> Type[MeasurementRecipe]:
        name = getattr(recipe_cls, "name", "")
        if not name:
            raise ValueError(f"{recipe_cls.__name__}: 'name' alanı zorunlu.")
        existing = self._classes.get(name)
        if existing is not None and existing is not recipe_cls:
            raise DuplicateRecipeError(
                f"'{name}' reçete adı zaten kayıtlı ({existing.__module__})."
            )
        self._classes[name] = recipe_cls
        self._instances.pop(name, None)
        return recipe_cls

    # ------------------------------------------------------------- keşif
    def discover(self, force: bool = False) -> None:
        """`parts` paketindeki tüm modülleri içe aktarır (bir kez)."""
        with self._lock:
            if self._discovered and not force:
                return
            try:
                package = importlib.import_module(self._parts_package)
            except ModuleNotFoundError:
                logger.warning("Reçete paketi bulunamadı: %s", self._parts_package)
                self._discovered = True
                return
            for module in pkgutil.iter_modules(package.__path__):
                if module.name.startswith("_"):
                    continue
                full_name = f"{self._parts_package}.{module.name}"
                try:
                    importlib.import_module(full_name)
                except Exception:
                    # Bozuk bir reçete tüm sistemi düşürmemeli; log'a yazıp geç.
                    logger.exception("Reçete modülü yüklenemedi: %s", full_name)
            self._discovered = True
            logger.info("Reçete keşfi tamam: %s", sorted(self._classes))

    # ------------------------------------------------------------- erişim
    def names(self) -> list[str]:
        self.discover()
        return sorted(self._classes)

    def get(self, name: str) -> MeasurementRecipe:
        self.discover()
        key = (name or "").strip()
        recipe_cls = self._classes.get(key)
        if recipe_cls is None:
            raise RecipeNotFoundError(key)
        instance = self._instances.get(key)
        if instance is None:
            instance = recipe_cls()
            self._instances[key] = instance
        return instance

    def all(self) -> list[MeasurementRecipe]:
        return [self.get(name) for name in self.names()]

    def describe_all(self) -> list[dict[str, Any]]:
        """Arayüz açılır listesi için üst veri listesi."""
        return [recipe.describe() for recipe in self.all()]

    def default_name(self) -> str | None:
        names = self.names()
        return names[0] if names else None

    def resolve(self, name: str | None) -> MeasurementRecipe:
        """Ad verilmemişse ilk kayıtlı reçeteyi döner."""
        if name:
            return self.get(name)
        default = self.default_name()
        if default is None:
            raise RecipeNotFoundError("kayıtlı reçete yok")
        return self.get(default)

    # ------------------------------------------------------------- test yardımı
    def registered_classes(self) -> Iterable[Type[MeasurementRecipe]]:
        self.discover()
        return tuple(self._classes.values())


registry = RecipeRegistry()


def register(recipe_cls: Type[MeasurementRecipe]) -> Type[MeasurementRecipe]:
    """Reçete sınıfını global kayıt defterine ekleyen dekoratör."""
    return registry.register(recipe_cls)
