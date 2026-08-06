"""
CV Pipeline — docs/04-CV_PIPELINE.md

Tüm sayısal eşikler config.json → cv_pipeline bölümünden okunur
(AGENTS.md Konfigürasyon Kuralı).
"""

from __future__ import annotations

import logging
import math
import time
from typing import Any, Optional

import cv2
import numpy as np

from app.config_loader import load_config
from app.services.calibration_service import MM_PER_UNIT

logger = logging.getLogger(__name__)


class CalibrationNotSetError(Exception):
    """pixels_per_mm yok — CALIBRATION_NOT_SET."""


class NoObjectDetectedError(Exception):
    """Ölçülecek kontur bulunamadı — NO_OBJECT_DETECTED."""


def _pipeline_config() -> dict[str, Any]:
    return load_config()["cv_pipeline"]


def px_to_unit(length_px: float, pixels_per_mm: float, unit: str) -> float:
    """docs/04-CV_PIPELINE.md §5 — piksel → seçili birim."""
    if unit not in MM_PER_UNIT:
        raise ValueError("INVALID_UNIT")
    value_mm = length_px / pixels_per_mm
    return value_mm / MM_PER_UNIT[unit]


def to_grayscale(frame: np.ndarray) -> np.ndarray:
    """docs/04-CV_PIPELINE.md §1.1 — gri tonlama."""
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


def apply_clahe(gray: np.ndarray, cfg: dict[str, Any]) -> np.ndarray:
    """docs/04-CV_PIPELINE.md §1.2 — opsiyonel kontrast eşitleme (speküler parlama)."""
    if not cfg.get("use_clahe"):
        return gray
    clip = float(cfg.get("clahe_clip_limit", 2.0))
    tile = int(cfg.get("clahe_tile_grid", 8))
    clahe = cv2.createCLAHE(clipLimit=clip, tileGridSize=(tile, tile))
    return clahe.apply(gray)


def apply_blur(gray: np.ndarray, cfg: dict[str, Any]) -> np.ndarray:
    """docs/04-CV_PIPELINE.md §1.3 — gürültü azaltma."""
    k = int(cfg["gaussian_blur_ksize"])
    if k % 2 == 0:
        k += 1
    return cv2.GaussianBlur(gray, (k, k), 0)


def apply_threshold(blurred: np.ndarray, cfg: dict[str, Any]) -> np.ndarray:
    """docs/04-CV_PIPELINE.md §1.4 — Otsu veya Adaptive eşikleme (birbirini dışlar)."""
    method = str(cfg.get("threshold_method", "otsu")).lower()
    if method == "adaptive":
        block = int(cfg["adaptive_block_size"])
        if block % 2 == 0:
            block += 1
        return cv2.adaptiveThreshold(
            blurred,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            block,
            float(cfg["adaptive_c"]),
        )
    _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def apply_canny_overlay(
    blurred: np.ndarray, binary: np.ndarray, cfg: dict[str, Any]
) -> np.ndarray:
    """docs/04-CV_PIPELINE.md §1.4 — opsiyonel, eşiklemeye EK kenar tespiti (OR)."""
    if not cfg.get("use_canny"):
        return binary
    edges = cv2.Canny(blurred, float(cfg["canny_low"]), float(cfg["canny_high"]))
    return cv2.bitwise_or(binary, edges)


def apply_invert(binary: np.ndarray, cfg: dict[str, Any]) -> np.ndarray:
    """Zemin/nesne polaritesini ters çevir."""
    if not cfg.get("invert_binary"):
        return binary
    return cv2.bitwise_not(binary)


def apply_morphology(
    binary: np.ndarray, cfg: dict[str, Any]
) -> tuple[np.ndarray, np.ndarray]:
    """docs/04-CV_PIPELINE.md §1.5 — MORPH_CLOSE ardından MORPH_OPEN.

    Dönüş: (close sonrası, open sonrası) — waterfall'da her ikisi de ayrı gösterilir.
    """
    mk = int(cfg["morph_kernel_size"])
    if mk < 1:
        mk = 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (mk, mk))
    close_iters = max(1, int(cfg.get("morph_close_iterations", 1)))
    closed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=close_iters)
    opened = cv2.morphologyEx(closed, cv2.MORPH_OPEN, kernel)
    return closed, opened


