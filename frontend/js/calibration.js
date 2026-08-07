/**
 * Kalibrasyon ekranı — docs/05-UI_SPEC.md §3
 * Vizör yerine POST /api/calibration/capture ile alınan ham 4K fotoğraf üzerinde
 * çalışır (docs/02-ARCHITECTURE.md) — pixels_per_mm burst ölçümle aynı çözünürlük
 * uzayında hesaplanır. Çap: +/- ; konum: ok tuşları / butonlar (foto içinde).
 *
 * Otomatik Bul: fotoğraf düşer düşmez POST /api/calibration/auto-fit çağrılır;
 * dönen cx/cy/r ham (raw) piksel uzayındadır. Ekrana çizim:
 *   scaleFactor = displayWidth / raw_width
 *   screenCx = cx * scaleFactor  (draw sırasında)
 * State (circleCenterX/Y, circleDiameterPx) her zaman RAW uzayda tutulur —
 * Onayla → pixel_diameter doğru kalibrasyon matematiği için ham olmalıdır.
 */

let circleDiameterPx = 300;
let circleStepPx = 2;
let circleMoveStepPx = 5;
/** Natural / raw image coords; null → merkez */
let circleCenterX = null;
let circleCenterY = null;
/** Son capture/auto-fit ham boyutları — naturalWidth henüz 0 iken ölçek için */
let photoRawWidth = 0;
let photoRawHeight = 0;
let rafId = null;
let detachOverlayResize = null;
let calibrationPhotoReady = false;
let autoFitSeq = 0;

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

function photoNaturalWidth(img) {
  return img?.naturalWidth || photoRawWidth || 0;
}

function photoNaturalHeight(img) {
  return img?.naturalHeight || photoRawHeight || 0;
}

function ensureCircleCenter(img) {
  const w = photoNaturalWidth(img);
  const h = photoNaturalHeight(img);
  if (!w || !h) return;
  if (circleCenterX == null || circleCenterY == null) {
    circleCenterX = w / 2;
    circleCenterY = h / 2;
  }
}

function clampCircleInFrame(width, height) {
  if (!width || !height) return;
  if (circleCenterX == null || circleCenterY == null) return;
  const r = circleDiameterPx / 2;
  const maxX = width - r;
  const maxY = height - r;
  circleCenterX = Math.min(Math.max(r, circleCenterX), Math.max(r, maxX));
  circleCenterY = Math.min(Math.max(r, circleCenterY), Math.max(r, maxY));
}

/**
 * Ekran ölçeği: displayWidth / raw_width.
 * naturalWidth henüz decode olmamışsa backend'den gelen raw_* kullanılır.
 */
function getCalibrationScale(img, canvas) {
  const displayW = canvas?.width || img?.clientWidth || 0;
  const displayH = canvas?.height || img?.clientHeight || 0;
  const rawW = photoNaturalWidth(img);
  const rawH = photoNaturalHeight(img);
  const sx = rawW > 0 && displayW > 0 ? displayW / rawW : 1;
  const sy = rawH > 0 && displayH > 0 ? displayH / rawH : 1;
  return { sx, sy, rawW, rawH, displayW, displayH };
}

function drawCalibrationCircle() {
  const { img, canvas } = getCalibrationElements();
  if (!img || !canvas || !calibrationPhotoReady) return;

  const { width, height } = syncOverlayCanvas(img, canvas);
  if (!width || !height) return;

  ensureCircleCenter(img);
  clampCircleInFrame(photoNaturalWidth(img), photoNaturalHeight(img));

  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, width, height);

  if (circleCenterX == null || circleCenterY == null) return;

  const { sx, sy } = getCalibrationScale(img, canvas);
  // Kullanıcı formülü: finalCx = response.cx * (displayWidth / raw_width)
  const finalCx = circleCenterX * sx;
  const finalCy = circleCenterY * sy;
  const finalR = (circleDiameterPx / 2) * sx;

  ctx.strokeStyle = "#0B4F9E";
  ctx.lineWidth = Math.max(2, width / 640);
  ctx.beginPath();
  ctx.arc(finalCx, finalCy, finalR, 0, Math.PI * 2);
  ctx.stroke();

  ctx.fillStyle = "#0B4F9E";
  ctx.beginPath();
  ctx.arc(finalCx, finalCy, Math.max(3, width / 320), 0, Math.PI * 2);
  ctx.fill();
}

