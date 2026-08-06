/**
 * Kalibrasyon ekranı — docs/05-UI_SPEC.md §3
 * Vizör yerine POST /api/calibration/capture ile alınan ham 4K fotoğraf üzerinde
 * çalışır (docs/02-ARCHITECTURE.md) — pixels_per_mm burst ölçümle aynı çözünürlük
 * uzayında hesaplanır. Çap: +/- ; konum: ok tuşları / butonlar (foto içinde).
 */

let circleDiameterPx = 300;
let circleStepPx = 2;
let circleMoveStepPx = 5;
/** Natural image coords; null → merkez */
let circleCenterX = null;
let circleCenterY = null;
let rafId = null;
let detachOverlayResize = null;
let calibrationPhotoReady = false;

function parseRealValue(raw, fallback) {
  const trimmed = (raw || "").trim();
  if (!trimmed) return fallback;
  const normalized = trimmed.replace(",", ".").replace(/[^\d.]/g, "");
  const value = Number.parseFloat(normalized);
  return Number.isFinite(value) && value > 0 ? value : null;
}

function getCalibrationElements() {
  return {
    img: document.getElementById("calibration-stream"),
    canvas: document.getElementById("calibration-canvas"),
  };
}

function setCalibrationLoading(on) {
  const el = document.getElementById("calibration-loading");
  if (!el) return;
  el.classList.toggle("hidden", !on);
  el.setAttribute("aria-hidden", on ? "false" : "true");
}

function ensureCircleCenter(img) {
  if (!img?.naturalWidth) return;
  if (circleCenterX == null || circleCenterY == null) {
    circleCenterX = img.naturalWidth / 2;
    circleCenterY = img.naturalHeight / 2;
  }
}

function clampCircleInFrame(img) {
  if (!img?.naturalWidth) return;
  const r = circleDiameterPx / 2;
  const maxX = img.naturalWidth - r;
  const maxY = img.naturalHeight - r;
  circleCenterX = Math.min(Math.max(r, circleCenterX), Math.max(r, maxX));
  circleCenterY = Math.min(Math.max(r, circleCenterY), Math.max(r, maxY));
}

function drawCalibrationCircle() {
  const { img, canvas } = getCalibrationElements();
  if (!img || !canvas || !calibrationPhotoReady) return;

  const { width, height } = syncOverlayCanvas(img, canvas);
  if (!width || !height) return;

  ensureCircleCenter(img);
  clampCircleInFrame(img);

  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, width, height);

  const sx = getOverlayScaleX(img, canvas);
  const sy = getOverlayScaleY(img, canvas);
  const radius = (circleDiameterPx / 2) * sx;
  const cx = circleCenterX * sx;
  const cy = circleCenterY * sy;

  ctx.strokeStyle = "#0B4F9E";
  ctx.lineWidth = Math.max(2, width / 640);
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, Math.PI * 2);
  ctx.stroke();

  ctx.fillStyle = "#0B4F9E";
  ctx.beginPath();
  ctx.arc(cx, cy, Math.max(3, width / 320), 0, Math.PI * 2);
  ctx.fill();
}

function updateDiameterReadout() {
  const el = document.getElementById("cal-diameter-value");
  if (el && document.activeElement !== el) el.value = String(Math.round(circleDiameterPx));
}

/**
 * ADIM 2 — Konumlandırma butonlarında long-press: fare basılı tutulduğu sürece
 * `onTick` sürekli tekrar çağrılır (operatör 50 px için 50 kez tıklamak zorunda
 * kalmasın). İlk tetikleme anında, ardından kısa bir gecikmeyle tekrarlar.
 */
