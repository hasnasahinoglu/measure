"""Ölçüm servisi — reçeteyi çalıştıran orkestra şefi.

Akış:

1. Aktif (veya istenen) reçete çözülür.
2. Ölçek (`mm/px`) ve lazer Z ofseti toplanır.
3. Kameradan arka arkaya N ham kare alınır.
4. Her kare **bağımsız** olarak reçeteden geçirilir.
5. Ölçüm kimliği bazında **medyan** alınır, temsilci kare seçilir (outlier eleme).
6. Temsilci kare, adım kaydı açık şekilde bir kez daha işlenir → şelale görselleri.
7. Sonuç: medyan sayısal değerler + üzerine çizim yapılmış tek ham fotoğraf.

Reçete, kare yakalamayı veya kodlamayı bilmez; servis de görüntü işleme
yapmaz. Sınırlar bilinçli olarak keskindir.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Optional

import cv2
import numpy as np

from app.config_loader import load_config
from app.hardware.interfaces import RobotArm
from app.recipes.base import (
    MeasurementFailedError,
    MeasurementRecipe,
    RecipeContext,
    StepImage,
    StepRecorder,
)
from app.services import recipe_service
from app.services.camera_service import camera_service
from app.services.laser_service import laser_service
from app.services.robot_service import robot_service
from app.services.scale_service import scale_service
from app.units import normalize_unit
from app.vision import geometry as geo
from app.vision.aggregate import InsufficientValidFramesError, combine_samples
from app.vision.annotate import annotate
from app.vision.types import Measurement

logger = logging.getLogger(__name__)

RESULT_STEP_NAME = "Olcum sonucu"


class CameraUnavailableError(RuntimeError):
    """Kameradan hiç kare alınamadı."""


@dataclass
class MeasurementRun:
    """Bir "Ölç" isteğinin tüm çıktısı."""

    recipe: dict[str, Any]
    unit: str
    measurements: list[Measurement]
    photo_jpeg: bytes
    steps: list[dict[str, Any]]
    quality: dict[str, Any]
    scale: dict[str, Any]
    notes: list[str] = field(default_factory=list)

    def measurement_dicts(self) -> list[dict[str, Any]]:
        return [item.to_dict() for item in self.measurements]


def _measurement_config() -> dict[str, Any]:
    return dict(load_config().get("measurement", {}))


def _recipe_extras() -> dict[str, Any]:
    """Reçetelerin config'e ihtiyaç duyduğu makineye özgü değerler.

    Reçete `config.json`'ı kendisi okumaz (katman sınırı); ihtiyaç duyduğu
    değerler burada toplanıp `ctx.extras` ile enjekte edilir.
    """
    cfg = load_config()
    return {
        "robot_axis_map": dict(cfg.get("robot", {}).get("camera_axis_map", {}) or {}),
        "plane_z_mm": dict(cfg.get("laser", {}).get("manual_plane_z_mm", {}) or {}),
    }


def _build_context(
    frame: np.ndarray,
    recipe: MeasurementRecipe,
    mm_per_px: float,
    unit: str,
    laser_offset_mm: float,
    steps: StepRecorder,
    robot: Optional[RobotArm] = None,
    extras: Optional[dict[str, Any]] = None,
) -> RecipeContext:
    scale_info = scale_service.get_info()
    return RecipeContext(
        frame=frame,
        unit=unit,
        base_mm_per_px=mm_per_px,
        steps=steps,
        part_thickness_mm=float(recipe.part_thickness_mm),
        camera_height_mm=scale_info.camera_height_mm,
        reference_distance_mm=scale_info.reference_distance_mm,
        laser_offset_mm=laser_offset_mm,
        robot=robot,
        laser=laser_service.get_sensor(),
        extras=dict(extras or {}),
    )


def _encode_steps(
    steps: list[StepImage], preview_width: int, quality: int
) -> list[dict[str, Any]]:
    """Adım görsellerini şelale için küçültüp JPEG/base64'e çevirir.

    Ham kare 8 MP olabilir; şelalede o boyutta göndermek tarayıcıyı kilitler.
    Ölçüm motoru her zaman tam çözünürlükte çalışır, yalnızca **önizleme**
    küçültülür.
    """
    import base64

    encoded: list[dict[str, Any]] = []
    for index, step in enumerate(steps):
        image = geo.to_bgr(step.image)
        height, width = image.shape[:2]
        if preview_width > 0 and width > preview_width:
            scale = preview_width / float(width)
            image = cv2.resize(
                image,
                (preview_width, max(1, int(round(height * scale)))),
                interpolation=cv2.INTER_AREA,
            )
        ok, buffer = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
        if not ok:
            logger.warning("Adım görseli kodlanamadı: %s", step.name)
            continue
        encoded.append(
            {
                "index": index,
                "name": step.name,
                "time_ms": round(float(step.time_ms), 2),
                "image_base64": base64.b64encode(buffer.tobytes()).decode("ascii"),
            }
        )
    return encoded


class MeasurementService:
    def run(
        self, recipe_name: Optional[str] = None, include_steps: bool = True
    ) -> MeasurementRun:
        """Tek bir ölçüm turu çalıştırır (senkron; router thread'e devreder)."""
        recipe = recipe_service.resolve_recipe(recipe_name)
        mm_per_px = scale_service.require_mm_per_px()
        cfg = _measurement_config()
        unit = normalize_unit(load_config().get("settings", {}).get("unit"))

        frame_count = max(1, int(cfg.get("frame_count", 3)))
        interval_ms = max(0, int(cfg.get("frame_interval_ms", 80)))
        min_valid = max(1, min(int(cfg.get("min_valid_frames", 2)), frame_count))
        laser_offset_mm = laser_service.get_offset_mm()

        logger.info(
            "measure: recipe=%s frames=%s interval_ms=%s min_valid=%s "
            "mm_per_px=%.6f laser_offset_mm=%.3f unit=%s",
            recipe.name,
            frame_count,
            interval_ms,
            min_valid,
            mm_per_px,
            laser_offset_mm,
            unit,
        )

        frames = camera_service.capture_burst(frame_count, interval_ms)
        if not frames:
            raise CameraUnavailableError("Kameradan kare alınamadı.")

        # Robot yalnızca ilk kareye verilir: hizalama gibi fiziksel hareketler
        # bir ölçüm turunda bir kez yapılır, her kare için tekrarlanmaz.
        robot = robot_service.get_arm()
        extras = _recipe_extras()

        samples: list[tuple[np.ndarray, list[Measurement]]] = []
        notes: list[str] = []
        last_failure: Optional[MeasurementFailedError] = None
        for index, frame in enumerate(frames):
            ctx = _build_context(
                frame,
                recipe,
                mm_per_px,
                unit,
                laser_offset_mm,
                StepRecorder(enabled=False),
                robot=robot if index == 0 else None,
                extras=extras,
            )
            try:
                result = recipe.measure(ctx)
            except MeasurementFailedError as exc:
                last_failure = exc
                continue
            if not result.measurements:
                last_failure = MeasurementFailedError("Reçete hiç ölçüm üretmedi.")
                continue
            samples.append((frame, list(result.measurements)))
            # Notlar ilk geçerli kareden alınır: donanım komutları o karede verildi.
            if not notes:
                notes = list(result.notes)

        if not samples:
            logger.info(
                "measure: NO_OBJECT_DETECTED (recipe=%s, %s kare denendi)",
                recipe.name,
                len(frames),
            )
            raise last_failure or MeasurementFailedError("Ölçüm yapılamadı.")

        combined = combine_samples(
            samples, min_valid_frames=min_valid, frames_captured=len(frames)
        )
        representative: np.ndarray = combined.frame

        steps: list[StepImage] = []
        if include_steps:
            recorder = StepRecorder(enabled=True)
            ctx = _build_context(
                representative,
                recipe,
                mm_per_px,
                unit,
                laser_offset_mm,
                recorder,
                extras=extras,
            )
            try:
                recipe.measure(ctx)
            except MeasurementFailedError:
                # Temsilci kare zaten başarılı ölçülmüştü; ikinci geçişte
                # başarısız olması beklenmez, olursa sadece şelale eksik kalır.
                logger.warning("Adım kaydı sırasında reçete başarısız oldu.")
            steps = recorder.steps

        annotated = annotate(representative, combined.measurements)
        if include_steps:
            steps.append(StepImage(name=RESULT_STEP_NAME, image=annotated, time_ms=0.0))

        photo_jpeg = camera_service.encode_jpeg(
            annotated, camera_service.capture_jpeg_quality
        )
        if photo_jpeg is None:
            raise CameraUnavailableError("Sonuç fotoğrafı kodlanamadı.")

        encoded_steps = _encode_steps(
            steps,
            preview_width=int(cfg.get("step_preview_width_px", 1080)),
            quality=int(cfg.get("step_preview_jpeg_quality", 80)),
        )

        logger.info(
            "measure: ok recipe=%s measurements=%s frames_valid=%s/%s",
            recipe.name,
            [item.id for item in combined.measurements],
            combined.quality["frames_valid"],
            combined.quality["frames_captured"],
        )

        return MeasurementRun(
            recipe=recipe.describe(),
            unit=unit,
            measurements=combined.measurements,
            photo_jpeg=photo_jpeg,
            steps=encoded_steps,
            quality=combined.quality,
            scale=scale_service.get_info().as_dict()
            | {"laser_offset_mm": laser_offset_mm},
            notes=notes,
        )


measurement_service = MeasurementService()

__all__ = [
    "CameraUnavailableError",
    "InsufficientValidFramesError",
    "MeasurementRun",
    "MeasurementService",
    "measurement_service",
]
