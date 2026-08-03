"""
Burst ölçüm — "Vizör + Burst Ölçüm" mimarisi (docs/02-ARCHITECTURE.md, docs/04-CV_PIPELINE.md §6).

Kullanıcı "Ölç" dediğinde N (`measurement.burst_frame_count`, varsayılan 3) adet
4K ham kare bağımsız olarak CV pipeline'ından geçirilir. Sonuçların id bazlı
MEDYANI alınır — bu, medyanın doğal outlier direnci sayesinde ışık parlaması
veya sensör gürültüsünden kaynaklanan hatalı bir kareyi otomatik eler; ayrı bir
outlier-eleme adımına gerek yoktur (eski foto modundaki mean/outlier_ratio
karmaşıklığı kasıtlı olarak kaldırıldı).
"""

from __future__ import annotations

import logging
import statistics
from typing import Any

logger = logging.getLogger(__name__)


class InsufficientValidFramesError(Exception):
    """Burst içinde yeterli sayıda geçerli (nesne tespit edilmiş) kare yok."""

    def __init__(self, valid: int, required: int, captured: int) -> None:
        self.valid = valid
        self.required = required
        self.captured = captured
        super().__init__(
            f"Yeterli geçerli ölçüm yok ({valid}/{required}; yakalanan {captured})."
        )


def primary_metric(measurements: list[dict[str, Any]]) -> float:
    for m in measurements:
        if m.get("contour_type") == "circle" and m.get("diameter_px") is not None:
            return float(m["diameter_px"])
        if m.get("contour_type") == "line" and m.get("length_px") is not None:
            return float(m["length_px"])
    return 0.0


def _scalar_for_item(m: dict[str, Any]) -> float:
    if m.get("contour_type") == "circle":
        return float(m.get("diameter_value") or m.get("diameter_px") or 0.0)
    return float(m.get("length_value") or m.get("length_px") or 0.0)


def _median(values: list[float]) -> float:
    return float(statistics.median(values)) if values else 0.0


def median_by_id(
    sample_lists: list[list[dict[str, Any]]],
) -> tuple[list[dict[str, Any]], dict[str, float]]:
    """Id bazlı medyan birleştirme + stddev (kalite göstergesi)."""
    by_id: dict[str, list[dict[str, Any]]] = {}
    for measurements in sample_lists:
        for m in measurements:
            mid = str(m.get("id", ""))
            if not mid:
                continue
            by_id.setdefault(mid, []).append(m)

    aggregated: list[dict[str, Any]] = []
    stddevs: dict[str, float] = {}

    for mid, items in by_id.items():
        base = dict(items[-1])
        ctype = base.get("contour_type")
        scalars = [_scalar_for_item(i) for i in items]
        stddevs[mid] = round(float(statistics.pstdev(scalars)), 4) if len(scalars) >= 2 else 0.0

        if ctype == "circle":
            base["center_px"] = [
                _median([i["center_px"][0] for i in items]),
                _median([i["center_px"][1] for i in items]),
            ]
            base["diameter_px"] = _median([float(i["diameter_px"]) for i in items])
            base["diameter_value"] = round(
                _median([float(i["diameter_value"]) for i in items]), 3
            )
        elif ctype == "line":
            base["from_px"] = [
                _median([i["from_px"][0] for i in items]),
                _median([i["from_px"][1] for i in items]),
            ]
            base["to_px"] = [
                _median([i["to_px"][0] for i in items]),
                _median([i["to_px"][1] for i in items]),
            ]
            base["length_px"] = _median([float(i["length_px"]) for i in items])
            base["length_value"] = round(
                _median([float(i["length_value"]) for i in items]), 3
            )
        aggregated.append(base)

    return aggregated, stddevs


def pick_representative_frame(
    samples: list[tuple[Any, list[dict[str, Any]]]],
    aggregated: list[dict[str, Any]],
) -> Any:
    """Medyan sonuca en yakın ölçümü üreten kareyi seç (Final Çizimi için)."""
    if not samples:
        return None
    target = primary_metric(aggregated)
    best_i = min(
        range(len(samples)),
        key=lambda i: abs(primary_metric(samples[i][1]) - target),
    )
    return samples[best_i][0]


def combine_burst_samples(
    samples: list[tuple[Any, list[dict[str, Any]]]],
    *,
    min_valid_frames: int = 2,
    frames_captured: int = 0,
) -> dict[str, Any]:
    """Geçerli (nesne bulunmuş) örnekleri medyanla birleştirir; temsilci kareyi seçer."""
    captured = frames_captured or len(samples)
    logger.info(
        "burst_measure combine: valid_samples=%s captured=%s min_valid_frames=%s",
        len(samples),
        captured,
        min_valid_frames,
    )
    if len(samples) < min_valid_frames:
        logger.info(
            "burst_measure result: INSUFFICIENT_VALID_FRAMES valid=%s required=%s",
            len(samples),
            min_valid_frames,
        )
        raise InsufficientValidFramesError(
            valid=len(samples), required=min_valid_frames, captured=captured
        )

    measurements, stddevs = median_by_id([m for _, m in samples])
    frame = pick_representative_frame(samples, measurements)
    types = [m.get("contour_type") for m in measurements]
    logger.info(
        "burst_measure result: ok frames_valid=%s measurements=%s types=%s",
        len(samples),
        len(measurements),
        types,
    )
    return {
        "frame": frame,
        "measurements": measurements,
        "quality": {
            "frames_captured": captured,
            "frames_valid": len(samples),
            "frames_no_detection": max(0, captured - len(samples)),
            "stddev_by_id": stddevs,
        },
    }
