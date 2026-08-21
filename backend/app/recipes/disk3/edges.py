"""Disk 3 kenar çıkarımı — alt-piksel çeperler.

Bu modül, kullanıcının bıraktığı `disk3_imgpros.py` görselleştirme script'inin
görüntü işleme adımlarının portudur. Script'teki üç çeper aynen korunur:

1. **Dış çember** — parlak eşik + `fitEllipse` (diskin üst yüzeyi).
2. **Pahlı çerçeve** — Canny + `fitLine` (cebin çevresindeki pah).
3. **İç dikdörtgen** — koyu eşik + `fitLine` (cebin tabanı).

Alt-piksel doğruluk, kontur noktalarına `cv2.fitLine` ile doğru oturtup
kenarları kesiştirerek elde edilir: tek tek piksellerin yuvarlanması değil,
yüzlerce kenar pikselinin en küçük kareler çözümü ölçülür.

Buradaki eşikler **Disk 3'e özgüdür**; başka bir parça için bu dosya
kopyalanmaz, o parçanın kendi reçetesi yazılır.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

import cv2
import numpy as np

from app.vision import geometry as geo

Point = tuple[float, float]

# --- Disk 3 eşikleri (disk3_imgpros.py'den) ------------------------------- #
DARK_THRESHOLD = 45  # cep tabanı bu değerin altında
BRIGHT_THRESHOLD = 150  # diskin üst yüzeyi bu değerin üstünde
CANNY_LOW = 30
CANNY_HIGH = 100
BLUR_KSIZE = 5
MIN_CONTOUR_AREA_PX = 10_000.0
MAX_CONTOUR_AREA_RATIO = 0.5  # bundan büyük kontur = zemin/disk sınırı
OUTER_MIN_AREA_RATIO = 0.25  # dış çember konturu karenin en az bu kadarı
FRAME_FILL_LIMIT = 0.9  # kareyi neredeyse dolduran kontur = dış çeper
EDGE_MARGIN_RATIO = 0.20  # kenar doğrusu için kenardan alınan bant genişliği
#: Alan / çevreleyen kutu oranı. Dikdörtgende ~1, çemberde π/4 ≈ 0,785 olur;
#: aradaki eşik, diskin dairesel konturunun cep sanılmasını engeller.
MIN_RECTANGULARITY = 0.85
#: Pah, cebi çevreler: en az bu kadar büyük, en çok bu kadar büyük olabilir.
CHAMFER_MIN_SIZE_RATIO = 1.02
CHAMFER_MAX_SIZE_RATIO = 2.0
#: Pahın merkezi, cebin merkezinden bu orandan (cep genişliği) fazla kaymamalı.
CHAMFER_CENTER_TOLERANCE_RATIO = 0.3


class EdgeExtractionError(RuntimeError):
    """Beklenen çeper bulunamadı."""


# --------------------------------------------------------------------------- #
# Geometri yardımcıları
# --------------------------------------------------------------------------- #
def line_intersection(line1: Sequence[float], line2: Sequence[float]) -> Optional[Point]:
    """`cv2.fitLine` çıktısı iki doğrunun kesişimi (paralelse `None`)."""
    vx1, vy1, x1, y1 = (float(v) for v in line1)
    vx2, vy2, x2, y2 = (float(v) for v in line2)
    det = vx1 * vy2 - vx2 * vy1
    if abs(det) < 1e-12:
        return None
    c1 = vy1 * x1 - vx1 * y1
    c2 = vy2 * x2 - vx2 * y2
    return ((vx1 * c2 - vx2 * c1) / det, (vy1 * c2 - vy2 * c1) / det)


def distance(p1: Point, p2: Point) -> float:
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


def midpoint(p1: Point, p2: Point) -> Point:
    return ((p1[0] + p2[0]) / 2.0, (p1[1] + p2[1]) / 2.0)


@dataclass(frozen=True)
class RectEdge:
    """Alt-piksel dikdörtgen çeper — köşeler [sol-üst, sağ-üst, sağ-alt, sol-alt]."""

    corners: tuple[Point, Point, Point, Point]

    @property
    def width_px(self) -> float:
        """Üst ve alt kenarın ortalaması — tek kenardaki gürültüyü söndürür."""
        top = distance(self.corners[0], self.corners[1])
        bottom = distance(self.corners[3], self.corners[2])
        return (top + bottom) / 2.0

    @property
    def height_px(self) -> float:
        left = distance(self.corners[0], self.corners[3])
        right = distance(self.corners[1], self.corners[2])
        return (left + right) / 2.0

    @property
    def center_px(self) -> Point:
        xs = [corner[0] for corner in self.corners]
        ys = [corner[1] for corner in self.corners]
        return (sum(xs) / 4.0, sum(ys) / 4.0)

    @property
    def width_segment(self) -> tuple[Point, Point]:
        """Sol kenar ortası → sağ kenar ortası (etiket bu doğruya çizilir)."""
        return (
            midpoint(self.corners[0], self.corners[3]),
            midpoint(self.corners[1], self.corners[2]),
        )

    @property
    def height_segment(self) -> tuple[Point, Point]:
        return (
            midpoint(self.corners[0], self.corners[1]),
            midpoint(self.corners[3], self.corners[2]),
        )

    @property
    def circumscribed_radius_px(self) -> float:
        center = self.center_px
        return max(distance(center, corner) for corner in self.corners)

    def as_int_array(self) -> np.ndarray:
        return np.array([[int(round(x)), int(round(y))] for x, y in self.corners], np.int32)


@dataclass(frozen=True)
class CircleEdge:
    """Elips oturtularak bulunmuş dış çeper."""

    center_px: Point
    diameter_px: float
    axes_px: tuple[float, float]
    angle_deg: float

    @property
    def roundness(self) -> float:
        """Kısa eksen / uzun eksen — 1'e yakınsa parça kameraya dik duruyor."""
        short, long_ = sorted(self.axes_px)
        return float(short / long_) if long_ > 0 else 0.0


