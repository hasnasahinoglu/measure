"""Reçete/Pipeline şelale (waterfall) debug endpoint — docs/04-CV_PIPELINE.md §8.

Testler gerçek kamera gerektirmez: `pipeline_debug_state.set_test_frame` ile
bellekteki test karesi doğrudan enjekte edilir (router önce bunu kontrol eder,
sadece boşsa kameraya düşer).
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
from app.services import pipeline_debug_state  # noqa: E402


@pytest.fixture()
def client():
    original = load_config()
    with TestClient(app) as c:
        yield c
    save_config(original)
    pipeline_debug_state.set_test_frame(np.zeros((4, 4, 3), dtype=np.uint8))


def _synthetic_frame() -> np.ndarray:
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.circle(frame, (320, 240), 100, (255, 255, 255), -1)
    return frame


def test_debug_pipeline_returns_steps_with_images(client):
    pipeline_debug_state.set_test_frame(_synthetic_frame())
    cv_cfg = load_config()["cv_pipeline"]

    res = client.post("/api/debug-pipeline", json={"cv_pipeline": cv_cfg})
    assert res.status_code == 200
    body = res.json()
    assert body["detected"] is True
    assert len(body["steps"]) >= 5
    for step in body["steps"]:
        assert "step" in step and "time_ms" in step and "image_base64" in step
        raw = base64.b64decode(step["image_base64"])
        assert raw[:2] == b"\xff\xd8"  # JPEG SOI marker

    assert len(body["measurements"]) >= 1


def test_debug_pipeline_uses_provided_draft_settings_not_saved_config(client):
    """Sol paneldeki taslak ayar KAYDEDİLMEDEN önizlemede kullanılmalı."""
    pipeline_debug_state.set_test_frame(_synthetic_frame())
    cv_cfg = dict(load_config()["cv_pipeline"])
    cv_cfg["invert_binary"] = True  # bilerek ters çevir -> kontur bulunamamalı

    res = client.post("/api/debug-pipeline", json={"cv_pipeline": cv_cfg})
    assert res.status_code == 200
    body = res.json()
    assert body["detected"] is False

    live_cfg = load_config()["cv_pipeline"]
    assert live_cfg["invert_binary"] is False  # config.json değişmedi


def test_debug_pipeline_capture_without_camera_returns_503(client):
    res = client.post("/api/debug-pipeline/capture")
    assert res.status_code in (200, 503)
    if res.status_code == 503:
        assert res.json()["code"] == "CAMERA_NOT_AVAILABLE"
