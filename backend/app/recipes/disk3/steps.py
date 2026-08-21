"""Disk 3 ölçüm adımları — 6 durumlu akış.

Her adım aynı imzayı taşır: `step(ctx, state) -> None`. Adım, `state` üzerinden
kendinden öncekilerin çıktısını okur, kendi çıktısını yazar ve şelale için bir
görsel kaydeder. Akışın sırası `recipe.py` içindeki `STEPS` demetidir; adımlar
arasında başka bir bağ yoktur.

    1. rough_center            görüntü        → kaba merkez (px)
    2. align_robot             merkez sapması → robot hizalama hareketi
    3. subpixel_edges          görüntü        → üç alt-piksel çeper
    4. get_laser_targets       çeperler       → düzlemler + lazer hedef noktaları
    5. measure_z               hedefler       → düzlem Z yükseklikleri (mm)
    6. calculate_real_dimensions  çeper + Z   → mm cinsinden ölçümler

Lazer henüz güvenilir okuma yapmadığı için 5. adım Z değerlerini
`config.json` → `laser.manual_plane_z_mm` içinden alır; robot ve canlı lazer
hazır olduğunda aynı adım noktaya gidip okur, diğer adımlar değişmez.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from typing import Any, Optional

import cv2
import numpy as np

from app.hardware.interfaces import HardwareError
from app.recipes.base import MeasurementFailedError, RecipeContext
from app.recipes.disk3 import edges as disk3_edges
from app.recipes.disk3.edges import Disk3Edges, EdgeExtractionError, Point, RectEdge
from app.vision import geometry as geo
from app.vision.types import Measurement

logger = logging.getLogger(__name__)

# Düzlem kimlikleri — `laser.manual_plane_z_mm` anahtarları da bunlardır.
PLANE_DISK_TOP = "disk_top"
PLANE_CHAMFER = "chamfer"
PLANE_POCKET_FLOOR = "pocket_floor"

#: Merkez bu kadar pikselden yakınsa robot hareket etmez (boşuna sürtünme yok).
ALIGN_TOLERANCE_PX = 8.0
#: Hizalama hareketinin üst sınırı (mm) — hatalı ölçek/eşleme ile robotu savurmamak için.
MAX_ALIGN_TRAVEL_MM = 50.0
#: Cep tabanında örneklenecek noktaların merkeze göre bağıl yarıçapı.
POCKET_SAMPLE_RATIO = 0.45


@dataclass
class LaserTarget:
    """Lazerin ölçüm yapacağı nokta (görüntü pikseli)."""

    plane_id: str
    x_px: float
    y_px: float


@dataclass
class Plane:
    """Aynı yükseklikte olduğu varsayılan yüzey."""

    id: str
    label: str
    targets: list[LaserTarget] = field(default_factory=list)
    z_mm: float = 0.0
    z_source: str = "default"


@dataclass
class Disk3State:
    """Adımlar arasında taşınan durum."""

    gray: np.ndarray
    center_px: Point = (0.0, 0.0)
    offset_px: Point = (0.0, 0.0)
    is_aligned: bool = False
    edges: Optional[Disk3Edges] = None
    planes: list[Plane] = field(default_factory=list)
    measurements: list[Measurement] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def plane(self, plane_id: str) -> Optional[Plane]:
        return next((item for item in self.planes if item.id == plane_id), None)

    def plane_z(self, plane_id: str) -> float:
        plane = self.plane(plane_id)
        return plane.z_mm if plane is not None else 0.0


# --------------------------------------------------------------------------- #
# 1. Kaba merkez
# --------------------------------------------------------------------------- #
def rough_center(ctx: RecipeContext, state: Disk3State) -> None:
    """Diskin dış çeperinden kaba merkezi bulur (hizalama için yeterli).

    Burada alt-piksel doğruluk aranmaz: amaç robotu doğru yöne göndermek.
    Otsu eşikleme + en büyük dış kontur + çevreleyen çember yeterlidir.
    """
    with ctx.steps.timed("1. Kaba merkez") as step:
        binary = geo.normalize_polarity(geo.otsu_binary(geo.blur(state.gray, 5)))
        contour = geo.largest_contour(
            geo.external_contours(binary, min_area=state.gray.size * 0.01, exclude_border=False)
        )
        if contour is None:
            raise MeasurementFailedError(
                "Disk bulunamadı — parça kadrajın dışında ya da kontrast çok düşük."
            )
        center, radius = geo.enclosing_circle(contour)
        state.center_px = center

        preview = geo.to_bgr(state.gray).copy()
        line = max(2, int(round(preview.shape[0] / 700.0)))
        pixel_center = (int(round(center[0])), int(round(center[1])))
        cv2.circle(preview, pixel_center, int(round(radius)), (0, 200, 255), line)
        cv2.drawMarker(preview, pixel_center, (0, 0, 255), cv2.MARKER_CROSS, 40 * line, line)
        step.note = f"merkez {center[0]:.0f},{center[1]:.0f} px"
        step.image = preview


# --------------------------------------------------------------------------- #
# 2. Robot hizalama
# --------------------------------------------------------------------------- #
def pixel_shift_to_robot_mm(
    dx_px: float, dy_px: float, mm_per_px: float, axis_map: dict[str, Any]
) -> tuple[float, float]:
    """Görüntüdeki kaymayı robot eksenlerindeki kaymaya (mm) çevirir.

    Eşleme kameranın robota göre montajına bağlıdır ve `config.json` →
    `robot.camera_axis_map` içinde tutulur (`.cursorrules` KURAL 5).
    """
    dx_mm = float(dx_px) * float(mm_per_px)
    dy_mm = float(dy_px) * float(mm_per_px)
    if bool(axis_map.get("swap_xy", False)):
        dx_mm, dy_mm = dy_mm, dx_mm
    return (
        dx_mm * float(axis_map.get("sign_x", 1) or 1),
        dy_mm * float(axis_map.get("sign_y", 1) or 1),
    )


def align_robot(ctx: RecipeContext, state: Disk3State) -> None:
    """Diski kare merkezine getirecek bağıl hareketi robota verir.

    Kare zaten çekilmiş olduğu için hareket **bu** ölçümü düzeltmez; bir
    sonraki "Ölç" turunda parça ortalanmış olur (kapalı çevrim, tur tur).
    Robot yoksa/kapalıysa adım not düşüp geçer: ölçüm robota bağımlı değildir.
    """
    with ctx.steps.timed("2. Robot hizalama") as step:
        height, width = state.gray.shape[:2]
        frame_center = (width / 2.0, height / 2.0)
        dx_px = state.center_px[0] - frame_center[0]
        dy_px = state.center_px[1] - frame_center[1]
        state.offset_px = (dx_px, dy_px)
        offset_px = math.hypot(dx_px, dy_px)
        state.is_aligned = offset_px <= ALIGN_TOLERANCE_PX

        axis_map = dict(ctx.extras.get("robot_axis_map") or {})
        dx_mm, dy_mm = pixel_shift_to_robot_mm(dx_px, dy_px, ctx.mm_per_px, axis_map)

        if state.is_aligned:
            state.notes.append(f"Parça ortalanmış ({offset_px:.1f} px), hizalama gerekmedi.")
        elif ctx.robot is None:
            state.notes.append(
                f"Merkez sapması {offset_px:.0f} px ({dx_mm:.2f}, {dy_mm:.2f} mm) — "
                "robot devre dışı, hizalama uygulanmadı."
            )
        elif math.hypot(dx_mm, dy_mm) > MAX_ALIGN_TRAVEL_MM:
            state.notes.append(
                f"Hizalama hareketi {math.hypot(dx_mm, dy_mm):.0f} mm hesaplandı, "
                f"{MAX_ALIGN_TRAVEL_MM:.0f} mm sınırını aştığı için uygulanmadı — "
                "ölçek ve kamera/robot eksen eşlemesini kontrol edin."
            )
        else:
            # Parça merkezin sağındaysa robot sola gider: hareket sapmanın tersi.
            try:
                ctx.robot.move_relative(dx=-dx_mm, dy=-dy_mm)
                state.notes.append(
                    f"Robot hizalandı: {-dx_mm:.2f}, {-dy_mm:.2f} mm "
                    "(düzeltme sonraki ölçümde geçerli)."
                )
            except HardwareError as exc:
                logger.warning("Hizalama hareketi başarısız: %s", exc)
                state.notes.append(f"Hizalama hareketi başarısız: {exc}")

        preview = geo.to_bgr(state.gray).copy()
        line = max(2, int(round(preview.shape[0] / 700.0)))
        target = (int(round(frame_center[0])), int(round(frame_center[1])))
        found = (int(round(state.center_px[0])), int(round(state.center_px[1])))
        cv2.drawMarker(preview, target, (0, 255, 0), cv2.MARKER_TILTED_CROSS, 40 * line, line)
        cv2.arrowedLine(preview, found, target, (0, 0, 255), line, tipLength=0.15)
        step.note = f"sapma {offset_px:.0f} px"
        step.image = preview


# --------------------------------------------------------------------------- #
# 3. Alt-piksel çeperler
# --------------------------------------------------------------------------- #
def subpixel_edges(ctx: RecipeContext, state: Disk3State) -> None:
    """Üç çeperi alt-piksel doğrulukla çıkarır (`edges.py`)."""
    with ctx.steps.timed("3. Alt-piksel ceperler") as step:
        try:
            state.edges = disk3_edges.extract_edges(state.gray)
        except EdgeExtractionError as exc:
            raise MeasurementFailedError(str(exc)) from exc

        found = ["dis cember"]
        if state.edges.chamfer is not None:
            found.append("pah")
        else:
            state.notes.append("Pahlı çerçeve bulunamadı; o düzlem ölçülmedi.")
        if state.edges.pocket is not None:
            found.append("cep")
        else:
            state.notes.append("Cep tabanı bulunamadı; o düzlem ölçülmedi.")

        step.note = ", ".join(found)
        step.image = disk3_edges.draw_edges(state.gray, state.edges)


# --------------------------------------------------------------------------- #
# 4. Lazer hedef noktaları
# --------------------------------------------------------------------------- #
def _ring_targets(center: Point, radius_px: float, plane_id: str) -> list[LaserTarget]:
    """Verilen yarıçapta çapraz dört nokta — köşelerden uzak, yüzey ortasında."""
    targets: list[LaserTarget] = []
    for angle_deg in (45.0, 135.0, 225.0, 315.0):
        angle = math.radians(angle_deg)
        targets.append(
            LaserTarget(
                plane_id=plane_id,
                x_px=center[0] + radius_px * math.cos(angle),
                y_px=center[1] + radius_px * math.sin(angle),
            )
        )
    return targets


def _band_targets(outer: RectEdge, inner: RectEdge, plane_id: str) -> list[LaserTarget]:
    """İki dikdörtgen arasındaki bandın dört kenar ortası."""
    outer_mids = (
        *outer.width_segment,
        *outer.height_segment,
    )
    inner_mids = (
        *inner.width_segment,
        *inner.height_segment,
    )
    return [
        LaserTarget(
            plane_id=plane_id,
            x_px=(outer_point[0] + inner_point[0]) / 2.0,
            y_px=(outer_point[1] + inner_point[1]) / 2.0,
        )
        for outer_point, inner_point in zip(outer_mids, inner_mids)
    ]


def _pocket_targets(pocket: RectEdge) -> list[LaserTarget]:
    """Cep tabanının merkezi + dört ara nokta."""
    center = pocket.center_px
    dx = pocket.width_px * POCKET_SAMPLE_RATIO / 2.0
    dy = pocket.height_px * POCKET_SAMPLE_RATIO / 2.0
    offsets = ((0.0, 0.0), (-dx, -dy), (dx, -dy), (dx, dy), (-dx, dy))
    return [
        LaserTarget(
            plane_id=PLANE_POCKET_FLOOR, x_px=center[0] + ox, y_px=center[1] + oy
        )
        for ox, oy in offsets
    ]


def get_laser_targets(ctx: RecipeContext, state: Disk3State) -> None:
    """Çeperler arasındaki alanları düzlemlere böler, her düzleme örnek nokta koyar.

    Noktalar kenarlardan uzak seçilir: lazer noktası bir kenara ya da paha
    denk gelirse okuma iki yüzeyin karışımı olur.
    """
    edges = state.edges
    if edges is None:  # pragma: no cover — akış sırası bunu engeller
        raise MeasurementFailedError("Çeperler çıkarılmadan lazer hedefi belirlenemez.")

    with ctx.steps.timed("4. Lazer hedefleri") as step:
        planes: list[Plane] = []

        inner_radius = (
            edges.chamfer.circumscribed_radius_px
            if edges.chamfer is not None
            else (edges.pocket.circumscribed_radius_px if edges.pocket is not None else 0.0)
        )
        top_radius = (inner_radius + edges.outer.diameter_px / 2.0) / 2.0
        planes.append(
            Plane(
                id=PLANE_DISK_TOP,
                label="Disk üst yüzeyi",
                targets=_ring_targets(edges.outer.center_px, top_radius, PLANE_DISK_TOP),
            )
        )

        if edges.chamfer is not None and edges.pocket is not None:
            planes.append(
                Plane(
                    id=PLANE_CHAMFER,
                    label="Pah bandı",
                    targets=_band_targets(edges.chamfer, edges.pocket, PLANE_CHAMFER),
                )
            )
        if edges.pocket is not None:
            planes.append(
                Plane(
                    id=PLANE_POCKET_FLOOR,
                    label="Cep tabanı",
                    targets=_pocket_targets(edges.pocket),
                )
            )
        state.planes = planes

        preview = disk3_edges.draw_edges(state.gray, edges)
        radius = max(4, int(round(preview.shape[0] / 200.0)))
        for plane in planes:
            for target in plane.targets:
                cv2.circle(
                    preview,
                    (int(round(target.x_px)), int(round(target.y_px))),
                    radius,
                    (0, 215, 255),
                    -1,
                )
        step.note = f"{len(planes)} duzlem, {sum(len(p.targets) for p in planes)} nokta"
        step.image = preview


# --------------------------------------------------------------------------- #
# 5. Z ölçümü
# --------------------------------------------------------------------------- #
def _laser_can_read(ctx: RecipeContext) -> bool:
    """Lazer canlı veri üretiyor mu? (Üretmiyorsa robotu boşuna gezdirmeyiz.)"""
    if ctx.laser is None:
        return False
    try:
        reading = ctx.laser.read_distance_mm()
    except Exception as exc:  # pragma: no cover — donanıma bağlı
        logger.warning("Lazer okunamadı: %s", exc)
        return False
    return bool(reading.is_live and reading.distance_mm is not None)


def _probe_with_laser(ctx: RecipeContext, plane: Plane) -> Optional[float]:
    """Robotu düzlemin ilk hedefine götürüp lazerle Z okur.

    Yükseklik, lazerin kalibrasyon düzlemine olan mesafesi (`get_laser_offset()`)
    ile okunan mesafenin farkıdır: yüzey ne kadar yüksekse lazer o kadar kısa
    mesafe görür.
    """
    if ctx.robot is None or not plane.targets or not _laser_can_read(ctx):
        return None

    target = plane.targets[0]
    height, width = ctx.frame.shape[:2]
    axis_map = dict(ctx.extras.get("robot_axis_map") or {})
    dx_mm, dy_mm = pixel_shift_to_robot_mm(
        target.x_px - width / 2.0, target.y_px - height / 2.0, ctx.mm_per_px, axis_map
    )
    try:
        ctx.robot.move_relative(dx=dx_mm, dy=dy_mm)
        reading = ctx.laser.read_distance_mm()  # type: ignore[union-attr]
        ctx.robot.move_relative(dx=-dx_mm, dy=-dy_mm)
    except HardwareError as exc:
        logger.warning("Lazer ölçüm noktasına gidilemedi: %s", exc)
        return None
    if not reading.is_live or reading.distance_mm is None:
        return None
    return float(ctx.laser_offset_mm) - float(reading.distance_mm)


def measure_z(ctx: RecipeContext, state: Disk3State) -> None:
    """Her düzlemin yüksekliğini (mm) belirler.

    Öncelik sırası: canlı lazer → `laser.manual_plane_z_mm` içindeki elle
    girilmiş değer → 0 mm (telafi yok). Lazer devreye girdiğinde bu adımın
    dışında hiçbir şey değişmez.
    """
    manual = dict(ctx.extras.get("plane_z_mm") or {})
    missing: list[str] = []

    with ctx.steps.timed("5. Duzlem Z olcumu") as step:
        for plane in state.planes:
            probed = _probe_with_laser(ctx, plane)
            if probed is not None:
                plane.z_mm, plane.z_source = probed, "laser"
                continue
            if plane.id in manual:
                plane.z_mm, plane.z_source = float(manual[plane.id]), "manual"
                continue
            plane.z_mm, plane.z_source = 0.0, "default"
            missing.append(plane.label)

        if missing:
            state.notes.append(
                "Yükseklik girilmemiş düzlemler ("
                + ", ".join(missing)
                + ") kalibrasyon düzleminde kabul edildi — config.json → "
                "laser.manual_plane_z_mm."
            )

        preview = geo.to_bgr(state.gray).copy()
        style_scale = max(1.0, preview.shape[0] / 1000.0)
        for plane in state.planes:
            for target in plane.targets:
                cv2.drawMarker(
                    preview,
                    (int(round(target.x_px)), int(round(target.y_px))),
                    (0, 215, 255),
                    cv2.MARKER_CROSS,
                    int(20 * style_scale),
                    max(1, int(round(style_scale))),
                )
            anchor = plane.targets[0] if plane.targets else None
            if anchor is not None:
                cv2.putText(
                    preview,
                    f"Z={plane.z_mm:.2f}mm ({plane.z_source})",
                    (int(round(anchor.x_px)) + 10, int(round(anchor.y_px)) - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6 * style_scale,
                    (0, 215, 255),
                    max(1, int(round(style_scale * 1.5))),
                )
        step.note = ", ".join(f"{plane.id}={plane.z_mm:.2f}" for plane in state.planes)
        step.image = preview


# --------------------------------------------------------------------------- #
# 6. Gerçek ölçüler
# --------------------------------------------------------------------------- #
def calculate_real_dimensions(ctx: RecipeContext, state: Disk3State) -> None:
    """Her çeperi kendi düzleminin Z'siyle eşleyip mm'ye çevirir.

    Ölçek dönüşümü `ctx.circle/segment(..., thickness_mm=…)` üzerinden pinhole
    modeline gider (`camera_robot_calibration/height_compensation.py`): yüzey
    kameraya yaklaştıkça bir piksel daha az mm'ye karşılık gelir.
    """
    edges = state.edges
    if edges is None:  # pragma: no cover — akış sırası bunu engeller
        raise MeasurementFailedError("Çeperler çıkarılmadan ölçü hesaplanamaz.")

    with ctx.steps.timed("6. Gercek olculer") as step:
        measurements: list[Measurement] = [
            ctx.circle(
                "outer_diameter",
                "Dış çap",
                center_px=edges.outer.center_px,
                diameter_px=edges.outer.diameter_px,
                thickness_mm=state.plane_z(PLANE_DISK_TOP),
                plane=PLANE_DISK_TOP,
            )
        ]
        if edges.outer.roundness < 0.98:
            state.notes.append(
                f"Dış çeper eliptik ölçüldü (yuvarlaklık {edges.outer.roundness:.3f}); "
                "parça kameraya dik durmuyor olabilir."
            )

        for rect, plane_id, prefix, label in (
            (edges.chamfer, PLANE_CHAMFER, "chamfer", "Pah"),
            (edges.pocket, PLANE_POCKET_FLOOR, "pocket", "Cep"),
        ):
            if rect is None:
                continue
            thickness_mm = state.plane_z(plane_id)
            width_from, width_to = rect.width_segment
            height_from, height_to = rect.height_segment
            measurements.append(
                ctx.segment(
                    f"{prefix}_width",
                    f"{label} genişlik",
                    from_px=width_from,
                    to_px=width_to,
                    length_px=rect.width_px,
                    thickness_mm=thickness_mm,
                    plane=plane_id,
                )
            )
            measurements.append(
                ctx.segment(
                    f"{prefix}_height",
                    f"{label} yükseklik",
                    from_px=height_from,
                    to_px=height_to,
                    length_px=rect.height_px,
                    thickness_mm=thickness_mm,
                    plane=plane_id,
                )
            )

        state.measurements = measurements
        step.note = f"{len(measurements)} olcum"
        step.image = disk3_edges.draw_edges(state.gray, edges)
