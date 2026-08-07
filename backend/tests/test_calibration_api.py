"""Kalibrasyon API — capture/set/status + auto-fit (docs/03-API_SPEC.md §2).

auto-fit: sabit Otsu + findContours + minEnclosingCircle; son capture karesi
üzerinde çalışır (calibration_capture_state). Kamera monkeypatch ile enjekte edilir.
"""

from __future__ import annotations

import base64
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.config_loader import load_config, save_config  # noqa: E402
from app.main import app  # noqa: E402
from app.services import calibration_capture_state  # noqa: E402
from app.services.camera_service import camera_service  # noqa: E402


@pytest.fixture()
def client():
    original_config = load_config()
    calibration_capture_state.clear_capture_frame()
    with TestClient(app) as c:
        yield c
    calibration_capture_state.clear_capture_frame()
    save_config(original_config)


def _synthetic_frame_bright_object_on_dark_bg() -> np.ndarray:
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.circle(frame, (100, 100), 20, (255, 255, 255), -1)
    cv2.circle(frame, (320, 240), 100, (255, 255, 255), -1)
    return frame


def _synthetic_frame_dark_object_on_bright_bg() -> np.ndarray:
    frame = np.full((480, 640, 3), 255, dtype=np.uint8)
    cv2.circle(frame, (320, 240), 100, (20, 20, 20), -1)
    return frame


def test_auto_fit_without_camera_and_no_capture_returns_503(client, monkeypatch):
    monkeypatch.setattr(camera_service, "is_available", lambda: False)
    calibration_capture_state.clear_capture_frame()
    res = client.post("/api/calibration/auto-fit")
    assert res.status_code == 503
    assert res.json()["code"] == "CAMERA_NOT_AVAILABLE"


def test_auto_fit_finds_largest_circle_bright_on_dark(client, monkeypatch):
    frame = _synthetic_frame_bright_object_on_dark_bg()
    monkeypatch.setattr(camera_service, "is_available", lambda: True)
    monkeypatch.setattr(camera_service, "get_latest_frame", lambda: frame)
    monkeypatch.setattr(
        camera_service,
        "encode_jpeg",
        lambda f, q: cv2.imencode(".jpg", f)[1].tobytes(),
    )

    # Capture önce — auto-fit AYNI kareyi kullanmalı
    cap = client.post("/api/calibration/capture")
    assert cap.status_code == 200

    res = client.post("/api/calibration/auto-fit")
    assert res.status_code == 200
    body = res.json()
    assert abs(body["cx"] - 320.0) < 3.0
    assert abs(body["cy"] - 240.0) < 3.0
    assert abs(body["r"] - 100.0) < 4.0
    assert body["raw_width"] == 640
    assert body["raw_height"] == 480


def test_auto_fit_finds_largest_circle_dark_on_bright(client, monkeypatch):
    frame = _synthetic_frame_dark_object_on_bright_bg()
    monkeypatch.setattr(camera_service, "is_available", lambda: True)
    monkeypatch.setattr(camera_service, "get_latest_frame", lambda: frame)

    calibration_capture_state.set_capture_frame(frame)
    res = client.post("/api/calibration/auto-fit")
    assert res.status_code == 200
    body = res.json()
    assert abs(body["cx"] - 320.0) < 3.0
    assert abs(body["cy"] - 240.0) < 3.0
    assert abs(body["r"] - 100.0) < 4.0


def test_auto_fit_uses_stored_capture_not_newer_camera_frame(client, monkeypatch):
    """Ekrandaki fotoğraf ile auto-fit karesi AYNI olmalı — kamera yeni kare verse bile."""
    captured = _synthetic_frame_bright_object_on_dark_bg()
    # Kamera artık boş kare döndürüyor (nesne yok) — ama auto-fit capture'ı kullanmalı
    empty = np.zeros((480, 640, 3), dtype=np.uint8)
    monkeypatch.setattr(camera_service, "is_available", lambda: True)
    monkeypatch.setattr(camera_service, "get_latest_frame", lambda: empty)

    calibration_capture_state.set_capture_frame(captured)
    res = client.post("/api/calibration/auto-fit")
    assert res.status_code == 200
    body = res.json()
    assert abs(body["cx"] - 320.0) < 3.0
    assert abs(body["r"] - 100.0) < 4.0


def test_auto_fit_no_object_returns_404(client, monkeypatch):
    monkeypatch.setattr(camera_service, "is_available", lambda: True)
    empty = np.zeros((480, 640, 3), dtype=np.uint8)
    calibration_capture_state.set_capture_frame(empty)

    res = client.post("/api/calibration/auto-fit")
    assert res.status_code == 404
    assert res.json()["code"] == "NO_OBJECT_DETECTED"


def test_auto_fit_ignores_active_recipe_cv_pipeline_settings(client, monkeypatch):
    config = load_config()
    config["cv_pipeline"]["invert_binary"] = True
    config["cv_pipeline"]["threshold_method"] = "adaptive"
    config["cv_pipeline"]["min_contour_area"] = 10_000_000
    save_config(config)

    frame = _synthetic_frame_bright_object_on_dark_bg()
    calibration_capture_state.set_capture_frame(frame)

    res = client.post("/api/calibration/auto-fit")
    assert res.status_code == 200
    body = res.json()
    assert abs(body["cx"] - 320.0) < 3.0
    assert abs(body["r"] - 100.0) < 4.0


def test_capture_stores_frame_and_returns_jpeg(client, monkeypatch):
    frame = _synthetic_frame_bright_object_on_dark_bg()
    monkeypatch.setattr(camera_service, "is_available", lambda: True)
    monkeypatch.setattr(camera_service, "get_latest_frame", lambda: frame)
    monkeypatch.setattr(
        camera_service,
        "encode_jpeg",
        lambda f, q: cv2.imencode(".jpg", f)[1].tobytes(),
    )

    res = client.post("/api/calibration/capture")
    assert res.status_code == 200
    body = res.json()
    assert body["width"] == 640
    assert body["height"] == 480
    raw = base64.b64decode(body["photo_base64"])
    assert raw[:2] == b"\xff\xd8"
    stored = calibration_capture_state.get_capture_frame()
    assert stored is not None
    assert stored.shape == frame.shape
