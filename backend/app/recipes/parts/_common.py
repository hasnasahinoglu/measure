"""Reçeteler arası paylaşılan ölçüm adımları.

Buradaki fonksiyonlar **parametrelidir**: her reçete kendi parçasına uygun
değerleri geçer. Ortak olan, adımların sırası ve şelaleye nasıl kaydedildiğidir;
eşik değerleri değildir.

Alan eşikleri piksel değil **kare alanına oran** olarak verilir; böylece aynı
reçete 1 MP önizlemede ve 8 MP ham karede aynı şekilde davranır.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np

from app.recipes.base import MeasurementFailedError, RecipeContext
from app.vision import geometry as geo


@dataclass(frozen=True)
class SilhouetteParams:
    """Parça siluetini zeminden ayırma parametreleri."""

    blur_ksize: int = 7
    morph_ksize: int = 5
    morph_close_iterations: int = 1
    use_morphology: bool = True
    min_area_ratio: float = 0.002
    max_area_ratio: float = 0.0
    exclude_border: bool = True
    border_margin_px: int = 4

    def min_area_px(self, frame_shape) -> float:
        return float(frame_shape[0]) * float(frame_shape[1]) * float(self.min_area_ratio)

    def max_area_px(self, frame_shape) -> float:
        if self.max_area_ratio <= 0:
            return 0.0
        return float(frame_shape[0]) * float(frame_shape[1]) * float(self.max_area_ratio)


def extract_silhouette(ctx: RecipeContext, params: SilhouetteParams) -> np.ndarray:
    """Gri → bulanıklaştırma → Otsu → polarite → (morfoloji) ikili maske.

    Her adım şelaleye kaydedilir, böylece operatör hangi aşamada bozulduğunu
    görebilir.
    """
    with ctx.steps.timed("1. Gri tonlama") as step:
        gray = geo.to_grayscale(ctx.frame)
        step.image = gray

    with ctx.steps.timed("2. Gurultu azaltma (blur)") as step:
        smoothed = geo.blur(gray, params.blur_ksize)
        step.image = smoothed

    with ctx.steps.timed("3. Otsu esikleme") as step:
        binary = geo.normalize_polarity(geo.otsu_binary(smoothed))
        step.image = binary

    if params.use_morphology:
        with ctx.steps.timed("4. Morfoloji (kapat + ac)") as step:
            binary = geo.morph_clean(
                binary, params.morph_ksize, params.morph_close_iterations
            )
            step.image = binary

    return binary


def require_largest_contour(
    ctx: RecipeContext, binary: np.ndarray, params: SilhouetteParams
) -> geo.Contour:
    """En büyük geçerli dış konturu döner; yoksa ölçüm başarısız."""
    contours = geo.external_contours(
        binary,
        min_area=params.min_area_px(binary.shape[:2]),
        max_area=params.max_area_px(binary.shape[:2]),
        exclude_border=params.exclude_border,
        border_margin_px=params.border_margin_px,
    )
    with ctx.steps.timed(f"5. Kontur tespiti ({len(contours)} aday)") as step:
        step.image = geo.draw_contours_preview(ctx.frame, contours[:1])
    if not contours:
        raise MeasurementFailedError("Parça silueti bulunamadı.")
    return contours[0]


def require_object_with_holes(
    ctx: RecipeContext, binary: np.ndarray, params: SilhouetteParams
) -> tuple[geo.Contour, list[geo.Contour]]:
    """En büyük dış kontur + içindeki delikler; yoksa ölçüm başarısız."""
    objects = geo.objects_with_holes(
        binary,
        min_area=params.min_area_px(binary.shape[:2]),
        max_area=params.max_area_px(binary.shape[:2]),
        exclude_border=params.exclude_border,
        border_margin_px=params.border_margin_px,
    )
    with ctx.steps.timed(
        f"5. Kontur ve delik tespiti ({len(objects)} nesne)"
    ) as step:
        outers = [item[0] for item in objects[:1]]
        holes = objects[0][1] if objects else []
        step.image = geo.draw_contours_preview(ctx.frame, outers, holes)
    if not objects:
        raise MeasurementFailedError("Parça silueti bulunamadı.")
    return objects[0]


def circularity_note(contour: geo.Contour, expected_min: float) -> Optional[str]:
    """Dairesellik beklenenin altındaysa operatöre uyarı notu üretir."""
    value = geo.circularity(contour)
    if value >= expected_min:
        return None
    return (
        f"Dairesellik {value:.2f} (beklenen >= {expected_min:.2f}) — "
        "parça yerleşimi veya aydınlatmayı kontrol edin."
    )