function attachLongPress(el, onTick, { intervalMs = 60, initialDelayMs = 300 } = {}) {
  if (!el) return;
  let repeatTimer = null;
  let delayTimer = null;

  const stop = () => {
    clearTimeout(delayTimer);
    clearInterval(repeatTimer);
    delayTimer = null;
    repeatTimer = null;
  };

  const start = (e) => {
    e.preventDefault();
    onTick();
    delayTimer = setTimeout(() => {
      repeatTimer = setInterval(onTick, intervalMs);
    }, initialDelayMs);
  };

  el.addEventListener("pointerdown", start);
  el.addEventListener("pointerup", stop);
  el.addEventListener("pointerleave", stop);
  el.addEventListener("pointercancel", stop);
  window.addEventListener("blur", stop);
}

function moveCircle(dx, dy) {
  const { img } = getCalibrationElements();
  ensureCircleCenter(img);
  circleCenterX += dx;
  circleCenterY += dy;
  clampCircleInFrame(img);
}

function calibrationLoop() {
  drawCalibrationCircle();
  rafId = requestAnimationFrame(calibrationLoop);
}

/**
 * ADIM 3 — Otomatik Bul: standart cv_pipeline (backend) ile bulunan en büyük
 * konturun piksel merkez/yarıçapını kalibrasyon çemberine doğrudan uygular.
 * Arka planda çalışır — nesne henüz yoksa veya bulunamazsa sessizce yoksayılır,
 * operatör her zaman elle ayarlayabilir (bu otomasyon sadece bir kolaylıktır).
 */
async function autoFitCalibrationCircle() {
  const { img } = getCalibrationElements();
  try {
    const res = await fetch(`${API_BASE}/api/calibration/auto-fit`, { method: "POST" });
    if (!res.ok) return;
    const data = await res.json();
    if (
      typeof data.cx !== "number" ||
      typeof data.cy !== "number" ||
      typeof data.r !== "number" ||
      data.r <= 0
    ) {
      return;
    }
    circleCenterX = data.cx;
    circleCenterY = data.cy;
    circleDiameterPx = data.r * 2;
    clampCircleInFrame(img);
    updateDiameterReadout();
  } catch (_) {
    /* arka plan otomasyonu — sessiz başarısızlık, operatör elle konumlandırır */
  }
}

async function captureCalibrationPhoto() {
  const { img } = getCalibrationElements();
  calibrationPhotoReady = false;
  setCalibrationLoading(true);
  try {
    const res = await fetch(`${API_BASE}/api/calibration/capture`, { method: "POST" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.message || "Fotoğraf çekilemedi");
    }
    circleCenterX = null;
    circleCenterY = null;
    if (img) img.src = `data:image/jpeg;base64,${data.photo_base64}`;
    calibrationPhotoReady = true;
    autoFitCalibrationCircle();
  } catch (err) {
    showToast(err.message || "Fotoğraf çekilemedi");
  } finally {
    setCalibrationLoading(false);
  }
}

function openCalibrationScreen() {
  circleDiameterPx = state.uiCircleDiameterPx;
  circleStepPx = state.uiCircleStepPx;
  circleMoveStepPx = state.uiCircleMoveStepPx || 5;
  circleCenterX = null;
  circleCenterY = null;
  calibrationPhotoReady = false;
  updateDiameterReadout();

  const input = document.getElementById("cal-real-value");
  if (input) {
    input.value = "";
    input.classList.remove("input-error");
  }
  document.getElementById("cal-error")?.classList.add("hidden");
  document.getElementById("cal-unit").value = "mm";

  const nameInput = document.getElementById("cal-reference-name");
  if (nameInput) nameInput.value = state.referenceObjectName || "";

  showScreen("calibration-screen");

  const { img, canvas } = getCalibrationElements();
  detachOverlayResize?.();
  detachOverlayResize = attachOverlayResize(img, canvas, () => {
    drawCalibrationCircle();
  });

  if (rafId) cancelAnimationFrame(rafId);
  rafId = requestAnimationFrame(calibrationLoop);

  captureCalibrationPhoto();
}

function closeCalibrationScreen() {
  if (rafId) {
    cancelAnimationFrame(rafId);
    rafId = null;
  }
  detachOverlayResize?.();
  detachOverlayResize = null;
  showScreen("live-screen");
}