def preprocess(frame: np.ndarray, cfg: Optional[dict[str, Any]] = None) -> np.ndarray:
    """docs/04-CV_PIPELINE.md §1 — gri, (opsiyonel CLAHE), blur, eşikleme, morfoloji.

    Granüler adım fonksiyonlarının (`to_grayscale`, `apply_blur`, …) sıralı
    kompozisyonudur — hem gerçek ölçüm hem de Reçete/Pipeline şelale önizlemesi
    (`build_waterfall`) aynı adımları kullanır, davranış birbirinden sapmaz.
    """
    cfg = cfg or _pipeline_config()
    gray = to_grayscale(frame)
    gray = apply_clahe(gray, cfg)
    blurred = apply_blur(gray, cfg)
    binary = apply_threshold(blurred, cfg)
    binary = apply_canny_overlay(blurred, binary, cfg)
    binary = apply_invert(binary, cfg)
    if cfg.get("use_morphology", True):
        _, binary = apply_morphology(binary, cfg)
    return binary


def touches_border(
    contour: np.ndarray, width: int, height: int, margin: int
) -> bool:
    """Kontur, görüntü kenarına margin içinde değiyor mu?"""
    pts = contour.reshape(-1, 2)
    if pts.size == 0:
        return True
    x = pts[:, 0]
    y = pts[:, 1]
    return bool(
        np.any(x <= margin)
        or np.any(y <= margin)
        or np.any(x >= width - 1 - margin)
        or np.any(y >= height - 1 - margin)
    )


def find_objects(
    binary: np.ndarray,
    cfg: dict[str, Any],
    reject_stats: Optional[dict[str, Any]] = None,
) -> list[tuple[np.ndarray, list[np.ndarray]]]:
    """docs/04-CV_PIPELINE.md §2 — RETR_CCOMP dış/iç eşleşmesi.

    Dönüş: [(outer, [inners...]), ...] — object_selection'a göre 1 veya tümü.
    reject_stats verilirse eleme sayaçları doldurulur (algoritma değişmez).
    """
    contours, hierarchy = cv2.findContours(
        binary, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE
    )
    stats = reject_stats if reject_stats is not None else {}
    stats.setdefault("raw_contour_count", 0)
    stats.setdefault("outer_raw", 0)
    stats.setdefault("rejected_min_area", 0)
    stats.setdefault("rejected_max_area", 0)
    stats.setdefault("rejected_border", 0)
    stats.setdefault("accepted_outers", 0)
    stats.setdefault("accepted_inners", 0)
    stats.setdefault("skipped_non_outer", 0)

    if not contours or hierarchy is None:
        stats["raw_contour_count"] = 0
        return []

    stats["raw_contour_count"] = len(contours)
    hierarchy = hierarchy[0]
    h, w = binary.shape[:2]
    min_area = float(cfg["min_contour_area"])
    max_area = float(cfg.get("max_contour_area") or 0)
    exclude_border = bool(cfg.get("exclude_border_contours", True))
    margin = int(cfg.get("border_margin_px", 5))

    outer_candidates: list[tuple[float, int, np.ndarray]] = []
    for i, cnt in enumerate(contours):
        parent = int(hierarchy[i][3])
        if parent != -1:
            stats["skipped_non_outer"] += 1
            continue
        stats["outer_raw"] += 1
        area = float(cv2.contourArea(cnt))
        if area < min_area:
            stats["rejected_min_area"] += 1
            continue
        if max_area > 0 and area > max_area:
            stats["rejected_max_area"] += 1
            continue
        if exclude_border and touches_border(cnt, w, h, margin):
            stats["rejected_border"] += 1
            continue
        outer_candidates.append((area, i, cnt))

    if not outer_candidates:
        return []

    outer_candidates.sort(key=lambda x: x[0], reverse=True)
    selection = str(cfg.get("object_selection", "largest")).lower()
    if selection != "all":
        outer_candidates = outer_candidates[:1]

    objects: list[tuple[np.ndarray, list[np.ndarray]]] = []
    for _, outer_idx, outer in outer_candidates:
        inners: list[np.ndarray] = []
        for i, cnt in enumerate(contours):
            parent = int(hierarchy[i][3])
            if parent != outer_idx:
                continue
            area = float(cv2.contourArea(cnt))
            if area < min_area:
                stats["rejected_min_area"] += 1
                continue
            if max_area > 0 and area > max_area:
                stats["rejected_max_area"] += 1
                continue
            inners.append(cnt)
        stats["accepted_outers"] += 1
        stats["accepted_inners"] += len(inners)
        objects.append((outer, inners))
    return objects


