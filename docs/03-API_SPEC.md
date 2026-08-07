# 03 — API Spesifikasyonu

> **Mimari:** "Vizör + Burst Ölçüm" (bkz. `02-ARCHITECTURE.md`). Canlı/Foto
> modu ayrımı ve `/ws/measurements` yoktur; ölçüm sadece `POST /api/measure`
> ile istek/yanıt bazlı tetiklenir.

Tüm yanıtlar JSON'dur (stream endpoint'i hariç). Hata formatı standarttır:

```json
{ "error": true, "code": "CALIBRATION_NOT_SET", "message": "Kalibrasyon henüz yapılmadı." }
```

## 1. Kamera

### `GET /api/camera/stream`
**Sadece vizör** — MJPEG multipart stream döner (`multipart/x-mixed-replace; boundary=frame`). Frontend'de doğrudan `<img src="...">` ile tüketilir. Ham frame `camera.viewfinder_width/height`'a resize edilip akıtılır; **hiçbir CV işlemi veya overlay çizimi yapılmaz** — sadece nesneyi kadraja yerleştirmek içindir.

### `GET /api/camera/snapshot`
Ham/tam çözünürlük (ör. 4K) tek kare döner (`image/jpeg`). Manuel ölçüm ekranı bu endpoint'i kullanır.

**Response:** binary JPEG.

---

## 2. Kalibrasyon

Kalibrasyon canlı vizör üzerinden **yapılmaz**; önce bir fotoğraf yakalanır, referans çemberi o foto üzerinde ayarlanır (`02-ARCHITECTURE.md` §1, `04-CV_PIPELINE.md` §6.1).

### `POST /api/calibration/capture`
Kalibrasyon ekranı açıldığında (veya "Yeniden Çek" ile) ham/tam çözünürlük bir fotoğraf yakalar.

**Response:**
```json
{
  "photo_base64": "...jpeg base64...",
  "width": 3840,
  "height": 2160
}
```

### `POST /api/calibration/auto-fit`
**"Otomatik Bul":** `/capture` ile alınan fotoğraf ekrana geldikten hemen sonra frontend tarafından arka planda çağrılır. Analiz, mümkünse **son `/capture` karesinin bellekteki kopyası** üzerinde yapılır (`calibration_capture_state`) — böylece ekranda görünen fotoğraf ile auto-fit karesi birebir aynıdır (yeni kamera karesi değil).

> **M14/M15:** Aktif Reçete'nin `cv_pipeline` ayarlarından BAĞIMSIZ, sabit mantık: gri ton → hafif `GaussianBlur` → **Otsu** (`cv2.THRESH_OTSU`) → her iki polaritede (`binary` ve `~binary`) `cv2.findContours(..., RETR_EXTERNAL)` → kareyi doldurmayan en büyük alanlı kontur → `cv2.minEnclosingCircle`. Alan/kenar filtreleri, blur miktarı, morfoloji YOKTUR — bunlar reçeteye özel ayarlardır ve kalibrasyonu etkilememelidir.

**Response:**
```json
{ "cx": 1923.4, "cy": 1077.8, "r": 210.6, "raw_width": 3840, "raw_height": 2160 }
```
`raw_width`/`raw_height`, analiz edilen ham karenin piksel boyutudur — frontend, çemberi ekrana ölçeklerken (`displayWidth / raw_width`) veya kırparken tarayıcının `<img>` elementinin `naturalWidth`'i henüz decode edilmemiş olabileceği (yarış durumu) riskine karşı bu değerlere güvenir.

Nesne bulunamazsa **404** `NO_OBJECT_DETECTED`, kamera yoksa **503** `CAMERA_NOT_AVAILABLE` döner — her iki durumda da frontend sessizce yoksayar (operatör her zaman elle konumlandırabilir; bu sadece bir kolaylıktır, zorunlu bir adım değildir).

### `POST /api/calibration/set`
Kullanıcı, yakalanan fotoğraf üzerinde referans çemberi (+/− butonları **veya** doğrudan piksel çapı girişi, ok tuşlarıyla/basılı-tutmayla konum, **veya** yukarıdaki "Otomatik Bul" sonucu) ayarlayıp onayladığında çağrılır. `pixel_diameter`, capture fotoğrafının piksel uzayındadır. `reference_object` operatörün Kalibrasyon ekranında serbestçe yazdığı isimdir (M11 — kod içinde "1 TL" hardcode değildir); gönderilmezse mevcut isim korunur.

