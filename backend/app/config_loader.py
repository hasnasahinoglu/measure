"""
config.json okuma/yazma — docs/02-ARCHITECTURE.md §4, AGENTS.md Konfigürasyon Kuralı.

Yazma atomiktir: önce .tmp, sonra os.replace (yarıda kesilirse eski dosya bozulmaz).
"""

from __future__ import annotations

import json
import os
import threading
from copy import deepcopy
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = BACKEND_ROOT / "config.json"
CONFIG_TMP_PATH = BACKEND_ROOT / "config.json.tmp"

_lock = threading.RLock()


def load_config() -> dict[str, Any]:
    with _lock:
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)


def save_config(config: dict[str, Any]) -> None:
    """Atomik yazım: tmp → fsync → os.replace."""
    with _lock:
        payload = json.dumps(config, indent=2, ensure_ascii=False) + "\n"
        with CONFIG_TMP_PATH.open("w", encoding="utf-8") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(CONFIG_TMP_PATH, CONFIG_PATH)


def update_config_section(section: str, updates: dict[str, Any]) -> dict[str, Any]:
    """Belirtilen üst düzey bölümü kısmi günceller; güncel config'i döner."""
    with _lock:
        config = load_config()
        current = deepcopy(config.get(section, {}))
        current.update(updates)
        config[section] = current
        save_config(config)
        return config
