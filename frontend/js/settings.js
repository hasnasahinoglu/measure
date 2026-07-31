/**
 * Ayarlar paneli — tüm config.json (M7)
 * GET/PUT /api/settings → tam yapı
 */

let cachedFullConfig = null;

function getByPath(obj, path) {
  return path.split(".").reduce((o, k) => (o == null ? undefined : o[k]), obj);
}

function setByPath(obj, path, value) {
  const parts = path.split(".");
  let cur = obj;
  for (let i = 0; i < parts.length - 1; i++) {
    const p = parts[i];
    if (cur[p] == null || typeof cur[p] !== "object") cur[p] = {};
    cur = cur[p];
  }
  cur[parts[parts.length - 1]] = value;
}

function coerceDeviceIndex(raw) {
  const t = String(raw).trim();
  if (t === "") return 0;
  if (/^-?\d+$/.test(t)) return Number.parseInt(t, 10);
  return t;
}

function fillSettingsForm(config) {
  cachedFullConfig = config;
  const form = document.getElementById("settings-form");
  if (!form || !config) return;

  form.querySelectorAll("[data-path]").forEach((el) => {
    const path = el.getAttribute("data-path");
    let value = getByPath(config, path);
    if (el.getAttribute("data-type") === "csv" && Array.isArray(value)) {
      value = value.join(", ");
    }
    if (el.type === "checkbox") {
      el.checked = Boolean(value);
    } else if (el.type === "radio") {
      el.checked = String(value) === el.value;
    } else if (value != null) {
      el.value = String(value);
    }
  });

  const ppm = document.getElementById("settings-ppm-ro");
  const calAt = document.getElementById("settings-cal-at-ro");
  if (ppm) ppm.value = config.calibration?.pixels_per_mm ?? "—";
  if (calAt) calAt.value = config.calibration?.last_calibrated_at ?? "—";

  togglePhotoSettingsVisibility();
}

function collectSettingsPatch() {
  const form = document.getElementById("settings-form");
  const patch = {};
  form.querySelectorAll("[data-path]").forEach((el) => {
    const path = el.getAttribute("data-path");
    if (el.type === "radio" && !el.checked) return;

    let value;
    if (el.type === "checkbox") {
      value = el.checked;
    } else if (el.getAttribute("data-type") === "csv") {
      value = String(el.value)
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
    } else if (el.type === "number") {
      value = el.value === "" ? null : Number(el.value);
    } else if (path === "camera.device_index") {
      value = coerceDeviceIndex(el.value);
    } else {
      value = el.value;
    }
    setByPath(patch, path, value);
  });
  return patch;
}

function applyConfigToAppState(config) {
  if (!config?.settings) return;
  state.unit = config.settings.unit || "mm";
  state.displayMode = config.settings.display_mode || "live";
  state.photoMode = config.settings.photo_mode || state.photoMode;
  if (config.manual_measure) state.manualMeasure = config.manual_measure;
  if (config.calibration) {
    state.referenceRealDiameterMm =
      config.calibration.reference_real_diameter_mm ?? state.referenceRealDiameterMm;
    state.uiCircleDiameterPx =
      config.calibration.ui_circle_diameter_px ?? state.uiCircleDiameterPx;
    state.uiCircleStepPx =
      config.calibration.ui_circle_step_px ?? state.uiCircleStepPx;
    state.uiCircleMoveStepPx =
      config.calibration.ui_circle_move_step_px ?? state.uiCircleMoveStepPx;
  }
  if (typeof applyDisplayModeUI === "function") applyDisplayModeUI();
}

function setSettingsStatus(text, isError = false) {
  const el = document.getElementById("settings-form-status");
  if (!el) return;
  el.textContent = text || "";
  el.classList.toggle("is-error", Boolean(isError));
}

async function loadSettingsIntoPanel() {
  try {
    const res = await fetch(`${API_BASE}/api/settings`);
    if (!res.ok) return;
    const data = await res.json();
    // Yeni tam şema veya (beklenmez) eski düz şema
    if (data.settings) {
      fillSettingsForm(data);
      applyConfigToAppState(data);
    } else if (data.unit) {
      applyConfigToAppState({
        settings: {
          unit: data.unit,
          display_mode: data.display_mode,
          photo_mode: data.photo_mode,
        },
        manual_measure: data.manual_measure,
      });
    }
  } catch (_) {
    /* backend yok */
  }
}