def find_outer_and_inners(
    binary: np.ndarray, min_area: float
) -> tuple[Optional[np.ndarray], list[np.ndarray]]:
    """Geriye uyumlu sarmalayıcı — en büyük dış + içleri."""
    cfg = _pipeline_config()
    cfg = {**cfg, "min_contour_area": min_area, "object_selection": "largest"}
    objects = find_objects(binary, cfg)
    if not objects:
        return None, []
    return objects[0]


# def circularity(contour: np.ndarray) -> float:
#     area = float(cv2.contourArea(contour))
#     peri = float(cv2.arcLength(contour, True))
#     if peri <= 0 or area <= 0:
#         return 0.0
#     return float(4.0 * math.pi * area / (peri * peri))

def circularity(contour: np.ndarray) -> float:
    # 1. Konturun dış bükey kapsayıcısını (sanal paket lastiği) hesapla
    hull = cv2.convexHull(contour)
    
    # 2. Alan ve çevreyi doğrudan konturdan değil, bu hull üzerinden hesapla
    hull_area = float(cv2.contourArea(hull))
    hull_peri = float(cv2.arcLength(hull, True))
    
    # 3. Sıfıra bölünme (ZeroDivisionError) koruması
    if hull_peri <= 0 or hull_area <= 0:
        return 0.0
        
    # 4. Kusursuz dairesellik formülünü döndür
    return float(4.0 * math.pi * hull_area / (hull_peri * hull_peri))


def measure_circle(
    contour: np.ndarray,
    measurement_id: str,
    pixels_per_mm: float,
    unit: str,
) -> dict[str, Any]:
    """Çap: cv2.minEnclosingCircle (docs/04-CV_PIPELINE.md §3 / §3.1)."""
    (cx, cy), radius = cv2.minEnclosingCircle(contour)
    diameter_px = float(radius * 2.0)
    return {
        "id": measurement_id,
        "contour_type": "circle",
        "center_px": [float(cx), float(cy)],
        "diameter_px": diameter_px,
        "diameter_value": round(px_to_unit(diameter_px, pixels_per_mm, unit), 3),
    }


def measure_min_area_rect(
    contour: np.ndarray,
    id_prefix: str,
    pixels_per_mm: float,
    unit: str,
) -> list[dict[str, Any]]:
    """docs/04-CV_PIPELINE.md §4 — çember olmayan TÜM şekiller için En/Boy.

    Tek ve kesin ölçüm kuralı: ağırlık merkezinden kenarlara/köşelere giden
    ışınsal (centroid-radiating) çizgi YOKTUR. `cv2.minAreaRect`, konturun
    tamamını saran en küçük döndürülmüş dikdörtgeni bulur — kenardaki ufak
    çapak/gürültü (approxPolyDP'nin fazladan köşe/kenar üretmesi) bu kutuyu
    pratikte etkilemez, çünkü minAreaRect tüm kontur noktalarının convex
    hull'ına dayanır, tek bir çapaklı köşeye değil. Şekle SADECE bu sanal
    dikdörtgenin merkezinden geçen, karşılıklı kenar orta noktalarını
    birleştiren (dolayısıyla kutunun bir ucundan diğer ucuna tam uzanan) İKİ
    dik eksen çizgisi (En, Boy) çizilir/ölçülür — kaç köşesi olursa olsun
    şekil başına tam olarak 2 ölçüm üretilir.
    """
    box = cv2.boxPoints(cv2.minAreaRect(contour)).astype(np.float64)
    p0, p1, p2, p3 = box[0], box[1], box[2], box[3]

    axes = (
        ((p0 + p1) / 2.0, (p2 + p3) / 2.0),  # p0-p1 kenarına dik eksen (uzunluk = |p1-p2|)
        ((p1 + p2) / 2.0, (p3 + p0) / 2.0),  # p1-p2 kenarına dik eksen (uzunluk = |p0-p1|)
    )

    results: list[dict[str, Any]] = []
    for axis_idx, (p_from, p_to) in enumerate(axes):
        length_px = float(np.linalg.norm(p_to - p_from))
        if length_px < 1e-6:
            continue
        suffix = "width" if axis_idx == 0 else "height"
        results.append(
            {
                "id": f"{id_prefix}_{suffix}",
                "contour_type": "line",
                "from_px": [float(p_from[0]), float(p_from[1])],
                "to_px": [float(p_to[0]), float(p_to[1])],
                "length_px": length_px,
                "length_value": round(px_to_unit(length_px, pixels_per_mm, unit), 3),
            }
        )
    return results


