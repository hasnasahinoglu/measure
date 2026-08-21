"""API şemaları (Pydantic) — `docs/03-API_SPEC.md` ile birebir.

Config şeması (`FullConfigModel`) aynı zamanda `config.json` doğrulayıcısıdır:
Ayarlar panelinden gelen kısmi güncelleme, birleştirildikten sonra bu modelden
geçmek zorundadır.
"""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Unit = Literal["mm", "cm", "inç"]
CameraSource = Literal["basler", "opencv"]
ScaleSource = Literal["manual", "kinematic"]
MeasurementKind = Literal["circle", "segment"]


class ErrorResponse(BaseModel):
    error: bool = True
    code: str
    message: str


# --------------------------------------------------------------------------- #
# config.json
# --------------------------------------------------------------------------- #
class ServerConfig(BaseModel):
    host: str
    port: int = Field(ge=1, le=65535)
    allowed_origins: list[str]


class CameraConfig(BaseModel):
    source: CameraSource = "basler"
    # OpenCV kaynağı: kamera index'i (int) veya dosya/stream yolu (str).
    device_index: int | str = 0
    capture_backend: Literal["auto", "dshow", "msmf", "v4l2"] = "auto"
    # Basler kaynağı: boş ise bulunan ilk kamera kullanılır.
    serial_number: Optional[str] = None
    exposure_time_us: float = Field(default=0, ge=0)
    gain_db: float = Field(default=0, ge=0)
    grab_timeout_ms: int = Field(default=15000, ge=100, le=60000)
    # Basler GigE aktarım ayarları (0 → düğüme dokunulmaz, kamera varsayılanı).
    packet_size_bytes: int = Field(default=1500, ge=0, le=16000)
    inter_packet_delay: int = Field(default=20000, ge=0, le=1000000)
    max_num_buffer: int = Field(default=20, ge=0, le=500)
    max_transfer_size: int = Field(default=65536, ge=0, le=4194304)
    frame_retention_us: int = Field(default=10000, ge=0, le=10000000)
    enable_resend_request: bool = True
    capture_width: int = Field(ge=64, le=20000)
    capture_height: int = Field(ge=64, le=20000)
    requested_fps: float = Field(ge=0, le=1000)
    viewfinder_width: int = Field(ge=64, le=20000)
    viewfinder_height: int = Field(ge=64, le=20000)
    viewfinder_target_fps: float = Field(ge=1, le=120)
    viewfinder_jpeg_quality: int = Field(ge=10, le=100)
    capture_jpeg_quality: int = Field(ge=10, le=100)


class ScaleConfig(BaseModel):
    """`pixel_to_mm`: 1 pikselin karşılığı **mm** (mm/px)."""

    pixel_to_mm: Optional[float] = Field(default=None, gt=0)
    source: ScaleSource = "manual"
    camera_height_mm: Optional[float] = Field(default=None, gt=0)
    reference_distance_mm: Optional[float] = Field(default=None, gt=0)
    updated_at: Optional[str] = None
    # Kinematik kalibrasyonun eksen bazlı çıktıları (bilgi amaçlı).
    mm_per_px_x: Optional[float] = Field(default=None, gt=0)
    mm_per_px_y: Optional[float] = Field(default=None, gt=0)


class CameraAxisMap(BaseModel):
    """Görüntü ekseni → robot ekseni eşlemesi (kamera montajına özgü).

    `swap_xy` doğruysa görüntünün X kayması robotun Y'sine gider. İşaretler,
    piksel yönü ile robot yönünün ters olduğu durumları çözer.
    """

    swap_xy: bool = False
    sign_x: Literal[-1, 1] = 1
    sign_y: Literal[-1, 1] = 1


class RobotConfig(BaseModel):
    enabled: bool = False
    ip: str = "192.168.58.2"
    tool: int = Field(default=0, ge=0, le=15)
    user: int = Field(default=0, ge=0, le=15)
    default_vel: float = Field(default=20.0, gt=0, le=100)
    auto_connect: bool = False
    camera_axis_map: CameraAxisMap = Field(default_factory=CameraAxisMap)


class LaserConfig(BaseModel):
    enabled: bool = False
    port: str = "COM3"
    baudrate: int = Field(default=9600, ge=1200, le=1000000)
    read_timeout_s: float = Field(default=0.5, gt=0, le=10)
    manual_distance_mm: Optional[float] = Field(default=None, ge=0)
    static_offset_mm: float = Field(default=0.0, ge=-1000, le=1000)
    # Lazer canlı okuyana kadar düzlem yükseklikleri elle girilir:
    # {"<düzlem kimliği>": yükseklik_mm}. Anahtarları reçete tanımlar.
    manual_plane_z_mm: dict[str, float] = Field(default_factory=dict)


