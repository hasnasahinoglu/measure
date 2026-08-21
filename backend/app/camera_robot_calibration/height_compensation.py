"""Yükseklik (Z) telafisi — kademeli kalınlıktaki parçalar için ölçek düzeltmesi.

Pinhole kamera modelinde bir pikselin karşılığı, nesneye olan mesafeyle
**doğru orantılıdır**:

    mm_per_px(d) = mm_per_px(d_ref) * d / d_ref

Bu yüzden kalibrasyonun yapıldığı düzlemden 20 mm yukarıda duran bir yüzey,
aynı ölçekle ölçülürse sistematik olarak büyük görünür. Kademeli (çok
seviyeli) parçalarda her seviye kendi çalışma mesafesiyle hesaplanır.

Mesafe zinciri:

    çalışma mesafesi = kamera yüksekliği - (parça kalınlığı + lazer Z ofseti)

Lazer ofseti `app.laser.laser_offset.get_laser_offset()` ile alınır (bugün
statik, yarın canlı okuma) — bu modül sadece sayı ister.
"""

from __future__ import annotations


class HeightCompensationError(ValueError):
    """Geçersiz mesafe/ölçek girdisi."""


def working_distance(
    camera_height_mm: float,
    part_thickness_mm: float = 0.0,
    laser_offset_mm: float = 0.0,
) -> float:
    """Kameradan ölçülen yüzeye olan mesafe (mm)."""
    distance = float(camera_height_mm) - float(part_thickness_mm) - float(laser_offset_mm)
    if distance <= 0:
        raise HeightCompensationError(
            "Çalışma mesafesi pozitif olmalı — kamera yüksekliği, parça kalınlığı "
            "ve lazer ofsetini kontrol edin."
        )
    return distance


def compensate_mm_per_px(
    base_mm_per_px: float,
    reference_distance_mm: float,
    target_distance_mm: float,
) -> float:
    """Kalibrasyon düzlemindeki ölçeği başka bir çalışma mesafesine taşır."""
    if base_mm_per_px <= 0:
        raise HeightCompensationError("base_mm_per_px pozitif olmalı.")
    if reference_distance_mm <= 0 or target_distance_mm <= 0:
        raise HeightCompensationError("Mesafeler pozitif olmalı.")
    return float(base_mm_per_px) * (float(target_distance_mm) / float(reference_distance_mm))


def mm_per_px_for_part(
    base_mm_per_px: float,
    reference_distance_mm: float,
    camera_height_mm: float,
    part_thickness_mm: float = 0.0,
    laser_offset_mm: float = 0.0,
) -> float:
    """Belirli bir yüzey seviyesi için etkin `mm/px`.

    Kalınlık ve ofset sıfırsa (ya da mesafe bilgisi eksikse) ölçek değişmez;
    böylece yükseklik bilgisi girilmemiş kurulumlar da doğru çalışır.
    """
    if reference_distance_mm <= 0 or camera_height_mm <= 0:
        return float(base_mm_per_px)
    if part_thickness_mm == 0 and laser_offset_mm == 0:
        return float(base_mm_per_px)
    target = working_distance(camera_height_mm, part_thickness_mm, laser_offset_mm)
    return compensate_mm_per_px(base_mm_per_px, reference_distance_mm, target)
