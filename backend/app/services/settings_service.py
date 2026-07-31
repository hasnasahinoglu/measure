"""
Tam config okuma/yazma — docs/03-API_SPEC.md §3, Konfigürasyon Kuralı.

Kamera değişikliği → camera_service.restart_async() (PUT bloklanmaz;
yanıtta camera_restarting=true). Sunucu → restart_required.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Optional

from pydantic import ValidationError

from app.config_defaults import get_default_config
from app.config_loader import load_config, save_config
from app.models.schemas import FullConfigModel
from app.services.camera_service import camera_service

_CALIBRATION_READONLY = frozenset({"pixels_per_mm", "last_calibrated_at"})
_TOP_LEVEL = frozenset(
    {"server", "camera", "calibration", "cv_pipeline", "manual_measure", "settings"}
)


class SettingsValidationError(Exception):
    def __init__(self, message: str, details: Optional[list] = None) -> None:
        self.message = message
        self.details = details or []
        super().__init__(message)


def get_full_config() -> dict[str, Any]:
    return deepcopy(load_config())


def _deep_merge(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(base)
    for key, value in patch.items():
        if key in out and isinstance(out[key], dict) and isinstance(value, dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = deepcopy(value)
    return out


def _strip_calibration_readonly(cal_patch: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in cal_patch.items() if k not in _CALIBRATION_READONLY}


def _normalize_patch(raw: dict[str, Any]) -> dict[str, Any]:
    patch = deepcopy(raw)

    # Eski düz şema → settings
    flat_keys = {"unit", "display_mode", "photo_mode"}
    if flat_keys & set(patch.keys()) and "settings" not in patch:
        settings_patch: dict[str, Any] = {}
        if "unit" in patch:
            settings_patch["unit"] = patch.pop("unit")
        if "display_mode" in patch:
            settings_patch["display_mode"] = patch.pop("display_mode")
        if "photo_mode" in patch:
            settings_patch["photo_mode"] = patch.pop("photo_mode")
        patch["settings"] = settings_patch

    unknown = set(patch.keys()) - _TOP_LEVEL
    if unknown:
        raise SettingsValidationError(
            f"Bilinmeyen üst alan(lar): {', '.join(sorted(unknown))}"
        )

    if "calibration" in patch and isinstance(patch["calibration"], dict):
        patch["calibration"] = _strip_calibration_readonly(patch["calibration"])
        if not patch["calibration"]:
            patch.pop("calibration", None)

    return patch


def update_full_config(raw_patch: dict[str, Any]) -> dict[str, Any]:
    if not raw_patch:
        raise SettingsValidationError("Boş güncelleme gövdesi.")

    patch = _normalize_patch(raw_patch)
    if not patch:
        raise SettingsValidationError("Güncellenecek alan yok.")

    current = load_config()
    merged = _deep_merge(current, patch)

    try:
        validated = FullConfigModel.model_validate(merged)
    except ValidationError as exc:
        raise SettingsValidationError(
            "Geçersiz ayar değeri.",
            details=exc.errors(),
        ) from exc

    new_config = validated.model_dump(mode="json")
    save_config(new_config)

    restart_required: list[str] = []
    camera_restarting = False

    if "server" in patch:
        restart_required.append("server")

    if "camera" in patch:
        camera_service.restart_async()
        camera_restarting = True

    return {
        "config": get_full_config(),
        "restart_required": restart_required,
        "camera_restarted": False,
        "camera_restarting": camera_restarting,
    }


def reset_to_defaults(preserve_calibration_result: bool = True) -> dict[str, Any]:
    defaults = get_default_config()
    if preserve_calibration_result:
        current = load_config()
        cal = current.get("calibration", {})
        defaults["calibration"]["pixels_per_mm"] = cal.get("pixels_per_mm")
        defaults["calibration"]["last_calibrated_at"] = cal.get("last_calibrated_at")

    try:
        validated = FullConfigModel.model_validate(defaults)
    except ValidationError as exc:
        raise SettingsValidationError(
            "Varsayılan config geçersiz.",
            details=exc.errors(),
        ) from exc

    save_config(validated.model_dump(mode="json"))
    camera_service.restart_async()
    return {
        "config": get_full_config(),
        "restart_required": ["server"],
        "camera_restarted": False,
        "camera_restarting": True,
    }
