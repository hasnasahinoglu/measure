/**
 * Cisim/Reçete (Recipe) yönetimi + Reçete/Pipeline şelale (waterfall) sayfası.
 * docs/05-UI_SPEC.md (Navbar §1, Reçete/Pipeline sayfası), docs/03-API_SPEC.md §6/§7.
 *
 * pixels_per_mm KASITLI OLARAK reçetenin bir parçasıdır (optik perspektif
 * hatası) — bir reçete aktifleştirildiğinde cv_pipeline + pixels_per_mm +
 * referans bilgisi TEK adımda canlı config'e yazılır; operatörden yeniden
 * kalibrasyon istenmez.
 */

let pipelineDebugTimer = null;

function getRecipeSelectEls() {
  return {
    select: document.getElementById("navbar-recipe-select"),
    saveAsBtn: document.getElementById("recipe-save-as-btn"),
    saveBtn: document.getElementById("recipe-save-btn"),
    deleteBtn: document.getElementById("recipe-delete-btn"),
  };
}

function updateRecipeCrudButtons() {
  const { saveBtn, deleteBtn } = getRecipeSelectEls();
  const hasActive = Boolean(state.activeRecipeName);
  if (saveBtn) saveBtn.disabled = !hasActive;
  if (deleteBtn) deleteBtn.disabled = !hasActive;
}

function populateRecipeSelect() {
  const { select } = getRecipeSelectEls();
  if (!select) return;
  const current = state.activeRecipeName || "";
  select.innerHTML = "";
  const emptyOpt = document.createElement("option");
  emptyOpt.value = "";
  emptyOpt.textContent = "— Reçete Seçilmedi —";
  select.appendChild(emptyOpt);
  (state.recipes || []).forEach((r) => {
    const opt = document.createElement("option");
    opt.value = r.name;
    opt.textContent = r.name;
    select.appendChild(opt);
  });
  select.value = current;
  updateRecipeCrudButtons();
}

async function loadRecipesIntoNavbar() {
  try {
    const res = await fetch(`${API_BASE}/api/recipes`);
    if (!res.ok) return;
    const data = await res.json();
    state.recipes = data.recipes || [];
    state.activeRecipeName = data.active_recipe_name || null;
    populateRecipeSelect();
  } catch (_) {
    /* backend henüz ayakta olmayabilir */
  }
}

function refreshRecipeScreenActiveLabel() {
  const el = document.getElementById("recipe-screen-active-label");
  if (el) el.textContent = state.activeRecipeName || "— (kaydedilmemiş) —";
}