@dataclass(frozen=True)
class Disk3Edges:
    """Tek karede bulunan üç çeper (pah/cep bulunamazsa `None`)."""

    outer: CircleEdge
    chamfer: Optional[RectEdge]
    pocket: Optional[RectEdge]


# --------------------------------------------------------------------------- #
# Alt-piksel dikdörtgen
# --------------------------------------------------------------------------- #
def fit_subpixel_rectangle(contour: np.ndarray) -> Optional[RectEdge]:
    """Kontur noktalarına dört kenar doğrusu oturtup köşeleri kesişimden bulur.

    Köşe bölgeleri (pah, radyus, çapak) dışlanır: her kenar için yalnızca o
    kenarın orta bandındaki noktalar kullanılır.
    """
    x, y, w, h = cv2.boundingRect(contour)
    points = contour.reshape(-1, 2).astype(np.float32)
    margin_x, margin_y = w * EDGE_MARGIN_RATIO, h * EDGE_MARGIN_RATIO

    inside_y = (points[:, 1] > y + margin_y) & (points[:, 1] < y + h - margin_y)
    inside_x = (points[:, 0] > x + margin_x) & (points[:, 0] < x + w - margin_x)
    bands = (
        points[(points[:, 0] < x + margin_x) & inside_y],  # sol
        points[(points[:, 0] > x + w - margin_x) & inside_y],  # sağ
        points[(points[:, 1] < y + margin_y) & inside_x],  # üst
        points[(points[:, 1] > y + h - margin_y) & inside_x],  # alt
    )
    if any(len(band) < 2 for band in bands):
        return None

    left, right, top, bottom = (
        cv2.fitLine(band, cv2.DIST_L2, 0, 0.01, 0.01).flatten() for band in bands
    )
    corners = (
        line_intersection(top, left),
        line_intersection(top, right),
        line_intersection(bottom, right),
        line_intersection(bottom, left),
    )
    if any(corner is None for corner in corners):
        return None
    return RectEdge(corners=tuple(corners))  # type: ignore[arg-type]


# --------------------------------------------------------------------------- #
# Çeper arama
# --------------------------------------------------------------------------- #
def _candidate_contours(
    binary: np.ndarray, min_rectangularity: float = 0.0
) -> list[np.ndarray]:
    """Boyut filtresinden geçen konturlar, büyükten küçüğe.

    `RETR_LIST`: cep konturu, zemin maskesinin içinde iki kat gömülü olabilir
    (zemin → disk → cep); dış konturlarla yetinmek onu kaçırır. Bunun bedeli
    disk sınırı gibi dairesel konturların da listeye girmesidir; kapalı maske
    konturlarında bunlar `min_rectangularity` ile ayıklanır. Canny kenar
    şeritleri kapalı bir alan çevrelemediği için orada bu filtre kullanılmaz.

    `CHAIN_APPROX_NONE`: alt-piksel doğru oturtma her kenar pikselini ister,
    köşe sıkıştırması (`SIMPLE`) veri kaybettirir.
    """
    contours, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    image_area = float(binary.shape[0] * binary.shape[1])
    kept: list[tuple[float, np.ndarray]] = []
    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area < MIN_CONTOUR_AREA_PX or area > image_area * MAX_CONTOUR_AREA_RATIO:
            continue
        _, _, width, height = cv2.boundingRect(contour)
        if (
            width > binary.shape[1] * FRAME_FILL_LIMIT
            or height > binary.shape[0] * FRAME_FILL_LIMIT
        ):
            continue
        if min_rectangularity > 0 and area < width * height * min_rectangularity:
            continue
        kept.append((area, contour))
    kept.sort(key=lambda item: item[0], reverse=True)
    return [contour for _, contour in kept]


