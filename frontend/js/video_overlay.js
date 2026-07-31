/**
 * Ortak video + canvas overlay yardımcısı.
 * Canlı ve kalibrasyon ekranları aynı .video-wrapper paternini kullanır.
 */

function getCameraStreamUrl() {
  return `${API_BASE}/api/camera/stream`;
}

function getMeasurementsWsUrl() {
  const base = API_BASE.replace(/^http/i, (m) => (m.toLowerCase() === "https" ? "wss" : "ws"));
  return `${base}/ws/measurements`;
}

function bindCameraStream(img) {
  if (!img) return;
  const url = getCameraStreamUrl();
  if (img.src !== url) img.src = url;
}

function bindAllCameraStreams(selectors = ["#camera-stream", "#calibration-stream"]) {
  selectors.forEach((sel) => bindCameraStream(document.querySelector(sel)));
}

/**
 * Canvas bitmap boyutunu görünen img boyutuna eşitler (CSS stretch → elips önlenir).
 * @returns {{ width: number, height: number }}
 */
function syncOverlayCanvas(img, canvas) {
  if (!img || !canvas) return { width: 0, height: 0 };

  const width = Math.max(1, Math.round(img.clientWidth));
  const height = Math.max(1, Math.round(img.clientHeight));

  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
  }

  return { width, height };
}

function getOverlayScaleX(img, canvas) {
  const natural = img?.naturalWidth || 0;
  if (!natural || !canvas?.width) return 1;
  return canvas.width / natural;
}

function getOverlayScaleY(img, canvas) {
  const natural = img?.naturalHeight || 0;
  if (!natural || !canvas?.height) return 1;
  return canvas.height / natural;
}

/**
 * img/wrapper boyutu değişince canvas'ı senkronlar.
 * @returns {() => void} disconnect
 */
function attachOverlayResize(img, canvas, onSync) {
  if (!img || !canvas) return () => {};

  const run = () => {
    const size = syncOverlayCanvas(img, canvas);
    if (typeof onSync === "function") onSync(size);
  };

  const ro = typeof ResizeObserver !== "undefined"
    ? new ResizeObserver(run)
    : null;

  if (ro) {
    ro.observe(img);
    if (img.parentElement) ro.observe(img.parentElement);
  }

  window.addEventListener("resize", run);
  img.addEventListener("load", run);

  run();

  return () => {
    ro?.disconnect();
    window.removeEventListener("resize", run);
    img.removeEventListener("load", run);
  };
}

function _drawLabel(ctx, text, x, y) {
  ctx.font = "600 13px Inter, Segoe UI, system-ui, sans-serif";
  const padX = 6;
  const padY = 4;
  const metrics = ctx.measureText(text);
  const tw = metrics.width;
  const th = 14;
  const bx = x - tw / 2 - padX;
  const by = y - th - padY;
  ctx.fillStyle = "rgba(255,255,255,0.92)";
  ctx.strokeStyle = "#0B4F9E";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.rect(bx, by, tw + padX * 2, th + padY * 2);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#0B4F9E";
  ctx.fillText(text, x - tw / 2, y - padY);
}

/**
 * Kamera piksel koordinatlı ölçümleri overlay canvas'a çizer.
 */
function drawMeasurementsOverlay(img, canvas, measurements, unit) {
  if (!img || !canvas) return;
  const { width, height } = syncOverlayCanvas(img, canvas);
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, width, height);
  if (!measurements || !measurements.length) return;

  const sx = getOverlayScaleX(img, canvas);
  const sy = getOverlayScaleY(img, canvas);
  const u = unit || "mm";

  ctx.strokeStyle = "#0B4F9E";
  ctx.fillStyle = "#0B4F9E";
  ctx.lineWidth = Math.max(2, width / 480);

  for (const m of measurements) {
    if (m.contour_type === "circle") {
      const cx = m.center_px[0] * sx;
      const cy = m.center_px[1] * sy;
      const r = (m.diameter_px / 2) * sx;
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(cx, cy, Math.max(2, width / 320), 0, Math.PI * 2);
      ctx.fill();
      _drawLabel(ctx, `Ø ${m.diameter_value} ${u}`, cx, cy - r - 8);
    } else if (m.contour_type === "line") {
      const x1 = m.from_px[0] * sx;
      const y1 = m.from_px[1] * sy;
      const x2 = m.to_px[0] * sx;
      const y2 = m.to_px[1] * sy;
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
      _drawLabel(
        ctx,
        `${m.length_value} ${u}`,
        (x1 + x2) / 2,
        (y1 + y2) / 2 - 8
      );
    }
  }
}

function clearOverlay(canvas) {
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, canvas.width, canvas.height);
}

/** Canvas üzerindeki event → görüntü (natural) piksel koordinatı */
function clientToImagePx(img, canvas, clientX, clientY) {
  const rect = canvas.getBoundingClientRect();
  const xCss = clientX - rect.left;
  const yCss = clientY - rect.top;
  const sx = img.naturalWidth / Math.max(1, canvas.clientWidth);
  const sy = img.naturalHeight / Math.max(1, canvas.clientHeight);
  return {
    x: xCss * sx,
    y: yCss * sy,
  };
}

function imageToCanvasPx(img, canvas, xImg, yImg) {
  const sx = getOverlayScaleX(img, canvas);
  const sy = getOverlayScaleY(img, canvas);
  return { x: xImg * sx, y: yImg * sy };
}

/**
 * Manuel ölçüm snap — docs/05-UI_SPEC.md §5
 * @returns {{ point: {x,y}, snappedOrigin: boolean, snappedAxis: null|"h"|"v" }}
 */
function applyManualSnap(pointA, pointB, origin, opts) {
  const tolOrigin = opts?.snap_origin_tolerance_px ?? 10;
  const tolDeg = opts?.snap_axis_tolerance_deg ?? 3;
  let x = pointB.x;
  let y = pointB.y;
  let snappedOrigin = false;
  let snappedAxis = null;

  if (origin && Number.isFinite(origin.x) && Number.isFinite(origin.y)) {
    const dx = x - origin.x;
    const dy = y - origin.y;
    if (Math.hypot(dx, dy) <= tolOrigin) {
      x = origin.x;
      y = origin.y;
      snappedOrigin = true;
    }
  }

  if (pointA) {
    const dx = x - pointA.x;
    const dy = y - pointA.y;
    const len = Math.hypot(dx, dy);
    if (len > 1e-6) {
      const angleDeg = (Math.atan2(dy, dx) * 180) / Math.PI;
      const norm = ((angleDeg % 180) + 180) % 180;
      const distH = Math.min(norm, 180 - norm);
      const distV = Math.abs(norm - 90);
      if (distH <= tolDeg) {
        y = pointA.y;
        snappedAxis = "h";
      } else if (distV <= tolDeg) {
        x = pointA.x;
        snappedAxis = "v";
      }
    }
  }

  return { point: { x, y }, snappedOrigin, snappedAxis };
}

function distPointToSegment(px, py, ax, ay, bx, by) {
  const abx = bx - ax;
  const aby = by - ay;
  const apx = px - ax;
  const apy = py - ay;
  const ab2 = abx * abx + aby * aby;
  if (ab2 < 1e-9) return Math.hypot(apx, apy);
  let t = (apx * abx + apy * aby) / ab2;
  t = Math.max(0, Math.min(1, t));
  const cx = ax + t * abx;
  const cy = ay + t * aby;
  return Math.hypot(px - cx, py - cy);
}
