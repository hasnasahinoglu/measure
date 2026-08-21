# 03 — API Sözleşmesi

Taban adres: `http://<host>:<port>` (`config.json` → `server`). Tüm gövdeler
JSON'dur (aksi belirtilmedikçe). Hata biçimi her uçta aynıdır:

```json
{ "error": true, "code": "SCALE_NOT_SET", "message": "Ölçek tanımlı değil…" }
```

## 0. Sağlık

### `GET /api/health`
```json
{ "status": "ok", "service": "kumpas-backend", "camera_available": true, "recipe_count": 3 }
```

## 1. Kamera

### `GET /api/camera/stream`
Vizör: `multipart/x-mixed-replace` MJPEG akışı. Düşük çözünürlük, **CV/overlay
yok**. Kamera yoksa `503 CAMERA_NOT_AVAILABLE`.

### `GET /api/camera/snapshot`
Ham/tam çözünürlükte tek kare (`image/jpeg`). Manuel ölçüm ekranı bunu kullanır.
Kamera yoksa `503 CAMERA_NOT_AVAILABLE`.

## 2. Ölçek / kalibrasyon

Ölçeğin kanonik anlamı: **bir pikselin karşılığı mm** (mm/px). Alan adı
`pixel_to_mm`.

### `GET /api/calibration/status`
```json
{
  "is_set": true,
  "pixel_to_mm": 0.04375,
  "source": "manual",
  "camera_height_mm": null,
  "reference_distance_mm": null,
  "updated_at": null
}
```

### `POST /api/calibration/scale`
Ölçeği elle ayarlar (kinematik akış gelene kadar geçerli yol).

```json
{ "pixel_to_mm": 0.0125, "camera_height_mm": 480.0, "reference_distance_mm": 476.0 }
```
`pixel_to_mm` zorunlu ve `> 0`; diğerleri opsiyonel. Yanıt:
`GET /api/calibration/status` ile aynı gövde (`source: "manual"`, `updated_at`
dolu). Geçersiz değer → `422`.

### `POST /api/calibration/kinematic`
Robot kaydırmalı otomatik kalibrasyon. **Henüz uygulanmadı:**
`501 NOT_IMPLEMENTED`. Sözleşmesi: gövde almaz, başarı durumunda
`GET /api/calibration/status` gövdesini `source: "kinematic"` ile döner.

> Eski referans-nesne uçları (`/capture`, `/auto-fit`, `/set`, `/reset`)
> kaldırılmıştır; çağrılırsa `404` döner.

## 3. Ayarlar

### `GET /api/settings`
`config.json`'ın tamamı (§2, `02-ARCHITECTURE.md` şeması).

### `PUT /api/settings`
Kısmi yama. Yalnızca bilinen üst düzey bölümler kabul edilir
(`server`, `camera`, `robot`, `laser`, `measurement`, `manual_measure`,
`settings`). Yama mevcut config ile birleştirilir ve `FullConfigModel` ile
doğrulanır; geçersizse hiçbir şey yazılmaz.

```json
{ "settings": { "unit": "cm" }, "measurement": { "frame_count": 5 } }
```
```json
{ "config": { ... }, "restart_required": [], "camera_restarting": false }
```
- `camera` alanları değişirse kamera arka planda yeniden bağlanır →
  `camera_restarting: true`.
- `server` alanları için süreç yeniden başlatılmalıdır → `restart_required`.
- `scale` yamayla yazılamaz (sessizce atılır); tek yazma yolu §2'deki uçlardır.
- Doğrulama hatası → `422 SETTINGS_VALIDATION_ERROR` + `details`.

### `POST /api/settings/reset`
Varsayılanlara döner, **ölçek korunur**. Yanıt `PUT` ile aynı biçimdedir.

## 4. Ölçüm

### `POST /api/measure`
Gövde opsiyoneldir:
```json
{ "recipe": "round_disk", "include_steps": true }
```
- `recipe` verilmezse `measurement.active_recipe` kullanılır.
- `include_steps: false` şelale görsellerini üretmez (daha hızlı/hafif yanıt).

