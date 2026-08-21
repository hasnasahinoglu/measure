/**
 * Manuel ölçüm ekranı — docs/05-UI_SPEC.md §5, docs/03-API_SPEC.md §4
 *
 * Snapshot üzerinde iki nokta arası uzaklık; ölçek (mm/px) backend'den gelir.
 * Son reçete ölçümü varsa konturları soluk referans olarak çizilir ve dairenin
 * merkezi snap orijini olur.
 */

let manualLines = [];
let manualPendingA = null;
let manualPreviewB = null;
let manualSnapInfo = { snappedOrigin: false, snappedAxis: null };
let manualEraserOn = false;
let manualDetachResize = null;
let manualOrigin = null;
let manualRefMeasurements = [];
let manualSnapOpts = {
  snap_origin_tolerance_px: 10,
  snap_axis_tolerance_deg: 3,
  line_hit_tolerance_px: 8,
};
let nextManualLineId = 1;

function getManualEls() {
  return {
    screen: document.getElementById("manual-screen"),
    img: document.getElementById("manual-snapshot"),
    canvas: document.getElementById("manual-canvas"),
    warning: document.getElementById("manual-cal-warning"),
    unitLabel: document.getElementById("manual-unit-label"),
    eraserBtn: document.getElementById("manual-eraser"),
  };
}

function resolveManualOrigin(measurements, img) {
  const circle = (measurements || []).find((m) => m.kind === "circle" && m.center_px);
  if (circle) {
    return { x: circle.center_px[0], y: circle.center_px[1] };
  }
  if (img?.naturalWidth) {
    return { x: img.naturalWidth / 2, y: img.naturalHeight / 2 };
  }
  return null;
}

function redrawManualCanvas() {
  const { img, canvas } = getManualEls();
  if (!img || !canvas) return;
  const { width, height } = syncOverlayCanvas(img, canvas);
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, width, height);

  // Referans konturlar (soluk) — docs/05-UI_SPEC.md §5
  if (manualRefMeasurements.length) {
    const sx = getOverlayScaleX(img, canvas);
    const sy = getOverlayScaleY(img, canvas);
    ctx.strokeStyle = "rgba(11, 79, 158, 0.35)";
    ctx.fillStyle = "rgba(11, 79, 158, 0.35)";
    ctx.lineWidth = Math.max(1, width / 640);
    for (const m of manualRefMeasurements) {
      if (m.kind === "circle" && m.center_px) {
        const cx = m.center_px[0] * sx;
        const cy = m.center_px[1] * sy;
        const r = ((m.value_px || 0) / 2) * sx;
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        ctx.stroke();
      } else if (m.kind === "segment" && m.from_px && m.to_px) {
        ctx.beginPath();
        ctx.moveTo(m.from_px[0] * sx, m.from_px[1] * sy);
        ctx.lineTo(m.to_px[0] * sx, m.to_px[1] * sy);
        ctx.stroke();
      }
    }
  }

  // Orijin kılavuzu
  if (manualOrigin) {
    const o = imageToCanvasPx(img, canvas, manualOrigin.x, manualOrigin.y);
    ctx.strokeStyle = "rgba(11, 79, 158, 0.4)";
    ctx.lineWidth = 1;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(o.x, 0);
    ctx.lineTo(o.x, height);
    ctx.moveTo(0, o.y);
    ctx.lineTo(width, o.y);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "#0B4F9E";
    ctx.beginPath();
    ctx.arc(o.x, o.y, 3, 0, Math.PI * 2);
    ctx.fill();
  }

  const unit = state.unit || "mm";
  for (const line of manualLines) {
    const a = imageToCanvasPx(img, canvas, line.a.x, line.a.y);
    const b = imageToCanvasPx(img, canvas, line.b.x, line.b.y);
    const highlight = line._hoverDelete;
    ctx.strokeStyle = highlight ? "#C0392B" : "#0B4F9E";
    ctx.lineWidth = Math.max(2, width / 480);
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
    ctx.fillStyle = ctx.strokeStyle;
    ctx.beginPath();
    ctx.arc(a.x, a.y, 4, 0, Math.PI * 2);
    ctx.arc(b.x, b.y, 4, 0, Math.PI * 2);
    ctx.fill();
    if (line.distance_value != null) {
      _drawLabel(
        ctx,
        `${line.distance_value} ${line.unit || unit}`,
        (a.x + b.x) / 2,
        (a.y + b.y) / 2 - 8
      );
    }
  }

  // Bekleyen / önizleme
  if (manualPendingA) {
    const a = imageToCanvasPx(img, canvas, manualPendingA.x, manualPendingA.y);
    ctx.fillStyle = "#0B4F9E";
    ctx.beginPath();
    ctx.arc(a.x, a.y, 5, 0, Math.PI * 2);
    ctx.fill();

    if (manualPreviewB) {
      const b = imageToCanvasPx(img, canvas, manualPreviewB.x, manualPreviewB.y);
      const axisSnap = manualSnapInfo.snappedAxis;
      ctx.strokeStyle = axisSnap ? "#2E7D32" : "#0B4F9E";
      ctx.lineWidth = Math.max(2, width / 480);
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(b.x, b.y, 5, 0, Math.PI * 2);
      ctx.fillStyle = ctx.strokeStyle;
      ctx.fill();

      const dPx = Math.hypot(
        manualPreviewB.x - manualPendingA.x,
        manualPreviewB.y - manualPendingA.y
      );
      _drawLabel(
        ctx,
        `${dPx.toFixed(1)} px`,
        (a.x + b.x) / 2,
        (a.y + b.y) / 2 - 8
      );

      if (manualSnapInfo.snappedOrigin && manualOrigin) {
        const o = imageToCanvasPx(img, canvas, manualOrigin.x, manualOrigin.y);
        ctx.strokeStyle = "#1565C0";
        ctx.beginPath();
        ctx.arc(o.x, o.y, 10, 0, Math.PI * 2);
        ctx.stroke();
      }
    }
  }
}