def classify_and_measure(
    contour: np.ndarray,
    measurement_id: str,
    pixels_per_mm: float,
    unit: str,
    cfg: dict[str, Any],
) -> list[dict[str, Any]]:
    """docs/04-CV_PIPELINE.md §3 — çember veya minAreaRect (En/Boy) ölçümleri."""
    circ = circularity(contour)
    if circ >= float(cfg["circularity_threshold"]):
        return [measure_circle(contour, measurement_id, pixels_per_mm, unit)]
    return measure_min_area_rect(contour, measurement_id, pixels_per_mm, unit)


def _measure_objects(
    objects: list[tuple[np.ndarray, list[np.ndarray]]],
    pixels_per_mm: float,
    unit: str,
    cfg: dict[str, Any],
) -> list[dict[str, Any]]:
    measurements: list[dict[str, Any]] = []
    multi = len(objects) > 1
    for obj_i, (outer, inners) in enumerate(objects):
        outer_id = "outer" if not multi else f"outer_{obj_i}"
        measurements.extend(
            classify_and_measure(outer, outer_id, pixels_per_mm, unit, cfg)
        )
        for i, inner in enumerate(inners):
            if not multi and len(inners) == 1:
                inner_id = "inner"
            elif not multi:
                inner_id = f"inner_{i}"
            else:
                inner_id = f"outer_{obj_i}_inner_{i}"
            measurements.extend(
                classify_and_measure(inner, inner_id, pixels_per_mm, unit, cfg)
            )
    return measurements


_LABEL_COLOR = (11, 79, 158)  # BGR ~ #0B4F9E
_LABEL_FONT = cv2.FONT_HERSHEY_SIMPLEX
# DÜZELTME 1 — 1000px yükseklik referans alınır (eski sabit 0.6/2/6/5
# davranışıyla ~uyumlu); daha yüksek çözünürlükte (ör. 4K = 2160px) tüm
# değerler orantılı büyür, böylece yazı/çizgi 4K fotoğrafta da okunur kalır.
_LABEL_BASE_FONT_SCALE = 0.6
_LABEL_BASE_PAD_X = 6
_LABEL_BASE_PAD_Y = 5
_LABEL_REFERENCE_HEIGHT_PX = 1000.0
# Hershey fontları Türkçe karakterleri (ç, Ø) doğru basmaz — fotoğraf üstü
# etiketler ASCII-güvenli kısaltma kullanır; yan paneldeki HTML listesi
# (video_overlay.js / live.js) Unicode gösterime devam eder.
_UNIT_ASCII = {"mm": "mm", "cm": "cm", "inç": "in"}


def _label_style(frame_shape: tuple[int, int]) -> dict[str, Any]:
    """docs/04-CV_PIPELINE.md §8 — 4K uyumluluğu için dinamik font/çizgi ölçeği.

    Görüntü yüksekliğine göre bir çarpan (`scale`) hesaplanır; font boyutu,
    kalınlık, dolgu ve çizgi kalınlığı bu çarpana göre büyütülür. 1000px'in
    altındaki (düşük çözünürlük) görüntülerde eski sabit davranışla aynı
    sonucu üretir (`scale == 1.0`).
    """
    height = float(frame_shape[0]) if frame_shape else _LABEL_REFERENCE_HEIGHT_PX
    scale = max(1.0, height / _LABEL_REFERENCE_HEIGHT_PX)
    return {
        "scale": scale,
        "font_scale": _LABEL_BASE_FONT_SCALE * scale,
        "thickness": max(2, int(round(scale * 1.5))),
        "pad_x": max(_LABEL_BASE_PAD_X, int(round(_LABEL_BASE_PAD_X * scale))),
        "pad_y": max(_LABEL_BASE_PAD_Y, int(round(_LABEL_BASE_PAD_Y * scale))),
        "line_thickness": max(2, int(round(scale * 2))),
        "dot_radius": max(3, int(round(scale * 3))),
        "leader_thickness": max(1, int(round(scale))),
        "box_border_thickness": max(1, int(round(scale))),
    }


