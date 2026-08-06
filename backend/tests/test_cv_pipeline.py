"""
CV pipeline birim testleri — sentetik görüntüler.
docs/06-TASKS.md Milestone 3 (+ iç/dış eşleşme, sınır filtre)
"""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.config_loader import load_config, save_config  # noqa: E402
from app.services import cv_pipeline  # noqa: E402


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
def ensure_cv_config():
    config = load_config()
    original = config.get("cv_pipeline")
    config["cv_pipeline"] = _default_cv_cfg()
    save_config(config)
    yield
    config = load_config()
    if original is None:
        config.pop("cv_pipeline", None)
    else:
        config["cv_pipeline"] = original
    save_config(config)


def _blank(w: int = 640, h: int = 480) -> np.ndarray:
    return np.zeros((h, w, 3), dtype=np.uint8)


def test_circle_diameter_mm(ensure_cv_config):
    frame = _blank()
    center = (320, 240)
    radius = 100
    cv2.circle(frame, center, radius, (255, 255, 255), -1)

    pixels_per_mm = 10.0
    measurements = cv_pipeline.process_frame(frame, pixels_per_mm, "mm")

    circles = [m for m in measurements if m["contour_type"] == "circle"]
    assert len(circles) >= 1
    outer = next(m for m in circles if m["id"] == "outer")
    assert abs(outer["diameter_px"] - 200.0) < 4.0
    assert abs(outer["diameter_value"] - 20.0) < 0.5
    assert abs(outer["center_px"][0] - 320) < 3
    assert abs(outer["center_px"][1] - 240) < 3


def test_rectangle_perpendicular_dimensions(ensure_cv_config):
    frame = _blank()
    x1, y1, x2, y2 = 220, 190, 420, 290
    cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 255, 255), -1)

    pixels_per_mm = 10.0
    measurements = cv_pipeline.process_frame(frame, pixels_per_mm, "mm")

    lines = [m for m in measurements if m["contour_type"] == "line"]
    # DÜZELTME 2 — minAreaRect zorlaması: her düz-kenarlı şekil için TAM
    # OLARAK 2 ölçüm (En, Boy) üretilmeli; çapak/gürültü fazladan çizgi
    # üretmemeli.
    assert len(lines) == 2
    lengths = sorted(m["length_px"] for m in lines)
    assert any(abs(L - 100.0) < 8.0 for L in lengths)
    assert any(abs(L - 200.0) < 8.0 for L in lengths)


def test_rectangle_with_burr_still_yields_two_lines(ensure_cv_config):
    """DÜZELTME 2 — kenarındaki ufak çapak fazladan çizgi üretmemeli."""
    frame = _blank()
    x1, y1, x2, y2 = 220, 190, 420, 290
    cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 255, 255), -1)
    # Üst kenara küçük bir "çapak" (burr) ekle — approxPolyDP'yi fazladan
    # köşe üretmeye kışkırtır, ama minAreaRect buna dayanıklı olmalı.
    cv2.rectangle(frame, (300, 185), (310, 191), (255, 255, 255), -1)

    measurements = cv_pipeline.process_frame(frame, 10.0, "mm")
    lines = [m for m in measurements if m["contour_type"] == "line"]
    assert len(lines) == 2


def test_min_area_rect_lines_span_full_extent_through_center():
    """Çizilen iki eksen, sanal minAreaRect kutusunun merkezinden geçip
    uçtan uca uzanmalı (boşlukta yarım kalmamalı)."""
    contour = np.array(
        [[[220, 190]], [[420, 190]], [[420, 290]], [[220, 290]]], dtype=np.int32
    )
    results = cv_pipeline.measure_min_area_rect(contour, "outer", 10.0, "mm")
    assert len(results) == 2
    lengths = sorted(r["length_px"] for r in results)
    assert abs(lengths[0] - 100.0) < 1.0
    assert abs(lengths[1] - 200.0) < 1.0
    for r in results:
        p1 = np.array(r["from_px"])
        p2 = np.array(r["to_px"])
        mid = (p1 + p2) / 2.0
        # Her iki eksen de dikdörtgenin merkezine (320, 240) çok yakın olmalı.
        assert abs(mid[0] - 320.0) < 1.0
        assert abs(mid[1] - 240.0) < 1.0


