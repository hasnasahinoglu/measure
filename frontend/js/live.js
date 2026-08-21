/**
 * Canlı ekran — vizör (düşük çözünürlük, CV yok) + "Ölç" (reçete ile ölçüm).
 * docs/02-ARCHITECTURE.md, docs/05-UI_SPEC.md §4.
 */

let measuring = false;

function setLiveStatusHint(text) {
  const el = document.getElementById("live-status-hint");
  if (!el) return;
  el.textContent = text || "";
  el.classList.toggle("hidden", !text);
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
  if (btn) btn.disabled = measuring;
  if (measuring) return;

  if (!isScaleSet()) {
    setLiveStatusHint("Ölçek tanımlı değil — üstteki Ölçek sekmesini kullanın");
  } else if (!state.activeRecipe) {
    setLiveStatusHint("Reçete seçilmedi — üstteki listeden bir parça seçin");
  } else {
    setLiveStatusHint("");
  }
}

/** Ölçüm satırı: daire için "Ø", çizgi/kenar için düz uzunluk. */
function formatMeasurement(item, fallbackUnit) {
  const unit = item.unit || fallbackUnit || "mm";
  const prefix = item.kind === "circle" ? "Ø " : "";
  return `${item.label}: ${prefix}${item.value} ${unit}`;
}

function showMeasureResult(data) {
  const panel = document.getElementById("measure-result");
  const img = document.getElementById("measure-result-photo");
  const list = document.getElementById("measure-result-values");
  if (!panel || !img || !list) return;

  img.src = `data:image/jpeg;base64,${data.photo_base64}`;

  list.innerHTML = "";
  (data.measurements || []).forEach((item) => {
    const li = document.createElement("li");
    li.textContent = formatMeasurement(item, data.unit);
    list.appendChild(li);
  });

  const recipeEl = document.getElementById("measure-result-recipe");
  if (recipeEl) {
    recipeEl.textContent = data.recipe?.display_name || data.recipe?.name || "";
  }

  const qualityEl = document.getElementById("measure-result-quality");
  if (qualityEl) {
    const q = data.quality || {};
    const parts = [
      `Kare: ${q.frames_valid ?? "?"}/${q.frames_captured ?? "?"}`,
      q.aggregation === "median" ? "medyan" : q.aggregation,
    ];
    if (data.scale?.mm_per_px) {
      parts.push(`${Number(data.scale.mm_per_px).toFixed(5)} mm/px`);
    }
    qualityEl.textContent = parts.filter(Boolean).join(" · ");
  }

  const notesEl = document.getElementById("measure-result-notes");
  if (notesEl) {
    const notes = data.notes || [];
    notesEl.textContent = notes.join(" · ");
    notesEl.classList.toggle("hidden", notes.length === 0);
  }

  const stepsBtn = document.getElementById("measure-result-steps");
  if (stepsBtn) stepsBtn.disabled = !(data.steps || []).length;

  panel.classList.remove("hidden");
}

function closeMeasureResult() {
  document.getElementById("measure-result")?.classList.add("hidden");
}

async function runMeasure() {
  if (measuring) return;
  if (!isScaleSet()) {
    showToast("Ölçek tanımlı değil — önce üstteki Ölçek sekmesini kullanın");
    return;
  }

  measuring = true;
  updateMeasureButtonState();
  setLiveLoading(true, "Ölçülüyor… kareler yakalanıyor");

  try {
    const res = await fetch(`${API_BASE}/api/measure`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ recipe: state.activeRecipe, include_steps: true }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || "Ölçüm başarısız");

    state.lastMeasurement = data;
    showMeasureResult(data);
    if (typeof renderSteps === "function") renderSteps();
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

  document.getElementById("measure-btn")?.addEventListener("click", () => runMeasure());
  document
    .getElementById("measure-result-close")
    ?.addEventListener("click", () => closeMeasureResult());
  document.getElementById("measure-result-steps")?.addEventListener("click", () => {
    closeMeasureResult();
    if (typeof openStepsScreen === "function") openStepsScreen();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const panel = document.getElementById("measure-result");
    if (panel && !panel.classList.contains("hidden")) closeMeasureResult();
  });

  updateMeasureButtonState();
}

document.addEventListener("DOMContentLoaded", () => {
  initLiveScreen();
});