def find_outer_circle(gray: np.ndarray) -> Optional[CircleEdge]:
    """Diskin dış çeperi — parlak maske üzerine elips oturtulur."""
    _, bright = cv2.threshold(gray, BRIGHT_THRESHOLD, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(bright, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    image_area = float(gray.shape[0] * gray.shape[1])
    candidates = [
        contour
        for contour in contours
        if len(contour) >= 5 and cv2.contourArea(contour) > image_area * OUTER_MIN_AREA_RATIO
    ]
    if not candidates:
        return None
    contour = max(candidates, key=lambda item: float(cv2.contourArea(item)))
    (cx, cy), (axis_a, axis_b), angle = cv2.fitEllipse(contour)
    return CircleEdge(
        center_px=(float(cx), float(cy)),
        diameter_px=(float(axis_a) + float(axis_b)) / 2.0,
        axes_px=(float(axis_a), float(axis_b)),
        angle_deg=float(angle),
    )


def find_pocket_rect(gray: np.ndarray) -> Optional[RectEdge]:
    """Cebin tabanındaki koyu dikdörtgen (en iç çeper)."""
    _, dark = cv2.threshold(gray, DARK_THRESHOLD, 255, cv2.THRESH_BINARY_INV)
    for contour in _candidate_contours(dark, min_rectangularity=MIN_RECTANGULARITY):
        rect = fit_subpixel_rectangle(contour)
        if rect is not None:
            return rect
    return None


def _surrounds(candidate: RectEdge, pocket: RectEdge) -> bool:
    """Aday çeper, cebi ortalayarak çevreliyor mu?

    Canny görüntüsünde diskin kenarı, gravür yazı ve vida delikleri de kontur
    üretir; pahı ayırt eden şey cebe göre konumu ve boyudur.
    """
    for candidate_size, pocket_size in (
        (candidate.width_px, pocket.width_px),
        (candidate.height_px, pocket.height_px),
    ):
        ratio = candidate_size / pocket_size if pocket_size > 0 else 0.0
        if not CHAMFER_MIN_SIZE_RATIO <= ratio <= CHAMFER_MAX_SIZE_RATIO:
            return False
    tolerance = pocket.width_px * CHAMFER_CENTER_TOLERANCE_RATIO
    return distance(candidate.center_px, pocket.center_px) <= tolerance


def find_chamfer_frame(gray: np.ndarray, pocket: Optional[RectEdge]) -> Optional[RectEdge]:
    """Cebi çevreleyen pahın dış kenarı — Canny kenarları üzerinden.

    Pah cepten büyük, diskten küçüktür ve cebi ortalar; adaylar büyükten
    küçüğe denenip bu koşulu sağlayan ilki seçilir. Cep bulunamadıysa pahı
    ayırt edecek referans yoktur, bu yüzden aranmaz.
    """
    if pocket is None:
        return None

    blurred = cv2.GaussianBlur(gray, (geo.odd(BLUR_KSIZE), geo.odd(BLUR_KSIZE)), 0)
    edges = cv2.Canny(blurred, CANNY_LOW, CANNY_HIGH)
    closed = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)

    for contour in _candidate_contours(closed):
        rect = fit_subpixel_rectangle(contour)
        if rect is not None and _surrounds(rect, pocket):
            return rect
    return None


def extract_edges(gray: np.ndarray) -> Disk3Edges:
    """Üç çeperi tek geçişte çıkarır; dış çeper bulunamazsa hata verir."""
    outer = find_outer_circle(gray)
    if outer is None:
        raise EdgeExtractionError(
            "Diskin dış çeperi bulunamadı — parça kadrajda mı ve aydınlatma yeterli mi?"
        )
    pocket = find_pocket_rect(gray)
    return Disk3Edges(outer=outer, chamfer=find_chamfer_frame(gray, pocket), pocket=pocket)


def draw_edges(frame: np.ndarray, edges: Disk3Edges) -> np.ndarray:
    """Şelale adımı için çeper görselleştirmesi (script'teki renk kodları)."""
    preview = geo.to_bgr(frame).copy()
    line = max(2, int(round(preview.shape[0] / 700.0)))
    center = (int(round(edges.outer.center_px[0])), int(round(edges.outer.center_px[1])))
    cv2.ellipse(
        preview,
        (center, (int(round(edges.outer.axes_px[0])), int(round(edges.outer.axes_px[1]))), edges.outer.angle_deg),
        (0, 255, 0),
        line,
    )
    if edges.chamfer is not None:
        cv2.polylines(preview, [edges.chamfer.as_int_array()], True, (255, 0, 255), line)
    if edges.pocket is not None:
        cv2.polylines(preview, [edges.pocket.as_int_array()], True, (255, 0, 0), line)
    return preview
