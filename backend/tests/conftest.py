"""Ortak test altyapısı.

İki temel izolasyon:

- **Config**: her test kendi geçici `config.json`'ı ile çalışır; depodaki gerçek
  dosya asla değişmez.
- **Donanım**: kamera/robot/lazer açılmaz; kareler sentetik üretilir. Testler
  gerçek Basler/FR3 olmadan da geçer.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import config_loader  # noqa: E402
from app.config_defaults import get_default_config  # noqa: E402
from app.main import app  # noqa: E402
from app.services.camera_service import camera_service  # noqa: E402

TEST_MM_PER_PX = 0.05


def make_config(**overrides: Any) -> dict[str, Any]:
    """Testler için kamerasız, ölçeği tanımlı config."""
    config = get_default_config()
    config["camera"]["source"] = "opencv"
    config["camera"]["capture_width"] = 800
    config["camera"]["capture_height"] = 800
    config["camera"]["viewfinder_width"] = 400
    config["camera"]["viewfinder_height"] = 400
    config["scale"]["pixel_to_mm"] = TEST_MM_PER_PX
    config["measurement"]["frame_count"] = 3
    config["measurement"]["frame_interval_ms"] = 0
    config["measurement"]["min_valid_frames"] = 2
    config["settings"]["unit"] = "mm"
    for section, values in overrides.items():
        config.setdefault(section, {}).update(values)
    return config


@pytest.fixture
def config_path(tmp_path, monkeypatch) -> Path:
    """Geçici config.json — `load_config`/`save_config` buraya yönlendirilir."""
    path = tmp_path / "config.json"
    path.write_text(json.dumps(make_config(), indent=2), encoding="utf-8")
    monkeypatch.setattr(config_loader, "CONFIG_PATH", path)
    monkeypatch.setattr(config_loader, "CONFIG_TMP_PATH", tmp_path / "config.json.tmp")
    return path


@pytest.fixture
def write_config(config_path):
    """Test içinden config'i toptan değiştirmek için yardımcı."""

    def _write(config: dict[str, Any]) -> None:
        config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    return _write


@pytest.fixture
def client(config_path) -> TestClient:
    """Lifespan çalıştırmayan istemci — kamera/robot açılmaz."""
    return TestClient(app)


# --------------------------------------------------------------------------- #
# Sentetik kareler
# --------------------------------------------------------------------------- #
def disk_frame(diameter_px: int = 400, size: int = 800) -> np.ndarray:
    """Koyu zemin üzerinde açık renkli dolu daire."""
    frame = np.zeros((size, size, 3), dtype=np.uint8)
    cv2.circle(frame, (size // 2, size // 2), diameter_px // 2, (235, 235, 235), -1)
    return frame


def ring_frame(
    outer_diameter_px: int = 500, inner_diameter_px: int = 200, size: int = 800
) -> np.ndarray:
    """Ortasında delik olan halka."""
    frame = np.zeros((size, size, 3), dtype=np.uint8)
    center = (size // 2, size // 2)
    cv2.circle(frame, center, outer_diameter_px // 2, (235, 235, 235), -1)
    cv2.circle(frame, center, inner_diameter_px // 2, (0, 0, 0), -1)
    return frame


def rect_frame(width_px: int = 200, height_px: int = 340, size: int = 800) -> np.ndarray:
    """Eksenlere hizalı dikdörtgen plaka."""
    frame = np.zeros((size, size, 3), dtype=np.uint8)
    cx, cy = size // 2, size // 2
    top_left = (cx - width_px // 2, cy - height_px // 2)
    bottom_right = (cx + width_px // 2, cy + height_px // 2)
    cv2.rectangle(frame, top_left, bottom_right, (235, 235, 235), -1)
    return frame


def disk3_frame(
    disk_diameter_px: int = 700,
    chamfer_size_px: tuple[int, int] = (260, 360),
    pocket_size_px: tuple[int, int] = (220, 320),
    size: int = 900,
    center_offset_px: tuple[int, int] = (0, 0),
) -> np.ndarray:
    """Disk 3 taklidi: parlak disk + orta gri pah bandı + koyu cep.

    Gri seviyeler `recipes/disk3/edges.py` eşiklerine göre seçilmiştir: disk
    parlak eşiğin (150) üstünde, pah iki eşiğin arasında, cep koyu eşiğin (45)
    altındadır.
    """
    frame = np.zeros((size, size, 3), dtype=np.uint8)
    cx = size // 2 + center_offset_px[0]
    cy = size // 2 + center_offset_px[1]
    cv2.circle(frame, (cx, cy), disk_diameter_px // 2, (210, 210, 210), -1)
    for (width, height), color in (
        (chamfer_size_px, (120, 120, 120)),
        (pocket_size_px, (20, 20, 20)),
    ):
        cv2.rectangle(
            frame,
            (cx - width // 2, cy - height // 2),
            (cx + width // 2, cy + height // 2),
            color,
            -1,
        )
    return frame


@pytest.fixture
def fake_camera(monkeypatch):
    """`camera_service`'i sentetik kare üretecek şekilde değiştirir."""

    def _install(frame: np.ndarray, *, available: bool = True, count: int | None = None):
        monkeypatch.setattr(camera_service, "is_available", lambda: available)
        monkeypatch.setattr(
            camera_service,
            "capture_burst",
            lambda frames, interval_ms: [
                frame.copy() for _ in range(frames if count is None else count)
            ],
        )
        monkeypatch.setattr(camera_service, "get_latest_frame", lambda: frame.copy())
        return camera_service

    return _install
