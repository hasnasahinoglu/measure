/**
 * Kumpas — genel uygulama state'i, ekran geçişleri, sistem banner'ı.
 *
 * Mimari (docs/02-ARCHITECTURE.md): vizör canlıdır ama üzerinde CV yoktur.
 * Ölçüm, "Ölç" butonuyla tetiklenir ve backend'deki **reçete modülü** tarafından
 * yapılır. Arayüzde CV parametresi (blur/eşik/morfoloji) yoktur — sadece reçete
 * seçilir.
 */

const API_BASE = "http://localhost:8000";

const state = {
  unit: "mm",
  /** GET /api/calibration/status yanıtı — ölçek (mm/px) durumu. */
  scale: {
    is_set: false,
    pixel_to_mm: null,
    source: "manual",
    camera_height_mm: null,
    reference_distance_mm: null,
    updated_at: null,
  },
  /** Backend'de kayıtlı reçete modülleri (GET /api/recipes). */
  recipes: [],
  activeRecipe: null,
  /** Son başarılı ölçüm — adımlar şelalesi ve manuel ekran bunu kullanır. */
  lastMeasurement: null,
};

function isScaleSet() {
  return Boolean(state.scale?.is_set);
}

function showToast(message, durationMs = 2500) {
  const toast = document.getElementById("toast");
  if (!toast) return;
  toast.textContent = message;
  toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => toast.classList.add("hidden"), durationMs);
}

/**
 * Üst sistem banner'ı — kamera yeniden bağlanma / restart uyarıları.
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
  document.getElementById(screenId)?.classList.remove("hidden");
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

/** Ölçek durumunu backend'den alır ve buna bağlı arayüzü tazeler. */
async function refreshScaleStatus() {
  try {
    const res = await fetch(`${API_BASE}/api/calibration/status`);
    if (!res.ok) return;
    state.scale = await res.json();
  } catch (_) {
    /* backend henüz ayakta olmayabilir */
  }
  if (typeof renderScalePanel === "function") renderScalePanel();
  if (typeof updateMeasureButtonState === "function") updateMeasureButtonState();
}

function initNavbar() {
  document.getElementById("settings-toggle")?.addEventListener("click", (e) => {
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
    if (panel && !panel.classList.contains("hidden")) closeSettingsPanel();
  });

  document.getElementById("nav-scale-btn")?.addEventListener("click", () => {
    closeSettingsPanel();
    if (typeof openScaleScreen === "function") openScaleScreen();
  });

  document.getElementById("nav-steps-btn")?.addEventListener("click", () => {
    closeSettingsPanel();
    if (typeof openStepsScreen === "function") openStepsScreen();
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  initNavbar();
  setCameraStreamSources();
  await refreshScaleStatus();
  if (typeof loadRecipes === "function") await loadRecipes();
  showScreen("live-screen");
});
