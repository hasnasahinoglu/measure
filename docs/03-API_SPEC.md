# 03 — API Spesifikasyonu

Tüm yanıtlar JSON'dur (stream endpoint'i hariç). Hata formatı standarttır:

```json
{ "error": true, "code": "CALIBRATION_NOT_SET", "message": "Kalibrasyon henüz yapılmadı." }
```

## 1. Kamera

### `GET /api/camera/stream`
MJPEG multipart stream döner (`multipart/x-mixed-replace; boundary=frame`). Frontend'de doğrudan `<img src="...">` ile tüketilir. Gösterilen frame, o anki moda göre (canlı ham görüntü + ölçüm overlay'i zaten sunucu tarafında mı çiziliyor yoksa frontend canvas'ında mı — bkz. not) hazırlanır.

> **Tasarım notu:** Overlay çizimi **frontend canvas** katmanında yapılır (bkz. `02-ARCHITECTURE.md` §5), bu endpoint yalnızca ham/temiz kamera görüntüsünü akıtır. Ölçüm koordinatları ayrı olarak `/ws/measurements`'tan gelir. Bu ayrım, overlay'in stil/ölçek değişikliklerinde backend'i yeniden kodlamayı gerektirmez.

### `GET /api/camera/snapshot`
Anlık tek kare foto döner (`image/jpeg`). Manuel ölçüm ekranı bu endpoint'i kullanır.

**Response:** binary JPEG.

---

## 2. Kalibrasyon

### `POST /api/calibration/frame-circle`
Kalibrasyon ekranında kullanıcı ok butonlarıyla referans çemberin piksel çapını değiştirdikçe, güncel çap frontend'de tutulur (backend'e her tık için istek atmak zorunlu değildir — bkz. not). Onaylama anında aşağıdaki endpoint çağrılır:

### `POST /api/calibration/set`
**Request:**
```json
{
  "pixel_diameter": 412.5,
  "real_value": 26.15,
  "unit": "mm"
}
```
**Response:**
```json
{
  "pixels_per_mm": 15.774,
  "unit": "mm",
  "calibrated_at": "2026-07-31T10:12:00Z"
}
```
Backend, `real_value`'yu dahili olarak mm'ye çevirip `pixels_per_mm` hesaplar ve `config.json`'a yazar (bkz. `04-CV_PIPELINE.md` §Kalibrasyon Matematiği).

### `GET /api/calibration/status`
**Response:**
```json
{
  "is_calibrated": true,
  "pixels_per_mm": 15.774,
  "reference_real_diameter_mm": 26.15,
  "calibrated_at": "2026-07-31T10:12:00Z",
  "ui_circle_diameter_px": 300,
  "ui_circle_step_px": 2,
  "ui_circle_move_step_px": 5
}
```
> `ui_circle_*` alanları `config.json` → `calibration` bölümünden gelir; frontend referans çemberinin başlangıç çapını, boyut ve konum adımlarını buradan alır (hardcode yok).

---

## 3. Ayarlar

### `GET /api/settings`
`config.json` dosyasının **tamamını** döner (tüm üst bölümler).

**Response (özet):**
```json
{
  "server": { "host": "0.0.0.0", "port": 8000, "allowed_origins": ["*"] },
  "camera": { "device_index": 0, "capture_backend": "auto", "width": 1920, "height": 1080, "requested_fps": 30, "stream_target_fps": 20, "stream_jpeg_quality": 80, "snapshot_jpeg_quality": 95 },
  "calibration": { "pixels_per_mm": null, "reference_object": "1_try_coin", "reference_real_diameter_mm": 26.15, "last_calibrated_at": null, "ui_circle_diameter_px": 300, "ui_circle_step_px": 2, "ui_circle_move_step_px": 5 },
  "cv_pipeline": { "circularity_threshold": 0.85, "/* …tüm cv_pipeline alanları… */": true },
  "manual_measure": { "snap_origin_tolerance_px": 10, "snap_axis_tolerance_deg": 3, "line_hit_tolerance_px": 8 },
  "settings": {
    "unit": "mm",
    "display_mode": "live",
    "photo_mode": {
      "average_frame_count": 5,
      "result_display": "duration",
      "result_display_seconds": 5
    }
  }
}
```

