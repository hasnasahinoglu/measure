/**
 * Ölçek (mm/px) ekranı — docs/05-UI_SPEC.md §6, docs/03-API_SPEC.md §2.
 *
 * Tek geçerli otomatik yöntem **kinematik kalibrasyondur**: kamera sabitken
 * robot X ve Y ekseninde bilinen bir mesafe kaydırılır, görüntüdeki piksel
 * kaymasından `pixel_to_mm` bulunur. O akış henüz uygulanmadı; bu ekran şimdilik
 * ölçeğin elle girilmesini ve mevcut durumun görülmesini sağlar.
 *
 * Eski "referans nesne / ekrandaki daireyi elle oturt" akışı kaldırılmıştır.
 */

function formatScaleValue(value, digits = 5) {
  return Number.isFinite(value) ? Number(value).toFixed(digits) : "—";
}

function renderScalePanel() {
  const scale = state.scale || {};

  const statusEl = document.getElementById("scale-status");
  if (statusEl) {
    statusEl.textContent = scale.is_set ? "Ölçek tanımlı" : "Ölçek tanımlı değil";
    statusEl.classList.toggle("is-warn", !scale.is_set);
  }

  const setText = (id, text) => {
    const el = document.getElementById(id);
    if (el) el.textContent = text;
  };
  setText("scale-mm-per-px", formatScaleValue(scale.pixel_to_mm));
  setText(
    "scale-px-per-mm",
    scale.pixel_to_mm ? formatScaleValue(1 / scale.pixel_to_mm, 2) : "—"
  );
  setText("scale-source", scale.source === "kinematic" ? "kinematik" : "manuel");
  setText("scale-camera-height", scale.camera_height_mm ?? "—");
  setText("scale-updated-at", scale.updated_at ?? "—");

  const input = document.getElementById("scale-mm-per-px-input");
  if (input && scale.pixel_to_mm && document.activeElement !== input) {
    input.value = scale.pixel_to_mm;
  }
  const heightInput = document.getElementById("scale-camera-height-input");
  if (heightInput && scale.camera_height_mm && document.activeElement !== heightInput) {
    heightInput.value = scale.camera_height_mm;
  }
}

function setScaleError(message) {
  const el = document.getElementById("scale-error");
  if (!el) return;
  el.textContent = message || "";
  el.classList.toggle("hidden", !message);
}

/** "0,05" gibi virgüllü girişleri de kabul eder. */
function parseDecimal(raw) {
  const text = String(raw ?? "").trim().replace(",", ".");
  if (!text) return NaN;
  return Number.parseFloat(text);
}

async function submitManualScale() {
  const mmPerPx = parseDecimal(document.getElementById("scale-mm-per-px-input")?.value);
  const cameraHeight = parseDecimal(
    document.getElementById("scale-camera-height-input")?.value
  );

  if (!Number.isFinite(mmPerPx) || mmPerPx <= 0) {
    setScaleError("mm/px pozitif bir sayı olmalı.");
    return;
  }

  const payload = { pixel_to_mm: mmPerPx };
  if (Number.isFinite(cameraHeight) && cameraHeight > 0) {
    payload.camera_height_mm = cameraHeight;
  }

  setScaleError("");
  try {
    const res = await fetch(`${API_BASE}/api/calibration/scale`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || "Ölçek kaydedilemedi");
    state.scale = data;
    renderScalePanel();
    if (typeof updateMeasureButtonState === "function") updateMeasureButtonState();
    showToast("Ölçek kaydedildi");
  } catch (err) {
    setScaleError(err.message || "Ölçek kaydedilemedi");
  }
}

async function runKinematicCalibration() {
  setScaleError("");
  try {
    const res = await fetch(`${API_BASE}/api/calibration/kinematic`, { method: "POST" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || "Kinematik kalibrasyon yapılamadı");
    state.scale = data;
    renderScalePanel();
    showToast("Kinematik kalibrasyon tamamlandı");
  } catch (err) {
    setScaleError(err.message || "Kinematik kalibrasyon yapılamadı");
  }
}

async function openScaleScreen() {
  await refreshScaleStatus();
  setScaleError("");
  showScreen("scale-screen");
}

function closeScaleScreen() {
  showScreen("live-screen");
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("scale-save")?.addEventListener("click", submitManualScale);
  document
    .getElementById("scale-kinematic")
    ?.addEventListener("click", runKinematicCalibration);
  document.getElementById("scale-close")?.addEventListener("click", closeScaleScreen);

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const screen = document.getElementById("scale-screen");
    if (screen && !screen.classList.contains("hidden")) closeScaleScreen();
  });
});