class MeasurementConfig(BaseModel):
    active_recipe: str = ""
    frame_count: int = Field(default=3, ge=1, le=15)
    frame_interval_ms: int = Field(default=80, ge=0, le=5000)
    min_valid_frames: int = Field(default=2, ge=1, le=15)
    step_preview_width_px: int = Field(default=1080, ge=240, le=4096)
    step_preview_jpeg_quality: int = Field(default=80, ge=10, le=100)


class ManualMeasureConfig(BaseModel):
    snap_origin_tolerance_px: float = Field(ge=0, le=200)
    snap_axis_tolerance_deg: float = Field(ge=0, le=45)
    line_hit_tolerance_px: float = Field(ge=1, le=200)


class AppSettingsBlock(BaseModel):
    unit: Unit = "mm"


class FullConfigModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    server: ServerConfig
    camera: CameraConfig
    scale: ScaleConfig
    robot: RobotConfig
    laser: LaserConfig
    measurement: MeasurementConfig
    manual_measure: ManualMeasureConfig
    settings: AppSettingsBlock


class SettingsUpdateResponse(BaseModel):
    config: FullConfigModel
    restart_required: list[str] = Field(default_factory=list)
    camera_restarting: bool = False


# --------------------------------------------------------------------------- #
# Ölçek / kalibrasyon
# --------------------------------------------------------------------------- #
class ScaleStatusResponse(BaseModel):
    is_set: bool
    pixel_to_mm: Optional[float] = None
    source: str = "manual"
    camera_height_mm: Optional[float] = None
    reference_distance_mm: Optional[float] = None
    updated_at: Optional[str] = None


class ScaleSetRequest(BaseModel):
    """Manuel ölçek girişi — kinematik kalibrasyon devreye girene kadar."""

    pixel_to_mm: float = Field(gt=0, description="1 pikselin karşılığı (mm)")
    camera_height_mm: Optional[float] = Field(default=None, gt=0)
    reference_distance_mm: Optional[float] = Field(default=None, gt=0)


# --------------------------------------------------------------------------- #
# Reçeteler
# --------------------------------------------------------------------------- #
class RecipeInfo(BaseModel):
    name: str
    display_name: str
    description: str = ""
    part_thickness_mm: float = 0.0
    requires_robot: bool = False
    requires_laser: bool = False


class RecipeListResponse(BaseModel):
    active_recipe: Optional[str] = None
    recipes: list[RecipeInfo] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Ölçüm
# --------------------------------------------------------------------------- #
class MeasurementItem(BaseModel):
    id: str
    label: str
    kind: MeasurementKind
    value: float
    unit: str
    value_px: float
    center_px: Optional[list[float]] = None
    from_px: Optional[list[float]] = None
    to_px: Optional[list[float]] = None
    meta: dict[str, Any] = Field(default_factory=dict)


class MeasurementStep(BaseModel):
    index: int
    name: str
    time_ms: float
    image_base64: str


class MeasureQuality(BaseModel):
    frames_captured: int
    frames_valid: int
    frames_used: int
    representative_frame_index: int
    aggregation: str


class MeasureRequest(BaseModel):
    """Reçete verilmezse aktif reçete kullanılır."""

    recipe: Optional[str] = None
    include_steps: bool = True


class MeasureResponse(BaseModel):
    recipe: RecipeInfo
    unit: str
    measurements: list[MeasurementItem]
    photo_base64: str
    steps: list[MeasurementStep] = Field(default_factory=list)
    quality: MeasureQuality
    scale: dict[str, Any] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)


class ManualMeasurementRequest(BaseModel):
    point_a_px: list[float] = Field(min_length=2, max_length=2)
    point_b_px: list[float] = Field(min_length=2, max_length=2)


class ManualMeasurementResponse(BaseModel):
    distance_px: float
    distance_value: float
    unit: str


# --------------------------------------------------------------------------- #
# Tanı
# --------------------------------------------------------------------------- #
class DiagnosticsResponse(BaseModel):
    timestamp: str
    camera: dict[str, Any]
    scale: dict[str, Any]
    robot: dict[str, Any]
    laser: dict[str, Any]
    recipes: dict[str, Any]
    measurement: dict[str, Any]
    manual_measure: dict[str, Any]
