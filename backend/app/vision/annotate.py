"""Fotoğraf üstü ölçüm çizimi — çakışmasız etiketler, çözünürlüğe göre ölçek.

İki kural:

1. **Dinamik ölçek.** Font, çizgi kalınlığı ve etiket dolgusu, görüntü
   yüksekliğiyle birlikte büyür; 1000 px referans alınır. Böylece aynı kod hem
   1 MP önizlemede hem 8 MP ham karede okunur çıktı verir.
2. **Çakışmasız yerleşim.** Her etiketin kaplayacağı dikdörtgen hesaplanır ve
   daha önce yerleştirilmiş etiketlerle kesişmeyen ilk konum seçilir; hiçbir
   konum tamamen boş değilse en az çakışan seçilir (algoritma her zaman
   sonlanır). Etiket kendi ölçümünden uzaklaştıysa ince bir kılavuz çizgi
   çizilir.

OpenCV Hershey fontları Türkçe karakter basmadığı için fotoğraf üstündeki
metinler ASCII'dir; arayüzdeki sayısal panel Unicode gösterime devam eder.
"""

from __future__ import annotations

import math
from typing import Any, Iterable, Optional, Sequence

import cv2
import numpy as np

from app.units import unit_suffix_ascii
from app.vision.types import Measurement

LABEL_COLOR = (11, 79, 158)  # BGR ≈ #0B4F9E (kurumsal mavi)
LABEL_BG_COLOR = (255, 255, 255)
_FONT = cv2.FONT_HERSHEY_SIMPLEX
_REFERENCE_HEIGHT_PX = 1000.0
_BASE_FONT_SCALE = 0.6
_BASE_PAD_X = 6
_BASE_PAD_Y = 5

Box = tuple[float, float, float, float]


def label_style(frame_shape: Sequence[int]) -> dict[str, Any]:
    """Görüntü yüksekliğine göre font/kalınlık/dolgu ölçeği."""
    height = float(frame_shape[0]) if len(frame_shape) else _REFERENCE_HEIGHT_PX
    scale = max(1.0, height / _REFERENCE_HEIGHT_PX)
    return {
        "scale": scale,
        "font_scale": _BASE_FONT_SCALE * scale,
        "thickness": max(2, int(round(scale * 1.5))),
        "pad_x": max(_BASE_PAD_X, int(round(_BASE_PAD_X * scale))),
        "pad_y": max(_BASE_PAD_Y, int(round(_BASE_PAD_Y * scale))),
        "line_thickness": max(2, int(round(scale * 2))),
        "dot_radius": max(3, int(round(scale * 3))),
        "leader_thickness": max(1, int(round(scale))),
        "border_thickness": max(1, int(round(scale))),
    }


def label_text(measurement: Measurement) -> str:
    """Etiket metni — ASCII; çemberde `D`, doğru parçasında `L` öneki."""
    suffix = unit_suffix_ascii(measurement.unit)
    prefix = "D" if measurement.is_circle else "L"
    return f"{prefix} {measurement.value:g}{suffix}"


def _anchor(measurement: Measurement) -> tuple[float, float]:
    """Etiketin sahiplendiği nokta: çemberde üst kenar, doğruda orta nokta."""
    if measurement.is_circle and measurement.center_px is not None:
        cx, cy = measurement.center_px
        return float(cx), float(cy) - measurement.value_px / 2.0
    if measurement.from_px is not None and measurement.to_px is not None:
        return (
            (measurement.from_px[0] + measurement.to_px[0]) / 2.0,
            (measurement.from_px[1] + measurement.to_px[1]) / 2.0,
        )
    if measurement.center_px is not None:
        return float(measurement.center_px[0]), float(measurement.center_px[1])
    return 0.0, 0.0


def _text_box_size(text: str, style: dict[str, Any]) -> tuple[float, float]:
    (width, height), baseline = cv2.getTextSize(
        text, _FONT, style["font_scale"], style["thickness"]
    )
    return (
        float(width + style["pad_x"] * 2),
        float(height + baseline + style["pad_y"] * 2),
    )


def _overlap_area(a: Box, b: Box) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix = max(0.0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0.0, min(ay + ah, by + bh) - max(ay, by))
    return ix * iy


