"""Reçete: Disk 3 — kademeli, cepli disk.

Parçanın üç çeperi üç ayrı yükseklikte durur (disk üst yüzeyi, pah bandı, cep
tabanı). Tek bir `pixel_to_mm` ile ölçülürlerse yüksek yüzeyler sistematik
olarak büyük çıkar; bu yüzden her çeper kendi düzleminin Z'siyle telafi edilir.

Akış `steps.py` içindeki altı adımdan oluşur ve burada yalnızca **sıra**
tanımlanır: yeni bir adım eklemek ya da sırayı değiştirmek için tek dokunulacak
yer `STEPS` demetidir.
"""

from __future__ import annotations

from typing import Callable

from app.recipes.base import MeasurementRecipe, RecipeContext, RecipeResult
from app.recipes.disk3.steps import (
    Disk3State,
    align_robot,
    calculate_real_dimensions,
    get_laser_targets,
    measure_z,
    rough_center,
    subpixel_edges,
)
from app.recipes.registry import register
from app.vision import geometry as geo

Step = Callable[[RecipeContext, Disk3State], None]

STEPS: tuple[Step, ...] = (
    rough_center,
    align_robot,
    subpixel_edges,
    get_laser_targets,
    measure_z,
    calculate_real_dimensions,
)


@register
class Disk3Recipe(MeasurementRecipe):
    name = "disk3"
    display_name = "Disk 3 (kademeli, cepli)"
    description = (
        "Dış çap, pahlı çerçeve ve cep tabanı — her çeper kendi düzleminin "
        "lazerle ölçülen yüksekliğine göre telafi edilir."
    )
    # Nominal kalınlık 0: gerçek yükseklikler 5. adımda düzlem düzlem bulunur.
    part_thickness_mm = 0.0
    # Robot ve lazer varsa kullanılır, yoksa reçete çalışmaya devam eder:
    # hizalama atlanır, Z değerleri config'ten okunur.
    requires_robot = False
    requires_laser = False

    def measure(self, ctx: RecipeContext) -> RecipeResult:
        state = Disk3State(gray=geo.to_grayscale(ctx.frame))
        for step in STEPS:
            step(ctx, state)
        return RecipeResult(measurements=state.measurements, notes=state.notes)
