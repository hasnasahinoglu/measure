"""Ölçüm sonucu veri modeli.

Tek bir `Measurement` tipi vardır; geometrisi `kind` ile ayrılır:

- `circle`  — `center_px` + `value_px` (çap) ile çizilir.
- `segment` — `from_px` → `to_px` doğru parçası (minAreaRect eksenleri, kenar
  mesafeleri, kademe genişlikleri…).

`value` her zaman **seçili birimdedir** (`unit`), `value_px` ise ham piksel
büyüklüğüdür — medyan/telafi hesapları piksel üzerinden yapılabilsin diye
ikisi birlikte taşınır.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Optional

Point = tuple[float, float]

CIRCLE = "circle"
SEGMENT = "segment"


@dataclass(frozen=True)
class Measurement:
    """Tek bir ölçüm değeri (çap, en, boy, kademe yüksekliği…)."""

    id: str
    label: str
    kind: str
    value: float
    unit: str
    value_px: float
    center_px: Optional[Point] = None
    from_px: Optional[Point] = None
    to_px: Optional[Point] = None
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def is_circle(self) -> bool:
        return self.kind == CIRCLE

    def with_value(self, value: float, value_px: float) -> "Measurement":
        """Geometriyi koruyarak sayısal değeri değiştirir (medyan birleştirme)."""
        return replace(self, value=value, value_px=value_px)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": self.id,
            "label": self.label,
            "kind": self.kind,
            "value": round(float(self.value), 3),
            "unit": self.unit,
            "value_px": round(float(self.value_px), 3),
        }
        if self.center_px is not None:
            data["center_px"] = [float(self.center_px[0]), float(self.center_px[1])]
        if self.from_px is not None:
            data["from_px"] = [float(self.from_px[0]), float(self.from_px[1])]
        if self.to_px is not None:
            data["to_px"] = [float(self.to_px[0]), float(self.to_px[1])]
        if self.meta:
            data["meta"] = dict(self.meta)
        return data
