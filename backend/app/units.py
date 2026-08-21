"""Birim dönüşümleri — tek doğruluk kaynağı.

Ölçek büyüklüğü sistem genelinde **`mm_per_px`** (1 pikselin kaç mm olduğu) olarak
taşınır; `config.json` → `scale.pixel_to_mm` alanı da aynı büyüklüktür.
Piksel/mm oranı (px/mm) hiçbir yerde saklanmaz, gerekiyorsa `1 / mm_per_px`.
"""

from __future__ import annotations

from typing import Final

MM_PER_UNIT: Final[dict[str, float]] = {
    "mm": 1.0,
    "cm": 10.0,
    "inç": 25.4,
}

DEFAULT_UNIT: Final[str] = "mm"


class InvalidUnitError(ValueError):
    """Bilinmeyen birim — API'de INVALID_UNIT."""


def normalize_unit(unit: str | None) -> str:
    """Birimi doğrular; geçersizse `InvalidUnitError`."""
    value = (unit or DEFAULT_UNIT).strip()
    if value not in MM_PER_UNIT:
        raise InvalidUnitError(value)
    return value


def px_to_mm(length_px: float, mm_per_px: float) -> float:
    """Piksel uzunluğunu mm'ye çevirir."""
    if mm_per_px <= 0:
        raise ValueError("mm_per_px pozitif olmalı")
    return float(length_px) * float(mm_per_px)


def mm_to_unit(value_mm: float, unit: str) -> float:
    return float(value_mm) / MM_PER_UNIT[normalize_unit(unit)]


def px_to_unit(length_px: float, mm_per_px: float, unit: str) -> float:
    """Piksel → seçili birim (ölçüm sonuçlarının tek dönüşüm noktası)."""
    return mm_to_unit(px_to_mm(length_px, mm_per_px), unit)


def unit_suffix_ascii(unit: str) -> str:
    """Fotoğraf üstü etiketler için ASCII kısaltma.

    OpenCV Hershey fontları Türkçe karakter basmaz; "inç" → "in".
    """
    return {"mm": "mm", "cm": "cm", "inç": "in"}.get(unit, unit)