### `PUT /api/settings`
Kısmi güncelleme: gönderilen üst bölümler (`server` | `camera` | `calibration` | `cv_pipeline` | `manual_measure` | `settings`) mevcut config ile deep-merge edilir; gönderilmeyenler korunur. Geçersiz değer → HTTP **422** `SETTINGS_VALIDATION_ERROR`.

`calibration.pixels_per_mm` ve `calibration.last_calibrated_at` PUT ile yazılmaz (kalibrasyon endpoint'i yazar).

**Response:**
```json
{
  "config": { /* GET ile aynı tam yapı */ },
  "restart_required": ["server"],
  "camera_restarted": false,
  "camera_restarting": true
}
```
- `camera` değiştiyse backend `camera_service.restart_async()` tetikler → `camera_restarting: true` (PUT bloklanmaz).
- `server` değiştiyse CORS/host/port için process restart gerekir → `restart_required` içinde `"server"`.

Geriye uyumluluk: gövdede düz `{ "unit", "display_mode", "photo_mode" }` gönderilirse `settings` altına map edilir.

### `POST /api/settings/reset`
Varsayılanlara sıfırlar; mevcut `pixels_per_mm` / `last_calibrated_at` korunur. Yanıt şekli PUT ile aynı.

---

## 4. Ölçüm

### `WS /ws/measurements`
Canlı modda backend, her işlenmiş frame için ölçüm sonuçlarını bu WebSocket üzerinden JSON olarak yayınlar (ör. saniyede birkaç kez, `CV_PIPELINE`'daki FPS hedefine göre).

**Yayınlanan mesaj örneği:**
```json
{
  "timestamp": "2026-07-31T10:15:03.120Z",
  "unit": "mm",
  "measurements": [
    {
      "id": "outer",
      "contour_type": "circle",
      "center_px": [320, 240],
      "diameter_value": 42.3,
      "diameter_px": 667.1
    },
    {
      "id": "inner",
      "contour_type": "line",
      "from_px": [280, 240],
      "to_px": [360, 240],
      "length_value": 12.6,
      "length_px": 198.9
    }
  ]
}
```
`contour_type`: `"circle"` ise `center_px` + `diameter_value` zorunlu; `"line"` ise `from_px`/`to_px` + `length_value` zorunlu.

**Durum alanları (ek, geriye uyumlu):** Yayın sıklığı `config.cv_pipeline.pipeline_hz`. Kamera kopsa bile soket açık kalır; şu mesajlar gönderilebilir:

| `status` | Anlamı |
|---|---|
| `ok` | Ölçümler dolu |
| `camera_unavailable` | Kamera yok / kare yok (`code`: `CAMERA_NOT_AVAILABLE`) |
| `calibration_not_set` | Kalibrasyon yok |
| `no_object_detected` | Bu karede nesne yok |

`overlay_smoothing_window` > 1 ise backend, id bazlı hareketli ortalama uygular.

### `POST /api/measurement/photo`
Foto modunu tetikler: N ardışık frame yakalar (`settings.photo_mode.average_frame_count` veya `cv_pipeline.photo_mode_frame_count`), her birinde `cv_pipeline` çalıştırır, `photo_mode_aggregation` (median/mean) + opsiyonel outlier eleme ile birleştirir.

**Response:**
```json
{
  "photo_base64": "...jpeg base64...",
  "unit": "mm",
  "measurements": [ /* /ws/measurements ile aynı şema */ ],
  "display": { "mode": "duration", "seconds": 5 },
  "quality": {
    "frames_captured": 10,
    "frames_valid": 9,
    "frames_used": 8,
    "frames_rejected": 1,
    "frames_failed_detection": 1,
    "aggregation": "median",
    "stddev_by_id": { "outer": 0.12, "inner": 0.08 }
  }
}
```

`INSUFFICIENT_VALID_FRAMES` (HTTP 422): geçerli frame sayısı `photo_mode_min_valid_frames` altındaysa.

### `POST /api/measurement/manual`
Manuel ölçüm ekranında iki nokta arası mesafe hesaplatmak için.

**Request:**
```json
{ "point_a_px": [120, 340], "point_b_px": [480, 340] }
```
**Response:**
```json
{ "distance_px": 360.0, "distance_value": 22.83, "unit": "mm" }
```
> Snap mantığı (orijine/eksene hizalama) **frontend'de** uygulanır (kullanıcıya anlık görsel geri bildirim gerektiği için); bu endpoint sadece son onaylanmış iki nokta için gerçek mesafeyi döner.

### `POST /api/measurement/debug`
Kameradan bağımsız debug/görsel doğrulama. Multipart form-data ile tek görüntü yüklenir (`file` alanı). Opsiyonel query: `unit` (`mm`|`cm`|`inç`); yoksa `settings.unit` kullanılır. Aynı `cv_pipeline.process_frame` mantığı çalışır.

**Request:** `multipart/form-data` — `file`: image/jpeg|png|…

**Response:**
```json
{
  "unit": "mm",
  "measurements": [ /* /ws/measurements ile aynı şema */ ],
  "binary_mask_png_base64": "...",
  "annotated_png_base64": "..."
}
```

### `GET /api/diagnostics`
M9 — uçtan uca donanım testi sırasında anlık sistem durumu (ölçüm algoritmasını değiştirmez).

**Response:**
```json
{
  "timestamp": "2026-07-31T12:00:00Z",
  "camera": {
    "is_available": true,
    "is_restarting": false,
    "device_index": 0,
    "capture_backend": "dshow",
    "resolution": { "width": 1920, "height": 1080 },
    "fps": 30.0,
    "requested_fps": 30.0,
    "stream_target_fps": 20.0
  },
  "calibration": {
    "is_calibrated": true,
    "pixels_per_mm": 15.774,
    "last_calibrated_at": "2026-07-31T10:12:00Z",
    "reference_real_diameter_mm": 26.15
  },
  "cv_pipeline": {
    "invert_binary": false,
    "threshold_method": "otsu",
    "circularity_threshold": 0.85,
    "min_contour_area": 500,
    "max_contour_area": 0,
    "exclude_border_contours": true,
    "object_selection": "largest",
    "pipeline_hz": 8
  },
  "photo_mode": {
    "ui_average_frame_count": 5,
    "ui_result_display": "duration",
    "ui_result_display_seconds": 5,
    "photo_mode_frame_count": 10,
    "photo_mode_capture_interval_ms": 50,
    "photo_mode_aggregation": "median",
    "photo_mode_outlier_reject_ratio": 0,
    "photo_mode_min_valid_frames": 3,
    "effective_frame_count": 5
  },
  "manual_measure": {
    "snap_origin_tolerance_px": 10,
    "snap_axis_tolerance_deg": 3,
    "line_hit_tolerance_px": 8
  },
  "websocket": {
    "measurements_active_connections": 1
  }
}
```

> `cv_pipeline` özet alanları; tam liste `GET /api/settings` → `cv_pipeline`. `photo_mode.effective_frame_count` = UI `average_frame_count` varsa o, yoksa pipeline `photo_mode_frame_count`.

---

## 5. Hata Kodları

| Kod | Anlamı |
|---|---|
| `CALIBRATION_NOT_SET` | Ölçüm istendi ama kalibrasyon yapılmamış (`message` eylem önerisi içerir) |
| `CAMERA_NOT_AVAILABLE` | Kamera açılamadı / bağlantı koptu |
| `NO_OBJECT_DETECTED` | Görüntüde ölçülecek kontur bulunamadı |
| `INSUFFICIENT_VALID_FRAMES` | Foto modunda yeterli geçerli frame yok |
| `SETTINGS_VALIDATION_ERROR` | Ayarlar PUT gövdesi geçersiz (HTTP 422) |
| `INVALID_UNIT` | Desteklenmeyen birim değeri gönderildi |
