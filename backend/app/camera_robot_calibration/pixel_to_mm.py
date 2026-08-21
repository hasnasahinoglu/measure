"""Kinematik kalibrasyon çekirdeği — `mm/px` ölçeğinin hesabı.

Yöntem: kamera sabit, robot bilinen bir mesafe kadar (ör. X ekseninde 10 mm)
hareket eder; görüntüdeki referans noktanın piksel kayması ölçülür.

    mm_per_px = robot_delta_mm / pixel_delta_px

X ve Y ekseni ayrı ayrı ölçülür. İkisi arasındaki fark (anizotropi) optik
bozulma veya kameranın ölçüm düzlemine dik olmadığının göstergesidir; bu yüzden
tek bir ortalama değerin yanında iki eksen ayrı ayrı saklanır.

Not: Bu modül yalnızca hesaplar. Robotu hareket ettirme ve piksel kaymasını
tespit etme akışı henüz uygulanmadı.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Optional, Sequence


class CalibrationInputError(ValueError):
    """Kalibrasyon girdisi geçersiz (sıfır/negatif kayma gibi)."""


def pixel_shift(point_before: Sequence[float], point_after: Sequence[float]) -> float:
    """İki piksel konumu arasındaki Öklid mesafesi (px)."""
    dx = float(point_after[0]) - float(point_before[0])
    dy = float(point_after[1]) - float(point_before[1])
    return math.hypot(dx, dy)


def compute_axis_scale(robot_delta_mm: float, pixel_delta_px: float) -> float:
    """Tek eksen için `mm/px`.

    Yönden bağımsızdır: negatif kaydırma da geçerlidir, mutlak değer kullanılır.
    """
    robot_delta = abs(float(robot_delta_mm))
    pixel_delta = abs(float(pixel_delta_px))
    if robot_delta <= 0:
        raise CalibrationInputError("Robot kaydırma mesafesi sıfır olamaz.")
    if pixel_delta <= 0:
        raise CalibrationInputError(
            "Piksel kayması sıfır — hareket görüntüye yansımamış (kamera/eksen eşleşmesini kontrol edin)."
        )
    return robot_delta / pixel_delta


@dataclass(frozen=True)
class AxisShift:
    """Tek eksende yapılan kalibrasyon hareketinin ölçümü."""

    axis: str
    robot_delta_mm: float
    pixel_delta_px: float

    @property
    def mm_per_px(self) -> float:
        return compute_axis_scale(self.robot_delta_mm, self.pixel_delta_px)


@dataclass(frozen=True)
class KinematicScale:
    """Kalibrasyon sonucu — iki eksen ölçeği ve geçerlilik bağlamı."""

    mm_per_px_x: float
    mm_per_px_y: float
    reference_distance_mm: Optional[float] = None

    @property
    def mm_per_px(self) -> float:
        """Ölçümlerde kullanılacak tek ölçek (iki eksenin ortalaması)."""
        return (self.mm_per_px_x + self.mm_per_px_y) / 2.0

    @property
    def anisotropy(self) -> float:
        """Eksenler arası bağıl fark; 0 ideal, >0.02 optik/dikleme sorunu işareti."""
        mean = self.mm_per_px
        if mean <= 0:
            return 0.0
        return abs(self.mm_per_px_x - self.mm_per_px_y) / mean

    def as_config_patch(self) -> dict[str, Any]:
        """`config.json` → `scale` bölümüne yazılacak gövde."""
        return {
            "pixel_to_mm": self.mm_per_px,
            "source": "kinematic",
            "reference_distance_mm": self.reference_distance_mm,
            "mm_per_px_x": self.mm_per_px_x,
            "mm_per_px_y": self.mm_per_px_y,
        }


def compute_kinematic_scale(
    x_shift: AxisShift,
    y_shift: AxisShift,
    reference_distance_mm: Optional[float] = None,
) -> KinematicScale:
    """X ve Y kaydırmalarından `KinematicScale` üretir."""
    return KinematicScale(
        mm_per_px_x=x_shift.mm_per_px,
        mm_per_px_y=y_shift.mm_per_px,
        reference_distance_mm=reference_distance_mm,
    )
