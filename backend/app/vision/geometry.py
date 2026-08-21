"""Geometrik / OpenCV yapı taşları — parçadan bağımsız, config'ten bağımsız.

Reçeteler bu fonksiyonları kendi parçasına uygun parametrelerle çağırır. Burada
hiçbir "akıllı" karar yoktur: eşik seçimi, hangi konturun ölçüleceği, kaç kademe
aranacağı gibi kararlar reçetenin sorumluluğundadır (SRP).
"""

from __future__ import annotations

import math
from typing import Any, Optional, Sequence

import cv2
import numpy as np

Contour = np.ndarray
ObjectWithHoles = tuple[Contour, list[Contour]]


# --------------------------------------------------------------------------- #
# Ön işleme
# --------------------------------------------------------------------------- #
def to_grayscale(frame: np.ndarray) -> np.ndarray:
    if frame.ndim == 2:
        return frame
    return cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)


def to_bgr(image: np.ndarray) -> np.ndarray:
    """Tek kanallı görüntüyü görselleştirme için BGR'ye çevirir."""
    if image.ndim == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    return image


def odd(value: int, minimum: int = 1) -> int:
    """OpenCV çekirdek boyutları tek sayı olmak zorundadır."""
    size = max(int(minimum), int(value))
    return size if size % 2 == 1 else size + 1


def blur(gray: np.ndarray, ksize: int) -> np.ndarray:
    k = odd(ksize)
    if k <= 1:
        return gray
    return cv2.GaussianBlur(gray, (k, k), 0)


def otsu_binary(gray: np.ndarray) -> np.ndarray:
    """Otsu eşikleme — parlaklık dağılımından eşiği kendi bulur."""
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return binary


def normalize_polarity(binary: np.ndarray) -> np.ndarray:
    """Nesne beyaz, zemin siyah olacak şekilde polariteyi düzeltir.

    Varsayım: nesne, görüntünün yarısından daha az yer kaplar. Bu, sabit bir
    "invert" ayarına gerek bırakmaz — parça koyu da açık da olsa çalışır.
    """
    white_ratio = float(np.count_nonzero(binary)) / float(binary.size or 1)
    if white_ratio > 0.5:
        return cv2.bitwise_not(binary)
    return binary


def morph_clean(binary: np.ndarray, ksize: int, close_iterations: int = 1) -> np.ndarray:
    """CLOSE (delik kapat) → OPEN (kum gürültüsünü at)."""
    k = max(1, int(ksize))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    closed = cv2.morphologyEx(
        binary, cv2.MORPH_CLOSE, kernel, iterations=max(1, int(close_iterations))
    )
    return cv2.morphologyEx(closed, cv2.MORPH_OPEN, kernel)


# --------------------------------------------------------------------------- #
# Kontur seçimi
# --------------------------------------------------------------------------- #
def touches_border(contour: Contour, width: int, height: int, margin: int) -> bool:
    points = contour.reshape(-1, 2)
    if points.size == 0:
        return True
    xs, ys = points[:, 0], points[:, 1]
    return bool(
        np.any(xs <= margin)
        or np.any(ys <= margin)
        or np.any(xs >= width - 1 - margin)
        or np.any(ys >= height - 1 - margin)
    )


def external_contours(
    binary: np.ndarray,
    min_area: float = 0.0,
    max_area: float = 0.0,
    exclude_border: bool = True,
    border_margin_px: int = 5,
) -> list[Contour]:
    """Dış konturlar, alana göre azalan sırada (`max_area <= 0` → üst sınır yok)."""
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    height, width = binary.shape[:2]
    kept: list[tuple[float, Contour]] = []
    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area < float(min_area):
            continue
        if max_area > 0 and area > float(max_area):
            continue
        if exclude_border and touches_border(contour, width, height, int(border_margin_px)):
            continue
        kept.append((area, contour))
    kept.sort(key=lambda item: item[0], reverse=True)
    return [contour for _, contour in kept]


