"""Reçete: düz yuvarlak disk — tek dış çap ölçümü.

Parça: tek seviyeli (kademesiz), koyu zemin üzerinde yüksek kontrastlı yuvarlak
disk. Ölçüm: dış çap (`minEnclosingCircle`).

Buradaki sayısal eşikler **bu parçaya** aittir ve arayüzden değiştirilmez
(`.cursorrules` KURAL 3).
"""

from __future__ import annotations

from app.recipes.base import MeasurementRecipe, RecipeContext, RecipeResult
from app.recipes.parts._common import (
    SilhouetteParams,
    circularity_note,
    extract_silhouette,
    require_largest_contour,
)
from app.recipes.registry import register
from app.vision import geometry as geo

# Diskin kenarı nettir; hafif bulanıklaştırma Otsu'yu stabilize etmeye yeter.
SILHOUETTE = SilhouetteParams(
    blur_ksize=7,
    morph_ksize=5,
    min_area_ratio=0.005,
    exclude_border=True,
    border_margin_px=4,
)
# Bunun altındaki dairesellikte parça eğik durmuş ya da gölge kenara karışmıştır.
MIN_EXPECTED_CIRCULARITY = 0.80


@register
class RoundDiskRecipe(MeasurementRecipe):
    name = "round_disk"
    display_name = "Yuvarlak Disk"
    description = "Tek seviyeli yuvarlak disk — dış çap ölçümü."
    part_thickness_mm = 4.0

    def measure(self, ctx: RecipeContext) -> RecipeResult:
        binary = extract_silhouette(ctx, SILHOUETTE)
        contour = require_largest_contour(ctx, binary, SILHOUETTE)

        with ctx.steps.timed("6. Cap olcumu") as step:
            center, radius = geo.enclosing_circle(contour)
            step.note = f"cap {radius * 2:.1f} px"
            step.image = geo.draw_contours_preview(ctx.frame, [contour])

        measurement = ctx.circle(
            "outer_diameter",
            "Dış çap",
            center_px=center,
            diameter_px=radius * 2.0,
            circularity=geo.circularity(contour),
        )
        notes = [note for note in (circularity_note(contour, MIN_EXPECTED_CIRCULARITY),) if note]
        return RecipeResult(measurements=[measurement], notes=notes)
