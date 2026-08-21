"""Çoklu kare birleştirme — medyan ile outlier eleme.

Aynı parça arka arkaya N kez ölçülür; her ölçüm kimliği (`Measurement.id`) için
**medyan** alınır. Anlık sensör gürültüsü veya bir parlama yüzünden sapan tek
kare böylece sonucu bozamaz.

Çizim için "temsilci kare" seçilir: medyana toplam sapması en küçük olan kare.
Sayısal değerler medyandan, çizgi/çember geometrisi ise bu gerçek kareden gelir
— yani ekranda görülen çizgiler uydurma değil, o karenin gerçek konturudur.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Any, Optional, Sequence, TypeVar

from app.vision.types import Measurement

FrameT = TypeVar("FrameT")

Sample = tuple[Any, Sequence[Measurement]]


class InsufficientValidFramesError(RuntimeError):
    """Geçerli kare sayısı eşiğin altında."""

    def __init__(self, valid: int, required: int, captured: int) -> None:
        super().__init__(
            f"Geçerli kare {valid}/{captured}, gereken en az {required}."
        )
        self.valid = valid
        self.required = required
        self.captured = captured


@dataclass
class AggregatedMeasurement:
    """Birleştirme sonucu."""

    measurements: list[Measurement]
    frame: Any
    frame_index: int
    quality: dict[str, Any]


def median_values(samples: Sequence[Sequence[Measurement]]) -> dict[str, tuple[float, float]]:
    """Ölçüm kimliği → (medyan değer, medyan piksel değeri).

    Yalnızca karelerin en az yarısında görülen kimlikler dikkate alınır; tek bir
    karede beliren hayalet ölçümler sonuca girmez.
    """
    values: dict[str, list[float]] = {}
    values_px: dict[str, list[float]] = {}
    for measurements in samples:
        for measurement in measurements:
            values.setdefault(measurement.id, []).append(float(measurement.value))
            values_px.setdefault(measurement.id, []).append(float(measurement.value_px))

    threshold = max(1, (len(samples) + 1) // 2)
    return {
        key: (statistics.median(items), statistics.median(values_px[key]))
        for key, items in values.items()
        if len(items) >= threshold
    }


def pick_representative_index(
    samples: Sequence[Sequence[Measurement]], medians: dict[str, tuple[float, float]]
) -> int:
    """Medyana en yakın kareyi seçer (eşitlikte ilk kare)."""
    best_index = 0
    best_error: Optional[float] = None
    for index, measurements in enumerate(samples):
        error = 0.0
        matched = 0
        for measurement in measurements:
            median = medians.get(measurement.id)
            if median is None:
                continue
            error += abs(float(measurement.value) - median[0])
            matched += 1
        if matched == 0:
            error = float("inf")
        if best_error is None or error < best_error:
            best_error, best_index = error, index
    return best_index


def combine_samples(
    samples: Sequence[Sample],
    min_valid_frames: int,
    frames_captured: int,
) -> AggregatedMeasurement:
    """Kare örneklerini tek sonuca indirger.

    `samples` yalnızca **başarılı** kareleri içerir; `frames_captured` toplam
    denemedir (kalite raporu için).
    """
    valid = len(samples)
    if valid < max(1, int(min_valid_frames)):
        raise InsufficientValidFramesError(valid, int(min_valid_frames), frames_captured)

    measurement_lists = [list(measurements) for _, measurements in samples]
    medians = median_values(measurement_lists)
    index = pick_representative_index(measurement_lists, medians)
    representative = measurement_lists[index]

    combined: list[Measurement] = []
    seen: set[str] = set()
    for measurement in representative:
        median = medians.get(measurement.id)
        seen.add(measurement.id)
        combined.append(
            measurement.with_value(median[0], median[1]) if median else measurement
        )
    # Temsilci karede olmayan ama medyana giren kimlikler (nadir) — geometriyi
    # onları içeren ilk kareden al.
    for measurement_id, (value, value_px) in medians.items():
        if measurement_id in seen:
            continue
        for measurements in measurement_lists:
            match = next((m for m in measurements if m.id == measurement_id), None)
            if match is not None:
                combined.append(match.with_value(value, value_px))
                break

    combined.sort(key=lambda item: item.id)
    return AggregatedMeasurement(
        measurements=combined,
        frame=samples[index][0],
        frame_index=index,
        quality={
            "frames_captured": int(frames_captured),
            "frames_valid": valid,
            "frames_used": valid,
            "representative_frame_index": index,
            "aggregation": "median",
        },
    )
