/**
 * Ayarlar paneli + paylaşılan form yardımcıları (M7, M11 — Operatör HMI).
 * GET/PUT /api/settings → tam yapı.
 *
 * Donanım (device_index/capture_backend), sunucu (host/port) ve manuel ölçüm
 * hassasiyet ayarları operatör panelinden KALDIRILDI — sadece config.json
 * içinde kalır (AGENTS.md Konfigürasyon Kuralı — makineye özgü değerler UI'da
 * gösterilmez, ama hâlâ config.json üzerinden okunur/yazılır).
 * CV Pipeline ayarları artık burada değil, "Reçete / Pipeline" sayfasındadır
 * (recipes.js) — ama aynı `fillFormFromConfig`/`collectFormPatch` altyapısını
 * paylaşır.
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

/** Bir <form> içindeki tüm [data-path] alanlarını config değerleriyle doldurur. */
function fillFormFromConfig(form, config) {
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
}

/** Bir <form> içindeki [data-path] alanlarından iç içe bir patch nesnesi üretir. */
function collectFormPatch(form) {
  const patch = {};
  if (!form) return patch;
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

/** Radio grupları dahil, bir [data-path] alanının GÜNCEL değerini okur. */
function getFormPathValue(form, path) {
  if (!form) return undefined;
  const els = form.querySelectorAll(`[data-path="${path}"]`);
  if (!els.length) return undefined;
  if (els[0].type === "radio") {
    for (const el of els) {
      if (el.checked) return el.value;
    }
    return undefined;
  }
  if (els[0].type === "checkbox") return els[0].checked;
  return els[0].value;
}

/**
 * ADIM 4 — mantıksal gruplama: `data-show-if="path"` (truthy/checkbox) veya
 * `data-show-if-value="path=deger"` (radio/select eşitliği) taşıyan elemanları
 * koşula göre gizler/gösterir. Reçete/Pipeline formunda mutually-exclusive
 * ayarları (Otsu/Adaptive, CLAHE, Canny) sadeleştirmek için kullanılır.
 */
function applyConditionalVisibility(form) {
  if (!form) return;
  form.querySelectorAll("[data-show-if]").forEach((el) => {
    const path = el.getAttribute("data-show-if");
    const value = getFormPathValue(form, path);
    el.classList.toggle("hidden", !value);
  });
  form.querySelectorAll("[data-show-if-value]").forEach((el) => {
    const [path, expected] = el.getAttribute("data-show-if-value").split("=");
    const value = getFormPathValue(form, path);
    el.classList.toggle("hidden", String(value) !== expected);
  });
}

function fillSettingsForm(config) {
  fillFormFromConfig(document.getElementById("settings-form"), config);
}

function collectSettingsPatch() {
  return collectFormPatch(document.getElementById("settings-form"));
}

function applyConfigToAppState(config) {
  cachedFullConfig = config;
  if (!config?.settings) return;
  state.unit = config.settings.unit || "mm";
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
    state.referenceObjectName =
      config.calibration.reference_object ?? state.referenceObjectName;
  }
}

/** Tam config alındığında/güncellendiğinde TÜM formları + app state'i senkronlar. */
function applyFullConfigEverywhere(config) {
  if (!config) return;
  applyConfigToAppState(config);
  fillFormFromConfig(document.getElementById("settings-form"), config);
  const recipeForm = document.getElementById("recipe-pipeline-form");
  if (recipeForm) {
    fillFormFromConfig(recipeForm, config);
    applyConditionalVisibility(recipeForm);
  }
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
    if (data.settings) {
      applyFullConfigEverywhere(data);
    }
  } catch (_) {
    /* backend yok */
  }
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
  applyFullConfigEverywhere(config);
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
  if (data.restart_required?.length) {
    if (typeof showAppBanner === "function") {
      showAppBanner(
        "Bu değişiklik için backend yeniden başlatılmalı.",
        "danger",
        { sticky: true }
      );
    }
    showToast("Ayar kaydedildi — backend yeniden başlatılmalı");
  }
  return data;
}

function initSettingsPanel() {
  document.getElementById("settings-panel-close")?.addEventListener("click", () => {
    closeSettingsPanel();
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
      applyFullConfigEverywhere(data.config);
      if (typeof setCameraStreamSources === "function") {
        setTimeout(() => setCameraStreamSources(), 800);
      }
      if (data.camera_restarting && typeof showAppBanner === "function") {
        showAppBanner("Kamera yeniden bağlanıyor…", "warn");
      }
      if (data.restart_required?.length && typeof showAppBanner === "function") {
        showAppBanner(
          "Bu değişiklik için backend yeniden başlatılmalı.",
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
