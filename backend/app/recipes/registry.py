"""Reçete kayıt defteri — açık/kapalı ilkesi (OCP) sınırı.

İki yerleşim de keşfedilir:

- `parts/<parca>.py` — tek dosyaya sığan reçeteler.
- `<parca>/` paketi   — birden çok modüle yayılan reçeteler (örn. `disk3/`);
  paketin `__init__.py`'si reçete sınıfını içe aktarır.

Modül içe aktarıldığında `@register` dekoratörü kendini buraya yazar. Yeni parça
eklemek için burada veya servis/router/UI katmanında hiçbir şey değişmez.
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
RECIPES_PACKAGE = "app.recipes"
#: Reçete taşımayan altyapı modülleri (paket taramasında atlanır).
_INFRASTRUCTURE_MODULES = frozenset({"base", "registry", "parts"})


class RecipeNotFoundError(KeyError):
    """İstenen reçete kayıtlı değil."""


class DuplicateRecipeError(ValueError):
    """Aynı `name` ile iki reçete kaydedilmiş."""


class RecipeRegistry:
    """Reçete sınıflarını adlarıyla tutar ve tek örnek (singleton) üretir."""

    def __init__(
        self,
        parts_package: str = PARTS_PACKAGE,
        recipes_package: str = RECIPES_PACKAGE,
    ) -> None:
        self._parts_package = parts_package
        self._recipes_package = recipes_package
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
    def _import(self, module_name: str) -> None:
        try:
            importlib.import_module(module_name)
        except Exception:
            # Bozuk bir reçete tüm sistemi düşürmemeli; log'a yazıp geç.
            logger.exception("Reçete modülü yüklenemedi: %s", module_name)

    def _submodules(self, package_name: str, packages_only: bool = False) -> list[str]:
        try:
            package = importlib.import_module(package_name)
        except ModuleNotFoundError:
            logger.warning("Reçete paketi bulunamadı: %s", package_name)
            return []
        names: list[str] = []
        for module in pkgutil.iter_modules(package.__path__):
            if module.name.startswith("_") or module.name in _INFRASTRUCTURE_MODULES:
                continue
            if packages_only and not module.ispkg:
                continue
            names.append(f"{package_name}.{module.name}")
        return names

    def discover(self, force: bool = False) -> None:
        """`parts` modüllerini ve parça paketlerini içe aktarır (bir kez)."""
        with self._lock:
            if self._discovered and not force:
                return
            for module_name in self._submodules(self._parts_package):
                self._import(module_name)
            for module_name in self._submodules(self._recipes_package, packages_only=True):
                self._import(module_name)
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
