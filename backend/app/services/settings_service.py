"""Ayar servisi — `config.json` üzerinde doğrulanmış kısmi güncelleme.

Kurallar:

- Gelen yama mevcut config ile birleştirilir, `FullConfigModel`'den geçmezse
  hiçbir şey yazılmaz (yarım/geçersiz config oluşmaz).
- `scale` bölümünün tek yazarı `scale_service`'tir; Ayarlar panelinden gelen
  ölçek alanları yok sayılır (tek yazar ilkesi).
- Kamera ayarı değişirse kamera arka planda yeniden başlatılır; istek beklemez.
- `server` değişikliği yeniden başlatma gerektirir (yanıtta bildirilir).
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Optional

from pydantic import ValidationError

from app.config_defaults import get_default_config
from app.config_loader import load_config, save_config
from app.models.schemas import FullConfigModel
from app.services.camera_service import camera_service

_TOP_LEVEL = frozenset(
    {
        "server",
        "camera",
        "scale",
        "robot",
        "laser",
        "measurement",
        "manual_measure",
        "settings",
    }
)


class SettingsValidationError(Exception):
    def __init__(self, message: str, details: Optional[list] = None) -> None:
        self.message = message
        self.details = details or []
        super().__init__(message)


def get_full_config() -> dict[str, Any]:
    return deepcopy(load_config())


def _deep_merge(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in patch.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = deepcopy(value)
    return merged


def _normalize_patch(raw: dict[str, Any]) -> dict[str, Any]:
    patch = deepcopy(raw)

    # Kolaylık: {"unit": "cm"} → {"settings": {"unit": "cm"}}
    if "unit" in patch and "settings" not in patch:
        patch["settings"] = {"unit": patch.pop("unit")}

    unknown = set(patch.keys()) - _TOP_LEVEL
    if unknown:
        raise SettingsValidationError(
            f"Bilinmeyen üst alan(lar): {', '.join(sorted(unknown))}"
        )

    # Ölçek yalnızca kalibrasyon uç noktasından yazılır.
    patch.pop("scale", None)
    return patch


def update_full_config(raw_patch: dict[str, Any]) -> dict[str, Any]:
    if not raw_patch:
        raise SettingsValidationError("Boş güncelleme gövdesi.")

    patch = _normalize_patch(raw_patch)
    if not patch:
        raise SettingsValidationError("Güncellenecek alan yok.")

    merged = _deep_merge(load_config(), patch)
    try:
        validated = FullConfigModel.model_validate(merged)
    except ValidationError as exc:
        raise SettingsValidationError("Geçersiz ayar değeri.", details=exc.errors()) from exc

    save_config(validated.model_dump(mode="json"))

    restart_required: list[str] = ["server"] if "server" in patch else []
    camera_restarting = False
    if "camera" in patch:
        camera_service.restart_async()
        camera_restarting = True

    return {
        "config": get_full_config(),
        "restart_required": restart_required,
        "camera_restarting": camera_restarting,
    }


def reset_to_defaults(preserve_scale: bool = True) -> dict[str, Any]:
    """Varsayılanlara döner; ölçek (kalibrasyon sonucu) korunur."""
    defaults = get_default_config()
    current = load_config()
    if preserve_scale:
        defaults["scale"] = deepcopy(current.get("scale", defaults["scale"]))
    # Aktif reçete seçimi bir "ayar" değil, operatörün o anki işidir.
    defaults["measurement"]["active_recipe"] = current.get("measurement", {}).get(
        "active_recipe", defaults["measurement"]["active_recipe"]
    )

    try:
        validated = FullConfigModel.model_validate(defaults)
    except ValidationError as exc:
        raise SettingsValidationError("Varsayılan config geçersiz.", details=exc.errors()) from exc

    save_config(validated.model_dump(mode="json"))
    camera_service.restart_async()
    return {
        "config": get_full_config(),
        "restart_required": ["server"],
        "camera_restarting": True,
    }
