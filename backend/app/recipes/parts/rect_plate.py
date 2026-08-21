"""Reçete: düz kenarlı plaka — en ve boy.

Ölçüm `cv2.minAreaRect` üzerinden yapılır: parçayı saran en küçük döndürülmüş
dikdörtgenin merkezinden geçen **iki dik eksen** çizilir. Kenardaki morfolojik
çapaklar fazladan çizgi/segment üretemez; düz kenarlı parça başına tam olarak
iki ölçüm çıkar.
"""

from __future__ import annotations

from app.recipes.base import MeasurementFailedError, MeasurementRecipe, RecipeContext, RecipeResult
from app.recipes.parts._common import (
    SilhouetteParams,
    extract_silhouette,
    require_largest_contour,
)
from app.recipes.registry import register
from app.vision import geometry as geo

SILHOUETTE = SilhouetteParams(
    blur_ksize=5,
    morph_ksize=5,
    min_area_ratio=0.004,
    exclude_border=True,
    border_margin_px=4,
)
# Kenar oranı bunun üzerindeyse "en" ve "boy" etiketleri anlamlıdır; kareye
# yakın parçalarda hangisinin en olduğu keyfidir, operatör bilsin diye not düşülür.
SQUARE_ASPECT_TOLERANCE = 1.05


@register
class RectPlateRecipe(MeasurementRecipe):
    name = "rect_plate"
    display_name = "Düz Kenarlı Plaka"
    description = "Dikdörtgen/kare plaka — minAreaRect ile en ve boy ölçümü."
    part_thickness_mm = 3.0

    def measure(self, ctx: RecipeContext) -> RecipeResult:
        binary = extract_silhouette(ctx, SILHOUETTE)
        contour = require_largest_contour(ctx, binary, SILHOUETTE)

        with ctx.steps.timed("6. minAreaRect eksenleri") as step:
            axes = geo.min_area_rect_axes(contour)
            step.image = geo.draw_contours_preview(ctx.frame, [contour])
        if len(axes) < 2:
            raise MeasurementFailedError("Parçanın en/boy eksenleri hesaplanamadı.")

        axes = sorted(axes, key=lambda axis: axis[2])
        (short_from, short_to, short_len), (long_from, long_to, long_len) = axes[0], axes[1]

        measurements = [
            ctx.segment("width", "En", short_from, short_to, short_len),
            ctx.segment("height", "Boy", long_from, long_to, long_len),
        ]
        notes: list[str] = []
        if short_len > 0 and (long_len / short_len) < SQUARE_ASPECT_TOLERANCE:
            notes.append("Parça kareye yakın — en/boy etiketleri yer değiştirebilir.")
        return RecipeResult(measurements=measurements, notes=notes)