async function loadManualSnapOpts() {
  try {
    const res = await fetch(`${API_BASE}/api/settings`);
    if (!res.ok) return;
    const data = await res.json();
    const mm = data.manual_measure;
    if (mm) manualSnapOpts = { ...manualSnapOpts, ...mm };
    const unit = data.settings?.unit || data.unit;
    if (unit) state.unit = unit;
  } catch (_) {
    /* defaults */
  }
}

async function commitManualLine(pointA, pointB) {
  const res = await fetch(`${API_BASE}/api/measurement/manual`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      point_a_px: [pointA.x, pointA.y],
      point_b_px: [pointB.x, pointB.y],
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.message || "Manuel ölçüm başarısız");
  }
  manualLines.push({
    id: `m${nextManualLineId++}`,
    a: { ...pointA },
    b: { ...pointB },
    distance_px: data.distance_px,
    distance_value: data.distance_value,
    unit: data.unit || state.unit,
  });
}

function findLineAtImagePoint(x, y) {
  const tol = manualSnapOpts.line_hit_tolerance_px ?? 8;
  let best = null;
  let bestD = tol;
  for (const line of manualLines) {
    const d = distPointToSegment(x, y, line.a.x, line.a.y, line.b.x, line.b.y);
    if (d <= bestD) {
      bestD = d;
      best = line;
    }
  }
  return best;
}

function setEraserMode(on) {
  manualEraserOn = on;
  const { eraserBtn, canvas } = getManualEls();
  eraserBtn?.setAttribute("aria-pressed", on ? "true" : "false");
  eraserBtn?.classList.toggle("is-active", on);
  if (canvas) canvas.style.cursor = on ? "cell" : "crosshair";
}

function clearManualSession() {
  manualLines = [];
  manualPendingA = null;
  manualPreviewB = null;
  manualSnapInfo = { snappedOrigin: false, snappedAxis: null };
  setEraserMode(false);
  redrawManualCanvas();
}

function closeManualScreen() {
  clearManualSession();
  manualDetachResize?.();
  manualDetachResize = null;
  showScreen("live-screen");
}

