"""Reçete arayüzü ve çalışma bağlamı.

Bir reçete tek bir soruya cevap verir: *"Bu parçanın bu karesinde hangi
ölçümler var?"* Kare yakalama, çoklu kare medyanı, JPEG kodlama, HTTP —
hiçbiri reçetenin işi değildir (SRP). Reçete yalnızca `measure(ctx)` uygular.

Bağlam (`RecipeContext`) reçeteye ihtiyaç duyduğu her şeyi **enjekte eder**:
kare, ölçek, birim, adım kaydedici, lazer Z ofseti ve (varsa) robot/lazer
portları. Reçete somut donanım sınıfı tanımaz (DIP).
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Iterator, Optional, Sequence

import numpy as np

from app.camera_robot_calibration.height_compensation import mm_per_px_for_part
from app.hardware.interfaces import LaserSensor, RobotArm
from app.units import px_to_unit
from app.vision.types import CIRCLE, SEGMENT, Measurement


class RecipeError(RuntimeError):
    """Reçete çalışırken oluşan genel hata."""


class MeasurementFailedError(RecipeError):
    """Parça/kenar bulunamadı — API'de NO_OBJECT_DETECTED."""


@dataclass
class StepImage:
    """Şelalede gösterilecek tek bir ölçüm adımı."""

    name: str
    image: np.ndarray
    time_ms: float


class _StepHandle:
    """`with steps.timed(...) as step:` içinde adımın görüntüsünü taşıyan tutamak."""

    __slots__ = ("image", "note")

    def __init__(self) -> None:
        self.image: Optional[np.ndarray] = None
        self.note: Optional[str] = None


class StepRecorder:
    """Ölçüm adımlarını süresiyle birlikte kaydeder.

    `enabled=False` ise hiçbir görüntü tutulmaz (kopya/bellek maliyeti sıfır) —
    ölçüm akışında yalnızca temsilci kare için açılır.
    """

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self._steps: list[StepImage] = []

    @property
    def steps(self) -> list[StepImage]:
        return list(self._steps)

    def record(self, name: str, image: np.ndarray, time_ms: float = 0.0) -> None:
        if not self.enabled or image is None:
            return
        self._steps.append(StepImage(name=name, image=image, time_ms=float(time_ms)))

    @contextmanager
    def timed(self, name: str) -> Iterator[_StepHandle]:
        """Adımı süreölçerle sarar; `handle.image` atanırsa kaydedilir."""
        handle = _StepHandle()
        started = time.perf_counter()
        try:
            yield handle
        finally:
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            if handle.image is not None:
                label = name if not handle.note else f"{name} — {handle.note}"
                self.record(label, handle.image, elapsed_ms)