def test_concentric_washer_inner_outer_match(ensure_cv_config):
    """İki eş merkezli daire (rondela): RETR_CCOMP iç/dış eşleşmesi."""
    frame = _blank()
    center = (320, 240)
    outer_r, inner_r = 120, 60
    cv2.circle(frame, center, outer_r, (255, 255, 255), -1)
    cv2.circle(frame, center, inner_r, (0, 0, 0), -1)

    measurements = cv_pipeline.process_frame(frame, 10.0, "mm")
    circles = {m["id"]: m for m in measurements if m["contour_type"] == "circle"}
    assert "outer" in circles
    assert "inner" in circles

    assert abs(circles["outer"]["diameter_px"] - outer_r * 2) < 6.0
    assert abs(circles["inner"]["diameter_px"] - inner_r * 2) < 6.0
    assert abs(circles["outer"]["center_px"][0] - center[0]) < 4
    assert abs(circles["outer"]["center_px"][1] - center[1]) < 4
    assert abs(circles["inner"]["center_px"][0] - center[0]) < 4
    assert abs(circles["inner"]["center_px"][1] - center[1]) < 4


def test_border_contour_excluded(ensure_cv_config):
    frame = _blank()
    # Kenara yapışık büyük beyaz blok — border filtresiyle elenmeli
    cv2.rectangle(frame, (0, 0), (200, 480), (255, 255, 255), -1)
    with pytest.raises(cv_pipeline.NoObjectDetectedError):
        cv_pipeline.process_frame(frame, 10.0, "mm")


def test_calibration_not_set(ensure_cv_config):
    frame = _blank()
    cv2.circle(frame, (320, 240), 50, (255, 255, 255), -1)
    with pytest.raises(cv_pipeline.CalibrationNotSetError):
        cv_pipeline.process_frame(frame, None, "mm")


def test_no_object(ensure_cv_config):
    frame = _blank()
    with pytest.raises(cv_pipeline.NoObjectDetectedError):
        cv_pipeline.process_frame(frame, 10.0, "mm")


def test_unit_conversion_cm(ensure_cv_config):
    frame = _blank()
    cv2.circle(frame, (320, 240), 100, (255, 255, 255), -1)
    measurements = cv_pipeline.process_frame(frame, 10.0, "cm")
    outer = next(m for m in measurements if m["id"] == "outer")
    assert abs(outer["diameter_value"] - 2.0) < 0.1


def test_label_placements_do_not_overlap():
    """ADIM 1 — iki çok yakın ölçüm etiketi birbirinin üzerine binmemeli."""
    measurements = [
        {
            "id": "outer",
            "contour_type": "circle",
            "center_px": [300.0, 240.0],
            "diameter_px": 60.0,
            "diameter_value": 6.0,
        },
        {
            "id": "inner",
            "contour_type": "circle",
            "center_px": [310.0, 240.0],
            "diameter_px": 50.0,
            "diameter_value": 5.0,
        },
        {
            "id": "edge_top",
            "contour_type": "line",
            "from_px": [280.0, 210.0],
            "to_px": [340.0, 210.0],
            "length_px": 60.0,
            "length_value": 6.0,
        },
    ]
    plans = cv_pipeline.plan_label_placements(measurements, "mm", (480, 640))
    assert len(plans) == 3

    def _overlaps(a, b) -> bool:
        ax, ay, aw, ah = a
        bx, by, bw, bh = b
        return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)

    boxes = [p["box"] for p in plans]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            assert not _overlaps(boxes[i], boxes[j])


def test_label_text_falls_back_to_px_when_uncalibrated():
    m = {"id": "outer", "contour_type": "circle", "diameter_px": 123.0, "diameter_value": None}
    assert cv_pipeline._label_text(m, "mm") == "D 123px"


