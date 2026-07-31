"""GET /api/diagnostics — M9 gözlemlenebilirlik."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.main import app  # noqa: E402


def test_diagnostics_shape():
    with TestClient(app) as client:
        res = client.get("/api/diagnostics")
    assert res.status_code == 200
    data = res.json()
    assert "timestamp" in data
    assert "camera" in data
    assert "is_available" in data["camera"]
    assert "device_index" in data["camera"]
    assert "capture_backend" in data["camera"]
    assert "resolution" in data["camera"]
    assert "fps" in data["camera"]
    assert "calibration" in data
    assert "pixels_per_mm" in data["calibration"]
    assert "cv_pipeline" in data
    assert "invert_binary" in data["cv_pipeline"]
    assert "circularity_threshold" in data["cv_pipeline"]
    assert "photo_mode" in data
    assert "effective_frame_count" in data["photo_mode"]
    assert "manual_measure" in data
    assert "websocket" in data
    assert data["websocket"]["measurements_active_connections"] >= 0


def test_error_messages_are_actionable():
    from app import error_messages as errmsg

    assert "Referans Ayarla" in errmsg.CALIBRATION_NOT_SET
    assert "Kamera" in errmsg.CAMERA_NOT_AVAILABLE
    assert "invert_binary" in errmsg.NO_OBJECT_DETECTED
    assert "{valid}" in errmsg.INSUFFICIENT_VALID_FRAMES