async function openManualScreen() {
  await refreshScaleStatus();
  await loadManualSnapOpts();

  const { img, canvas, warning, unitLabel } = getManualEls();
  if (unitLabel) unitLabel.textContent = state.unit || "mm";

  warning?.classList.toggle("hidden", isScaleSet());

  try {
    const res = await fetch(`${API_BASE}/api/camera/snapshot`);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.message || "Snapshot alınamadı");
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    if (img._objectUrl) URL.revokeObjectURL(img._objectUrl);
    img._objectUrl = url;
    img.src = url;
  } catch (err) {
    showToast(err.message || "Snapshot alınamadı");
    return;
  }

  manualRefMeasurements = state.lastMeasurement?.measurements
    ? [...state.lastMeasurement.measurements]
    : [];

  showScreen("manual-screen");
  clearManualSession();

  const onReady = () => {
    manualOrigin = resolveManualOrigin(manualRefMeasurements, img);
    manualDetachResize?.();
    manualDetachResize = attachOverlayResize(img, canvas, () => redrawManualCanvas());
    canvas.style.pointerEvents = "auto";
    canvas.style.cursor = "crosshair";
    redrawManualCanvas();
  };

  if (img.complete && img.naturalWidth) onReady();
  else img.onload = onReady;
}

function onManualPointer(e) {
  const { img, canvas } = getManualEls();
  if (!img || !canvas || !img.naturalWidth) return;
  const raw = clientToImagePx(img, canvas, e.clientX, e.clientY);

  if (manualEraserOn) {
    manualLines.forEach((l) => {
      l._hoverDelete = false;
    });
    const hit = findLineAtImagePoint(raw.x, raw.y);
    if (hit) hit._hoverDelete = true;
    redrawManualCanvas();
    return;
  }

  if (!manualPendingA) return;

  const snapped = applyManualSnap(manualPendingA, raw, manualOrigin, manualSnapOpts);
  manualPreviewB = snapped.point;
  manualSnapInfo = {
    snappedOrigin: snapped.snappedOrigin,
    snappedAxis: snapped.snappedAxis,
  };
  redrawManualCanvas();
}

async function onManualClick(e) {
  const { img, canvas } = getManualEls();
  if (!img || !canvas || !img.naturalWidth) return;
  const raw = clientToImagePx(img, canvas, e.clientX, e.clientY);

  if (manualEraserOn) {
    const hit = findLineAtImagePoint(raw.x, raw.y);
    if (hit) {
      manualLines = manualLines.filter((l) => l.id !== hit.id);
      redrawManualCanvas();
    }
    return;
  }

  if (!isScaleSet()) {
    showToast("Ölçek tanımlı değil — ölçüm yapılamaz");
    return;
  }

  if (!manualPendingA) {
    manualPendingA = raw;
    manualPreviewB = null;
    redrawManualCanvas();
    return;
  }

  const snapped = applyManualSnap(manualPendingA, raw, manualOrigin, manualSnapOpts);
  const pointB = snapped.point;
  try {
    await commitManualLine(manualPendingA, pointB);
  } catch (err) {
    showToast(err.message || "Ölçüm başarısız");
  }
  manualPendingA = null;
  manualPreviewB = null;
  manualSnapInfo = { snappedOrigin: false, snappedAxis: null };
  redrawManualCanvas();
}

function initManualScreen() {
  document.getElementById("manual-measure-btn")?.addEventListener("click", () => {
    openManualScreen();
  });
  document.getElementById("manual-undo")?.addEventListener("click", () => {
    if (manualPendingA) {
      manualPendingA = null;
      manualPreviewB = null;
    } else {
      manualLines.pop();
    }
    redrawManualCanvas();
  });
  document.getElementById("manual-eraser")?.addEventListener("click", () => {
    setEraserMode(!manualEraserOn);
    manualPendingA = null;
    manualPreviewB = null;
    redrawManualCanvas();
  });
  document.getElementById("manual-clear")?.addEventListener("click", () => {
    clearManualSession();
  });
  document.getElementById("manual-close")?.addEventListener("click", () => {
    closeManualScreen();
  });

  const canvas = document.getElementById("manual-canvas");
  canvas?.addEventListener("mousemove", onManualPointer);
  canvas?.addEventListener("click", onManualClick);

  document.addEventListener("keydown", (e) => {
    const screen = document.getElementById("manual-screen");
    if (!screen || screen.classList.contains("hidden")) return;
    if (e.key === "Escape") {
      e.preventDefault();
      closeManualScreen();
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initManualScreen();
});
