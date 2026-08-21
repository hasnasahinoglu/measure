"""Disk 3 reçetesi — altı adımlı akış, düzlem yükseklikleri ve robot hizalama.

Donanım gerekmez: robot yerine çağrıları kaydeden bir kukla, lazer yerine
config'ten gelen elle girilmiş Z değerleri kullanılır.
"""

from __future__ import annotations

import numpy as np
import pytest

from app.hardware.interfaces import HardwareError, Pose
from app.recipes.base import MeasurementFailedError, RecipeContext, StepRecorder
from app.recipes.disk3 import edges as disk3_edges
from app.recipes.disk3.steps import (
    ALIGN_TOLERANCE_PX,
    PLANE_CHAMFER,
    PLANE_DISK_TOP,
    PLANE_POCKET_FLOOR,
    pixel_shift_to_robot_mm,
)
from app.recipes.registry import registry
from tests.conftest import TEST_MM_PER_PX, disk3_frame

DISK_DIAMETER_PX = 700
CHAMFER_SIZE_PX = (260, 360)
POCKET_SIZE_PX = (220, 320)
TOLERANCE_PX = 6  # dilatasyon ve elips oturtma birkaç piksel oynatır


class FakeRobot:
    """`RobotArm` portunun test kuklası — hareketleri kaydeder, hareket etmez."""

    name = "fake"

    def __init__(self, fail: bool = False) -> None:
        self.moves: list[tuple[float, float, float]] = []
        self.fail = fail

    def connect(self) -> None: ...

    def disconnect(self) -> None: ...

    def is_connected(self) -> bool:
        return True

    def get_pose(self) -> Pose:
        return Pose(0.0, 0.0, 0.0)

    def move_linear(self, pose: Pose, vel: float | None = None) -> None:
        self.moves.append((pose.x, pose.y, pose.z))

    def move_relative(
        self, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0, vel: float | None = None
    ) -> None:
        if self.fail:
            raise HardwareError("MoveL başarısız — Fairino hata kodu 14")
        self.moves.append((dx, dy, dz))

    def stop(self) -> None: ...

    def describe(self) -> dict:
        return {"name": self.name}


def make_context(frame: np.ndarray, **kwargs) -> RecipeContext:
    return RecipeContext(
        frame=frame,
        unit=kwargs.pop("unit", "mm"),
        base_mm_per_px=kwargs.pop("base_mm_per_px", TEST_MM_PER_PX),
        steps=StepRecorder(enabled=kwargs.pop("record_steps", True)),
        **kwargs,
    )


def recipe():
    return registry.get("disk3")


def by_id(result, measurement_id):
    return next(item for item in result.measurements if item.id == measurement_id)


class TestEdgeExtraction:
    def test_finds_three_edges(self):
        gray = disk3_frame()[:, :, 0]
        edges = disk3_edges.extract_edges(gray)

        assert edges.outer.diameter_px == pytest.approx(DISK_DIAMETER_PX, abs=TOLERANCE_PX)
        assert edges.outer.roundness == pytest.approx(1.0, abs=0.01)
        assert edges.pocket is not None
        assert edges.pocket.width_px == pytest.approx(POCKET_SIZE_PX[0], abs=TOLERANCE_PX)
        assert edges.pocket.height_px == pytest.approx(POCKET_SIZE_PX[1], abs=TOLERANCE_PX)
        assert edges.chamfer is not None
        assert edges.chamfer.width_px > edges.pocket.width_px

    def test_blank_frame_raises(self):
        with pytest.raises(disk3_edges.EdgeExtractionError):
            disk3_edges.extract_edges(np.zeros((900, 900), dtype=np.uint8))


class TestDisk3Recipe:
    def test_measures_every_plane(self):
        result = recipe().measure(make_context(disk3_frame()))

        ids = {item.id for item in result.measurements}
        assert ids == {
            "outer_diameter",
            "chamfer_width",
            "chamfer_height",
            "pocket_width",
            "pocket_height",
        }
        # 700 px * 0.05 mm/px = 35 mm
        assert by_id(result, "outer_diameter").value == pytest.approx(35.0, abs=0.3)
        assert by_id(result, "pocket_height").value == pytest.approx(
            POCKET_SIZE_PX[1] * TEST_MM_PER_PX, abs=0.3
        )

    def test_measurements_carry_their_plane(self):
        result = recipe().measure(make_context(disk3_frame()))
        assert by_id(result, "outer_diameter").meta["plane"] == PLANE_DISK_TOP
        assert by_id(result, "chamfer_width").meta["plane"] == PLANE_CHAMFER
        assert by_id(result, "pocket_width").meta["plane"] == PLANE_POCKET_FLOOR

    def test_records_six_steps_in_order(self):
        ctx = make_context(disk3_frame())
        recipe().measure(ctx)

        names = [step.name for step in ctx.steps.steps]
        assert len(names) == 6
        for index, name in enumerate(names, start=1):
            assert name.startswith(f"{index}.")
        assert all(step.image is not None for step in ctx.steps.steps)

    def test_blank_frame_fails_with_measurement_error(self):
        ctx = make_context(np.zeros((900, 900, 3), dtype=np.uint8))
        with pytest.raises(MeasurementFailedError):
            recipe().measure(ctx)

    def test_pocket_only_frame_still_measures_outer_diameter(self):
        """Pah bulunamazsa ölçüm devam eder, not düşülür."""
        frame = disk3_frame(chamfer_size_px=POCKET_SIZE_PX)
        result = recipe().measure(make_context(frame))
        assert by_id(result, "outer_diameter").value_px == pytest.approx(
            DISK_DIAMETER_PX, abs=TOLERANCE_PX
        )


