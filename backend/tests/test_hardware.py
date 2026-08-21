"""Donanım adapter'ları — lazer ofseti ve Fairino istemcisi (SDK taklidi ile).

Gerçek donanım olmadan çalışır: robot SDK'sı yerine, SDK'nın **çağrı
sözleşmesini** (komut → int, sorgu → tuple) taklit eden bir sahte modül
enjekte edilir.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.hardware.camera_sources import (
    create_frame_source,
    resolve_capture_backend,
    resolve_capture_source,
)
from app.hardware.interfaces import HardwareError, HardwareUnavailableError, Pose
from app.laser.driver import ManualLaserSensor, PanasonicHgF13aSensor, create_laser_sensor
from app.laser.laser_offset import resolve_laser_offset
from app.robot import client as robot_client


class TestLaser:
    def test_disabled_laser_uses_manual_sensor(self):
        sensor = create_laser_sensor({"enabled": False, "manual_distance_mm": 42.0})
        assert isinstance(sensor, ManualLaserSensor)
        reading = sensor.read_distance_mm()
        assert reading.distance_mm == pytest.approx(42.0)
        assert reading.is_live is False

    def test_enabled_laser_uses_serial_driver(self):
        sensor = create_laser_sensor({"enabled": True, "port": "COM9"})
        assert isinstance(sensor, PanasonicHgF13aSensor)
        assert sensor.is_connected() is False

    def test_unconnected_serial_driver_falls_back_to_manual_value(self):
        sensor = PanasonicHgF13aSensor({"enabled": True, "manual_distance_mm": 7.5})
        reading = sensor.read_distance_mm()
        assert reading.distance_mm == pytest.approx(7.5)
        assert reading.is_live is False
        assert reading.source == "manual_fallback"

    def test_offset_uses_static_config_value_when_not_live(self):
        offset = resolve_laser_offset(
            sensor=ManualLaserSensor({"manual_distance_mm": 12.0}),
            cfg={"static_offset_mm": 3.5},
        )
        assert offset.value_mm == pytest.approx(3.5)
        assert offset.is_live is False
        assert offset.source == "config.static_offset_mm"

    def test_offset_prefers_a_live_reading(self):
        class LiveSensor(ManualLaserSensor):
            def read_distance_mm(self):
                reading = super().read_distance_mm()
                return type(reading)(
                    distance_mm=18.25, is_live=True, source="panasonic_hg_f13a"
                )

        offset = resolve_laser_offset(
            sensor=LiveSensor({}), cfg={"static_offset_mm": 3.5}
        )
        assert offset.value_mm == pytest.approx(18.25)
        assert offset.is_live is True

    def test_missing_manual_value_reads_as_none(self):
        reading = ManualLaserSensor({}).read_distance_mm()
        assert reading.distance_mm is None
        assert reading.is_valid is False


class FakeRPC:
    """Fairino `RPC` taklidi — komutlar int, sorgular (kod, veri) döner."""

    def __init__(self, ip: str = "192.168.58.2", *, connected: bool = True, error_code: int = 0):
        self.ip = ip
        self.is_conect = connected
        self._error_code = error_code
        self.moves: list[list[float]] = []
        self.closed = False
        self.enabled: int | None = None
        self.stopped = False

    def GetActualTCPPose(self, flag=1):
        return 0, [10.0, 20.0, 30.0, 1.0, 2.0, 3.0]

    def GetActualJointPosDegree(self, flag=1):
        return 0, [0.0, -90.0, 90.0, 0.0, 0.0, 0.0]

    def MoveL(self, desc_pos, tool, user, vel=20.0):
        self.moves.append(list(desc_pos))
        return self._error_code

    def RobotEnable(self, state):
        self.enabled = state
        return self._error_code

    def StopMotion(self):
        self.stopped = True
        return self._error_code

    def CloseRPC(self):
        self.closed = True
        return 0


class FakeSdk:
    def __init__(self, **kwargs):
        self._kwargs = kwargs
        self.instances: list[FakeRPC] = []

    def RPC(self, ip):
        instance = FakeRPC(ip, **self._kwargs)
        self.instances.append(instance)
        return instance


@pytest.fixture
def fake_sdk(monkeypatch):
    def _install(**kwargs) -> FakeSdk:
        sdk = FakeSdk(**kwargs)
        monkeypatch.setattr(robot_client, "load_robot_sdk", lambda: sdk)
        return sdk

    return _install


class TestFairinoClient:
    def test_connect_uses_configured_ip(self, fake_sdk):
        sdk = fake_sdk()
        arm = robot_client.create_robot_arm({"ip": "10.0.0.5"})
        arm.connect()
        assert arm.is_connected() is True
        assert sdk.instances[0].ip == "10.0.0.5"

    def test_rejected_connection_raises_unavailable(self, fake_sdk):
        fake_sdk(connected=False)
        arm = robot_client.create_robot_arm({})
        with pytest.raises(HardwareUnavailableError):
            arm.connect()

    def test_pose_query_unpacks_the_tuple(self, fake_sdk):
        fake_sdk()
        arm = robot_client.create_robot_arm({})
        arm.connect()
        pose = arm.get_pose()
        assert pose == Pose(10.0, 20.0, 30.0, 1.0, 2.0, 3.0)

    def test_relative_move_adds_to_current_pose(self, fake_sdk):
        sdk = fake_sdk()
        arm = robot_client.create_robot_arm({})
        arm.connect()
        arm.move_relative(dx=10.0)
        assert sdk.instances[0].moves == [[20.0, 20.0, 30.0, 1.0, 2.0, 3.0]]

    def test_non_zero_error_code_raises(self, fake_sdk):
        fake_sdk(error_code=4)
        arm = robot_client.create_robot_arm({})
        arm.connect()
        with pytest.raises(HardwareError) as exc:
            arm.move_linear(Pose(1.0, 2.0, 3.0))
        assert "4" in str(exc.value)

    def test_commands_before_connect_are_refused(self, fake_sdk):
        fake_sdk()
        arm = robot_client.create_robot_arm({})
        with pytest.raises(HardwareUnavailableError):
            arm.get_pose()

    def test_disconnect_closes_the_rpc_channel(self, fake_sdk):
        sdk = fake_sdk()
        arm = robot_client.create_robot_arm({})
        arm.connect()
        arm.disconnect()
        assert sdk.instances[0].closed is True
        assert arm.is_connected() is False

    def test_describe_reports_connection_state(self, fake_sdk):
        fake_sdk()
        arm = robot_client.create_robot_arm({"ip": "10.0.0.7"})
        assert arm.describe()["is_connected"] is False
        arm.connect()
        info = arm.describe()
        assert info["ip"] == "10.0.0.7"
        assert info["pose"] == [10.0, 20.0, 30.0, 1.0, 2.0, 3.0]


class TestCameraSources:
    def test_source_factory_selects_adapter_by_config(self):
        assert create_frame_source({"source": "opencv"}).name == "opencv"
        assert create_frame_source({"source": "basler"}).name == "basler"

    def test_unknown_source_falls_back_to_opencv(self):
        assert create_frame_source({"source": "hayali"}).name == "opencv"

    def test_backend_names_map_to_opencv_flags(self):
        assert resolve_capture_backend("auto") is None
        assert resolve_capture_backend("dshow") is not None

    def test_device_index_accepts_index_or_path(self):
        assert resolve_capture_source("2") == 2
        assert resolve_capture_source("C:/kareler/test.jpg") == "C:/kareler/test.jpg"

    def test_relative_path_is_resolved_against_backend_root(self):
        resolved = Path(resolve_capture_source("test_images/x.png"))
        assert resolved.is_absolute()
        assert resolved.parts[-2:] == ("test_images", "x.png")

    def test_missing_file_source_reports_unavailable(self):
        source = create_frame_source({"source": "opencv", "device_index": "yok.jpg"})
        with pytest.raises(HardwareUnavailableError):
            source.open()