def test_build_waterfall_detected(ensure_cv_config):
    frame = _blank()
    cv2.circle(frame, (320, 240), 100, (255, 255, 255), -1)
    cfg = _default_cv_cfg()
    result = cv_pipeline.build_waterfall(frame, cfg, pixels_per_mm=10.0, unit="mm")
    assert result["detected"] is True
    assert len(result["steps"]) >= 5
    for step in result["steps"]:
        assert step["image"].ndim == 3  # her adım _to_bgr ile 3 kanala normalize edilir
        assert step["time_ms"] >= 0.0
    outer = next(m for m in result["measurements"] if m["id"] == "outer")
    assert abs(outer["diameter_value"] - 20.0) < 0.5


def test_build_waterfall_uncalibrated_shows_px(ensure_cv_config):
    frame = _blank()
    cv2.circle(frame, (320, 240), 100, (255, 255, 255), -1)
    cfg = _default_cv_cfg()
    result = cv_pipeline.build_waterfall(frame, cfg, pixels_per_mm=None, unit="mm")
    assert result["detected"] is True
    outer = next(m for m in result["measurements"] if m["id"] == "outer")
    assert outer["diameter_value"] is None


def test_build_waterfall_no_object_returns_partial_steps(ensure_cv_config):
    frame = _blank()
    cfg = _default_cv_cfg()
    result = cv_pipeline.build_waterfall(frame, cfg, pixels_per_mm=10.0, unit="mm")
    assert result["detected"] is False
    assert result["measurements"] == []
    assert len(result["steps"]) >= 1


def test_preprocess_skips_morphology_when_disabled(ensure_cv_config):
    """use_morphology=False → apply_morphology hiç çağrılmamalı (bypass)."""
    frame = _blank()
    cv2.circle(frame, (320, 240), 100, (255, 255, 255), -1)

    cfg_on = _default_cv_cfg(use_morphology=True)
    cfg_off = _default_cv_cfg(use_morphology=False)

    binary_on = cv_pipeline.preprocess(frame, cfg_on)
    binary_off = cv_pipeline.preprocess(frame, cfg_off)

    # Her iki durumda da nesne hâlâ algılanabilir olmalı (basit sentetik
    # görüntüde morfoloji şart değil); iki çıktı bağımsız hesaplanabilmeli.
    assert binary_on.shape == binary_off.shape
    objects_on = cv_pipeline.find_objects(binary_on, cfg_on)
    objects_off = cv_pipeline.find_objects(binary_off, cfg_off)
    assert len(objects_on) >= 1
    assert len(objects_off) >= 1


def test_build_waterfall_omits_morphology_steps_when_disabled(ensure_cv_config):
    frame = _blank()
    cv2.circle(frame, (320, 240), 100, (255, 255, 255), -1)

    cfg_on = _default_cv_cfg(use_morphology=True)
    cfg_off = _default_cv_cfg(use_morphology=False)

    result_on = cv_pipeline.build_waterfall(frame, cfg_on, pixels_per_mm=10.0, unit="mm")
    result_off = cv_pipeline.build_waterfall(frame, cfg_off, pixels_per_mm=10.0, unit="mm")

    names_on = [s["step"] for s in result_on["steps"]]
    names_off = [s["step"] for s in result_off["steps"]]
    assert any("Morfoloji" in n for n in names_on)
    assert not any("Morfoloji" in n for n in names_off)
    # Morfoloji devre dışıyken de nesne hâlâ bulunmalı (bypass, hata değil).
    assert result_off["detected"] is True


def test_annotate_measurements_smoke():
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    measurements = [
        {
            "id": "outer",
            "contour_type": "circle",
            "center_px": [320.0, 240.0],
            "diameter_px": 100.0,
            "diameter_value": 10.0,
        }
    ]
    annotated = cv_pipeline.annotate_measurements(frame, measurements, "mm")
    assert annotated.shape == frame.shape
    assert annotated.sum() > 0
