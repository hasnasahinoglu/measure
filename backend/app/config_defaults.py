"""`config.json` varsayılanları — sıfırlama ve doğrulama referansı.

Makineye özgü hiçbir değer koda gömülmez; buradaki değerler yalnızca
"hiç config yoksa / sıfırla denirse" başlangıç noktasıdır
(`.cursorrules` KURAL 5).
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

DEFAULT_CONFIG: dict[str, Any] = {
    "server": {
        "host": "0.0.0.0",
        "port": 8000,
        "allowed_origins": ["*"],
    },
    # Kamera: üretimde Basler a2A2840-14gc BAS (2840x2840, 14 fps).
    # Geliştirme PC'sinde source="opencv" + device_index (index veya dosya yolu).
    "camera": {
        "source": "basler",
        "device_index": 0,
        "capture_backend": "auto",
        "serial_number": None,
        "exposure_time_us": 0,
        "gain_db": 0,
        "grab_timeout_ms": 15000,
        # GigE aktarım ayarları (yalnızca source="basler"): ağ/anahtar
        # donanımına göre ayarlanır, paket kaybını ve kare düşmesini engeller.
        "packet_size_bytes": 1500,
        "inter_packet_delay": 20000,
        "max_num_buffer": 20,
        "max_transfer_size": 65536,
        "frame_retention_us": 10000,
        "enable_resend_request": True,
        "capture_width": 2840,
        "capture_height": 2840,
        "requested_fps": 14,
        "viewfinder_width": 1280,
        "viewfinder_height": 1280,
        "viewfinder_target_fps": 20,
        "viewfinder_jpeg_quality": 80,
        "capture_jpeg_quality": 95,
    },
    # Ölçek: pixel_to_mm = 1 pikselin kaç mm olduğu (mm/px).
    # source="kinematic" değeri, kamera–robot kinematik kalibrasyonundan gelir.
    "scale": {
        "pixel_to_mm": None,
        "source": "manual",
        "camera_height_mm": None,
        "reference_distance_mm": None,
        "updated_at": None,
    },
    "robot": {
        "enabled": False,
        "ip": "192.168.58.2",
        "tool": 0,
        "user": 0,
        "default_vel": 20.0,
        "auto_connect": False,
        # Görüntü ekseninden robot eksenine geçiş: kameranın robota göre nasıl
        # monte edildiğine bağlıdır, kurulumda bir kez ölçülüp yazılır.
        "camera_axis_map": {"swap_xy": False, "sign_x": 1, "sign_y": 1},
    },
    "laser": {
        "enabled": False,
        "port": "COM3",
        "baudrate": 9600,
        "read_timeout_s": 0.5,
        "manual_distance_mm": None,
        "static_offset_mm": 0.0,
        # Lazer canlı okumaya geçene kadar düzlem yükseklikleri (mm) elle
        # girilir. Anahtarlar reçetenin düzlem kimlikleridir.
        "manual_plane_z_mm": {},
    },
    "measurement": {
        "active_recipe": "round_disk",
        "frame_count": 3,
        "frame_interval_ms": 80,
        "min_valid_frames": 2,
        "step_preview_width_px": 1080,
        "step_preview_jpeg_quality": 80,
    },
    "manual_measure": {
        "snap_origin_tolerance_px": 10,
        "snap_axis_tolerance_deg": 3,
        "line_hit_tolerance_px": 8,
    },
    "settings": {
        "unit": "mm",
    },
}


def get_default_config() -> dict[str, Any]:
    return deepcopy(DEFAULT_CONFIG)
