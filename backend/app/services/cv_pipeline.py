"""
CV Pipeline — docs/04-CV_PIPELINE.md

Tüm sayısal eşikler config.json → cv_pipeline bölümünden okunur
(AGENTS.md Konfigürasyon Kuralı).
"""

from __future__ import annotations

import logging
import math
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


def preprocess(frame: np.ndarray, cfg: Optional[dict[str, Any]] = None) -> np.ndarray:
    """docs/04-CV_PIPELINE.md §1 — gri, (opsiyonel CLAHE), blur, eşikleme, morfoloji."""
    cfg = cfg or _pipeline_config()
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    if cfg.get("use_clahe"):
        clip = float(cfg.get("clahe_clip_limit", 2.0))
        tile = int(cfg.get("clahe_tile_grid", 8))
        clahe = cv2.createCLAHE(clipLimit=clip, tileGridSize=(tile, tile))
        gray = clahe.apply(gray)

    k = int(cfg["gaussian_blur_ksize"])
    if k % 2 == 0:
        k += 1
    blurred = cv2.GaussianBlur(gray, (k, k), 0)

    method = str(cfg.get("threshold_method", "otsu")).lower()
    if method == "adaptive":
        block = int(cfg["adaptive_block_size"])
        if block % 2 == 0:
            block += 1
        binary = cv2.adaptiveThreshold(
            blurred,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            block,
            float(cfg["adaptive_c"]),
        )
    else:
        _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    if cfg.get("use_canny"):
        edges = cv2.Canny(
            blurred,
            float(cfg["canny_low"]),
            float(cfg["canny_high"]),
        )
        binary = cv2.bitwise_or(binary, edges)

    if cfg.get("invert_binary"):
        binary = cv2.bitwise_not(binary)

    mk = int(cfg["morph_kernel_size"])
    if mk < 1:
        mk = 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (mk, mk))
    close_iters = max(1, int(cfg.get("morph_close_iterations", 1)))
    binary = cv2.morphologyEx(
        binary, cv2.MORPH_CLOSE, kernel, iterations=close_iters
    )
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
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


def circularity(contour: np.ndarray) -> float:
    area = float(cv2.contourArea(contour))
    peri = float(cv2.arcLength(contour, True))
    if peri <= 0 or area <= 0:
        return 0.0
    return float(4.0 * math.pi * area / (peri * peri))


def contour_centroid(contour: np.ndarray) -> np.ndarray:
    moments = cv2.moments(contour)
    if abs(moments["m00"]) < 1e-6:
        pts = contour.reshape(-1, 2).astype(np.float64)
        return pts.mean(axis=0)
    return np.array(
        [moments["m10"] / moments["m00"], moments["m01"] / moments["m00"]],
        dtype=np.float64,
    )


def _ray_segment_intersection(
    origin: np.ndarray,
    direction: np.ndarray,
    a: np.ndarray,
    b: np.ndarray,
) -> Optional[tuple[float, np.ndarray]]:
    """Işın origin+t*direction (t>=0) ile segment [a,b] kesişimi."""
    r = direction
    s = b - a
    rxs = r[0] * s[1] - r[1] * s[0]
    if abs(rxs) < 1e-9:
        return None
    q_p = a - origin
    t = (q_p[0] * s[1] - q_p[1] * s[0]) / rxs
    u = (q_p[0] * r[1] - q_p[1] * r[0]) / rxs
    if t > 1e-3 and 0.0 <= u <= 1.0:
        return t, origin + t * r
    return None


def opposite_point_on_contour(
    mid: np.ndarray, normal: np.ndarray, contour: np.ndarray
) -> Optional[np.ndarray]:
    """docs/04-CV_PIPELINE.md §4 — M'den n yönünde aynı konturda ikinci kesişim."""
    pts = contour.reshape(-1, 2).astype(np.float64)
    best_t: Optional[float] = None
    best_q: Optional[np.ndarray] = None
    n_pts = len(pts)
    for i in range(n_pts):
        a = pts[i]
        b = pts[(i + 1) % n_pts]
        hit = _ray_segment_intersection(mid, normal, a, b)
        if hit is None:
            continue
        t, q = hit
        if best_t is None or t < best_t:
            best_t = t
            best_q = q
    return best_q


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