function updateDiameterReadout() {
  const el = document.getElementById("cal-diameter-value");
  if (el && document.activeElement !== el) el.value = String(Math.round(circleDiameterPx));
}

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
  clampCircleInFrame(photoNaturalWidth(img), photoNaturalHeight(img));
}

function calibrationLoop() {
  drawCalibrationCircle();
  rafId = requestAnimationFrame(calibrationLoop);
}

/**
 * Fotoğrafın <img> üzerinde decode edilmesini bekler — naturalWidth/Height
 * hazır olmadan çizim ölçeği bozulmasın diye.
 */
function waitForPhotoDecode(img) {
  if (!img) return Promise.resolve();
  if (img.complete && img.naturalWidth > 0) return Promise.resolve();
  return new Promise((resolve) => {
    const done = () => {
      img.removeEventListener("load", done);
      img.removeEventListener("error", done);
      resolve();
    };
    img.addEventListener("load", done);
    img.addEventListener("error", done);
    if (typeof img.decode === "function") {
      img.decode().then(done).catch(done);
    }
  });
}

/**
 * Backend Otsu + minEnclosingCircle → çemberi ham piksel uzayında kilitle.
 * Ekran ölçeği draw sırasında: scaleFactor = displayWidth / raw_width.
 */
async function autoFitCalibrationCircle(expectedSeq) {
  const { img } = getCalibrationElements();
  const seq = expectedSeq ?? autoFitSeq;
  try {
    const res = await fetch(`${API_BASE}/api/calibration/auto-fit`, { method: "POST" });
    if (seq !== autoFitSeq) return; // daha yeni bir capture geldi
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      console.warn("[kalibrasyon] Otomatik Bul başarısız:", res.status, err.message || err.code || "");
      showToast(err.message || "Otomatik Bul: nesne algılanamadı — elle konumlandırın");
      return;
    }
    const data = await res.json();
    if (seq !== autoFitSeq) return;
    if (
      typeof data.cx !== "number" ||
      typeof data.cy !== "number" ||
      typeof data.r !== "number" ||
      !(data.r > 0)
    ) {
      console.warn("[kalibrasyon] Otomatik Bul: geçersiz yanıt", data);
      return;
    }

    // Ham (raw) uzay — Onayla için pixel_diameter doğru kalsın
    circleCenterX = data.cx;
    circleCenterY = data.cy;
    circleDiameterPx = data.r * 2;

    if (Number(data.raw_width) > 0) photoRawWidth = Number(data.raw_width);
    if (Number(data.raw_height) > 0) photoRawHeight = Number(data.raw_height);
    if (img?.naturalWidth > 0) photoRawWidth = img.naturalWidth;
    if (img?.naturalHeight > 0) photoRawHeight = img.naturalHeight;

    clampCircleInFrame(photoRawWidth, photoRawHeight);
    updateDiameterReadout();
    drawCalibrationCircle();
    console.info(
      "[kalibrasyon] Otomatik Bul kilitlendi:",
      { cx: circleCenterX, cy: circleCenterY, d: circleDiameterPx, rawW: photoRawWidth, rawH: photoRawHeight }
    );
  } catch (err) {
    console.warn("[kalibrasyon] Otomatik Bul isteği başarısız:", err);
  }
}

async function captureCalibrationPhoto() {
  const { img } = getCalibrationElements();
  const seq = ++autoFitSeq; // önceki auto-fit'i geçersiz kıl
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
    photoRawWidth = Number(data.width) || 0;
    photoRawHeight = Number(data.height) || 0;

    if (img) {
      img.src = `data:image/jpeg;base64,${data.photo_base64}`;
      await waitForPhotoDecode(img);
      if (img.naturalWidth > 0) photoRawWidth = img.naturalWidth;
      if (img.naturalHeight > 0) photoRawHeight = img.naturalHeight;
    }

    calibrationPhotoReady = true;
    // Fotoğraf arayüze düştüğü an — kullanıcı müdahalesi beklemeden auto-fit
    await autoFitCalibrationCircle(seq);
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
  photoRawWidth = 0;
  photoRawHeight = 0;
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
  const diameterInput = document.getElementById("cal-diameter-value");
  diameterInput?.addEventListener("change", (e) => {
    const v = Number.parseFloat(e.target.value);
    if (Number.isFinite(v) && v > 0) circleDiameterPx = v;
    updateDiameterReadout();
  });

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