def objects_with_holes(
    binary: np.ndarray,
    min_area: float = 0.0,
    max_area: float = 0.0,
    exclude_border: bool = True,
    border_margin_px: int = 5,
) -> list[ObjectWithHoles]:
    """`RETR_CCOMP` ile dış kontur + içindeki delikleri eşler (alana göre sıralı)."""
    contours, hierarchy = cv2.findContours(binary, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if not contours or hierarchy is None:
        return []
    hierarchy = hierarchy[0]
    height, width = binary.shape[:2]

    outers: list[tuple[float, int, Contour]] = []
    for index, contour in enumerate(contours):
        if int(hierarchy[index][3]) != -1:
            continue
        area = float(cv2.contourArea(contour))
        if area < float(min_area):
            continue
        if max_area > 0 and area > float(max_area):
            continue
        if exclude_border and touches_border(contour, width, height, int(border_margin_px)):
            continue
        outers.append((area, index, contour))
    outers.sort(key=lambda item: item[0], reverse=True)

    results: list[ObjectWithHoles] = []
    for _, outer_index, outer in outers:
        holes = [
            contour
            for index, contour in enumerate(contours)
            if int(hierarchy[index][3]) == outer_index
            and float(cv2.contourArea(contour)) >= float(min_area)
        ]
        holes.sort(key=lambda contour: float(cv2.contourArea(contour)), reverse=True)
        results.append((outer, holes))
    return results


def largest_contour(contours: Sequence[Contour]) -> Optional[Contour]:
    if not contours:
        return None
    return max(contours, key=lambda contour: float(cv2.contourArea(contour)))


def circularity(contour: Contour) -> float:
    """Convex hull üzerinden dairesellik (0–1).

    Ham kontur çevresi, kenardaki testere dişi gürültüsünde şişerek dairesel
    parçaları da düşük skorlu gösterir; hull bu gürültüyü yok sayar.
    """
    hull = cv2.convexHull(contour)
    area = float(cv2.contourArea(hull))
    perimeter = float(cv2.arcLength(hull, True))
    if area <= 0 or perimeter <= 0:
        return 0.0
    return float(4.0 * math.pi * area / (perimeter * perimeter))


# --------------------------------------------------------------------------- #
# Ölçüm geometrisi
# --------------------------------------------------------------------------- #
def enclosing_circle(contour: Contour) -> tuple[tuple[float, float], float]:
    """(merkez, yarıçap) — çap ölçümünün tek yöntemi."""
    (cx, cy), radius = cv2.minEnclosingCircle(contour)
    return (float(cx), float(cy)), float(radius)


def min_area_rect_axes(contour: Contour) -> list[tuple[tuple[float, float], tuple[float, float], float]]:
    """Konturu saran en küçük dikdörtgenin iki dik ekseni.

    Dönüş: `[(from_px, to_px, length_px), …]` — ilk eksen "en", ikincisi "boy".
    Eksenler kutunun karşılıklı kenar orta noktalarını birleştirir, yani
    merkezden geçip uçtan uca uzanır. Şeklin kaç köşesi olduğu (ya da kenarda
    kaç morfolojik çapak bulunduğu) sonucu etkilemez: düz kenarlı her parça için
    tam olarak iki ölçüm üretilir.
    """
    box = cv2.boxPoints(cv2.minAreaRect(contour)).astype(np.float64)
    p0, p1, p2, p3 = box
    axes = (
        ((p0 + p1) / 2.0, (p2 + p3) / 2.0),
        ((p1 + p2) / 2.0, (p3 + p0) / 2.0),
    )
    result: list[tuple[tuple[float, float], tuple[float, float], float]] = []
    for start, end in axes:
        length = float(np.linalg.norm(end - start))
        if length < 1e-6:
            continue
        result.append(
            ((float(start[0]), float(start[1])), (float(end[0]), float(end[1])), length)
        )
    return result


def contour_center(contour: Contour) -> tuple[float, float]:
    moments = cv2.moments(contour)
    if abs(moments["m00"]) < 1e-9:
        (cx, cy), _ = enclosing_circle(contour)
        return cx, cy
    return float(moments["m10"] / moments["m00"]), float(moments["m01"] / moments["m00"])


def draw_contours_preview(
    frame: np.ndarray,
    outers: Sequence[Contour],
    holes: Sequence[Contour] = (),
    outer_color: tuple[int, int, int] = (11, 79, 158),
    hole_color: tuple[int, int, int] = (0, 140, 255),
    thickness: Optional[int] = None,
) -> np.ndarray:
    """Şelale adımı için kontur görselleştirmesi (ölçüm yapmaz)."""
    preview = frame.copy() if frame.ndim == 3 else to_bgr(frame)
    line = thickness or max(2, int(round(preview.shape[0] / 700.0)))
    if outers:
        cv2.drawContours(preview, list(outers), -1, outer_color, line)
    if holes:
        cv2.drawContours(preview, list(holes), -1, hole_color, line)
    return preview


def describe_contour(contour: Contour) -> dict[str, Any]:
    """Log/tanı için kısa kontur özeti."""
    (cx, cy), radius = enclosing_circle(contour)
    return {
        "area_px": float(cv2.contourArea(contour)),
        "perimeter_px": float(cv2.arcLength(contour, True)),
        "circularity": circularity(contour),
        "center_px": [cx, cy],
        "enclosing_radius_px": radius,
    }