@dataclass
class RecipeContext:
    """Reçeteye enjekte edilen çalışma bağlamı.

    `extras`, reçetelerin ihtiyaç duyduğu makineye özgü config değerlerini
    taşır (reçete `config.json`'ı kendisi okumaz). Bugün kullanılan anahtarlar:

    - `robot_axis_map` — görüntü ekseni → robot ekseni eşlemesi
      (`config.json` → `robot.camera_axis_map`).
    - `plane_z_mm` — düzlem kimliği → yükseklik (mm), lazer canlı okuyana kadar
      elle girilen değerler (`config.json` → `laser.manual_plane_z_mm`).
    """

    frame: np.ndarray
    unit: str
    base_mm_per_px: float
    steps: StepRecorder = field(default_factory=StepRecorder)
    part_thickness_mm: float = 0.0
    camera_height_mm: Optional[float] = None
    reference_distance_mm: Optional[float] = None
    laser_offset_mm: float = 0.0
    robot: Optional[RobotArm] = None
    laser: Optional[LaserSensor] = None
    extras: dict[str, Any] = field(default_factory=dict)

    # ------------------------------------------------------------- ölçekleme
    def mm_per_px_at(self, thickness_mm: Optional[float] = None) -> float:
        """Belirli bir yüzey seviyesi için etkin ölçek (kademeli parçalar).

        Kamera yüksekliği / referans mesafe girilmemişse kalibrasyon ölçeği
        aynen kullanılır.
        """
        thickness = self.part_thickness_mm if thickness_mm is None else float(thickness_mm)
        return mm_per_px_for_part(
            base_mm_per_px=self.base_mm_per_px,
            reference_distance_mm=float(self.reference_distance_mm or 0.0),
            camera_height_mm=float(self.camera_height_mm or 0.0),
            part_thickness_mm=thickness,
            laser_offset_mm=self.laser_offset_mm,
        )

    @property
    def mm_per_px(self) -> float:
        """Reçetenin nominal kalınlığına göre düzeltilmiş ölçek."""
        return self.mm_per_px_at()

    def to_unit(self, length_px: float, thickness_mm: Optional[float] = None) -> float:
        return px_to_unit(length_px, self.mm_per_px_at(thickness_mm), self.unit)

    # ---------------------------------------------------------- ölçüm üretme
    def circle(
        self,
        measurement_id: str,
        label: str,
        center_px: Sequence[float],
        diameter_px: float,
        thickness_mm: Optional[float] = None,
        **meta: Any,
    ) -> Measurement:
        return Measurement(
            id=measurement_id,
            label=label,
            kind=CIRCLE,
            value=self.to_unit(diameter_px, thickness_mm),
            unit=self.unit,
            value_px=float(diameter_px),
            center_px=(float(center_px[0]), float(center_px[1])),
            meta=dict(meta),
        )

    def segment(
        self,
        measurement_id: str,
        label: str,
        from_px: Sequence[float],
        to_px: Sequence[float],
        length_px: Optional[float] = None,
        thickness_mm: Optional[float] = None,
        **meta: Any,
    ) -> Measurement:
        if length_px is None:
            length_px = float(
                np.hypot(float(to_px[0]) - float(from_px[0]), float(to_px[1]) - float(from_px[1]))
            )
        return Measurement(
            id=measurement_id,
            label=label,
            kind=SEGMENT,
            value=self.to_unit(length_px, thickness_mm),
            unit=self.unit,
            value_px=float(length_px),
            from_px=(float(from_px[0]), float(from_px[1])),
            to_px=(float(to_px[0]), float(to_px[1])),
            meta=dict(meta),
        )


@dataclass
class RecipeResult:
    """Bir karedeki ölçüm sonucu."""

    measurements: list[Measurement]
    notes: list[str] = field(default_factory=list)


class MeasurementRecipe(ABC):
    """Parçaya özel ölçüm reçetesi.

    Alt sınıflar `name` (kalıcı kimlik) ve `display_name` (arayüz metni) tanımlar;
    `measure()` içinde kendi görüntü işleme adımlarını uygular ve her adımı
    `ctx.steps` ile kaydeder.
    """

    #: Kalıcı kimlik — config ve API'de kullanılır, değiştirilmemelidir.
    name: str = ""
    #: Açılır listede görünen ad.
    display_name: str = ""
    #: Operatöre kısa açıklama.
    description: str = ""
    #: Nominal parça kalınlığı (mm) — yükseklik telafisinin girdisi.
    part_thickness_mm: float = 0.0
    #: Reçete robot/lazer olmadan çalışabiliyor mu?
    requires_robot: bool = False
    requires_laser: bool = False

    @abstractmethod
    def measure(self, ctx: RecipeContext) -> RecipeResult:
        """Verilen karede ölçümleri üretir; bulamazsa `MeasurementFailedError`."""

    def describe(self) -> dict[str, Any]:
        """Arayüz açılır listesi için üst veri."""
        return {
            "name": self.name,
            "display_name": self.display_name or self.name,
            "description": self.description,
            "part_thickness_mm": float(self.part_thickness_mm),
            "requires_robot": bool(self.requires_robot),
            "requires_laser": bool(self.requires_laser),
        }
