"""Donanım portları (arayüzler) — Dependency Inversion sınırı.

Kamera, robot ve lazer bu üç protokol üzerinden kullanılır. Yeni bir marka/model
eklemek, yalnızca yeni bir adapter yazmak demektir; çağıran kodun (reçete,
servis, router) değişmesi gerekmez.

Birimler: uzunluk **mm**, açı **derece**, süre **ms** (aksi belirtilmedikçe).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional, Protocol, runtime_checkable

import numpy as np


class HardwareError(RuntimeError):
    """Donanım kaynaklı genel hata."""


class HardwareUnavailableError(HardwareError):
    """Donanım yok / bağlanamadı / sürücü kütüphanesi kurulu değil.

    Uygulama bu hatada çökmez: ilgili birim "unavailable" olarak raporlanır,
    kalan işlevler çalışmaya devam eder.
    """


# --------------------------------------------------------------------------- #
# Kamera
# --------------------------------------------------------------------------- #
@runtime_checkable
class FrameSource(Protocol):
    """Tek kare üreten görüntü kaynağı (Basler, OpenCV, dosya…).

    Sözleşme: `open()` başarılıysa `read()` BGR (H, W, 3) `uint8` dizi döner;
    geçici olarak kare yoksa `None`. Kaynak, kendi çözünürlük/FPS ayarlarını
    `open()` içinde uygular ve `describe()` ile raporlar.
    """

    name: str

    def open(self) -> None: ...

    def close(self) -> None: ...

    def is_open(self) -> bool: ...

    def read(self) -> Optional[np.ndarray]: ...

    def describe(self) -> dict[str, Any]: ...


# --------------------------------------------------------------------------- #
# Robot
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Pose:
    """Kartezyen TCP pozu — konum mm, oryantasyon derece (rx, ry, rz)."""

    x: float
    y: float
    z: float
    rx: float = 0.0
    ry: float = 0.0
    rz: float = 0.0

    def as_list(self) -> list[float]:
        """Fairino `desc_pos` sırası: [x, y, z, rx, ry, rz]."""
        return [self.x, self.y, self.z, self.rx, self.ry, self.rz]

    @classmethod
    def from_sequence(cls, values: Any) -> "Pose":
        items = [float(v) for v in list(values)[:6]]
        if len(items) < 6:
            items += [0.0] * (6 - len(items))
        return cls(*items)

    def shifted(self, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0) -> "Pose":
        return Pose(self.x + dx, self.y + dy, self.z + dz, self.rx, self.ry, self.rz)


@runtime_checkable
class RobotArm(Protocol):
    """Robot kolu portu — kinematik kalibrasyon ve parça konumlandırma için.

    Hareket metodları hedefe **varana kadar bloklar** ve başarısızlıkta
    `HardwareError` fırlatır (hata kodunu sessizce yutmaz).
    """

    name: str

    def connect(self) -> None: ...

    def disconnect(self) -> None: ...

    def is_connected(self) -> bool: ...

    def get_pose(self) -> Pose: ...

    def move_linear(self, pose: Pose, vel: Optional[float] = None) -> None: ...

    def move_relative(
        self, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0, vel: Optional[float] = None
    ) -> None: ...

    def stop(self) -> None: ...

    def describe(self) -> dict[str, Any]: ...


# --------------------------------------------------------------------------- #
# Lazer mesafe sensörü
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class LaserReading:
    """Lazer okuması.

    `is_live=False` ise değer sensörden değil, config'teki manuel girişten
    gelmiştir (Panasonic HG-F13A okumaları henüz güvenilir değil). Çağıran taraf
    ayrım yapmak zorunda değildir; sadece raporlamak isterse bakar.
    """

    distance_mm: Optional[float]
    is_live: bool
    source: str
    detail: dict[str, Any] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return self.distance_mm is not None


@runtime_checkable
class LaserSensor(Protocol):
    """Lazer mesafe sensörü portu (parça yüksekliği / Z ofseti)."""

    name: str

    def connect(self) -> None: ...

    def disconnect(self) -> None: ...

    def is_connected(self) -> bool: ...

    def read_distance_mm(self) -> LaserReading: ...

    def describe(self) -> dict[str, Any]: ...
