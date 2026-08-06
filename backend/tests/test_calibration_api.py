"""Kalibrasyon API — capture/set/status + auto-fit (docs/03-API_SPEC.md §2).

Kamera donanımı gerektirmeyen testler için `camera_service.is_available` /
`get_latest_frame` monkeypatch ile enjekte edilir (gerçek `cv2.VideoCapture`
açılmaz).
"""

from __future__ import annotations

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
from app.services.camera_service import camera_service  # noqa: E402


def _default_cv_cfg(**overrides):
    base = {
        "circularity_threshold": 0.85,
        "min_contour_area": 200,
        "max_contour_area": 0,
        "gaussian_blur_ksize": 5,
        "use_morphology": True,
        "morph_kernel_size": 5,
        "morph_close_iterations": 1,
        "threshold_method": "otsu",
        "adaptive_block_size": 11,
        "adaptive_c": 2,
        "use_canny": False,
        "canny_low": 50,
        "canny_high": 150,
        "invert_binary": False,
        "use_clahe": False,
        "clahe_clip_limit": 2.0,
        "clahe_tile_grid": 8,
        "exclude_border_contours": True,
        "border_margin_px": 5,
        "object_selection": "largest",
    }
    base.update(overrides)
    return base


@pytest.fixture()
def client():
    original_config = load_config()
    config = load_config()
    config["cv_pipeline"] = _default_cv_cfg()
    save_config(config)
    with TestClient(app) as c:
        yield c
    save_config(original_config)


def _synthetic_frame_with_circle() -> np.ndarray:
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    # Küçük bir gürültü konturu — "en büyük" seçimi doğrulanır.
    cv2.circle(frame, (100, 100), 20, (255, 255, 255), -1)
    cv2.circle(frame, (320, 240), 100, (255, 255, 255), -1)
    return frame


def test_auto_fit_without_camera_returns_503(client, monkeypatch):
    monkeypatch.setattr(camera_service, "is_available", lambda: False)
    res = client.post("/api/calibration/auto-fit")
    assert res.status_code == 503
    assert res.json()["code"] == "CAMERA_NOT_AVAILABLE"


def test_auto_fit_finds_largest_circle(client, monkeypatch):
    monkeypatch.setattr(camera_service, "is_available", lambda: True)
    monkeypatch.setattr(
        camera_service, "get_latest_frame", lambda: _synthetic_frame_with_circle()
    )

    res = client.post("/api/calibration/auto-fit")
    assert res.status_code == 200
    body = res.json()
    # En büyük kontur (r=100, merkez 320,240) seçilmeli — küçük gürültü değil.
    assert abs(body["cx"] - 320.0) < 3.0
    assert abs(body["cy"] - 240.0) < 3.0
    assert abs(body["r"] - 100.0) < 4.0


def test_auto_fit_no_object_returns_404(client, monkeypatch):
    monkeypatch.setattr(camera_service, "is_available", lambda: True)
    monkeypatch.setattr(
        camera_service,
        "get_latest_frame",
        lambda: np.zeros((480, 640, 3), dtype=np.uint8),
    )

    res = client.post("/api/calibration/auto-fit")
    assert res.status_code == 404
    assert res.json()["code"] == "NO_OBJECT_DETECTED"
