"""
recipes.json okuma/yazma — docs/02-ARCHITECTURE.md, docs/03-API_SPEC.md §6.

Bu dosya bir "veritabanı" DEĞİLDİR (AGENTS.md); config.json'un aksine
sistemin TEK bir çalışma durumunu değil, isimlendirilmiş cisim/reçete
ön ayarlarının bir listesini tutar. Yazma atomiktir (config_loader.py ile
aynı desen): önce .tmp, sonra os.replace.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parent.parent
RECIPES_PATH = BACKEND_ROOT / "recipes.json"
RECIPES_TMP_PATH = BACKEND_ROOT / "recipes.json.tmp"

_DEFAULT: dict[str, Any] = {"active_recipe_name": None, "recipes": []}

_lock = threading.RLock()


def load_recipes() -> dict[str, Any]:
    with _lock:
        if not RECIPES_PATH.exists():
            return dict(_DEFAULT)
        with RECIPES_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        data.setdefault("active_recipe_name", None)
        data.setdefault("recipes", [])
        return data


def save_recipes(data: dict[str, Any]) -> None:
    """Atomik yazım: tmp → fsync → os.replace."""
    with _lock:
        payload = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        with RECIPES_TMP_PATH.open("w", encoding="utf-8") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(RECIPES_TMP_PATH, RECIPES_PATH)
