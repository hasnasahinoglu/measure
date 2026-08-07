"""
Pydantic şemaları — docs/03-API_SPEC.md

Mimari: Vizör (düşük çözünürlük, CV yok) + Burst Ölçüm (4K, "Ölç" ile tetiklenir).
Canlı/Foto modu ayrımı yoktur (docs/02-ARCHITECTURE.md).
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator


Unit = Literal["mm", "cm", "inç"]
ContourType = Literal["circle", "line"]


class ErrorResponse(BaseModel):
    error: bool = True
    code: str
    message: str


# --- Kalibrasyon (03-API_SPEC.md §2) ---

class CalibrationCaptureResponse(BaseModel):
    """POST /api/calibration/capture — 4K kalibrasyon fotoğrafı."""

    photo_base64: str
    width: int
    height: int


class CalibrationSetRequest(BaseModel):
    pixel_diameter: float = Field(..., gt=0)
    real_value: float = Field(..., gt=0)
    unit: Unit = "mm"
    # Operatörün Kalibrasyon ekranında serbest metin olarak girdiği isim
    # (docs/05-UI_SPEC.md §3 — artık "1 TL" kod içinde hardcode değildir).
    reference_object: Optional[str] = Field(None, min_length=1, max_length=80)


class CalibrationSetResponse(BaseModel):
    pixels_per_mm: float
    unit: Unit
    reference_object: str
    calibrated_at: datetime


class CalibrationStatusResponse(BaseModel):
    is_calibrated: bool
    pixels_per_mm: Optional[float] = None
    reference_object: str
    reference_real_diameter_mm: float
    calibrated_at: Optional[datetime] = None
    ui_circle_diameter_px: float
    ui_circle_step_px: float
    ui_circle_move_step_px: float = 5


class CalibrationAutoFitResponse(BaseModel):
    """POST /api/calibration/auto-fit — Otsu eşikleme + `cv2.findContours` ile
    bulunan en büyük (alan) konturun `minEnclosingCircle`'ı (piksel). Ölçüm/
    birim dönüşümü yok. `raw_width`/`raw_height`, analiz edilen ham karenin
    boyutudur — frontend'in kendi `img.naturalWidth`'ine güvenmeden (yükleme
    zamanlaması riski) doğru ölçek/kırpma sınırını hesaplaması içindir."""

    cx: float
    cy: float
    r: float
    raw_width: int
    raw_height: int


# --- Ayarlar / tam config (03-API_SPEC.md §3) ---

class ManualMeasureConfig(BaseModel):
    snap_origin_tolerance_px: float = Field(10, ge=0, le=200)
    snap_axis_tolerance_deg: float = Field(3, ge=0, le=45)
    line_hit_tolerance_px: float = Field(8, ge=1, le=100)


class ServerConfig(BaseModel):
    host: str = Field(..., min_length=1)
    port: int = Field(..., ge=1, le=65535)
    allowed_origins: list[str] = Field(default_factory=lambda: ["*"])


class CameraConfig(BaseModel):
    """Vizör (düşük çözünürlük, sadece MJPEG) ve burst-capture (4K ham) ayarları ayrıdır."""

    # int index veya video yolu (str)
    device_index: int | str
    capture_backend: Literal["auto", "dshow", "msmf", "v4l2"] = "auto"
    # Kamera donanımının sürekli okuduğu ham çözünürlük — burst ölçüm ve
    # kalibrasyon bu çözünürlükte çalışır (ör. 4K).
    capture_width: int = Field(..., ge=160, le=7680)
    capture_height: int = Field(..., ge=120, le=4320)
    requested_fps: float = Field(..., gt=0, le=240)
    # Sadece vizör (MJPEG stream) için düşürülmüş çözünürlük — CV işlemi yapılmaz.
    viewfinder_width: int = Field(..., ge=160, le=7680)
    viewfinder_height: int = Field(..., ge=120, le=4320)
    viewfinder_target_fps: float = Field(..., gt=0, le=120)
    viewfinder_jpeg_quality: int = Field(..., ge=1, le=100)
    # Burst ölçüm sonucu / kalibrasyon fotoğrafı / manuel ölçüm snapshot'ı için kalite.
    capture_jpeg_quality: int = Field(..., ge=1, le=100)


class CalibrationConfig(BaseModel):
    pixels_per_mm: Optional[float] = Field(None, gt=0)
    reference_object: str = "1 TL"
    reference_real_diameter_mm: float = Field(26.15, gt=0)
    last_calibrated_at: Optional[str] = None
    ui_circle_diameter_px: float = Field(300, gt=0, le=10000)
    ui_circle_step_px: float = Field(2, gt=0, le=100)
    ui_circle_move_step_px: float = Field(5, gt=0, le=200)


class CvPipelineConfig(BaseModel):
    circularity_threshold: float = Field(0.85, ge=0, le=1)
    min_contour_area: float = Field(500, ge=0)
    max_contour_area: float = Field(0, ge=0)
    gaussian_blur_ksize: int = Field(5, ge=1, le=51)
    use_morphology: bool = True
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


class MeasurementConfig(BaseModel):
    """Burst ölçüm ayarları (docs/04-CV_PIPELINE.md §6)."""

    burst_frame_count: int = Field(3, ge=1, le=10)
    burst_capture_interval_ms: int = Field(80, ge=0, le=5000)
    burst_min_valid_frames: int = Field(2, ge=1, le=10)

    @model_validator(mode="after")
    def _check_min_valid(self) -> "MeasurementConfig":
        if self.burst_min_valid_frames > self.burst_frame_count:
            raise ValueError(
                "burst_min_valid_frames, burst_frame_count'tan büyük olamaz"
            )
        return self


class AppSettingsBlock(BaseModel):
    unit: Unit = "mm"


class PipelineDebugConfig(BaseModel):
    """Reçete/Pipeline şelale önizlemesi — sadece görüntü aktarım kalitesi.

    Asıl ölçüm motoru her zaman 4K çalışır; bu alanlar yalnızca operatöre
    gösterilen küçültülmüş önizleme görüntülerini etkiler.
    """

    preview_width_px: int = Field(1080, ge=160, le=3840)
    preview_jpeg_quality: int = Field(80, ge=1, le=100)


class FullConfigModel(BaseModel):
    """config.json'un tamamı — GET /api/settings yanıt gövdesi."""

    server: ServerConfig
    camera: CameraConfig
    calibration: CalibrationConfig
    cv_pipeline: CvPipelineConfig
    measurement: MeasurementConfig
    manual_measure: ManualMeasureConfig
    settings: AppSettingsBlock
    pipeline_debug: PipelineDebugConfig


