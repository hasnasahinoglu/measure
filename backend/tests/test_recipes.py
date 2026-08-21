"""Somut reçeteler — sentetik kareler üzerinde ölçüm doğruluğu ve adım kaydı."""

from __future__ import annotations

import numpy as np
import pytest

from app.recipes.base import MeasurementFailedError, RecipeContext, StepRecorder
from app.recipes.registry import registry
from tests.conftest import TEST_MM_PER_PX, disk_frame, rect_frame, ring_frame

TOLERANCE = 0.03  # %3 — morfoloji kenarı bir iki piksel oynatabilir


def make_context(frame: np.ndarray, recipe, record_steps: bool = True, **kwargs) -> RecipeContext:
    return RecipeContext(
        frame=frame,
        unit=kwargs.pop("unit", "mm"),
        base_mm_per_px=kwargs.pop("base_mm_per_px", TEST_MM_PER_PX),
        steps=StepRecorder(enabled=record_steps),
        part_thickness_mm=recipe.part_thickness_mm,
        **kwargs,
    )


def measurement_by_id(result, measurement_id):
    return next(item for item in result.measurements if item.id == measurement_id)


class TestRoundDisk:
    def test_measures_outer_diameter(self):
        recipe = registry.get("round_disk")
        ctx = make_context(disk_frame(diameter_px=400), recipe)
        result = recipe.measure(ctx)

        diameter = measurement_by_id(result, "outer_diameter")
        assert diameter.kind == "circle"
        assert diameter.value_px == pytest.approx(400, rel=TOLERANCE)
        # 400 px * 0.05 mm/px = 20 mm
        assert diameter.value == pytest.approx(20.0, rel=TOLERANCE)
        assert diameter.unit == "mm"

    def test_records_waterfall_steps(self):
        recipe = registry.get("round_disk")
        ctx = make_context(disk_frame(), recipe)
        recipe.measure(ctx)

        names = [step.name for step in ctx.steps.steps]
        assert any("Gri" in name for name in names)
        assert any("Otsu" in name for name in names)
        assert any("Kontur" in name for name in names)
        assert all(step.image is not None for step in ctx.steps.steps)

    def test_steps_are_skipped_when_recorder_disabled(self):
        recipe = registry.get("round_disk")
        ctx = make_context(disk_frame(), recipe, record_steps=False)
        recipe.measure(ctx)
        assert ctx.steps.steps == []

    def test_empty_frame_fails_with_measurement_error(self):
        recipe = registry.get("round_disk")
        ctx = make_context(np.zeros((800, 800, 3), dtype=np.uint8), recipe)
        with pytest.raises(MeasurementFailedError):
            recipe.measure(ctx)

    def test_unit_conversion_follows_context(self):
        recipe = registry.get("round_disk")
        ctx = make_context(disk_frame(diameter_px=400), recipe, unit="cm")
        result = recipe.measure(ctx)
        assert measurement_by_id(result, "outer_diameter").value == pytest.approx(
            2.0, rel=TOLERANCE
        )


class TestSteppedRing:
    def test_measures_outer_and_inner_diameters(self):
        recipe = registry.get("stepped_ring")
        ctx = make_context(ring_frame(outer_diameter_px=500, inner_diameter_px=200), recipe)
        result = recipe.measure(ctx)

        outer = measurement_by_id(result, "outer_diameter")
        inner = measurement_by_id(result, "inner_diameter")
        assert outer.value_px == pytest.approx(500, rel=0.05)
        assert inner.value_px == pytest.approx(200, rel=0.08)
        assert outer.value > inner.value

    def test_missing_hole_is_reported(self):
        recipe = registry.get("stepped_ring")
        ctx = make_context(disk_frame(diameter_px=500), recipe)
        with pytest.raises(MeasurementFailedError):
            recipe.measure(ctx)

    def test_planes_use_their_own_height_compensation(self):
        """Kademeli parçada iki yüzey aynı ölçekle ölçülmez."""
        recipe = registry.get("stepped_ring")
        ctx = make_context(
            ring_frame(outer_diameter_px=400, inner_diameter_px=400),
            recipe,
            camera_height_mm=500.0,
            reference_distance_mm=500.0,
        )
        outer_scale = ctx.mm_per_px_at(12.0)
        inner_scale = ctx.mm_per_px_at(6.0)
        # Dış bilezik kameraya daha yakın → aynı piksel daha az mm eder.
        assert outer_scale < inner_scale


class TestRectPlate:
    def test_measures_width_and_height_only(self):
        recipe = registry.get("rect_plate")
        ctx = make_context(rect_frame(width_px=200, height_px=340), recipe)
        result = recipe.measure(ctx)

        assert {item.id for item in result.measurements} == {"width", "height"}
        width = measurement_by_id(result, "width")
        height = measurement_by_id(result, "height")
        assert width.value_px == pytest.approx(200, rel=TOLERANCE)
        assert height.value_px == pytest.approx(340, rel=TOLERANCE)
        assert width.kind == "segment"

    def test_burrs_do_not_add_extra_measurements(self):
        """Kenardaki çapaklar fazladan çizgi üretmez — minAreaRect zorlaması."""
        frame = rect_frame(width_px=200, height_px=340)
        # Sağ kenara birkaç çapak ekle.
        for offset in (-60, -20, 20, 60):
            frame[400 + offset : 404 + offset, 500:512] = 235

        recipe = registry.get("rect_plate")
        result = recipe.measure(make_context(frame, recipe))
        assert len(result.measurements) == 2

    def test_square_part_gets_a_note(self):
        recipe = registry.get("rect_plate")
        result = recipe.measure(make_context(rect_frame(width_px=300, height_px=300), recipe))
        assert any("kare" in note.lower() for note in result.notes)
