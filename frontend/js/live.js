/**
 * Canlı ekran — Vizör (düşük çözünürlük, CV yok) + Burst Ölçüm ("Ölç" butonu).
 * docs/02-ARCHITECTURE.md, docs/05-UI_SPEC.md §4.
 */

let measuring = false;

function setLiveStatusHint(text) {
  const el = document.getElementById("live-status-hint");
  if (!el) return;
  if (!text) {
    el.classList.add("hidden");
    el.textContent = "";
    return;
  }
  el.textContent = text;
  el.classList.remove("hidden");
}

function setLiveLoading(on, text) {
  const el = document.getElementById("live-loading");
  if (!el) return;
  const label = document.getElementById("live-loading-text");
  if (label && text) label.textContent = text;
  el.classList.toggle("hidden", !on);
  el.setAttribute("aria-hidden", on ? "false" : "true");
}

function updateMeasureButtonState() {
  const btn = document.getElementById("measure-btn");
  if (!btn) return;
  btn.disabled = measuring;
  if (!measuring) {
    setLiveStatusHint(
      state.isCalibrated ? "" : "Kalibrasyon gerekli — üstteki Kalibrasyon sekmesini kullanın"
    );
  }
}

function formatMeasurementLabel(m, unit) {
  if (m.contour_type === "circle") {
    return `Ø ${m.diameter_value} ${unit} · ${m.id}`;
  }
  return `${m.length_value} ${unit} · ${m.id}`;
}

function showMeasureResult(data) {
  const panel = document.getElementById("measure-result");
  const img = document.getElementById("measure-result-photo");
  const list = document.getElementById("measure-result-values");
  const qualityEl = document.getElementById("measure-result-quality");
  if (!panel || !img || !list) return;

  img.src = `data:image/jpeg;base64,${data.photo_base64}`;
  list.innerHTML = "";
  (data.measurements || []).forEach((m) => {
    const li = document.createElement("li");
    li.textContent = formatMeasurementLabel(m, data.unit || state.unit || "mm");
    list.appendChild(li);
  });

  const q = data.quality || {};
  if (qualityEl) {
    const stdParts = Object.entries(q.stddev_by_id || {}).map(
      ([id, v]) => `σ(${id})=${Number(v).toFixed(3)}`
    );
    qualityEl.textContent =
      `Kullanılan kare: ${q.frames_valid ?? "?"}/${q.frames_captured ?? "?"}` +
      (stdParts.length ? ` · ${stdParts.join(", ")}` : "");
  }

  panel.classList.remove("hidden");
}

function closeMeasureResult() {
  document.getElementById("measure-result")?.classList.add("hidden");
}

async function runMeasure() {
  if (measuring) return;
  if (!state.isCalibrated) {
    showToast("Kalibrasyon gerekli — önce üstteki Kalibrasyon sekmesini kullanın");
    return;
  }

  measuring = true;
  updateMeasureButtonState();
  setLiveLoading(true, "Ölçülüyor… kareler yakalanıyor");

  try {
    const res = await fetch(`${API_BASE}/api/measure`, { method: "POST" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.message || "Ölçüm başarısız");
    }

    state.lastMeasurement = { unit: data.unit, measurements: data.measurements };
    showMeasureResult(data);
  } catch (err) {
    showToast(err.message || "Ölçüm başarısız");
  } finally {
    measuring = false;
    setLiveLoading(false);
    updateMeasureButtonState();
  }
}

function initLiveScreen() {
  const img = document.getElementById("camera-stream");
  if (!img) return;

  bindCameraStream(img);

  document.getElementById("measure-btn")?.addEventListener("click", () => {
    runMeasure();
  });
  document.getElementById("measure-result-close")?.addEventListener("click", () => {
    closeMeasureResult();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const panel = document.getElementById("measure-result");
    if (panel && !panel.classList.contains("hidden")) {
      closeMeasureResult();
    }
  });

  updateMeasureButtonState();
}

document.addEventListener("DOMContentLoaded", () => {
  initLiveScreen();
});
