/**
 * Canlı / Foto ölçüm ekranı — docs/05-UI_SPEC.md §4
 */

let detachLiveOverlayResize = null;
let measurementsSocket = null;
let lastLiveMeasurements = [];
let lastLiveUnit = "mm";
let liveWsRetryTimer = null;
let photoResultTimer = null;
let photoModeActive = false;
let streamUrlCache = null;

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

function setLiveLoading(on) {
  const el = document.getElementById("live-loading");
  if (!el) return;
  el.classList.toggle("hidden", !on);
  el.setAttribute("aria-hidden", on ? "false" : "true");
}

function redrawLiveOverlay() {
  const img = document.getElementById("camera-stream");
  const canvas = document.getElementById("overlay-canvas");
  if (!img || !canvas) return;
  if (lastLiveMeasurements.length) {
    drawMeasurementsOverlay(img, canvas, lastLiveMeasurements, lastLiveUnit);
  } else {
    clearOverlay(canvas);
    syncOverlayCanvas(img, canvas);
  }
}

function handleMeasurementsMessage(data) {
  if (photoModeActive || state.displayMode === "photo") return;

  lastLiveUnit = data.unit || state.unit || "mm";
  const status = data.status || "ok";

  if (status === "ok") {
    lastLiveMeasurements = data.measurements || [];
    setLiveStatusHint("");
    redrawLiveOverlay();
    return;
  }

  lastLiveMeasurements = [];
  redrawLiveOverlay();

  if (status === "calibration_not_set") {
    setLiveStatusHint("Kalibrasyon gerekli — Ayarlar → Referans Ayarla");
  } else if (status === "no_object_detected") {
    setLiveStatusHint("Nesne bekleniyor");
  } else if (status === "camera_unavailable") {
    setLiveStatusHint("Kamera bağlantısı yok");
  } else {
    setLiveStatusHint(data.message || "Ölçüm bekleniyor");
  }
}

function handleWsDisconnected() {
  setLiveStatusHint("Ölçüm bağlantısı koptu — yeniden deneniyor…");
}

function connectMeasurementsWs() {
  if (measurementsSocket &&
      (measurementsSocket.readyState === WebSocket.OPEN ||
       measurementsSocket.readyState === WebSocket.CONNECTING)) {
    return;
  }

  const url = getMeasurementsWsUrl();
  const ws = new WebSocket(url);
  measurementsSocket = ws;

  ws.onmessage = (ev) => {
    try {
      handleMeasurementsMessage(JSON.parse(ev.data));
    } catch (_) {
      /* ignore */
    }
  };

  ws.onclose = () => {
    if (measurementsSocket === ws) measurementsSocket = null;
    handleWsDisconnected();
    clearTimeout(liveWsRetryTimer);
    liveWsRetryTimer = setTimeout(connectMeasurementsWs, 1500);
  };

  ws.onerror = () => {
    try { ws.close(); } catch (_) { /* ignore */ }
  };
}

function restoreLiveStream() {
  photoModeActive = false;
  clearTimeout(photoResultTimer);
  photoResultTimer = null;
  const img = document.getElementById("camera-stream");
  if (img && streamUrlCache) img.src = streamUrlCache;
  lastLiveMeasurements = [];
  redrawLiveOverlay();
  setLiveStatusHint(state.displayMode === "photo" ? "Foto modu — Foto Ölç'e basın" : "");
  updateCaptureButton();
}

function applyDisplayModeUI() {
  updateCaptureButton();
  if (state.displayMode === "photo") {
    if (!photoModeActive) {
      setLiveStatusHint("Foto modu — Foto Ölç'e basın");
    }
  } else if (!photoModeActive) {
    setLiveStatusHint("");
    restoreLiveStream();
  }
}

function updateCaptureButton() {
  const btn = document.getElementById("photo-capture-btn");
  const manual = document.getElementById("manual-measure-btn");
  if (!btn) return;
  const showPhoto = state.displayMode === "photo";
  btn.classList.toggle("hidden", !showPhoto || photoModeActive);
  if (manual) manual.classList.toggle("hidden", showPhoto && !photoModeActive);
}

async function runPhotoMeasurement() {
  const btn = document.getElementById("photo-capture-btn");
  const n = state.photoMode?.average_frame_count || 5;
  photoModeActive = true;
  updateCaptureButton();
  setLiveStatusHint(`Ölçülüyor… ${n} frame yakalanıyor`);
  setLiveLoading(true);
  if (btn) btn.disabled = true;

  try {
    const res = await fetch(`${API_BASE}/api/measurement/photo`, { method: "POST" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.message || "Foto ölçümü başarısız");
    }

    const img = document.getElementById("camera-stream");
    if (!streamUrlCache && img) streamUrlCache = img.src || getCameraStreamUrl();
    if (img && data.photo_base64) {
      img.src = `data:image/jpeg;base64,${data.photo_base64}`;
    }

    lastLiveUnit = data.unit || state.unit || "mm";
    lastLiveMeasurements = data.measurements || [];
    redrawLiveOverlay();

    const q = data.quality || {};
    const stdOuter = q.stddev_by_id?.outer;
    const stdText =
      stdOuter != null ? ` · σ(outer)=${Number(stdOuter).toFixed(3)}` : "";
    setLiveStatusHint(
      `Kullanılan ${q.frames_used ?? "?"}/${q.frames_captured ?? n} frame` +
        (q.frames_rejected ? ` · elenen ${q.frames_rejected}` : "") +
        stdText
    );

    const display = data.display || {};
    clearTimeout(photoResultTimer);
    if (display.mode === "until_esc") {
      setLiveStatusHint(
        (document.getElementById("live-status-hint")?.textContent || "") +
          " — ESC ile kapat"
      );
    } else {
      const sec = Number(display.seconds || state.photoMode?.result_display_seconds || 5);
      photoResultTimer = setTimeout(restoreLiveStream, sec * 1000);
    }
  } catch (err) {
    showToast(err.message || "Foto ölçümü başarısız");
    restoreLiveStream();
  } finally {
    setLiveLoading(false);
    if (btn) btn.disabled = false;
    updateCaptureButton();
  }
}

function initLiveOverlay() {
  const img = document.getElementById("camera-stream");
  const canvas = document.getElementById("overlay-canvas");
  if (!img || !canvas) return;

  bindCameraStream(img);
  streamUrlCache = getCameraStreamUrl();
  detachLiveOverlayResize?.();
  detachLiveOverlayResize = attachOverlayResize(img, canvas, () => {
    redrawLiveOverlay();
  });
  connectMeasurementsWs();

  document.getElementById("photo-capture-btn")?.addEventListener("click", () => {
    runPhotoMeasurement();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && photoModeActive && state.displayMode === "photo") {
      restoreLiveStream();
    }
  });

  applyDisplayModeUI();
}

document.addEventListener("DOMContentLoaded", () => {
  if (!state.photoMode) {
    state.photoMode = {
      average_frame_count: 5,
      result_display: "duration",
      result_display_seconds: 5,
    };
  }
  initLiveOverlay();
});
