"""
Pydantic şemaları — docs/03-API_SPEC.md
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


Unit = Literal["mm", "cm", "inç"]
DisplayMode = Literal["live", "photo"]
ResultDisplay = Literal["duration", "until_esc"]
ContourType = Literal["circle", "line"]


class ErrorResponse(BaseModel):
    error: bool = True
    code: str
    message: str


# --- Kalibrasyon (03-API_SPEC.md §2) ---

class CalibrationSetRequest(BaseModel):
    pixel_diameter: float = Field(..., gt=0)
    real_value: float = Field(..., gt=0)
    unit: Unit = "mm"


class CalibrationSetResponse(BaseModel):
    pixels_per_mm: float
    unit: Unit
    calibrated_at: datetime


class CalibrationStatusResponse(BaseModel):
    is_calibrated: bool
    pixels_per_mm: Optional[float] = None
    reference_real_diameter_mm: float
    calibrated_at: Optional[datetime] = None
    ui_circle_diameter_px: float
    ui_circle_step_px: float
    ui_circle_move_step_px: float = 5


# --- Ayarlar / tam config (03-API_SPEC.md §3) ---

class PhotoModeSettings(BaseModel):
    average_frame_count: int = Field(5, ge=1)
    result_display: ResultDisplay = "duration"
    result_display_seconds: int = Field(5, ge=1)


class ManualMeasureConfig(BaseModel):
    snap_origin_tolerance_px: float = Field(10, ge=0, le=200)
    snap_axis_tolerance_deg: float = Field(3, ge=0, le=45)
    line_hit_tolerance_px: float = Field(8, ge=1, le=100)


class ServerConfig(BaseModel):
    host: str = Field(..., min_length=1)
    port: int = Field(..., ge=1, le=65535)
    allowed_origins: list[str] = Field(default_factory=lambda: ["*"])


class CameraConfig(BaseModel):
    # int index veya video yolu (str)
    device_index: int | str
    capture_backend: Literal["auto", "dshow", "msmf", "v4l2"] = "auto"
    width: int = Field(..., ge=160, le=7680)
    height: int = Field(..., ge=120, le=4320)
    requested_fps: float = Field(..., gt=0, le=240)
    stream_target_fps: float = Field(..., gt=0, le=120)
    stream_jpeg_quality: int = Field(..., ge=1, le=100)
    snapshot_jpeg_quality: int = Field(..., ge=1, le=100)


class CalibrationConfig(BaseModel):
    pixels_per_mm: Optional[float] = Field(None, gt=0)
    reference_object: str = "1_try_coin"
    reference_real_diameter_mm: float = Field(26.15, gt=0)
    last_calibrated_at: Optional[str] = None
    ui_circle_diameter_px: float = Field(300, gt=0, le=10000)
    ui_circle_step_px: float = Field(2, gt=0, le=100)
    ui_circle_move_step_px: float = Field(5, gt=0, le=200)


class CvPipelineConfig(BaseModel):
    circularity_threshold: float = Field(0.85, ge=0, le=1)
    approx_epsilon_ratio: float = Field(0.01, ge=0.0001, le=0.5)
    min_contour_area: float = Field(500, ge=0)
    max_contour_area: float = Field(0, ge=0)
    min_edge_length_px: float = Field(20, ge=0)
    gaussian_blur_ksize: int = Field(5, ge=1, le=51)
    morph_kernel_size: int = Field(5, ge=1, le=51)
    morph_close_iterations: int = Field(1, ge=1, le=20)
    threshold_method: Literal["otsu", "adaptive"] = "otsu"
    adaptive_block_size: int = Field(11, ge=3, le=99)
    adaptive_c: float = Field(2, ge=-50, le=50)
    use_canny: bool = False
    canny_low: float = Field(50, ge=0, le=500)
    canny_high: float = Field(150, ge=0, le=500)
    invert_binary: bool = False
    use_clahe: bool = False
    clahe_clip_limit: float = Field(2.0, gt=0, le=40)
    clahe_tile_grid: int = Field(8, ge=2, le=64)
    exclude_border_contours: bool = True
    border_margin_px: int = Field(5, ge=0, le=200)
    object_selection: Literal["largest", "all"] = "largest"
    pipeline_hz: float = Field(8, gt=0, le=60)
    overlay_smoothing_window: int = Field(3, ge=1, le=30)
    photo_mode_frame_count: int = Field(10, ge=1, le=120)
    photo_mode_capture_interval_ms: int = Field(50, ge=0, le=5000)
    photo_mode_aggregation: Literal["mean", "median"] = "median"
    photo_mode_outlier_reject_ratio: float = Field(0, ge=0, le=1)
    photo_mode_min_valid_frames: int = Field(5, ge=1, le=120)


class AppSettingsBlock(BaseModel):
    unit: Unit = "mm"
    display_mode: DisplayMode = "live"
    photo_mode: PhotoModeSettings = Field(default_factory=PhotoModeSettings)


class FullConfigModel(BaseModel):
    """config.json'un tamamı — GET /api/settings yanıt gövdesi."""

    server: ServerConfig
    camera: CameraConfig
    calibration: CalibrationConfig
    cv_pipeline: CvPipelineConfig
    manual_measure: ManualMeasureConfig
    settings: AppSettingsBlock