function togglePhotoSettingsVisibility() {
  const block = document.getElementById("settings-photo-fields");
  if (!block) return;
  const mode =
    document.querySelector('input[data-path="settings.display_mode"]:checked')?.value ||
    "live";
  block.classList.toggle("hidden", mode !== "photo");
}

async function persistSettings(partial) {
  const res = await fetch(`${API_BASE}/api/settings`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(partial),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = data.details?.[0]?.msg || data.message || "Ayarlar kaydedilemedi";
    throw new Error(detail);
  }
  const config = data.config || data;
  fillSettingsForm(config);
  applyConfigToAppState(config);
  if (data.camera_restarting || data.camera_restarted) {
    if (typeof setCameraStreamSources === "function") {
      setTimeout(() => setCameraStreamSources(), 800);
    }
    if (typeof showAppBanner === "function") {
      showAppBanner(
        "Kamera yeniden bağlanıyor — görüntü kısa süre kesilebilir.",
        "warn",
        { sticky: false, durationMs: 8000 }
      );
    }
  }
  if (data.restart_required?.includes("server")) {
    if (typeof showAppBanner === "function") {
      showAppBanner(
        "Bu değişiklik için backend yeniden başlatılmalı (host/port/CORS).",
        "danger",
        { sticky: true }
      );
    }
    showToast("Sunucu ayarı kaydedildi — backend yeniden başlatılmalı");
  }
  return data;
}

function initSettingsPanel() {
  document.getElementById("settings-panel-close")?.addEventListener("click", () => {
    closeSettingsPanel();
  });

  document.getElementById("btn-reference-setup")?.addEventListener("click", () => {
    closeSettingsPanel();
    if (typeof openCalibrationScreen === "function") openCalibrationScreen();
  });

  document.querySelectorAll('input[data-path="settings.display_mode"]').forEach((el) => {
    el.addEventListener("change", togglePhotoSettingsVisibility);
  });

  document.getElementById("settings-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    setSettingsStatus("Kaydediliyor…");
    try {
      const patch = collectSettingsPatch();
      const result = await persistSettings(patch);
      let msg = "Ayarlar kaydedildi.";
      if (result.camera_restarting) msg += " Kamera yeniden bağlanıyor…";
      else if (result.camera_restarted) msg += " Kamera yeniden bağlandı.";
      if (result.restart_required?.length) {
        msg += ` Backend restart gerekli: ${result.restart_required.join(", ")}.`;
      }
      setSettingsStatus(msg);
      showToast(msg);
    } catch (err) {
      setSettingsStatus(err.message || "Kayıt başarısız", true);
      showToast(err.message || "Kayıt başarısız");
    }
  });

  document.getElementById("settings-reset")?.addEventListener("click", async () => {
    if (!window.confirm("Ayarlar varsayılana sıfırlansın mı? (Kalibrasyon oranı korunur)")) {
      return;
    }
    setSettingsStatus("Sıfırlanıyor…");
    try {
      const res = await fetch(`${API_BASE}/api/settings/reset`, { method: "POST" });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.message || "Sıfırlama başarısız");
      fillSettingsForm(data.config);
      applyConfigToAppState(data.config);
      if (typeof setCameraStreamSources === "function") {
        setTimeout(() => setCameraStreamSources(), 800);
      }
      if (data.camera_restarting && typeof showAppBanner === "function") {
        showAppBanner("Kamera yeniden bağlanıyor…", "warn");
      }
      if (data.restart_required?.includes("server") && typeof showAppBanner === "function") {
        showAppBanner(
          "Bu değişiklik için backend yeniden başlatılmalı (host/port/CORS).",
          "danger",
          { sticky: true }
        );
      }
      setSettingsStatus("Varsayılanlara sıfırlandı.");
      showToast("Varsayılanlara sıfırlandı");
    } catch (err) {
      setSettingsStatus(err.message || "Sıfırlama başarısız", true);
    }
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  initSettingsPanel();
  await loadSettingsIntoPanel();
});