**Request:**
```json
{
  "pixel_diameter": 412.5,
  "real_value": 26.15,
  "unit": "mm",
  "reference_object": "1 TL"
}
```
**Response:**
```json
{
  "pixels_per_mm": 15.774,
  "unit": "mm",
  "reference_object": "1 TL",
  "calibrated_at": "2026-07-31T10:12:00Z"
}
```
Backend, `real_value`'yu dahili olarak mm'ye çevirip `pixels_per_mm` hesaplar ve `config.json`'a yazar (bkz. `04-CV_PIPELINE.md` §5).

### `GET /api/calibration/status`
**Response:**
```json
{
  "is_calibrated": true,
  "pixels_per_mm": 15.774,
  "reference_object": "1 TL",
  "reference_real_diameter_mm": 26.15,
  "calibrated_at": "2026-07-31T10:12:00Z",
  "ui_circle_diameter_px": 300,
  "ui_circle_step_px": 2,
  "ui_circle_move_step_px": 5
}
```
> `ui_circle_*` alanları `config.json` → `calibration` bölümünden gelir; frontend referans çemberinin başlangıç çapını, boyut ve konum adımlarını buradan alır (hardcode yok).
>
> **M11 not:** Bir Reçete aktifleştirildiğinde (`POST /api/recipes/{name}/activate`, bkz. §6) `pixels_per_mm`/`reference_object`/`reference_real_diameter_mm` bu endpoint'ten BAĞIMSIZ olarak da güncellenebilir — optik perspektif hatası nedeniyle her reçetenin kendi oranı vardır (`04-CV_PIPELINE.md` §6.1).

---

## 3. Ayarlar

### `GET /api/settings`
`config.json` dosyasının **tamamını** döner (tüm üst bölümler) — bu, backend'in doğruluk kaynağıdır. **Operatör (HMI) arayüzü** artık bunun sadece bir alt kümesini (`settings.unit`, kamera kalite/çözünürlük alanları, `measurement`) düzenlenebilir gösterir; `device_index`/`capture_backend`/`server`/`manual_measure`/`cv_pipeline` (Reçete/Pipeline sayfasına taşındı) UI'dan kaldırılmıştır ama API'de değişmemiştir (M11 — bkz. `05-UI_SPEC.md` §2).

**Response (özet):**
```json
{
  "server": { "host": "0.0.0.0", "port": 8000, "allowed_origins": ["*"] },
  "camera": {
    "device_index": 0, "capture_backend": "auto",
    "capture_width": 3840, "capture_height": 2160, "requested_fps": 15,
    "viewfinder_width": 1920, "viewfinder_height": 1080,
    "viewfinder_target_fps": 20, "viewfinder_jpeg_quality": 80,
    "capture_jpeg_quality": 95
  },
  "calibration": { "pixels_per_mm": null, "reference_object": "1 TL", "reference_real_diameter_mm": 26.15, "last_calibrated_at": null, "ui_circle_diameter_px": 300, "ui_circle_step_px": 2, "ui_circle_move_step_px": 5 },
  "cv_pipeline": { "circularity_threshold": 0.85, "/* …tüm cv_pipeline alanları… */": true },
  "measurement": { "burst_frame_count": 3, "burst_capture_interval_ms": 80, "burst_min_valid_frames": 2 },
  "manual_measure": { "snap_origin_tolerance_px": 10, "snap_axis_tolerance_deg": 3, "line_hit_tolerance_px": 8 },
  "settings": { "unit": "mm" },
  "pipeline_debug": { "preview_width_px": 1080, "preview_jpeg_quality": 80 }
}
```

### `PUT /api/settings`
Kısmi güncelleme: gönderilen üst bölümler (`server` | `camera` | `calibration` | `cv_pipeline` | `measurement` | `manual_measure` | `settings` | `pipeline_debug`) mevcut config ile deep-merge edilir; gönderilmeyenler korunur. Geçersiz değer → HTTP **422** `SETTINGS_VALIDATION_ERROR`.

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

Geriye uyumluluk: gövdede düz `{ "unit" }` gönderilirse `settings` altına map edilir.

### `POST /api/settings/reset`
Varsayılanlara sıfırlar; mevcut `pixels_per_mm` / `last_calibrated_at` korunur. Yanıt şekli PUT ile aynı.

---

## 4. Ölçüm

### `POST /api/measure`
**Ana ölçüm eylemi.** Kullanıcı arayüzdeki "Ölç" butonuna bastığında çağrılır. Burst yakalama + medyan birleştirme (`04-CV_PIPELINE.md` §6): `measurement.burst_frame_count` (varsayılan 3) ardışık ham/4K kare yakalanır, her biri bağımsız ölçülür, id bazlı medyan alınır, medyana en yakın kareye çizim yapılır.