class FullConfigUpdateRequest(BaseModel):
    """PUT /api/settings — kısmi; gönderilmeyen üst bölümler korunur."""

    server: Optional[ServerConfig] = None
    camera: Optional[CameraConfig] = None
    calibration: Optional[CalibrationConfig] = None
    cv_pipeline: Optional[CvPipelineConfig] = None
    measurement: Optional[MeasurementConfig] = None
    manual_measure: Optional[ManualMeasureConfig] = None
    settings: Optional[AppSettingsBlock] = None
    pipeline_debug: Optional[PipelineDebugConfig] = None


class SettingsUpdateResponse(BaseModel):
    config: FullConfigModel
    restart_required: list[str] = Field(default_factory=list)
    camera_restarted: bool = False
    camera_restarting: bool = False


# --- Tanı (03-API_SPEC.md — GET /api/diagnostics) ---

class DiagnosticsCamera(BaseModel):
    is_available: bool
    is_restarting: bool = False
    device_index: int | str
    capture_backend: str
    capture_resolution: dict
    viewfinder_resolution: dict
    fps: Optional[float] = None
    requested_fps: float = 0
    viewfinder_target_fps: float = 0


class DiagnosticsCalibration(BaseModel):
    is_calibrated: bool
    pixels_per_mm: Optional[float] = None
    last_calibrated_at: Optional[str] = None
    reference_real_diameter_mm: Optional[float] = None


class DiagnosticsResponse(BaseModel):
    timestamp: str
    camera: DiagnosticsCamera
    calibration: DiagnosticsCalibration
    cv_pipeline: dict
    measurement: dict
    manual_measure: dict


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


class BurstQualityInfo(BaseModel):
    frames_captured: int
    frames_valid: int
    frames_no_detection: int = 0
    stddev_by_id: dict[str, float] = Field(default_factory=dict)


class MeasureResponse(BaseModel):
    """POST /api/measure — burst ölçüm sonucu (annotated 4K fotoğraf + medyan değerler)."""

    photo_base64: str
    unit: Unit
    measurements: list[MeasurementItem]
    quality: BurstQualityInfo


class ManualMeasurementRequest(BaseModel):
    point_a_px: list[float] = Field(..., min_length=2, max_length=2)
    point_b_px: list[float] = Field(..., min_length=2, max_length=2)


class ManualMeasurementResponse(BaseModel):
    distance_px: float
    distance_value: float
    unit: Unit


# --- Reçete (Recipe) — recipes.json, docs/03-API_SPEC.md §6 ---
#
# pixels_per_mm KASITLI OLARAK reçetenin bir parçasıdır: endüstriyel
# kameralarda optik perspektif (paraksiyel) hatası nedeniyle farklı
# kalınlıktaki/boydaki parçalar farklı çalışma mesafesinde durur, dolayısıyla
# piksel/mm oranı fikstüre (dolayısıyla reçeteye) özeldir — global/tek bir
# değer DEĞİLDİR (bkz. docs/04-CV_PIPELINE.md §6.1).


class RecipeSavePayload(BaseModel):
    reference_object: str = Field(..., min_length=1, max_length=80)
    reference_real_diameter_mm: float = Field(..., gt=0)
    pixels_per_mm: float = Field(..., gt=0)
    cv_pipeline: CvPipelineConfig


class RecipeCreateRequest(RecipeSavePayload):
    name: str = Field(..., min_length=1, max_length=60)


class RecipeModel(RecipeSavePayload):
    name: str


class RecipeListResponse(BaseModel):
    active_recipe_name: Optional[str] = None
    recipes: list[RecipeModel] = Field(default_factory=list)


class RecipeActivateResponse(BaseModel):
    config: FullConfigModel
    active_recipe_name: str


# --- Reçete/Pipeline Şelale (Waterfall) Debug — docs/04-CV_PIPELINE.md §8 ---


class PipelineDebugRequest(BaseModel):
    """Kaydedilmemiş taslak cv_pipeline ayarları — config.json'a YAZILMAZ."""

    cv_pipeline: CvPipelineConfig


class PipelineDebugStep(BaseModel):
    step: str
    time_ms: float
    image_base64: str


class PipelineDebugResponse(BaseModel):
    steps: list[PipelineDebugStep]
    detected: bool
    measurements: list[MeasurementItem] = Field(default_factory=list)


class PipelineDebugCaptureResponse(BaseModel):
    width: int
    height: int
