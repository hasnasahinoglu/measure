"""Birim dönüşümleri + kinematik kalibrasyon / yükseklik telafisi matematiği."""

from __future__ import annotations

import pytest

from app.camera_robot_calibration.height_compensation import (
    HeightCompensationError,
    compensate_mm_per_px,
    mm_per_px_for_part,
    working_distance,
)
from app.camera_robot_calibration.pixel_to_mm import (
    AxisShift,
    CalibrationInputError,
    compute_axis_scale,
    compute_kinematic_scale,
    pixel_shift,
)
from app.units import InvalidUnitError, normalize_unit, px_to_unit


class TestUnits:
    def test_px_to_mm_and_cm(self):
        assert px_to_unit(100, 0.05, "mm") == pytest.approx(5.0)
        assert px_to_unit(100, 0.05, "cm") == pytest.approx(0.5)
        assert px_to_unit(254, 0.1, "inç") == pytest.approx(1.0)

    def test_invalid_unit_rejected(self):
        with pytest.raises(InvalidUnitError):
            normalize_unit("parsek")

    def test_none_unit_falls_back_to_mm(self):
        assert normalize_unit(None) == "mm"


class TestKinematicScale:
    def test_axis_scale_is_mm_per_pixel(self):
        # 10 mm robot hareketi 200 piksel kayma yaptıysa 1 px = 0.05 mm.
        assert compute_axis_scale(10.0, 200.0) == pytest.approx(0.05)

    def test_direction_does_not_matter(self):
        assert compute_axis_scale(-10.0, -200.0) == pytest.approx(0.05)

    def test_zero_pixel_shift_is_an_error(self):
        with pytest.raises(CalibrationInputError):
            compute_axis_scale(10.0, 0.0)

    def test_zero_robot_move_is_an_error(self):
        with pytest.raises(CalibrationInputError):
            compute_axis_scale(0.0, 100.0)

    def test_pixel_shift_is_euclidean(self):
        assert pixel_shift((0, 0), (30, 40)) == pytest.approx(50.0)

    def test_two_axes_are_averaged_and_anisotropy_reported(self):
        scale = compute_kinematic_scale(
            AxisShift("x", 10.0, 200.0),
            AxisShift("y", 10.0, 190.0),
            reference_distance_mm=500.0,
        )
        assert scale.mm_per_px == pytest.approx((0.05 + 10 / 190) / 2)
        assert scale.anisotropy > 0
        patch = scale.as_config_patch()
        assert patch["source"] == "kinematic"
        assert patch["reference_distance_mm"] == 500.0

    def test_identical_axes_have_no_anisotropy(self):
        scale = compute_kinematic_scale(
            AxisShift("x", 10.0, 200.0), AxisShift("y", 10.0, 200.0)
        )
        assert scale.anisotropy == pytest.approx(0.0)


class TestHeightCompensation:
    def test_scale_grows_with_distance(self):
        # Kalibrasyon 500 mm'de yapıldıysa 250 mm'de piksel yarı yarıya küçülür.
        assert compensate_mm_per_px(0.05, 500.0, 250.0) == pytest.approx(0.025)

    def test_working_distance_subtracts_thickness_and_offset(self):
        assert working_distance(500.0, 20.0, 5.0) == pytest.approx(475.0)

    def test_negative_working_distance_rejected(self):
        with pytest.raises(HeightCompensationError):
            working_distance(10.0, 20.0)

    def test_thicker_part_is_closer_so_scale_shrinks(self):
        base = 0.05
        effective = mm_per_px_for_part(
            base_mm_per_px=base,
            reference_distance_mm=500.0,
            camera_height_mm=500.0,
            part_thickness_mm=25.0,
        )
        assert effective < base
        assert effective == pytest.approx(base * 475.0 / 500.0)

    def test_without_height_info_scale_is_unchanged(self):
        assert mm_per_px_for_part(0.05, 0.0, 0.0, 12.0) == pytest.approx(0.05)

    def test_flat_part_scale_is_unchanged(self):
        assert mm_per_px_for_part(0.05, 500.0, 500.0, 0.0, 0.0) == pytest.approx(0.05)