async function confirmCalibration() {
  const errorEl = document.getElementById("cal-error");
  const input = document.getElementById("cal-real-value");
  const unit = document.getElementById("cal-unit")?.value || "mm";
  const referenceObject = (document.getElementById("cal-reference-name")?.value || "").trim();

  if (!calibrationPhotoReady) {
    showToast("Önce kalibrasyon fotoğrafının çekilmesini bekleyin");
    return;
  }

  const realValue = parseRealValue(input?.value, state.referenceRealDiameterMm);
  if (realValue == null) {
    input?.classList.add("input-error");
    if (errorEl) {
      errorEl.textContent = "Geçerli bir sayısal değer girin.";
      errorEl.classList.remove("hidden");
    }
    return;
  }

  input?.classList.remove("input-error");
  errorEl?.classList.add("hidden");

  try {
    const res = await fetch(`${API_BASE}/api/calibration/set`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        pixel_diameter: circleDiameterPx,
        real_value: realValue,
        unit,
        reference_object: referenceObject || undefined,
      }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.message || "Kalibrasyon kaydedilemedi.");
    }

    await res.json();
    state.isCalibrated = true;
    showToast("Kalibrasyon kaydedildi.");
    await refreshCalibrationStatus();
    if (typeof loadSettingsIntoPanel === "function") await loadSettingsIntoPanel();
    closeCalibrationScreen();
  } catch (err) {
    if (errorEl) {
      errorEl.textContent = err.message || "Kalibrasyon başarısız.";
      errorEl.classList.remove("hidden");
    }
  }
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("cal-recapture")?.addEventListener("click", () => {
    captureCalibrationPhoto();
  });
  document.getElementById("cal-diameter-up")?.addEventListener("click", () => {
    circleDiameterPx += circleStepPx;
    updateDiameterReadout();
  });
  document.getElementById("cal-diameter-down")?.addEventListener("click", () => {
    circleDiameterPx = Math.max(circleStepPx, circleDiameterPx - circleStepPx);
    updateDiameterReadout();
  });
  // ADIM 2 — çap artık +/- yanında doğrudan klavyeden de yazılabilir.
  const diameterInput = document.getElementById("cal-diameter-value");
  diameterInput?.addEventListener("change", (e) => {
    const v = Number.parseFloat(e.target.value);
    if (Number.isFinite(v) && v > 0) circleDiameterPx = v;
    updateDiameterReadout();
  });

  // ADIM 2 — konum butonları: basılı tutarak sürekli hareket (long-press).
  attachLongPress(document.getElementById("cal-move-up"), () => moveCircle(0, -circleMoveStepPx));
  attachLongPress(document.getElementById("cal-move-down"), () => moveCircle(0, circleMoveStepPx));
  attachLongPress(document.getElementById("cal-move-left"), () => moveCircle(-circleMoveStepPx, 0));
  attachLongPress(document.getElementById("cal-move-right"), () => moveCircle(circleMoveStepPx, 0));

  document.getElementById("cal-confirm")?.addEventListener("click", confirmCalibration);
  document.getElementById("cal-cancel")?.addEventListener("click", closeCalibrationScreen);

  document.addEventListener("keydown", (e) => {
    const screen = document.getElementById("calibration-screen");
    if (!screen || screen.classList.contains("hidden")) return;
    if (e.key === "Escape") {
      e.preventDefault();
      closeCalibrationScreen();
      return;
    }
    const step = circleMoveStepPx;
    if (e.key === "ArrowUp") {
      e.preventDefault();
      moveCircle(0, -step);
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      moveCircle(0, step);
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      moveCircle(-step, 0);
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      moveCircle(step, 0);
    } else if (e.key === "+" || e.key === "=") {
      circleDiameterPx += circleStepPx;
      updateDiameterReadout();
    } else if (e.key === "-" || e.key === "_") {
      circleDiameterPx = Math.max(circleStepPx, circleDiameterPx - circleStepPx);
      updateDiameterReadout();
    }
  });
});
