"""Reçete (Recipe) CRUD + aktifleştirme — docs/03-API_SPEC.md §6.

pixels_per_mm KASITLI OLARAK reçetenin bir parçasıdır (optik perspektif
hatası) — aktivasyon sonrası canlı config'e doğrudan yazılmalı, operatörden
yeniden kalibrasyon istenmemeli.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.config_loader import load_config, save_config  # noqa: E402
from app.main import app  # noqa: E402
from app.recipes_loader import load_recipes, save_recipes  # noqa: E402


@pytest.fixture()
def client():
    original_config = load_config()
    original_recipes = load_recipes()
    # Testler mutlak durumlar (örn. "recipes == []") varsayar; gerçek
    # kullanımda recipes.json'da operatörün kaydettiği reçeteler olabilir —
    # test yalıtımı için boş bir başlangıç durumuna sıfırlanır, sonunda
    # orijinal içerik geri yüklenir.
    save_recipes({"active_recipe_name": None, "recipes": []})
    with TestClient(app) as c:
        yield c
    save_config(original_config)
    save_recipes(original_recipes)


def _recipe_payload(name: str, pixels_per_mm: float = 12.5) -> dict:
    cv_pipeline = load_config()["cv_pipeline"]
    return {
        "name": name,
        "reference_object": "1 TL",
        "reference_real_diameter_mm": 23.25,
        "pixels_per_mm": pixels_per_mm,
        "cv_pipeline": cv_pipeline,
    }


def test_create_list_and_duplicate_recipe(client):
    res = client.post("/api/recipes", json=_recipe_payload("buyuk_disk"))
    assert res.status_code == 200
    body = res.json()
    assert body["active_recipe_name"] is None
    assert any(r["name"] == "buyuk_disk" for r in body["recipes"])

    res = client.post("/api/recipes", json=_recipe_payload("buyuk_disk"))
    assert res.status_code == 409
    assert res.json()["code"] == "RECIPE_ALREADY_EXISTS"

    res = client.get("/api/recipes")
    assert res.status_code == 200
    assert len(res.json()["recipes"]) == 1


def test_activate_recipe_applies_pixels_per_mm_without_recalibration(client):
    client.post("/api/recipes", json=_recipe_payload("kucuk_pul", pixels_per_mm=42.0))

    res = client.post("/api/recipes/kucuk_pul/activate")
    assert res.status_code == 200
    body = res.json()
    assert body["active_recipe_name"] == "kucuk_pul"
    assert body["config"]["calibration"]["pixels_per_mm"] == 42.0
    assert body["config"]["calibration"]["reference_object"] == "1 TL"

    # Canlı config gerçekten güncellendi mi (operatörden yeniden kalibrasyon istenmeden).
    live = load_config()
    assert live["calibration"]["pixels_per_mm"] == 42.0

    res = client.get("/api/recipes")
    assert res.json()["active_recipe_name"] == "kucuk_pul"


def test_overwrite_and_delete_recipe(client):
    client.post("/api/recipes", json=_recipe_payload("orta_boy", pixels_per_mm=10.0))

    updated = _recipe_payload("orta_boy", pixels_per_mm=20.0)
    del updated["name"]
    res = client.put("/api/recipes/orta_boy", json=updated)
    assert res.status_code == 200
    recipe = next(r for r in res.json()["recipes"] if r["name"] == "orta_boy")
    assert recipe["pixels_per_mm"] == 20.0

    res = client.delete("/api/recipes/orta_boy")
    assert res.status_code == 200
    assert res.json()["recipes"] == []


def test_activate_missing_recipe_returns_404(client):
    res = client.post("/api/recipes/does_not_exist/activate")
    assert res.status_code == 404
    assert res.json()["code"] == "RECIPE_NOT_FOUND"


def test_delete_missing_recipe_returns_404(client):
    res = client.delete("/api/recipes/does_not_exist")
    assert res.status_code == 404
    assert res.json()["code"] == "RECIPE_NOT_FOUND"


def test_put_missing_recipe_returns_404(client):
    res = client.put("/api/recipes/does_not_exist", json=_recipe_payload("ignored"))
    assert res.status_code == 404
    assert res.json()["code"] == "RECIPE_NOT_FOUND"
