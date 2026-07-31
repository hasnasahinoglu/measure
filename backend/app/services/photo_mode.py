"""
Foto modu — N-frame yakalama sonrası ölçüm birleştirme.
docs/04-CV_PIPELINE.md §6, config: cv_pipeline.photo_mode_*
"""

from __future__ import annotations

import logging
import statistics
from typing import Any, Optional

logger = logging.getLogger(__name__)


class InsufficientValidFramesError(Exception):
    """Yeterli geçerli frame yok."""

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


def reject_outlier_samples(
    samples: list[tuple[Any, list[dict[str, Any]]]],
    reject_ratio: float,
) -> tuple[list[tuple[Any, list[dict[str, Any]]]], int]:
    """Aykırı frame'leri ele. reject_ratio<=0 ise hepsini koru.

    Merkez: medyan primary metric. |x - center| > ratio * max(|center|, eps) → ele.
    """
    if reject_ratio <= 0 or len(samples) < 3:
        return samples, 0

    metrics = [primary_metric(m) for _, m in samples]
    center = statistics.median(metrics)
    scale = max(abs(center), 1e-6)
    kept: list[tuple[Any, list[dict[str, Any]]]] = []
    rejected = 0
    for sample, metric in zip(samples, metrics):
        if abs(metric - center) > reject_ratio * scale:
            rejected += 1
            continue
        kept.append(sample)
    if not kept:
        return samples, 0
    return kept, rejected


def _aggregate_values(values: list[float], method: str) -> float:
    if not values:
        return 0.0
    if method == "mean":
        return float(statistics.fmean(values))
    return float(statistics.median(values))


def aggregate_measurement_lists(
    sample_lists: list[list[dict[str, Any]]],
    aggregation: str = "median",
) -> tuple[list[dict[str, Any]], dict[str, float]]:
    """Id bazlı mean/median birleştirme + std sapma (değer biriminde)."""
    method = "mean" if aggregation == "mean" else "median"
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
        if len(scalars) >= 2:
            stddevs[mid] = round(float(statistics.pstdev(scalars)), 4)
        else:
            stddevs[mid] = 0.0

        if ctype == "circle":
            base["center_px"] = [
                _aggregate_values([i["center_px"][0] for i in items], method),
                _aggregate_values([i["center_px"][1] for i in items], method),
            ]
            base["diameter_px"] = _aggregate_values(
                [float(i["diameter_px"]) for i in items], method
            )
            base["diameter_value"] = round(
                _aggregate_values([float(i["diameter_value"]) for i in items], method),
                3,
            )
        elif ctype == "line":
            base["from_px"] = [
                _aggregate_values([i["from_px"][0] for i in items], method),
                _aggregate_values([i["from_px"][1] for i in items], method),
            ]
            base["to_px"] = [
                _aggregate_values([i["to_px"][0] for i in items], method),
                _aggregate_values([i["to_px"][1] for i in items], method),
            ]
            base["length_px"] = _aggregate_values(
                [float(i["length_px"]) for i in items], method
            )
            base["length_value"] = round(
                _aggregate_values([float(i["length_value"]) for i in items], method),
                3,
            )
        aggregated.append(base)

    return aggregated, stddevs


def pick_representative_frame(
    samples: list[tuple[Any, list[dict[str, Any]]]],
    aggregated: list[dict[str, Any]],
) -> Any:
    """Aggregated primary metric'e en yakın frame'i seç (overlay için)."""
    if not samples:
        return None
    target = primary_metric(aggregated)
    best_i = min(
        range(len(samples)),
        key=lambda i: abs(primary_metric(samples[i][1]) - target),
    )
    return samples[best_i][0]


def combine_photo_samples(
    samples: list[tuple[Any, list[dict[str, Any]]]],
    *,
    aggregation: str = "median",
    outlier_reject_ratio: float = 0.0,
    min_valid_frames: int = 1,
    frames_captured: int = 0,
) -> dict[str, Any]:
    """Valid sample listesini birleştir; quality meta döner."""
    captured = frames_captured or len(samples)
    logger.info(
        "photo_mode combine: samples=%s captured=%s aggregation=%s "
        "outlier_reject_ratio=%s min_valid_frames=%s",
        len(samples),
        captured,
        aggregation,
        outlier_reject_ratio,
        min_valid_frames,
    )
    if len(samples) < min_valid_frames:
        logger.info(
            "photo_mode result: INSUFFICIENT_VALID_FRAMES "
            "valid=%s required=%s (outlier öncesi)",
            len(samples),
            min_valid_frames,
        )
        raise InsufficientValidFramesError(
            valid=len(samples),
            required=min_valid_frames,
            captured=captured,
        )

    kept, rejected = reject_outlier_samples(samples, outlier_reject_ratio)
    if len(kept) < min_valid_frames:
        logger.info(
            "photo_mode result: INSUFFICIENT_VALID_FRAMES "
            "valid=%s required=%s outlier_rejected=%s",
            len(kept),
            min_valid_frames,
            rejected,
        )
        raise InsufficientValidFramesError(
            valid=len(kept),
            required=min_valid_frames,
            captured=captured,
        )

    measurements, stddevs = aggregate_measurement_lists(
        [m for _, m in kept], aggregation
    )
    frame = pick_representative_frame(kept, measurements)
    types = [m.get("contour_type") for m in measurements]
    logger.info(
        "photo_mode result: ok frames_used=%s outlier_rejected=%s "
        "failed_detection=%s measurements=%s types=%s",
        len(kept),
        rejected,
        max(0, captured - len(samples)),
        len(measurements),
        types,
    )
    return {
        "frame": frame,
        "measurements": measurements,
        "quality": {
            "frames_captured": captured,
            "frames_valid": len(samples),
            "frames_used": len(kept),
            "frames_rejected": rejected,
            "frames_failed_detection": max(0, captured - len(samples)),
            "aggregation": "mean" if aggregation == "mean" else "median",
            "stddev_by_id": stddevs,
        },
    }
