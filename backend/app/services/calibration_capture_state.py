"""Son kalibrasyon fotoğrafının ham karesi — capture ile auto-fit aynı kareyi paylaşır.

`POST /calibration/capture` ile ekrana gelen fotoğraf, `POST /calibration/auto-fit`
için yeniden kameradan okunursa (yeni kare) çember gösterilen nesneye oturmaz.
Bu modül, capture anındaki kopyayı bellekte tutar.
"""

from __future__ import annotations

from typing import Optional

import numpy as np

_last_frame: Optional[np.ndarray] = None


def set_capture_frame(frame: np.ndarray) -> None:
    global _last_frame
    _last_frame = frame.copy() if frame is not None else None


def get_capture_frame() -> Optional[np.ndarray]:
    if _last_frame is None:
        return None
    return _last_frame.copy()


def clear_capture_frame() -> None:
    global _last_frame
    _last_frame = None
