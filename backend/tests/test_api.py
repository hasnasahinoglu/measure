"""HTTP uçları — ölçüm, reçete, ayarlar, kalibrasyon, tanı."""

from __future__ import annotations

import json

import pytest

from tests.conftest import disk_frame, make_config, rect_frame


class TestHealth:
    def test_health_reports_recipe_count(self, client):
        body = client.get("/api/health").json()
        assert body["status"] == "ok"
        assert body["recipe_count"] >= 3


class TestMeasure:
    def test_measure_returns_median_values_photo_and_steps(self, client, fake_camera):
        fake_camera(disk_frame(diameter_px=400))
        response = client.post("/api/measure", json={"recipe": "round_disk"})
        assert response.status_code == 200
        body = response.json()

        assert body["recipe"]["name"] == "round_disk"
        assert body["unit"] == "mm"
        assert body["photo_base64"]
        assert body["quality"]["frames_captured"] == 3
        assert body["quality"]["frames_valid"] == 3
        assert body["quality"]["aggregation"] == "median"

        (measurement,) = body["measurements"]
        assert measurement["id"] == "outer_diameter"
        assert measurement["value"] == pytest.approx(20.0, rel=0.03)

        assert len(body["steps"]) >= 4
        assert body["steps"][-1]["name"] == "Olcum sonucu"
        assert all(step["image_base64"] for step in body["steps"])
        assert all("time_ms" in step for step in body["steps"])

    def test_measure_uses_active_recipe_when_none_given(self, client, fake_camera, write_config):
        config = make_config()
        config["measurement"]["active_recipe"] = "rect_plate"
        write_config(config)
        fake_camera(rect_frame(width_px=200, height_px=340))

        body = client.post("/api/measure").json()
        assert body["recipe"]["name"] == "rect_plate"
        assert {item["id"] for item in body["measurements"]} == {"width", "height"}

    def test_steps_can_be_disabled(self, client, fake_camera):
        fake_camera(disk_frame())
        body = client.post("/api/measure", json={"include_steps": False}).json()
        assert body["steps"] == []

    def test_step_previews_are_downscaled(self, client, fake_camera, write_config):
        config = make_config()
        config["measurement"]["step_preview_width_px"] = 240
        write_config(config)
        fake_camera(disk_frame(size=800))

        import base64

        import cv2
        import numpy as np

        body = client.post("/api/measure").json()
        raw = base64.b64decode(body["steps"][0]["image_base64"])
        image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
        assert image.shape[1] == 240

    def test_missing_scale_is_reported(self, client, fake_camera, write_config):
        config = make_config()
        config["scale"]["pixel_to_mm"] = None
        write_config(config)
        fake_camera(disk_frame())

        response = client.post("/api/measure")
        assert response.status_code == 400
        assert response.json()["code"] == "SCALE_NOT_SET"

    def test_unknown_recipe_returns_404(self, client, fake_camera):
        fake_camera(disk_frame())
        response = client.post("/api/measure", json={"recipe": "olmayan"})
        assert response.status_code == 404
        assert response.json()["code"] == "RECIPE_NOT_FOUND"

    def test_no_object_returns_404(self, client, fake_camera):
        import numpy as np

        fake_camera(np.zeros((800, 800, 3), dtype=np.uint8))
        response = client.post("/api/measure")
        assert response.status_code == 404
        assert response.json()["code"] == "NO_OBJECT_DETECTED"

    def test_camera_without_frames_returns_503(self, client, fake_camera):
        fake_camera(disk_frame(), count=0)
        response = client.post("/api/measure")
        assert response.status_code == 503
        assert response.json()["code"] == "CAMERA_NOT_AVAILABLE"

    def test_insufficient_valid_frames_returns_422(
        self, client, fake_camera, write_config, monkeypatch
    ):
        config = make_config()
        config["measurement"]["min_valid_frames"] = 3
        write_config(config)

        # İlk kare ölçülebilir, sonrakiler boş → 1 geçerli kare, 3 gerekiyor.
        import numpy as np

        from app.services.camera_service import camera_service

        frames = [disk_frame(), np.zeros((800, 800, 3), np.uint8), np.zeros((800, 800, 3), np.uint8)]
        monkeypatch.setattr(camera_service, "capture_burst", lambda count, interval: frames)

        response = client.post("/api/measure")
        assert response.status_code == 422
        assert response.json()["code"] == "INSUFFICIENT_VALID_FRAMES"


class TestManualMeasurement:
    def test_distance_uses_configured_scale(self, client):
        body = client.post(
            "/api/measurement/manual",
            json={"point_a_px": [0, 0], "point_b_px": [300, 400]},
        ).json()
        assert body["distance_px"] == pytest.approx(500.0)
        assert body["distance_value"] == pytest.approx(25.0)  # 500 px * 0.05 mm/px
        assert body["unit"] == "mm"

    def test_without_scale_returns_400(self, client, write_config):
        config = make_config()
        config["scale"]["pixel_to_mm"] = None
        write_config(config)
        response = client.post(
            "/api/measurement/manual",
            json={"point_a_px": [0, 0], "point_b_px": [10, 0]},
        )
        assert response.status_code == 400
        assert response.json()["code"] == "SCALE_NOT_SET"


