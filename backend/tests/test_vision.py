"""Görüntü katmanı — medyan birleştirme, etiket yerleşimi, geometri."""

from __future__ import annotations

import numpy as np
import pytest

from app.vision import geometry as geo
from app.vision.aggregate import (
    InsufficientValidFramesError,
    combine_samples,
    median_values,
    pick_representative_index,
)
from app.vision.annotate import annotate, label_style, plan_label_placements
from app.vision.types import CIRCLE, SEGMENT, Measurement
from tests.conftest import disk_frame, rect_frame


def circle(measurement_id: str, value: float, value_px: float, center=(100.0, 100.0)):
    return Measurement(
        id=measurement_id,
        label=measurement_id,
        kind=CIRCLE,
        value=value,
        unit="mm",
        value_px=value_px,
        center_px=center,
    )


class TestAggregate:
    def test_median_rejects_a_single_outlier(self):
        samples = [
            [circle("outer", 20.0, 400.0)],
            [circle("outer", 20.1, 402.0)],
            [circle("outer", 35.0, 700.0)],  # parlama kaynaklı sapma
        ]
        medians = median_values(samples)
        assert medians["outer"][0] == pytest.approx(20.1)

    def test_ids_seen_in_only_one_frame_are_dropped(self):
        samples = [
            [circle("outer", 20.0, 400.0)],
            [circle("outer", 20.0, 400.0)],
            [circle("outer", 20.0, 400.0), circle("hayalet", 5.0, 100.0)],
        ]
        assert set(median_values(samples)) == {"outer"}

    def test_representative_frame_is_closest_to_median(self):
        samples = [
            [circle("outer", 30.0, 600.0)],
            [circle("outer", 20.0, 400.0)],
            [circle("outer", 20.1, 402.0)],
        ]
        medians = median_values(samples)
        assert pick_representative_index(samples, medians) in (1, 2)

    def test_combine_keeps_geometry_but_uses_median_value(self):
        frames = ["kare0", "kare1", "kare2"]
        samples = [
            (frames[0], [circle("outer", 20.0, 400.0, center=(10.0, 10.0))]),
            (frames[1], [circle("outer", 20.1, 402.0, center=(11.0, 11.0))]),
            (frames[2], [circle("outer", 40.0, 800.0, center=(12.0, 12.0))]),
        ]
        combined = combine_samples(samples, min_valid_frames=2, frames_captured=3)
        assert combined.measurements[0].value == pytest.approx(20.1)
        assert combined.measurements[0].center_px in {(10.0, 10.0), (11.0, 11.0)}
        assert combined.quality["frames_valid"] == 3
        assert combined.quality["aggregation"] == "median"

    def test_too_few_valid_frames_raises(self):
        samples = [("kare", [circle("outer", 20.0, 400.0)])]
        with pytest.raises(InsufficientValidFramesError) as exc:
            combine_samples(samples, min_valid_frames=2, frames_captured=3)
        assert exc.value.valid == 1
        assert exc.value.required == 2
        assert exc.value.captured == 3


class TestAnnotate:
    def test_font_scales_with_resolution(self):
        small = label_style((1000, 1000))
        large = label_style((4000, 4000))
        assert large["font_scale"] > small["font_scale"]
        assert large["line_thickness"] > small["line_thickness"]

    def test_labels_do_not_overlap(self):
        # Aynı noktaya yığılmış üç ölçüm: etiketler birbirinden kaçmalı.
        measurements = [
            circle("a", 10.0, 200.0, center=(400.0, 400.0)),
            circle("b", 10.0, 200.0, center=(402.0, 402.0)),
            circle("c", 10.0, 200.0, center=(404.0, 404.0)),
        ]
        plans = plan_label_placements(measurements, (800, 800))
        boxes = [plan["box"] for plan in plans]
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                ax, ay, aw, ah = boxes[i]
                bx, by, bw, bh = boxes[j]
                overlap_x = max(0.0, min(ax + aw, bx + bw) - max(ax, bx))
                overlap_y = max(0.0, min(ay + ah, by + bh) - max(ay, by))
                assert overlap_x * overlap_y == 0.0

    def test_labels_stay_inside_the_frame(self):
        measurements = [circle("a", 10.0, 200.0, center=(5.0, 5.0))]
        (plan,) = plan_label_placements(measurements, (800, 800))
        bx, by, bw, bh = plan["box"]
        assert bx >= 0 and by >= 0
        assert bx + bw <= 800 and by + bh <= 800

    def test_annotate_does_not_modify_the_source_frame(self):
        frame = disk_frame()
        original = frame.copy()
        annotated = annotate(frame, [circle("a", 20.0, 400.0, center=(400.0, 400.0))])
        assert np.array_equal(frame, original)
        assert not np.array_equal(annotated, original)

    def test_segment_measurement_is_drawn(self):
        frame = np.zeros((400, 400, 3), dtype=np.uint8)
        segment = Measurement(
            id="width",
            label="En",
            kind=SEGMENT,
            value=5.0,
            unit="mm",
            value_px=100.0,
            from_px=(150.0, 200.0),
            to_px=(250.0, 200.0),
        )
        annotated = annotate(frame, [segment])
        assert annotated[:, :, 0].max() > 0


class TestGeometry:
    def test_polarity_is_normalized_for_bright_background(self):
        binary = np.full((100, 100), 255, dtype=np.uint8)
        binary[40:60, 40:60] = 0
        normalized = geo.normalize_polarity(binary)
        # Nesne (küçük kare) beyaz kalmalı, zemin siyah olmalı.
        assert normalized[50, 50] == 255
        assert normalized[0, 0] == 0

    def test_border_contours_can_be_excluded(self):
        binary = np.zeros((200, 200), dtype=np.uint8)
        binary[0:50, 0:50] = 255  # kenara değen parça
        assert geo.external_contours(binary, exclude_border=True) == []
        assert len(geo.external_contours(binary, exclude_border=False)) == 1

    def test_min_area_rect_gives_exactly_two_axes(self):
        frame = rect_frame(width_px=200, height_px=300)
        binary = geo.normalize_polarity(geo.otsu_binary(geo.to_grayscale(frame)))
        contour = geo.largest_contour(geo.external_contours(binary))
        assert contour is not None
        axes = geo.min_area_rect_axes(contour)
        assert len(axes) == 2
        lengths = sorted(axis[2] for axis in axes)
        assert lengths[0] == pytest.approx(200, rel=0.02)
        assert lengths[1] == pytest.approx(300, rel=0.02)

    def test_circularity_is_high_for_a_circle(self):
        frame = disk_frame(diameter_px=300)
        binary = geo.normalize_polarity(geo.otsu_binary(geo.to_grayscale(frame)))
        contour = geo.largest_contour(geo.external_contours(binary))
        assert contour is not None
        assert geo.circularity(contour) > 0.9