class TestRobotAlignment:
    def test_off_center_part_triggers_opposite_move(self):
        offset_px = (60, -40)
        robot = FakeRobot()
        ctx = make_context(disk3_frame(center_offset_px=offset_px), robot=robot)

        recipe().measure(ctx)

        assert len(robot.moves) == 1
        dx_mm, dy_mm, dz_mm = robot.moves[0]
        # Parça sağa kaydıysa robot sola gider (hareket sapmanın tersi).
        assert dx_mm == pytest.approx(-offset_px[0] * TEST_MM_PER_PX, abs=0.2)
        assert dy_mm == pytest.approx(-offset_px[1] * TEST_MM_PER_PX, abs=0.2)
        assert dz_mm == 0.0

    def test_centered_part_does_not_move_robot(self):
        robot = FakeRobot()
        result = recipe().measure(make_context(disk3_frame(), robot=robot))

        assert robot.moves == []
        assert any("hizalama gerekmedi" in note for note in result.notes)

    def test_without_robot_alignment_is_only_reported(self):
        result = recipe().measure(make_context(disk3_frame(center_offset_px=(60, 0))))
        assert any("robot devre dışı" in note for note in result.notes)

    def test_failed_move_does_not_fail_measurement(self):
        ctx = make_context(disk3_frame(center_offset_px=(60, 0)), robot=FakeRobot(fail=True))
        result = recipe().measure(ctx)

        assert by_id(result, "outer_diameter").value > 0
        assert any("Hizalama hareketi başarısız" in note for note in result.notes)

    def test_axis_map_swaps_and_flips_axes(self):
        robot = FakeRobot()
        ctx = make_context(
            disk3_frame(center_offset_px=(60, -40)),
            robot=robot,
            extras={"robot_axis_map": {"swap_xy": True, "sign_x": -1, "sign_y": 1}},
        )
        recipe().measure(ctx)

        dx_mm, dy_mm, _ = robot.moves[0]
        # swap → görüntünün Y'si robotun X'ine; sign_x=-1 işareti çevirir.
        assert dx_mm == pytest.approx(-(-40) * TEST_MM_PER_PX * -1, abs=0.2)
        assert dy_mm == pytest.approx(-60 * TEST_MM_PER_PX, abs=0.2)

    def test_pixel_shift_mapping_is_pure(self):
        assert pixel_shift_to_robot_mm(10, 20, 0.5, {}) == (5.0, 10.0)
        assert pixel_shift_to_robot_mm(10, 20, 0.5, {"swap_xy": True}) == (10.0, 5.0)
        assert pixel_shift_to_robot_mm(10, 20, 0.5, {"sign_y": -1}) == (5.0, -10.0)

    def test_tolerance_is_small_enough_to_be_meaningful(self):
        assert 0 < ALIGN_TOLERANCE_PX < 50


class TestPlaneHeights:
    """Elle girilen düzlem Z'leri pinhole telafisini etkiler."""

    def _context(self, plane_z: dict[str, float], robot=None) -> RecipeContext:
        return make_context(
            disk3_frame(),
            robot=robot,
            camera_height_mm=500.0,
            reference_distance_mm=500.0,
            extras={"plane_z_mm": plane_z},
        )

    def test_higher_plane_measures_smaller(self):
        """Yüzey kameraya yaklaştıkça bir piksel daha az mm'ye karşılık gelir."""
        flat = recipe().measure(self._context({}))
        raised = recipe().measure(self._context({PLANE_DISK_TOP: 50.0}))

        flat_value = by_id(flat, "outer_diameter").value
        raised_value = by_id(raised, "outer_diameter").value
        # 500 mm referans, 50 mm yükseklik → ölçek 450/500 = 0.9
        assert raised_value == pytest.approx(flat_value * 0.9, rel=1e-3)

    def test_planes_are_compensated_independently(self):
        result = recipe().measure(
            self._context({PLANE_DISK_TOP: 50.0, PLANE_POCKET_FLOOR: 0.0})
        )
        outer = by_id(result, "outer_diameter")
        pocket = by_id(result, "pocket_width")

        assert outer.value == pytest.approx(outer.value_px * TEST_MM_PER_PX * 0.9, rel=1e-3)
        assert pocket.value == pytest.approx(pocket.value_px * TEST_MM_PER_PX, rel=1e-3)

    def test_missing_height_is_reported(self):
        result = recipe().measure(self._context({}))
        assert any("Yükseklik girilmemiş düzlemler" in note for note in result.notes)


def test_registry_exposes_disk3():
    assert "disk3" in registry.names()
    entry = next(item for item in registry.describe_all() if item["name"] == "disk3")
    assert entry["display_name"]
    assert entry["requires_robot"] is False
