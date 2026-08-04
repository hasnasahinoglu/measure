"""Settings GET/PUT — docs/03-API_SPEC.md §3 (M7)."""

from __future__ import annotations

import sys
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.config_loader import load_config, save_config  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    original = load_config()
    with TestClient(app) as c:
        yield c
    save_config(original)


def test_get_settings_returns_all_sections(client):
    res = client.get("/api/settings")
    assert res.status_code == 200
    data = res.json()
    for key in (
        "server",
        "camera",
        "calibration",
        "cv_pipeline",
        "measurement",
        "manual_measure",
        "settings",
        "pipeline_debug",
    ):
        assert key in data


def test_put_settings_happy_path(client):
    res = client.put(
        "/api/settings",
        json={"settings": {"unit": "cm"}},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["config"]["settings"]["unit"] == "cm"
    assert "restart_required" in body


def test_put_settings_validation_error(client):
    res = client.put(
        "/api/settings",
        json={"cv_pipeline": {"circularity_threshold": 1.5}},
    )
    assert res.status_code == 422
    data = res.json()
    assert data.get("error") is True
    assert data.get("code") == "SETTINGS_VALIDATION_ERROR"
