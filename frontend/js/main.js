/**
 * Kumpas — Genel uygulama state'i, ekran geçişleri, sistem banner.
 * Mimari: Vizör (canlı, CV yok) + Burst Ölçüm ("Ölç" butonu) — docs/02-ARCHITECTURE.md.
 */

const API_BASE = "http://localhost:8000";

const state = {
  unit: "mm",
  isCalibrated: false,
  referenceObjectName: "1 TL",
  referenceRealDiameterMm: 26.15,
  uiCircleDiameterPx: 300,
  uiCircleStepPx: 2,
  uiCircleMoveStepPx: 5,
  /** Son başarılı burst ölçümü — manuel ölçüm ekranında orijin ipucu için. */
  lastMeasurement: null,
  /** ADIM 3 — Cisim/Reçete yönetimi (recipes.js) */
  activeRecipeName: null,
  recipes: [],
};

function showToast(message, durationMs = 2500) {
  const toast = document.getElementById("toast");
  if (!toast) return;
  toast.textContent = message;
  toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => toast.classList.add("hidden"), durationMs);
}

/**
 * Üst sistem banner'ı — restart / kamera / kalibrasyon uyarıları.
 * @param {string} message
 * @param {"info"|"warn"|"danger"} [tone]
 * @param {{ sticky?: boolean, durationMs?: number }} [opts]
 */
function showAppBanner(message, tone = "info", opts = {}) {
  const el = document.getElementById("app-banner");
  if (!el) return;
  el.textContent = message;
  el.classList.remove("hidden", "tone-info", "tone-warn", "tone-danger");
  el.classList.add(`tone-${tone}`);
  clearTimeout(showAppBanner._timer);
  if (!opts.sticky) {
    const ms = opts.durationMs ?? 6000;
    showAppBanner._timer = setTimeout(() => hideAppBanner(), ms);
  }
}

function hideAppBanner() {
  document.getElementById("app-banner")?.classList.add("hidden");
}

function showScreen(screenId) {
  document.querySelectorAll(".screen").forEach((el) => el.classList.add("hidden"));
  const target = document.getElementById(screenId);
  if (target) target.classList.remove("hidden");
}

function setCameraStreamSources() {
  bindAllCameraStreams();
}

function closeSettingsPanel() {
  document.getElementById("settings-panel")?.classList.add("hidden");
}

function toggleSettingsPanel() {
  document.getElementById("settings-panel")?.classList.toggle("hidden");
}

async function refreshCalibrationStatus() {
  try {
    const res = await fetch(`${API_BASE}/api/calibration/status`);
    if (!res.ok) return;
    const data = await res.json();
    state.isCalibrated = Boolean(data.is_calibrated);
    state.referenceObjectName = data.reference_object ?? state.referenceObjectName;
    state.referenceRealDiameterMm = data.reference_real_diameter_mm ?? 26.15;
    state.uiCircleDiameterPx = data.ui_circle_diameter_px ?? 300;
    state.uiCircleStepPx = data.ui_circle_step_px ?? 2;
    state.uiCircleMoveStepPx = data.ui_circle_move_step_px ?? 5;
    if (typeof updateMeasureButtonState === "function") updateMeasureButtonState();
  } catch (_) {
    /* backend henüz ayakta olmayabilir */
  }
}

function initNavbar() {
  const toggle = document.getElementById("settings-toggle");
  toggle?.addEventListener("click", (e) => {
    e.stopPropagation();
    toggleSettingsPanel();
  });

  document.addEventListener("click", (e) => {
    const panel = document.getElementById("settings-panel");
    const toggleBtn = document.getElementById("settings-toggle");
    if (!panel || panel.classList.contains("hidden")) return;
    if (panel.contains(e.target) || toggleBtn?.contains(e.target)) return;
    closeSettingsPanel();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const panel = document.getElementById("settings-panel");
    if (panel && !panel.classList.contains("hidden")) {
      closeSettingsPanel();
    }
  });

  document.getElementById("nav-calibration-btn")?.addEventListener("click", () => {
    closeSettingsPanel();
    if (typeof openCalibrationScreen === "function") openCalibrationScreen();
  });

  document.getElementById("nav-recipe-page-btn")?.addEventListener("click", () => {
    closeSettingsPanel();
    if (typeof openRecipeScreen === "function") openRecipeScreen();
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  initNavbar();
  setCameraStreamSources();
  await refreshCalibrationStatus();
  if (typeof loadRecipesIntoNavbar === "function") await loadRecipesIntoNavbar();
  showScreen("live-screen");
});