class TestRecipesApi:
    def test_list_contains_registered_modules(self, client):
        body = client.get("/api/recipes").json()
        names = {item["name"] for item in body["recipes"]}
        assert {"round_disk", "stepped_ring", "rect_plate"} <= names
        assert body["active_recipe"] in names

    def test_activate_persists_selection(self, client, config_path):
        body = client.post("/api/recipes/stepped_ring/activate").json()
        assert body["active_recipe"] == "stepped_ring"
        saved = json.loads(config_path.read_text(encoding="utf-8"))
        assert saved["measurement"]["active_recipe"] == "stepped_ring"

    def test_activate_unknown_returns_404(self, client):
        response = client.post("/api/recipes/olmayan/activate")
        assert response.status_code == 404
        assert response.json()["code"] == "RECIPE_NOT_FOUND"

    def test_no_crud_endpoints_exist(self, client):
        # Reçeteler kod modülüdür: oluşturma/silme uçları olmamalı.
        assert client.post("/api/recipes", json={"name": "x"}).status_code in (404, 405)
        assert client.delete("/api/recipes/round_disk").status_code in (404, 405)


class TestCalibrationApi:
    def test_status_reflects_config(self, client):
        body = client.get("/api/calibration/status").json()
        assert body["is_set"] is True
        assert body["pixel_to_mm"] == pytest.approx(0.05)
        assert body["source"] == "manual"

    def test_manual_scale_entry_is_saved(self, client, config_path):
        body = client.post(
            "/api/calibration/scale",
            json={"pixel_to_mm": 0.0125, "camera_height_mm": 480.0},
        ).json()
        assert body["pixel_to_mm"] == pytest.approx(0.0125)
        assert body["camera_height_mm"] == pytest.approx(480.0)
        assert body["updated_at"]

        saved = json.loads(config_path.read_text(encoding="utf-8"))
        assert saved["scale"]["pixel_to_mm"] == pytest.approx(0.0125)

    def test_non_positive_scale_is_rejected(self, client):
        response = client.post("/api/calibration/scale", json={"pixel_to_mm": 0})
        assert response.status_code == 422

    def test_kinematic_endpoint_is_declared_but_not_implemented(self, client):
        response = client.post("/api/calibration/kinematic")
        assert response.status_code == 501
        assert response.json()["code"] == "NOT_IMPLEMENTED"

    def test_old_reference_object_endpoints_are_gone(self, client):
        assert client.post("/api/calibration/capture").status_code == 404
        assert client.post("/api/calibration/auto-fit").status_code == 404
        assert client.post("/api/calibration/set", json={}).status_code == 404


class TestSettingsApi:
    def test_get_returns_all_sections(self, client):
        body = client.get("/api/settings").json()
        assert set(body) == {
            "server",
            "camera",
            "scale",
            "robot",
            "laser",
            "measurement",
            "manual_measure",
            "settings",
        }
        assert "cv_pipeline" not in body

    def test_put_updates_unit_and_measurement(self, client, config_path):
        response = client.put(
            "/api/settings",
            json={"settings": {"unit": "cm"}, "measurement": {"frame_count": 5}},
        )
        assert response.status_code == 200
        saved = json.loads(config_path.read_text(encoding="utf-8"))
        assert saved["settings"]["unit"] == "cm"
        assert saved["measurement"]["frame_count"] == 5

    def test_camera_change_triggers_background_restart(self, client, monkeypatch):
        from app.services.camera_service import camera_service

        calls: list[bool] = []
        monkeypatch.setattr(camera_service, "restart_async", lambda: calls.append(True) or True)
        body = client.put("/api/settings", json={"camera": {"requested_fps": 10}}).json()
        assert body["camera_restarting"] is True
        assert calls

    def test_scale_cannot_be_written_through_settings(self, client, config_path):
        client.put("/api/settings", json={"scale": {"pixel_to_mm": 9.9}})
        saved = json.loads(config_path.read_text(encoding="utf-8"))
        assert saved["scale"]["pixel_to_mm"] == pytest.approx(0.05)

    def test_invalid_value_is_rejected(self, client):
        response = client.put("/api/settings", json={"measurement": {"frame_count": 0}})
        assert response.status_code == 422
        assert response.json()["code"] == "SETTINGS_VALIDATION_ERROR"

    def test_unknown_section_is_rejected(self, client):
        response = client.put("/api/settings", json={"cv_pipeline": {"blur": 3}})
        assert response.status_code == 422


class TestDiagnostics:
    def test_reports_every_subsystem(self, client):
        body = client.get("/api/diagnostics").json()
        assert set(body) >= {
            "timestamp",
            "camera",
            "scale",
            "robot",
            "laser",
            "recipes",
            "measurement",
            "manual_measure",
        }
        assert body["robot"]["enabled"] is False
        assert body["laser"]["enabled"] is False
        assert body["scale"]["is_set"] is True
        assert body["recipes"]["active_recipe"]