def straight_edges(
    contour: np.ndarray, epsilon_ratio: float, min_edge_length: float
) -> list[tuple[np.ndarray, np.ndarray]]:
    """approxPolyDP sonrası min uzunluk eşiğini geçen kenarlar (§3)."""
    peri = float(cv2.arcLength(contour, True))
    epsilon = float(epsilon_ratio) * peri
    approx = cv2.approxPolyDP(contour, epsilon, True)
    pts = approx.reshape(-1, 2).astype(np.float64)
    if len(pts) < 2:
        return []
    edges: list[tuple[np.ndarray, np.ndarray]] = []
    for i in range(len(pts)):
        p1 = pts[i]
        p2 = pts[(i + 1) % len(pts)]
        if float(np.linalg.norm(p2 - p1)) >= min_edge_length:
            edges.append((p1, p2))
    return edges


def measure_straight_edges(
    contour: np.ndarray,
    id_prefix: str,
    pixels_per_mm: float,
    unit: str,
    cfg: dict[str, Any],
) -> list[dict[str, Any]]:
    """docs/04-CV_PIPELINE.md §4 — her düz kenar için dik karşı mesafe."""
    edges = straight_edges(
        contour,
        float(cfg["approx_epsilon_ratio"]),
        float(cfg["min_edge_length_px"]),
    )
    centroid = contour_centroid(contour)
    results: list[dict[str, Any]] = []

    for idx, (p1, p2) in enumerate(edges):
        mid = (p1 + p2) / 2.0
        direction = p2 - p1
        length = float(np.linalg.norm(direction))
        if length < 1e-6:
            continue
        direction = direction / length
        normal = np.array([-direction[1], direction[0]], dtype=np.float64)

        to_center = centroid - mid
        if float(np.dot(normal, to_center)) < 0:
            normal = -normal

        opposite = opposite_point_on_contour(mid, normal, contour)
        if opposite is None:
            continue

        length_px = float(np.linalg.norm(opposite - mid))
        if length_px < float(cfg["min_edge_length_px"]) * 0.5:
            continue

        results.append(
            {
                "id": f"{id_prefix}_edge_{idx}",
                "contour_type": "line",
                "from_px": [float(mid[0]), float(mid[1])],
                "to_px": [float(opposite[0]), float(opposite[1])],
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
    """docs/04-CV_PIPELINE.md §3 — çember veya düz-kenar ölçümleri."""
    circ = circularity(contour)
    if circ >= float(cfg["circularity_threshold"]):
        return [measure_circle(contour, measurement_id, pixels_per_mm, unit)]
    return measure_straight_edges(contour, measurement_id, pixels_per_mm, unit, cfg)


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


def annotate_measurements(
    frame: np.ndarray, measurements: list[dict[str, Any]]
) -> np.ndarray:
    """Ölçümleri BGR kopya üzerine çizer (debug)."""
    out = frame.copy()
    color = (11, 79, 158)  # BGR ~ #0B4F9E
    for m in measurements:
        if m.get("contour_type") == "circle":
            cx, cy = m["center_px"]
            r = float(m["diameter_px"]) / 2.0
            center = (int(round(cx)), int(round(cy)))
            cv2.circle(out, center, int(round(r)), color, 2)
            cv2.circle(out, center, 3, color, -1)
        elif m.get("contour_type") == "line":
            p1 = tuple(int(round(v)) for v in m["from_px"])
            p2 = tuple(int(round(v)) for v in m["to_px"])
            cv2.line(out, p1, p2, color, 2)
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

    annotated = annotate_measurements(frame, measurements)
    return {
        "measurements": measurements,
        "binary": binary,
        "annotated": annotated,
        "reject_stats": reject_stats,
    }
