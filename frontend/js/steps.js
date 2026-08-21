/**
 * Ölçüm adımları şelalesi (waterfall) — docs/05-UI_SPEC.md §7.
 *
 * Salt görüntüleme ekranı: son ölçümün **reçete adımlarını** (hizalama, kenar
 * bulma, sonuç…) sırayla gösterir. Burada ayarlanacak bir CV parametresi yoktur;
 * adımları reçete modülü belirler.
 */

function setStepsStatus(text, isWarn = false) {
  const el = document.getElementById("steps-status");
  if (!el) return;
  el.textContent = text || "";
  el.classList.toggle("is-warn", isWarn);
}

function renderSteps() {
  const stack = document.getElementById("steps-stack");
  if (!stack) return;

  const measurement = state.lastMeasurement;
  const steps = measurement?.steps || [];
  stack.innerHTML = "";

  const recipeEl = document.getElementById("steps-recipe");
  if (recipeEl) {
    recipeEl.textContent =
      measurement?.recipe?.display_name || measurement?.recipe?.name || "—";
  }

  if (!steps.length) {
    setStepsStatus(
      measurement
        ? "Bu ölçümde adım görüntüsü kaydedilmedi."
        : "Henüz ölçüm yapılmadı — canlı ekranda \"Ölç\" butonuna basın.",
      true
    );
    return;
  }

  const total = steps.reduce((sum, step) => sum + (step.time_ms || 0), 0);
  setStepsStatus(`${steps.length} adım · toplam ${total.toFixed(1)} ms`);

  steps.forEach((step) => {
    const card = document.createElement("figure");
    card.className = "waterfall-card";

    const img = document.createElement("img");
    img.src = `data:image/jpeg;base64,${step.image_base64}`;
    img.alt = step.name;
    img.loading = "lazy";

    const caption = document.createElement("figcaption");
    const name = document.createElement("span");
    name.className = "waterfall-step-name";
    name.textContent = `${step.index + 1}. ${step.name}`;
    const time = document.createElement("span");
    time.className = "waterfall-step-time";
    time.textContent = `${Number(step.time_ms || 0).toFixed(1)} ms`;
    caption.append(name, time);

    card.append(img, caption);
    stack.appendChild(card);
  });
}

function openStepsScreen() {
  renderSteps();
  showScreen("steps-screen");
}

function closeStepsScreen() {
  showScreen("live-screen");
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("steps-close")?.addEventListener("click", closeStepsScreen);

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const screen = document.getElementById("steps-screen");
    if (screen && !screen.classList.contains("hidden")) closeStepsScreen();
  });
});