**Response:**
```json
{
  "photo_base64": "...annotated jpeg base64 (4K)...",
  "unit": "mm",
  "measurements": [
    {
      "id": "outer",
      "contour_type": "circle",
      "center_px": [1920, 1080],
      "diameter_value": 42.3,
      "diameter_px": 667.1
    },
    {
      "id": "inner",
      "contour_type": "line",
      "from_px": [1780, 1080],
      "to_px": [2060, 1080],
      "length_value": 12.6,
      "length_px": 198.9
    }
  ],
  "quality": {
    "frames_captured": 3,
    "frames_valid": 3,
    "frames_no_detection": 0,
    "stddev_by_id": { "outer": 0.12, "inner": 0.08 }
  }
}
```
`contour_type`: `"circle"` ise `center_px` + `diameter_value` zorunlu; `"line"` ise `from_px`/`to_px` + `length_value` zorunlu.

Sonuç, frontend'de kullanıcı **"Kapat"** deyene kadar ekranda kalır (otomatik zamanlayıcı/ESC ile kapanma yoktur — eski foto modu süreli/ESC ayrımı kaldırılmıştır).

`INSUFFICIENT_VALID_FRAMES` (HTTP 422): geçerli (nesne bulunmuş) kare sayısı `measurement.burst_min_valid_frames` altındaysa.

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
> Snap mantığı (orijine/eksene hizalama) **frontend'de** uygulanır (kullanıcıya anlık görsel geri bildirim gerektiği için); bu endpoint sadece son onaylanmış iki nokta için gerçek mesafeyi döner. Nokta koordinatları, `GET /api/camera/snapshot`'ın döndürdüğü ham/tam çözünürlük foto uzayındadır — `pixels_per_mm` ile aynı çözünürlük.

### `POST /api/measurement/debug`
Kameradan bağımsız debug/görsel doğrulama aracı (M9). Multipart form-data ile tek görüntü yüklenir (`file` alanı). Opsiyonel query: `unit` (`mm`|`cm`|`inç`); yoksa `settings.unit` kullanılır. Aynı `cv_pipeline.process_frame` mantığı çalışır.

**Request:** `multipart/form-data` — `file`: image/jpeg|png|…

**Response:**
```json
{
  "unit": "mm",
  "measurements": [ /* /api/measure ile aynı şema */ ],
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
    "capture_resolution": { "width": 3840, "height": 2160 },
    "viewfinder_resolution": { "width": 1920, "height": 1080 },
    "fps": 15.0,
    "requested_fps": 15.0,
    "viewfinder_target_fps": 20.0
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
    "object_selection": "largest"
  },
  "measurement": {
    "burst_frame_count": 3,
    "burst_capture_interval_ms": 80,
    "burst_min_valid_frames": 2
  },
  "manual_measure": {
    "snap_origin_tolerance_px": 10,
    "snap_axis_tolerance_deg": 3,
    "line_hit_tolerance_px": 8
  }
}
```

> `cv_pipeline` özet alanları; tam liste `GET /api/settings` → `cv_pipeline`.

---

## 6. Reçete (Recipe) — M11 ADIM 3

`recipes.json` tabanlı (DB değil) cisim/reçete deposu — her reçete kendi `cv_pipeline` ayarlarını **ve** kendi `pixels_per_mm`/referans bilgisini taşır. Gerekçe: endüstriyel kameralarda optik perspektif (paraksiyel) hatası nedeniyle farklı kalınlık/boydaki parçalar farklı çalışma mesafesinde durur, dolayısıyla piksel/mm oranı fikstüre özeldir — global/tek bir kalibrasyon **yeterli değildir** (bkz. `04-CV_PIPELINE.md` §6.1). Bir reçete aktifleştirildiğinde `cv_pipeline` + `pixels_per_mm` + referans bilgisi **tek adımda** canlı `config.json`'a yazılır; operatörden yeniden kalibrasyon istenmez.

Reçete kaydı: `{ "name", "reference_object", "reference_real_diameter_mm", "pixels_per_mm", "cv_pipeline" }`.

### `GET /api/recipes`
**Response:**
```json
{
  "active_recipe_name": "Buyuk Disk",
  "recipes": [
    {
      "name": "Buyuk Disk",
      "reference_object": "1 TL",
      "reference_real_diameter_mm": 23.25,
      "pixels_per_mm": 12.5,
      "cv_pipeline": { "/* …tüm cv_pipeline alanları… */": true }
    }
  ]
}
```

