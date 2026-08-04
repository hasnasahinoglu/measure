"""
Reçete/Pipeline şelale önizlemesi için bellekte tutulan TEK test karesi.

Bu, bir ölçüm sonucu/geçmişi DEĞİLDİR (AGENTS.md — "ölçüm geçmişi yok"
kuralına aykırı değildir); sadece operatörün CV eşiklerini ayarlarken
kullandığı geçici bir önizleme yardımcısıdır. Diske yazılmaz, backend
yeniden başlayınca kaybolur.
"""

from __future__ import annotations

import threading
from typing import Optional

import numpy as np

_lock = threading.Lock()
_test_frame: Optional[np.ndarray] = None


def set_test_frame(frame: np.ndarray) -> None:
    global _test_frame
    with _lock:
        _test_frame = frame.copy()


def get_test_frame() -> Optional[np.ndarray]:
    with _lock:
        if _test_frame is None:
            return None
        return _test_frame.copy()