def _unit_ascii(unit: str) -> str:
    return _UNIT_ASCII.get(unit, unit)


def _label_text(m: dict[str, Any], unit: str) -> str:
    u = _unit_ascii(unit)
    if m.get("contour_type") == "circle":
        value = m.get("diameter_value")
        if value is None:
            return f"D {float(m.get('diameter_px', 0)):.0f}px"
        return f"D {value:g}{u}"
    value = m.get("length_value")
    if value is None:
        return f"L {float(m.get('length_px', 0)):.0f}px"
    return f"L {value:g}{u}"


def _measurement_anchor(m: dict[str, Any]) -> tuple[float, float]:
    """Etiketin "sahiplendiği" nokta — çemberde üst kenar, çizgide orta nokta."""
    if m.get("contour_type") == "circle":
        cx, cy = m["center_px"]
        r = float(m.get("diameter_px", 0)) / 2.0
        return (float(cx), float(cy) - r)
    p1 = np.array(m["from_px"], dtype=np.float64)
    p2 = np.array(m["to_px"], dtype=np.float64)
    mid = (p1 + p2) / 2.0
    return (float(mid[0]), float(mid[1]))


def _text_box_size(text: str, style: dict[str, Any]) -> tuple[float, float]:
    (tw, th), baseline = cv2.getTextSize(
        text, _LABEL_FONT, style["font_scale"], style["thickness"]
    )
    return (
        float(tw + style["pad_x"] * 2),
        float(th + baseline + style["pad_y"] * 2),
    )


def _overlap_area(
    a: tuple[float, float, float, float], b: tuple[float, float, float, float]
) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix = max(0.0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0.0, min(ay + ah, by + bh) - max(ay, by))
    return ix * iy


def _candidate_offsets(is_circle: bool, base_step: float) -> list[tuple[float, float]]:
    """Aday (dx, dy) ofsetleri — yakından uzağa, doğal yönler önce denenir."""
    if is_circle:
        # Çemberde önce dışa/yukarı, sonra 8 yönlü artan yarıçap taraması.
        directions = [
            (0, -1), (1, -1), (-1, -1), (1, 0), (-1, 0), (1, 1), (-1, 1), (0, 1),
        ]
    else:
        # Çizgide önce dikey (üst/alt) — çizginin üstünde/altında okunması en doğal.
        directions = [
            (0, -1), (0, 1), (1, -1), (-1, -1), (1, 1), (-1, 1), (1, 0), (-1, 0),
        ]
    offsets: list[tuple[float, float]] = []
    for ring in range(1, 7):
        radius = base_step * ring
        offsets.extend((dx * radius, dy * radius) for dx, dy in directions)
    return offsets


def plan_label_placements(
    measurements: list[dict[str, Any]], unit: str, frame_shape: tuple[int, int]
) -> list[dict[str, Any]]:
    """ADIM 1 — akıllı etiket yerleşimi.

    Her ölçüm için metin kutusunun (bounding box) boyutunu hesaplar; anchor
    noktası etrafında halka biçiminde adaylar dener ve önceden yerleştirilmiş
    kutularla ÇAKIŞMAYAN ilk konumu seçer. Hiçbir aday tamamen boşsa (çok
    kalabalık sahne), en az çakışan aday seçilir — algoritma her zaman
    sonlanır. Etiket anchor'dan yeterince uzaklaştıysa ince bir "leader"
    çizgisiyle hangi ölçüme ait olduğu gösterilir.
    """
    h, w = frame_shape[:2]
    style = _label_style(frame_shape)
    base_step = max(18.0 * style["scale"], min(w, h) * 0.02)
    placed: list[tuple[float, float, float, float]] = []
    plans: list[dict[str, Any]] = []

    # Deterministik sıralama (id) — aynı girdi her zaman aynı yerleşimi üretir.
    ordered = sorted(measurements, key=lambda m: str(m.get("id", "")))
    for m in ordered:
        text = _label_text(m, unit)
        tw, th = _text_box_size(text, style)
        anchor = _measurement_anchor(m)
        is_circle = m.get("contour_type") == "circle"

        best_box: Optional[tuple[float, float, float, float]] = None
        best_overlap: Optional[float] = None
        candidates = [(0.0, 0.0)] + _candidate_offsets(is_circle, base_step)
        for dx, dy in candidates:
            cx = anchor[0] + dx
            cy = anchor[1] + dy
            box = (cx - tw / 2.0, cy - th / 2.0, tw, th)
            overlap = sum(_overlap_area(box, other) for other in placed)
            if best_overlap is None or overlap < best_overlap:
                best_overlap = overlap
                best_box = box
            if overlap <= 0.0:
                break

        assert best_box is not None
        bx, by, bw, bh = best_box
        bx = min(max(0.0, bx), max(0.0, w - bw))
        by = min(max(0.0, by), max(0.0, h - bh))
        best_box = (bx, by, bw, bh)
        placed.append(best_box)

        box_center = (bx + bw / 2.0, by + bh / 2.0)
        leader = math.hypot(box_center[0] - anchor[0], box_center[1] - anchor[1]) > (
            th * 0.9
        )
        plans.append(
            {
                "id": m.get("id"),
                "text": text,
                "box": best_box,
                "anchor": anchor,
                "leader": leader,
                "style": style,
            }
        )
    return plans


