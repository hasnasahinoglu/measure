"""Disk 3 reçetesi — parçaya özel modüller.

- `edges.py`  : alt-piksel çeper çıkarımı (dış çember, pah, cep).
- `steps.py`  : altı adımlı ölçüm akışı.
- `recipe.py` : adımları sıraya dizen `MeasurementRecipe` alt sınıfı.

Paket içe aktarıldığında reçete kayıt defterine girer; `registry.discover()`
`app.recipes` altındaki parça paketlerini tarar.
"""

from app.recipes.disk3.recipe import Disk3Recipe

__all__ = ["Disk3Recipe"]