async function activateRecipe(name) {
  if (!name) {
    state.activeRecipeName = null;
    updateRecipeCrudButtons();
    refreshRecipeScreenActiveLabel();
    return;
  }
  try {
    const res = await fetch(`${API_BASE}/api/recipes/${encodeURIComponent(name)}/activate`, {
      method: "POST",
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || "Reçete etkinleştirilemedi");

    state.activeRecipeName = data.active_recipe_name;
    applyFullConfigEverywhere(data.config);
    await refreshCalibrationStatus();
    populateRecipeSelect();
    refreshRecipeScreenActiveLabel();

    const refObj = data.config?.calibration?.reference_object;
    const refSuffix = refObj && String(refObj).trim() ? ` (Referans: ${refObj})` : "";
    showToast(`Reçete etkinleştirildi: ${data.active_recipe_name}${refSuffix}`);

    const recipeScreen = document.getElementById("recipe-screen");
    if (recipeScreen && !recipeScreen.classList.contains("hidden")) {
      runPipelineDebug();
    }
  } catch (err) {
    showToast(err.message || "Reçete etkinleştirilemedi");
    populateRecipeSelect();
  }
}

function collectCurrentCvPipeline() {
  const form = document.getElementById("recipe-pipeline-form");
  const patch = collectFormPatch(form);
  const formCv = patch.cv_pipeline || {};
  // Form henüz doldurulmamışsa (ör. sayfa yeni açıldı) sayısal alanlar boş
  // (null) gelir — bunlar cachedFullConfig'teki geçerli değerleri EZMESİN.
  const merged = { ...(cachedFullConfig?.cv_pipeline || {}) };
  Object.keys(formCv).forEach((key) => {
    const value = formCv[key];
    if (value !== null && value !== undefined && value !== "") {
      merged[key] = value;
    }
  });
  return merged;
}

function buildRecipeSavePayload() {
  const cal = cachedFullConfig?.calibration || {};
  return {
    reference_object: cal.reference_object || state.referenceObjectName || "1 TL",
    reference_real_diameter_mm: cal.reference_real_diameter_mm ?? state.referenceRealDiameterMm ?? 26.15,
    pixels_per_mm: cal.pixels_per_mm ?? null,
    cv_pipeline: collectCurrentCvPipeline(),
  };
}

function openRecipeSaveDialog() {
  const dialog = document.getElementById("recipe-save-dialog");
  const nameInput = document.getElementById("recipe-save-name-input");
  const ppmPreview = document.getElementById("recipe-save-ppm-preview");
  const errorEl = document.getElementById("recipe-save-error");
  if (!dialog) return;

  const payload = buildRecipeSavePayload();
  if (!payload.pixels_per_mm) {
    showToast("Önce kalibrasyon yapın — pixels_per_mm olmadan reçete kaydedilemez.");
    return;
  }
  if (nameInput) nameInput.value = "";
  if (ppmPreview) ppmPreview.textContent = payload.pixels_per_mm.toFixed(4);
  errorEl?.classList.add("hidden");
  dialog.classList.remove("hidden");
  nameInput?.focus();
}

function closeRecipeSaveDialog() {
  document.getElementById("recipe-save-dialog")?.classList.add("hidden");
}

async function confirmRecipeSaveAs() {
  const nameInput = document.getElementById("recipe-save-name-input");
  const errorEl = document.getElementById("recipe-save-error");
  const name = (nameInput?.value || "").trim();
  if (!name) {
    if (errorEl) {
      errorEl.textContent = "Reçete adı gerekli.";
      errorEl.classList.remove("hidden");
    }
    return;
  }

  const payload = buildRecipeSavePayload();
  try {
    const res = await fetch(`${API_BASE}/api/recipes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, ...payload }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || "Reçete kaydedilemedi");

    state.recipes = data.recipes || [];
    closeRecipeSaveDialog();
    showToast(`Reçete kaydedildi: ${name}`);
    await activateRecipe(name);
  } catch (err) {
    if (errorEl) {
      errorEl.textContent = err.message || "Reçete kaydedilemedi";
      errorEl.classList.remove("hidden");
    }
  }
}

async function overwriteActiveRecipe() {
  const name = state.activeRecipeName;
  if (!name) {
    showToast("Önce bir reçete seçin veya 'Yeni / Farklı Kaydet' kullanın.");
    return;
  }
  const payload = buildRecipeSavePayload();
  if (!payload.pixels_per_mm) {
    showToast("Önce kalibrasyon yapın — pixels_per_mm olmadan reçete kaydedilemez.");
    return;
  }
  try {
    const res = await fetch(`${API_BASE}/api/recipes/${encodeURIComponent(name)}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || "Reçete güncellenemedi");
    state.recipes = data.recipes || [];
    showToast(`Reçete güncellendi: ${name}`);
    await activateRecipe(name);
  } catch (err) {
    showToast(err.message || "Reçete güncellenemedi");
  }
}

async function deleteActiveRecipe() {
  const name = state.activeRecipeName;
  if (!name) return;
  if (!window.confirm(`"${name}" reçetesi silinsin mi? Bu işlem geri alınamaz.`)) return;
  try {
    const res = await fetch(`${API_BASE}/api/recipes/${encodeURIComponent(name)}`, {
      method: "DELETE",
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || "Reçete silinemedi");
    state.recipes = data.recipes || [];
    state.activeRecipeName = data.active_recipe_name || null;
    populateRecipeSelect();
    refreshRecipeScreenActiveLabel();
    showToast(`Reçete silindi: ${name}`);
  } catch (err) {
    showToast(err.message || "Reçete silinemedi");
  }
}

/* --- Reçete / Pipeline sayfası — şelale (waterfall) önizleme --- */

function setWaterfallStatus(text, isWarn = false) {
  const el = document.getElementById("waterfall-status");
  if (!el) return;
  el.textContent = text || "";
  el.classList.toggle("is-warn", Boolean(isWarn));
}

function renderWaterfall(data) {
  const stack = document.getElementById("waterfall-stack");
  if (!stack) return;
  stack.innerHTML = "";
  (data.steps || []).forEach((step, idx) => {
    const card = document.createElement("figure");
    card.className = "waterfall-card";
    const img = document.createElement("img");
    img.src = `data:image/jpeg;base64,${step.image_base64}`;
    img.alt = step.step;
    const caption = document.createElement("figcaption");
    const nameSpan = document.createElement("span");
    nameSpan.className = "waterfall-step-name";
    nameSpan.textContent = `${idx + 1}. ${step.step}`;
    const timeSpan = document.createElement("span");
    timeSpan.className = "waterfall-step-time";
    timeSpan.textContent = `${step.time_ms.toFixed(1)} ms`;
    caption.appendChild(nameSpan);
    caption.appendChild(timeSpan);
    card.appendChild(img);
    card.appendChild(caption);
    stack.appendChild(card);
  });

  if (data.detected) {
    setWaterfallStatus(`Nesne bulundu · ${data.measurements.length} ölçüm`);
  } else {
    setWaterfallStatus("Nesne bulunamadı — ayarları kontrol edin", true);
  }
}

async function runPipelineDebug() {
  const form = document.getElementById("recipe-pipeline-form");
  if (!form) return;
  const cvPipeline = collectCurrentCvPipeline();
  setWaterfallStatus("Hesaplanıyor…");
  try {
    const res = await fetch(`${API_BASE}/api/debug-pipeline`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cv_pipeline: cvPipeline }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || "Önizleme başarısız");
    renderWaterfall(data);
  } catch (err) {
    setWaterfallStatus(err.message || "Önizleme başarısız", true);
  }
}

function schedulePipelineDebugRun() {
  clearTimeout(pipelineDebugTimer);
  pipelineDebugTimer = setTimeout(runPipelineDebug, 350);
}

async function captureNewTestFrame() {
  setWaterfallStatus("Yeni kare çekiliyor…");
  try {
    const res = await fetch(`${API_BASE}/api/debug-pipeline/capture`, { method: "POST" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.message || "Kare çekilemedi");
    showToast("Yeni test karesi çekildi.");
  } catch (err) {
    showToast(err.message || "Kare çekilemedi");
  }
  runPipelineDebug();
}

function openRecipeScreen() {
  showScreen("recipe-screen");
  refreshRecipeScreenActiveLabel();
  const form = document.getElementById("recipe-pipeline-form");
  if (form && cachedFullConfig) {
    fillFormFromConfig(form, cachedFullConfig);
    applyConditionalVisibility(form);
  }
  runPipelineDebug();
}

function closeRecipeScreen() {
  showScreen("live-screen");
}

function initRecipeScreen() {
  const form = document.getElementById("recipe-pipeline-form");
  form?.addEventListener("input", () => {
    applyConditionalVisibility(form);
    schedulePipelineDebugRun();
  });
  form?.addEventListener("change", () => {
    applyConditionalVisibility(form);
    schedulePipelineDebugRun();
  });

  document.getElementById("recipe-capture-test-frame")?.addEventListener("click", () => {
    captureNewTestFrame();
  });
  document.getElementById("recipe-screen-close")?.addEventListener("click", () => {
    closeRecipeScreen();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const screen = document.getElementById("recipe-screen");
    if (screen && !screen.classList.contains("hidden")) {
      closeRecipeScreen();
    }
  });
}

function initRecipeNavbar() {
  const { select, saveAsBtn, saveBtn, deleteBtn } = getRecipeSelectEls();
  select?.addEventListener("change", (e) => {
    activateRecipe(e.target.value || null);
  });
  saveAsBtn?.addEventListener("click", () => openRecipeSaveDialog());
  saveBtn?.addEventListener("click", () => overwriteActiveRecipe());
  deleteBtn?.addEventListener("click", () => deleteActiveRecipe());

  document.getElementById("recipe-save-confirm")?.addEventListener("click", () => {
    confirmRecipeSaveAs();
  });
  document.getElementById("recipe-save-cancel")?.addEventListener("click", () => {
    closeRecipeSaveDialog();
  });
  document.getElementById("recipe-save-name-input")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      confirmRecipeSaveAs();
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initRecipeNavbar();
  initRecipeScreen();
});