def _draw_label(out: np.ndarray, plan: dict[str, Any]) -> None:
    style = plan["style"]
    bx, by, bw, bh = plan["box"]
    x0, y0 = int(round(bx)), int(round(by))
    x1, y1 = int(round(bx + bw)), int(round(by + bh))
    if plan["leader"]:
        box_center = (int(round(bx + bw / 2)), int(round(by + bh / 2)))
        anchor_pt = (int(round(plan["anchor"][0])), int(round(plan["anchor"][1])))
        cv2.line(
            out, anchor_pt, box_center, _LABEL_COLOR, style["leader_thickness"], cv2.LINE_AA
        )
    cv2.rectangle(out, (x0, y0), (x1, y1), (255, 255, 255), -1)
    cv2.rectangle(out, (x0, y0), (x1, y1), _LABEL_COLOR, style["box_border_thickness"])
    text_origin = (x0 + style["pad_x"], y1 - style["pad_y"] - 3)
    cv2.putText(
        out,
        plan["text"],
        text_origin,
        _LABEL_FONT,
        style["font_scale"],
        _LABEL_COLOR,
        style["thickness"],
        cv2.LINE_AA,
    )


def annotate_measurements(
    frame: np.ndarray, measurements: list[dict[str, Any]], unit: str = "mm"
) -> np.ndarray:
    """Ölçümleri + akıllı yerleştirilmiş sayısal etiketleri BGR kopya üzerine çizer.

    ADIM 1: etiketler artık sadece yan paneле değil, doğrudan fotoğraf üstüne
    (ilgili çizginin/çemberin yanına) çizilir; çakışan etiketler
    `plan_label_placements` ile birbirinden kaydırılır.

    DÜZELTME 1: çizgi/çember kalınlığı ve etiket fontu, görüntü boyutuna göre
    dinamik ölçeklenir (`_label_style`) — 4K fotoğraflarda sabit kalıp
    okunmaz hale gelmez.
    """
    out = frame.copy()
    style = _label_style(out.shape[:2])
    for m in measurements:
        if m.get("contour_type") == "circle":
            cx, cy = m["center_px"]
            r = float(m["diameter_px"]) / 2.0
            center = (int(round(cx)), int(round(cy)))
            cv2.circle(out, center, int(round(r)), _LABEL_COLOR, style["line_thickness"])
            cv2.circle(out, center, style["dot_radius"], _LABEL_COLOR, -1)
        elif m.get("contour_type") == "line":
            p1 = tuple(int(round(v)) for v in m["from_px"])
            p2 = tuple(int(round(v)) for v in m["to_px"])
            cv2.line(out, p1, p2, _LABEL_COLOR, style["line_thickness"])

    if measurements:
        for plan in plan_label_placements(measurements, unit, out.shape[:2]):
            _draw_label(out, plan)
    return out


def process_frame(
    frame: np.ndarray,
    pixels_per_mm: float | None,
    unit: str = "mm",
) -> list[dict[str, Any]]:
    """Bir frame üzerinde tam ölçüm pipeline'ını çalıştırır (§1–5).

    Dönüş: 03-API_SPEC.md §4 measurements listesi.
    """
    result = process_frame_debug(frame, pixels_per_mm, unit)
    return result["measurements"]