### `POST /api/recipes`
Yeni bir reçete oluşturur ("Yeni Ekle / Farklı Kaydet"). Gövde `RecipeCreateRequest` = yukarıdaki kayıt + `name`. Operatör sadece bir isim girer; `pixels_per_mm`/`cv_pipeline`/referans bilgisi frontend tarafından **anlık canlı config'ten** doldurulur (M11 ADIM 3 — "o anki `pixels_per_mm` değeri de reçeteye mühürlenir"). Aynı isim varsa HTTP **409** `RECIPE_ALREADY_EXISTS`. Yanıt `GET /api/recipes` ile aynı şema.

### `PUT /api/recipes/{name}`
Var olan bir reçeteyi üzerine yazar ("Kaydet"). Gövde: kayıt (isim hariç). Yoksa HTTP **404** `RECIPE_NOT_FOUND`.

### `DELETE /api/recipes/{name}`
Reçeteyi siler. Aktif reçete silinirse `active_recipe_name` `null` olur (canlı config **değişmez** — sadece bookkeeping). Yoksa HTTP **404** `RECIPE_NOT_FOUND`.

### `POST /api/recipes/{name}/activate`
Reçeteyi etkinleştirir: `cv_pipeline` + `pixels_per_mm` + `reference_object`/`reference_real_diameter_mm` **tek adımda** canlı `config.json`'a yazılır (bkz. `calibration_service.apply_recipe_calibration`).

**Response:**
```json
{
  "config": { "/* GET /api/settings ile aynı tam yapı, güncellenmiş */": true },
  "active_recipe_name": "Buyuk Disk"
}
```

---

## 7. Reçete / Pipeline Debug (Şelale / Waterfall) — M11 ADIM 4

Operatör "Reçete / Pipeline" sayfasında bir CV ayarını değiştirdiğinde (debounce ile) tetiklenir. **Taslak** (henüz kaydedilmemiş) `cv_pipeline` ayarları, bellekteki (veya lazy yakalanan) TEK bir 4K test karesi üzerinde adım adım çalıştırılır; `config.json` bu istekle **değiştirilmez**.

### `POST /api/debug-pipeline/capture`
Yeni bir 4K test karesi yakalar ve bellekte tutar (diske yazılmaz — bu bir ölçüm geçmişi değildir, AGENTS.md).

**Response:** `{ "width": 3840, "height": 2160 }`. Kamera yoksa HTTP **503** `CAMERA_NOT_AVAILABLE`.

### `POST /api/debug-pipeline`
**Request:**
```json
{ "cv_pipeline": { "/* taslak — henüz kaydedilmemiş cv_pipeline alanları */": true } }
```
**Response:**
```json
{
  "detected": true,
  "measurements": [ "/* /api/measure ile aynı şema (kalibrasyon yoksa *_value: null, etiket px gösterir) */" ],
  "steps": [
    { "step": "1. Griye Cevirme", "time_ms": 1.2, "image_base64": "...jpeg..." },
    { "step": "2. Esikleme - Otsu", "time_ms": 3.4, "image_base64": "...jpeg..." },
    { "step": "4. Kontur Tespiti (1 nesne)", "time_ms": 0.9, "image_base64": "...jpeg..." }
  ]
}
```
Her adımın görüntüsü `pipeline_debug.preview_width_px`'e küçültülüp `pipeline_debug.preview_jpeg_quality` ile JPEG'e sıkıştırılır (asıl işleme her zaman 4K'da yapılır — sadece dönen önizleme küçültülür). Test karesi hiç yoksa bu endpoint otomatik olarak bir tane yakalar (kamera yoksa HTTP **503**). Kontur bulunamazsa hata FIRLATILMAZ; `detected: false` ile o ana kadarki adımlar döner (operatör nedenini görebilsin).

---

## 8. Hata Kodları

| Kod | Anlamı |
|---|---|
| `CALIBRATION_NOT_SET` | Ölçüm istendi ama kalibrasyon yapılmamış (`message` eylem önerisi içerir) |
| `CAMERA_NOT_AVAILABLE` | Kamera açılamadı / bağlantı koptu |
| `NO_OBJECT_DETECTED` | Görüntüde ölçülecek kontur bulunamadı |
| `INSUFFICIENT_VALID_FRAMES` | Burst ölçümde yeterli geçerli kare yok |
| `SETTINGS_VALIDATION_ERROR` | Ayarlar PUT gövdesi geçersiz (HTTP 422) |
| `INVALID_UNIT` | Desteklenmeyen birim değeri gönderildi |
| `RECIPE_NOT_FOUND` | Belirtilen isimde bir reçete yok (HTTP 404) |
| `RECIPE_ALREADY_EXISTS` | Aynı isimde bir reçete zaten var (HTTP 409) |