Başarılı yanıt:
```json
{
  "recipe": {
    "name": "stepped_ring",
    "display_name": "Kademeli Halka",
    "description": "…",
    "part_thickness_mm": 12.0,
    "requires_robot": false,
    "requires_laser": false
  },
  "unit": "mm",
  "measurements": [
    {
      "id": "outer_diameter",
      "label": "Dış çap",
      "kind": "circle",
      "value": 61.24,
      "unit": "mm",
      "value_px": 1399.8,
      "center_px": [1420.0, 1418.5],
      "from_px": null,
      "to_px": null,
      "meta": { "plane": "dış bilezik" }
    }
  ],
  "photo_base64": "…",
  "steps": [
    { "index": 0, "name": "1. Gri tonlama", "time_ms": 3.4, "image_base64": "…" }
  ],
  "quality": {
    "frames_captured": 3,
    "frames_valid": 3,
    "frames_used": 3,
    "representative_frame_index": 1,
    "aggregation": "median"
  },
  "scale": { "is_set": true, "pixel_to_mm": 0.04375, "source": "manual",
             "laser_offset_mm": 0.0 },
  "notes": []
}
```

| Durum | Kod | Anlam |
|---|---|---|
| `404` | `RECIPE_NOT_FOUND` | İstenen reçete kayıtlı değil |
| `400` | `SCALE_NOT_SET` | Ölçek tanımlı değil |
| `400` | `INVALID_UNIT` | `settings.unit` geçersiz |
| `503` | `CAMERA_NOT_AVAILABLE` | Kameradan kare alınamadı |
| `422` | `INSUFFICIENT_VALID_FRAMES` | Geçerli kare sayısı `min_valid_frames` altında |
| `404` | `NO_OBJECT_DETECTED` | Reçete parçayı/kenarı bulamadı |

`kind` iki değer alır: `circle` (merkez + çap; `value_px` = çap) ve `segment`
(`from_px` → `to_px`; `value_px` = uzunluk).

### `POST /api/measurement/manual`
```json
{ "point_a_px": [120, 340], "point_b_px": [980, 341] }
```
```json
{ "distance_px": 860.0, "distance_value": 37.63, "unit": "mm" }
```
Ölçek yoksa `400 SCALE_NOT_SET`. Noktalar **ham kare** piksel koordinatlarıdır.

## 5. Reçeteler

Reçeteler backend'de kod modülüdür: **oluşturma/güncelleme/silme ucu yoktur.**

### `GET /api/recipes`
```json
{
  "active_recipe": "round_disk",
  "recipes": [
    { "name": "rect_plate", "display_name": "Düz Kenarlı Plaka", "description": "…",
      "part_thickness_mm": 3.0, "requires_robot": false, "requires_laser": false }
  ]
}
```

### `POST /api/recipes/{name}/activate`
Aktif reçeteyi değiştirir ve `config.json`'a yazar. Yanıt `GET /api/recipes` ile
aynıdır. Bilinmeyen ad → `404 RECIPE_NOT_FOUND`.

## 6. Tanı

### `GET /api/diagnostics`
Tek çağrıda sistem durumu; sorun ararken ilk bakılacak yer.
```json
{
  "timestamp": "2026-08-21T01:36:25Z",
  "camera": { "is_available": true, "is_restarting": false, "source": "opencv",
              "device": {}, "capture_resolution": {}, "viewfinder_resolution": {},
              "last_frame_resolution": null, "fps": 15.0, "last_error": null },
  "scale":  { "is_set": true, "pixel_to_mm": 0.04375, "source": "manual" },
  "robot":  { "enabled": false, "is_connected": false, "ip": "192.168.58.2",
              "detail": "config.json → robot.enabled = false" },
  "laser":  { "name": "manual", "model": "manuel giriş", "is_connected": true,
              "is_live": false, "manual_distance_mm": null, "enabled": false,
              "offset": { "value_mm": 0.0, "is_live": false,
                          "source": "config.static_offset_mm" } },
  "recipes": { "active_recipe": "round_disk", "recipes": [ … ] },
  "measurement": { … }, "manual_measure": { … }
}
```

## 7. Hata kodları

| Kod | HTTP | Açıklama |
|---|---|---|
| `CAMERA_NOT_AVAILABLE` | 503 | Kamera açılamadı / kare yok |
| `SCALE_NOT_SET` | 400 | mm/px tanımlı değil |
| `INVALID_UNIT` | 400 | Bilinmeyen ölçü birimi |
| `RECIPE_NOT_FOUND` | 404 | Reçete modülü yok |
| `NO_OBJECT_DETECTED` | 404 | Reçete ölçüm üretemedi |
| `INSUFFICIENT_VALID_FRAMES` | 422 | Yeterli geçerli kare yok |
| `SETTINGS_VALIDATION_ERROR` | 422 | Config yaması şemaya uymadı |
| `NOT_IMPLEMENTED` | 501 | Sözleşmesi tanımlı, henüz yazılmadı (kinematik) |
| `ROBOT_UNAVAILABLE` | 503 | Robot kapalı/bağlanamadı |
| `LASER_UNAVAILABLE` | 503 | Lazer kapalı/okunamadı |