def _log_pipeline_config(cfg: dict[str, Any]) -> None:
    logger.info(
        "cv_pipeline config: invert_binary=%s threshold_method=%s "
        "circularity_threshold=%s min_contour_area=%s max_contour_area=%s "
        "exclude_border=%s border_margin_px=%s object_selection=%s "
        "use_clahe=%s use_canny=%s",
        cfg.get("invert_binary"),
        cfg.get("threshold_method"),
        cfg.get("circularity_threshold"),
        cfg.get("min_contour_area"),
        cfg.get("max_contour_area"),
        cfg.get("exclude_border_contours"),
        cfg.get("border_margin_px"),
        cfg.get("object_selection"),
        cfg.get("use_clahe"),
        cfg.get("use_canny"),
    )


def process_frame_debug(
    frame: np.ndarray,
    pixels_per_mm: float | None,
    unit: str = "mm",
) -> dict[str, Any]:
    """Pipeline + binary mask + annotated frame (debug endpoint)."""
    if pixels_per_mm is None or pixels_per_mm <= 0:
        raise CalibrationNotSetError("Kalibrasyon henüz yapılmadı.")
    if unit not in MM_PER_UNIT:
        raise ValueError("INVALID_UNIT")
    if frame is None or frame.size == 0:
        raise NoObjectDetectedError("Görüntüde ölçülecek kontur bulunamadı.")

    cfg = _pipeline_config()
    _log_pipeline_config(cfg)
    binary = preprocess(frame, cfg)
    reject_stats: dict[str, Any] = {}
    objects = find_objects(binary, cfg, reject_stats=reject_stats)
    logger.info(
        "cv_pipeline contours: raw=%s outer_raw=%s rejected_min_area=%s "
        "rejected_max_area=%s rejected_border=%s accepted_outers=%s "
        "accepted_inners=%s",
        reject_stats.get("raw_contour_count"),
        reject_stats.get("outer_raw"),
        reject_stats.get("rejected_min_area"),
        reject_stats.get("rejected_max_area"),
        reject_stats.get("rejected_border"),
        reject_stats.get("accepted_outers"),
        reject_stats.get("accepted_inners"),
    )
    if not objects:
        logger.info(
            "cv_pipeline result: NO_OBJECT_DETECTED (hiç kabul edilen dış kontur yok)"
        )
        raise NoObjectDetectedError("Görüntüde ölçülecek kontur bulunamadı.")

    measurements = _measure_objects(
        objects, float(pixels_per_mm), unit, cfg
    )
    if not measurements:
        logger.info(
            "cv_pipeline result: NO_OBJECT_DETECTED "
            "(kontur var ama ölçüm üretilemedi; circularity/edge eşiklerine bakın)"
        )
        raise NoObjectDetectedError("Görüntüde ölçülecek kontur bulunamadı.")

    types = [m.get("contour_type") for m in measurements]
    logger.info(
        "cv_pipeline result: ok measurements=%s types=%s ids=%s",
        len(measurements),
        types,
        [m.get("id") for m in measurements],
    )

    annotated = annotate_measurements(frame, measurements, unit)
    return {
        "measurements": measurements,
        "binary": binary,
        "annotated": annotated,
        "reject_stats": reject_stats,
    }


def _to_bgr(img: np.ndarray) -> np.ndarray:
    if img.ndim == 2:
        return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    return img


def _measure_for_preview(
    objects: list[tuple[np.ndarray, list[np.ndarray]]],
    pixels_per_mm: float | None,
    unit: str,
    cfg: dict[str, Any],
) -> tuple[list[dict[str, Any]], bool]:
    """Reçete/Pipeline önizlemesi için ölçüm — kalibrasyon yoksa da çalışır.

    Kalibre değilse gerçek `*_value` alanları None bırakılır (etiketler piksel
    cinsinden gösterilir, bkz. `_label_text`); gerçek ölçüm akışı
    (`process_frame`) bundan etkilenmez, hâlâ kalibrasyonu zorunlu kılar.
    """
    calibrated = bool(pixels_per_mm)
    ratio = float(pixels_per_mm) if calibrated else 1.0
    measurements = _measure_objects(objects, ratio, unit if calibrated else "mm", cfg)
    if not calibrated:
        for m in measurements:
            if m.get("contour_type") == "circle":
                m["diameter_value"] = None
            else:
                m["length_value"] = None
    return measurements, calibrated


