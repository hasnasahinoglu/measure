"""Kamera–robot kinematik kalibrasyonu (saf matematik).

- `pixel_to_mm.py`         — robot ekseninde bilinen bir kaydırmadan `mm/px` ölçeği.
- `height_compensation.py` — parça kalınlığı / çalışma mesafesi için ölçek telafisi.

Bu paket bilinçli olarak donanımdan bağımsızdır: girdiler sayı (mm, piksel),
çıktılar sayıdır. Robotu hareket ettirip piksel kaymasını ölçen **akış** henüz
yazılmamıştır (bkz. `docs/06-TASKS.md`); buradaki fonksiyonlar o akışın
hesaplama çekirdeğidir ve testlerle doğrulanır.
"""

from app.camera_robot_calibration.height_compensation import (  # noqa: F401
    compensate_mm_per_px,
    mm_per_px_for_part,
    working_distance,
)
from app.camera_robot_calibration.pixel_to_mm import (  # noqa: F401
    AxisShift,
    KinematicScale,
    compute_axis_scale,
    compute_kinematic_scale,
    pixel_shift,
)