class FullConfigUpdateRequest(BaseModel):
    """PUT /api/settings — kısmi; gönderilmeyen üst bölümler korunur."""

    server: Optional[ServerConfig] = None
    camera: Optional[CameraConfig] = None
    calibration: Optional[CalibrationConfig] = None
    cv_pipeline: Optional[CvPipelineConfig] = None
    manual_measure: Optional[ManualMeasureConfig] = None
    settings: Optional[AppSettingsBlock] = None


class SettingsUpdateResponse(BaseModel):
    config: FullConfigModel
    restart_required: list[str] = Field(default_factory=list)
    camera_restarted: bool = False
    camera_restarting: bool = False


# Geriye uyumluluk (eski düz şema tüketicileri)
class SettingsModel(BaseModel):
    unit: Unit = "mm"
    display_mode: DisplayMode = "live"
    photo_mode: PhotoModeSettings = Field(default_factory=PhotoModeSettings)
    manual_measure: Optional[ManualMeasureConfig] = None


class PhotoModeSettingsUpdate(BaseModel):
    average_frame_count: Optional[int] = Field(None, ge=1)
    result_display: Optional[ResultDisplay] = None
    result_display_seconds: Optional[int] = Field(None, ge=1)


class SettingsUpdateRequest(BaseModel):
    """Eski kısmi şema — FullConfigUpdateRequest tercih edilir."""

    unit: Optional[Unit] = None
    display_mode: Optional[DisplayMode] = None
    photo_mode: Optional[PhotoModeSettingsUpdate] = None


# --- Tanı (03-API_SPEC.md — GET /api/diagnostics) ---

class DiagnosticsCamera(BaseModel):
    is_available: bool
    is_restarting: bool = False
    device_index: int | str
    capture_backend: str
    resolution: dict
    fps: Optional[float] = None
    requested_fps: float = 0
    stream_target_fps: float = 0


class DiagnosticsCalibration(BaseModel):
    is_calibrated: bool
    pixels_per_mm: Optional[float] = None
    last_calibrated_at: Optional[str] = None
    reference_real_diameter_mm: Optional[float] = None


class DiagnosticsWebsocket(BaseModel):
    measurements_active_connections: int = 0


class DiagnosticsResponse(BaseModel):
    timestamp: str
    camera: DiagnosticsCamera
    calibration: DiagnosticsCalibration
    cv_pipeline: dict
    photo_mode: dict
    manual_measure: dict
    websocket: DiagnosticsWebsocket


# --- Ölçüm (03-API_SPEC.md §4) ---

class MeasurementItem(BaseModel):
    id: str
    contour_type: ContourType
    # circle
    center_px: Optional[list[float]] = None
    diameter_value: Optional[float] = None
    diameter_px: Optional[float] = None
    # line
    from_px: Optional[list[float]] = None
    to_px: Optional[list[float]] = None
    length_value: Optional[float] = None
    length_px: Optional[float] = None


class MeasurementsMessage(BaseModel):
    timestamp: datetime
    unit: Unit
    measurements: list[MeasurementItem]


class PhotoDisplayInfo(BaseModel):
    mode: ResultDisplay
    seconds: Optional[int] = None


class PhotoQualityInfo(BaseModel):
    frames_captured: int
    frames_valid: int
    frames_used: int
    frames_rejected: int
    frames_failed_detection: int = 0
    aggregation: Literal["mean", "median"]
    stddev_by_id: dict[str, float] = Field(default_factory=dict)


class PhotoMeasurementResponse(BaseModel):
    photo_base64: str
    unit: Unit
    measurements: list[MeasurementItem]
    display: PhotoDisplayInfo
    quality: Optional[PhotoQualityInfo] = None


class ManualMeasurementRequest(BaseModel):
    point_a_px: list[float] = Field(..., min_length=2, max_length=2)
    point_b_px: list[float] = Field(..., min_length=2, max_length=2)


class ManualMeasurementResponse(BaseModel):
    distance_px: float
    distance_value: float
    unit: Unit