def build_waterfall(
    frame: np.ndarray,
    cfg: dict[str, Any],
    pixels_per_mm: float | None,
    unit: str = "mm",
) -> dict[str, Any]:
    """Reçete/Pipeline sayfası — pipeline'ı adım adım çalıştırır.

    Her adımın görüntüsünü (BGR, henüz küçültülmemiş) ve süresini (ms) döner.
    Kontur bulunamazsa hata FIRLATMAZ; o ana kadarki adımları `detected=False`
    ile döner (operatör "neden bulunamadı" diye tuning sırasında görebilsin).
    docs/04-CV_PIPELINE.md §8.
    """
    steps: list[dict[str, Any]] = []

    t0 = time.perf_counter()
    gray = to_grayscale(frame)
    steps.append(
        {"step": "1. Griye Cevirme", "time_ms": (time.perf_counter() - t0) * 1000.0, "image": _to_bgr(gray)}
    )

    if cfg.get("use_clahe"):
        t0 = time.perf_counter()
        gray = apply_clahe(gray, cfg)
        steps.append(
            {"step": "1. On Isleme - CLAHE", "time_ms": (time.perf_counter() - t0) * 1000.0, "image": _to_bgr(gray)}
        )

    t0 = time.perf_counter()
    blurred = apply_blur(gray, cfg)
    steps.append(
        {"step": "1. On Isleme - Blur", "time_ms": (time.perf_counter() - t0) * 1000.0, "image": _to_bgr(blurred)}
    )

    method_label = (
        "2. Esikleme - Adaptive"
        if str(cfg.get("threshold_method", "otsu")).lower() == "adaptive"
        else "2. Esikleme - Otsu"
    )
    t0 = time.perf_counter()
    binary = apply_threshold(blurred, cfg)
    steps.append(
        {"step": method_label, "time_ms": (time.perf_counter() - t0) * 1000.0, "image": _to_bgr(binary)}
    )

    if cfg.get("use_canny"):
        t0 = time.perf_counter()
        binary = apply_canny_overlay(blurred, binary, cfg)
        steps.append(
            {
                "step": "2. Esikleme - Canny Ekle",
                "time_ms": (time.perf_counter() - t0) * 1000.0,
                "image": _to_bgr(binary),
            }
        )

    if cfg.get("invert_binary"):
        t0 = time.perf_counter()
        binary = apply_invert(binary, cfg)
        steps.append(
            {
                "step": "2. Esikleme - Ters Cevir",
                "time_ms": (time.perf_counter() - t0) * 1000.0,
                "image": _to_bgr(binary),
            }
        )

    if cfg.get("use_morphology", True):
        t0 = time.perf_counter()
        closed, opened = apply_morphology(binary, cfg)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        steps.append({"step": "3. Morfoloji - Close", "time_ms": dt_ms / 2.0, "image": _to_bgr(closed)})
        steps.append({"step": "3. Morfoloji - Open", "time_ms": dt_ms / 2.0, "image": _to_bgr(opened)})
        binary = opened

    t0 = time.perf_counter()
    reject_stats: dict[str, Any] = {}
    objects = find_objects(binary, cfg, reject_stats=reject_stats)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    contour_img = frame.copy()
    if objects:
        cv2.drawContours(contour_img, [o[0] for o in objects], -1, _LABEL_COLOR, 2)
        for _, inners in objects:
            if inners:
                cv2.drawContours(contour_img, inners, -1, (0, 140, 255), 2)
    steps.append(
        {
            "step": f"4. Kontur Tespiti ({len(objects)} nesne)",
            "time_ms": dt_ms,
            "image": contour_img,
        }
    )

    if not objects:
        logger.info("build_waterfall: kontur bulunamadi (0 nesne)")
        return {"steps": steps, "detected": False, "measurements": []}

    t0 = time.perf_counter()
    measurements, calibrated = _measure_for_preview(objects, pixels_per_mm, unit, cfg)
    dt_ms = (time.perf_counter() - t0) * 1000.0

    if not measurements:
        steps.append({"step": "5. Siniflandirma ve Olcum", "time_ms": dt_ms, "image": frame.copy()})
        return {"steps": steps, "detected": False, "measurements": []}

    annotated = annotate_measurements(frame, measurements, unit)
    label = "5. Olcum Sonucu" if calibrated else "5. Olcum Sonucu (kalibrasyon yok, px)"
    steps.append({"step": label, "time_ms": dt_ms, "image": annotated})

    return {"steps": steps, "detected": True, "measurements": measurements}
