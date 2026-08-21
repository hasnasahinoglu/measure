"""Reçete: kademeli halka — dış çap + iç delik çapı, iki farklı Z seviyesinde.

Parçanın dış bileziği ile iç omuzu farklı yüksekliklerdedir; kameraya olan
mesafeleri de farklıdır. Bu yüzden iki ölçüm **aynı ölçekle** değil, her
seviyenin kendi kalınlığına göre düzeltilmiş ölçekle hesaplanır
(`ctx.circle(..., thickness_mm=…)` → `height_compensation`).

Bu, "parçaya özel reçete" fikrinin asıl gerekçesidir: tek bir küresel
`pixel_to_mm` değeri kademeli parçalarda sistematik hata üretir.
"""

from __future__ import annotations

from app.recipes.base import MeasurementFailedError, MeasurementRecipe, RecipeContext, RecipeResult
from app.recipes.parts._common import (
    SilhouetteParams,
    circularity_note,
    extract_silhouette,
    require_object_with_holes,
)
from app.recipes.registry import register
from app.vision import geometry as geo

SILHOUETTE = SilhouetteParams(
    blur_ksize=9,
    morph_ksize=7,
    morph_close_iterations=2,
    min_area_ratio=0.004,
    exclude_border=True,
    border_margin_px=6,
)
# Kademe yükseklikleri (mm) — dış bilezik üst yüzeyi ve iç omuz yüzeyi.
OUTER_RIM_THICKNESS_MM = 12.0
INNER_SHOULDER_THICKNESS_MM = 6.0
MIN_EXPECTED_CIRCULARITY = 0.75


@register
class SteppedRingRecipe(MeasurementRecipe):
    name = "stepped_ring"
    display_name = "Kademeli Halka"
    description = (
        "İki kademeli halka — dış çap (üst bilezik) ve iç delik çapı (alt omuz), "
        "her biri kendi Z seviyesine göre telafi edilir."
    )
    part_thickness_mm = OUTER_RIM_THICKNESS_MM

    def measure(self, ctx: RecipeContext) -> RecipeResult:
        binary = extract_silhouette(ctx, SILHOUETTE)
        outer, holes = require_object_with_holes(ctx, binary, SILHOUETTE)

        with ctx.steps.timed("6. Dis cap olcumu") as step:
            outer_center, outer_radius = geo.enclosing_circle(outer)
            step.note = f"dis cap {outer_radius * 2:.1f} px"
            step.image = geo.draw_contours_preview(ctx.frame, [outer])

        measurements = [
            ctx.circle(
                "outer_diameter",
                "Dış çap",
                center_px=outer_center,
                diameter_px=outer_radius * 2.0,
                thickness_mm=OUTER_RIM_THICKNESS_MM,
                plane="dış bilezik",
            )
        ]
        notes = [note for note in (circularity_note(outer, MIN_EXPECTED_CIRCULARITY),) if note]

        if not holes:
            raise MeasurementFailedError(
                "İç delik bulunamadı — parça deliği kapanmış veya aydınlatma yetersiz."
            )

        with ctx.steps.timed("7. Ic delik olcumu") as step:
            hole_center, hole_radius = geo.enclosing_circle(holes[0])
            step.note = f"ic cap {hole_radius * 2:.1f} px"
            step.image = geo.draw_contours_preview(ctx.frame, [outer], [holes[0]])

        measurements.append(
            ctx.circle(
                "inner_diameter",
                "İç delik çapı",
                center_px=hole_center,
                diameter_px=hole_radius * 2.0,
                thickness_mm=INNER_SHOULDER_THICKNESS_MM,
                plane="iç omuz",
            )
        )
        if len(holes) > 1:
            notes.append(
                f"{len(holes)} delik bulundu; en büyüğü ölçüldü. Diğerleri için ayrı reçete gerekir."
            )
        return RecipeResult(measurements=measurements, notes=notes)