def _candidate_offsets(is_circle: bool, base_step: float) -> list[tuple[float, float]]:
    """Aday ofsetler — doğal yönler önce, sonra artan yarıçapla 8 yön taraması."""
    if is_circle:
        directions = [(0, -1), (1, -1), (-1, -1), (1, 0), (-1, 0), (1, 1), (-1, 1), (0, 1)]
    else:
        directions = [(0, -1), (0, 1), (1, -1), (-1, -1), (1, 1), (-1, 1), (1, 0), (-1, 0)]
    offsets: list[tuple[float, float]] = []
    for ring in range(1, 7):
        radius = base_step * ring
        offsets.extend((dx * radius, dy * radius) for dx, dy in directions)
    return offsets


def plan_label_placements(
    measurements: Iterable[Measurement], frame_shape: Sequence[int]
) -> list[dict[str, Any]]:
    """Her ölçüm için çakışmayan bir etiket kutusu planlar (deterministik)."""
    height, width = int(frame_shape[0]), int(frame_shape[1])
    style = label_style(frame_shape)
    base_step = max(18.0 * style["scale"], min(width, height) * 0.02)
    placed: list[Box] = []
    plans: list[dict[str, Any]] = []

    for measurement in sorted(measurements, key=lambda item: item.id):
        text = label_text(measurement)
        box_w, box_h = _text_box_size(text, style)
        anchor = _anchor(measurement)

        best_box: Optional[Box] = None
        best_overlap: Optional[float] = None
        for dx, dy in [(0.0, 0.0)] + _candidate_offsets(measurement.is_circle, base_step):
            candidate = (
                anchor[0] + dx - box_w / 2.0,
                anchor[1] + dy - box_h / 2.0,
                box_w,
                box_h,
            )
            overlap = sum(_overlap_area(candidate, other) for other in placed)
            if best_overlap is None or overlap < best_overlap:
                best_overlap, best_box = overlap, candidate
            if overlap <= 0.0:
                break

        assert best_box is not None
        bx, by, bw, bh = best_box
        bx = min(max(0.0, bx), max(0.0, width - bw))
        by = min(max(0.0, by), max(0.0, height - bh))
        box = (bx, by, bw, bh)
        placed.append(box)

        center = (bx + bw / 2.0, by + bh / 2.0)
        plans.append(
            {
                "id": measurement.id,
                "text": text,
                "box": box,
                "anchor": anchor,
                "leader": math.hypot(center[0] - anchor[0], center[1] - anchor[1]) > bh * 0.9,
                "style": style,
            }
        )
    return plans


def _draw_label(canvas: np.ndarray, plan: dict[str, Any]) -> None:
    style = plan["style"]
    bx, by, bw, bh = plan["box"]
    x0, y0 = int(round(bx)), int(round(by))
    x1, y1 = int(round(bx + bw)), int(round(by + bh))
    if plan["leader"]:
        cv2.line(
            canvas,
            (int(round(plan["anchor"][0])), int(round(plan["anchor"][1]))),
            (int(round(bx + bw / 2)), int(round(by + bh / 2))),
            LABEL_COLOR,
            style["leader_thickness"],
            cv2.LINE_AA,
        )
    cv2.rectangle(canvas, (x0, y0), (x1, y1), LABEL_BG_COLOR, -1)
    cv2.rectangle(canvas, (x0, y0), (x1, y1), LABEL_COLOR, style["border_thickness"])
    cv2.putText(
        canvas,
        plan["text"],
        (x0 + style["pad_x"], y1 - style["pad_y"] - 3),
        _FONT,
        style["font_scale"],
        LABEL_COLOR,
        style["thickness"],
        cv2.LINE_AA,
    )


def annotate(frame: np.ndarray, measurements: Sequence[Measurement]) -> np.ndarray:
    """Ölçüm geometrisini ve etiketlerini kopya bir kare üzerine çizer."""
    canvas = frame.copy()
    style = label_style(canvas.shape[:2])

    for measurement in measurements:
        if measurement.is_circle and measurement.center_px is not None:
            center = (
                int(round(measurement.center_px[0])),
                int(round(measurement.center_px[1])),
            )
            cv2.circle(
                canvas,
                center,
                int(round(measurement.value_px / 2.0)),
                LABEL_COLOR,
                style["line_thickness"],
            )
            cv2.circle(canvas, center, style["dot_radius"], LABEL_COLOR, -1)
        elif measurement.from_px is not None and measurement.to_px is not None:
            cv2.line(
                canvas,
                (int(round(measurement.from_px[0])), int(round(measurement.from_px[1]))),
                (int(round(measurement.to_px[0])), int(round(measurement.to_px[1]))),
                LABEL_COLOR,
                style["line_thickness"],
            )

    for plan in plan_label_placements(measurements, canvas.shape[:2]):
        _draw_label(canvas, plan)
    return canvas
