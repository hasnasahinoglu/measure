# 02 — Sistem Mimarisi

## 1. Genel Veri Akışı

```
[USB/CSI Kamera]
      |  cv2.VideoCapture (arka planda ayrı thread)
      v
[CameraService]  --frame--> [CVPipelineService] --> ölçüm sonuçları (JSON) + işlenmiş frame
      |                                                        |
      |  (ham/işlenmiş frame, MJPEG veya WS binary)            |  (ölçüm JSON, WS/REST)
      v                                                        v
[FastAPI Router Katmanı] <---------------------------------------
      |
      v
[Frontend: index.html + canvas overlay + JS modülleri]
```

- Kamera her zaman backend'e bağlıdır; frontend kamerayı hiç görmez.
- Görüntü akışı ile ölçüm verisi ayrı kanallardan gidebilir: video/foto **MJPEG stream** (`/api/camera/stream`), ölçüm sonuçları **WebSocket** (`/ws/measurements`) üzerinden JSON olarak. Bu ayrım, canvas overlay'in video ile senkron ama bağımsız güncellenmesini kolaylaştırır.

## 2. Klasör Yapısı

```
kumpas/
├── docs/                     # Bu dokümanlar
├── backend/
│   ├── requirements.txt
│   ├── config.json           # Sunucu/kamera + kalibrasyon + kullanıcı ayarları (runtime config, DB DEĞİL)
│   └── app/
│       ├── main.py            # FastAPI app, router include, CORS (server.allowed_origins)
│       ├── config_loader.py   # config.json okuma/yazma (makineye özgü değerler burada)
│       ├── routers/
│       │   ├── camera.py        # /api/camera/*  (stream, snapshot)
│       │   ├── calibration.py   # /api/calibration/*
│       │   ├── measurement.py   # /api/measurement/* (live/photo/manual)
│       │   └── settings.py      # /api/settings/*
│       ├── services/
│       │   ├── camera_service.py     # VideoCapture yönetimi, frame buffer, thread
│       │   ├── cv_pipeline.py        # Kontur tespiti, şekil sınıflandırma, ölçüm hesabı
│       │   └── calibration_service.py # piksel/mm hesap ve config okuma/yazma
│       └── models/
│           └── schemas.py     # Pydantic request/response şemaları
└── frontend/
    ├── index.html
    ├── css/style.css
    ├── js/
    │   ├── main.js          # Genel state, navbar, mod geçişleri
    │   ├── video_overlay.js # Ortak MJPEG src + canvas overlay sync (canlı/kalibrasyon)
    │   ├── calibration.js   # Referans ayarlama ekranı mantığı
    │   ├── live.js          # Canlı/foto ölçüm overlay çizimi
    │   ├── manual.js        # "Ölçüm Yap" ekranı: snap, undo, silme
    │   └── settings.js      # Ayarlar paneli
    └── assets/
```

## 3. Backend Katman Sorumlulukları

- **`config_loader.py`**: `config.json` için tek okuma/yazma kapısı. Makineye özgü tüm değerler (host/port, kamera index/backend, çözünürlük, FPS, JPEG kalitesi, CORS origin'leri vb.) buradan okunur; kodda hardcode edilmez.
- **`camera_service.py`**: `cv2.VideoCapture` açar, ayrı bir thread'de sürekli frame okur, en güncel frame'i thread-safe bir buffer'da tutar. Cihaz index'i, backend (`capture_backend`), çözünürlük, FPS ve JPEG kalitesi `config.json` → `camera` bölümünden gelir. Router'lar bu buffer'dan okur, kamerayı doğrudan bloklamaz.
- **`cv_pipeline.py`**: Saf görüntü işleme mantığı — girdi: frame (ve kalibrasyon oranı), çıktı: ölçüm listesi (her biri: tip=`circle`/`line`, koordinatlar, piksel değeri, gerçek birim değeri). Bu modül `04-CV_PIPELINE.md`'deki algoritmayı birebir uygular. UI'dan tamamen bağımsız, test edilebilir olmalı. Ayarlanabilir eşikler config'ten okunur.
- **`calibration_service.py`**: Referans çemberin piksel çapını alır, kullanıcının girdiği gerçek değere böler, `config.json`'a yazar (`config_loader` üzerinden). Diğer servisler kalibrasyon oranını buradan okur.
- **`routers/*`**: İnce katman — sadece HTTP/WS sözleşmesini karşılar, iş mantığını `services/`e devreder. Böylece yeni bir istemci (ör. masaüstü uygulaması) aynı servisleri farklı bir router/protokol üzerinden tüketebilir (modülerlik gereksinimi F15/PRD).
- **CORS / sunucu:** `main.py`, `config.json` → `server.allowed_origins` ile CORS'u yapılandırır; uvicorn `host`/`port` değerleri de `server` bölümünden okunur.
- **Ayarların canlı uygulanması:** `PUT /api/settings` sonrası:
  - `camera.*` değiştiyse `CameraService.restart_async()` arka planda VideoCapture'ı yeniden açar (**PUT yanıtını bloklamaz**). Yanıtta `camera_restarting: true` döner; `is_available` geçici olarak false olabilir. Gerekçe: USB/video yeniden açılışı saniyeler sürebilir; senkron timeout+rollback yerine non-blocking tercih edildi (operatör anında HTTP 200 alır, UI banner gösterir).
  - `cv_pipeline`, `manual_measure`, `settings`, `calibration` (UI alanları) bir sonraki ölçüm/frame'de okunur (canlı).
  - `server.*` (host/port/allowed_origins) uygulama başlangıcında bağlandığı için **process yeniden başlatılmadan uygulanmaz**; API `restart_required: ["server"]` döner.
- **`config.json` yazımı atomiktir:** `config.json.tmp` → `fsync` → `os.replace` (`config_loader.save_config`). Yarıda kesilirse önceki dosya bozulmaz.
- **Auth (ileride açılabilir):** Router'lar, opsiyonel bir `Depends(verify_api_key)` dependency'si ile tasarlanır; şu an devre dışı (no-op), ileride `config.json`'a bir `api_key` alanı eklenip aktif edilebilir.

## 4. `config.json` Şeması (taslak)

```json
{
  "server": {
    "host": "0.0.0.0",
    "port": 8000,
    "allowed_origins": ["*"]
  },
  "camera": {
    "device_index": 0,
    "capture_backend": "auto",
    "width": 1920,
    "height": 1080,
    "requested_fps": 30,
    "stream_target_fps": 20,
    "stream_jpeg_quality": 80,
    "snapshot_jpeg_quality": 95
  },
  "calibration": {
    "pixels_per_mm": null,
    "reference_object": "1_try_coin",
    "reference_real_diameter_mm": 26.15,
    "last_calibrated_at": null,
    "ui_circle_diameter_px": 300,
    "ui_circle_step_px": 2,
    "ui_circle_move_step_px": 5
  },
  "cv_pipeline": {
    "circularity_threshold": 0.85,
    "approx_epsilon_ratio": 0.01,
    "min_contour_area": 500,
    "max_contour_area": 0,
    "min_edge_length_px": 20,
    "gaussian_blur_ksize": 5,
    "morph_kernel_size": 5,
    "morph_close_iterations": 1,
    "threshold_method": "otsu",
    "adaptive_block_size": 11,
    "adaptive_c": 2,
    "use_canny": false,
    "canny_low": 50,
    "canny_high": 150,
    "invert_binary": false,
    "use_clahe": false,
    "clahe_clip_limit": 2.0,
    "clahe_tile_grid": 8,
    "exclude_border_contours": true,
    "border_margin_px": 5,
    "object_selection": "largest",
    "pipeline_hz": 8,
    "overlay_smoothing_window": 3,
    "photo_mode_frame_count": 10,
    "photo_mode_capture_interval_ms": 50,
    "photo_mode_aggregation": "median",
    "photo_mode_outlier_reject_ratio": 0,
    "photo_mode_min_valid_frames": 5
  },
  "manual_measure": {
    "snap_origin_tolerance_px": 10,
    "snap_axis_tolerance_deg": 3,
    "line_hit_tolerance_px": 8
  },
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
> **`camera.device_index`:** USB kamera için tamsayı index (`0`, `1`, …) veya geliştirme/test için video dosya yolu (string). Gerekçe: test PC'si ile geliştirme ortamı farklı kaynak kullanabilir.
>
> **`capture_backend` değerleri:** `"auto"` (OpenCV varsayılanı; `VideoCapture`'a ekstra flag verilmez), `"dshow"` → `cv2.CAP_DSHOW`, `"msmf"` → `cv2.CAP_MSMF`, `"v4l2"` → `cv2.CAP_V4L2`. Geliştirme PC'si ile test PC'si farklı olabileceği için makineye göre `config.json` değiştirilir; koda gömülmez.
>
> **`cv_pipeline`:** Kontur/şekil eşikleri ve ön işleme parametreleri (`04-CV_PIPELINE.md`). `threshold_method`: `"otsu"` | `"adaptive"`. `invert_binary`: nesne/zemin polaritesi. `max_contour_area`: `0` = üst sınır yok. `object_selection`: `"largest"` | `"all"` (çoklu nesne; ölçümler aynı `measurements[]` listesinde `outer_N` id'leriyle — mevcut API şemasıyla uyumlu). `exclude_border_contours` / `border_margin_px`: kenara değen konturları ele. `use_clahe` + `clahe_*`: speküler parlama toleransı. `morph_close_iterations`: CLOSE tekrar sayısı. `overlay_smoothing_window`: canlı overlay hareketli ortalama (1 = kapalı).
>
> **Foto modu parametreleri (`cv_pipeline.photo_mode_*`):** `photo_mode_frame_count` sistem varsayılanı N; UI'daki `settings.photo_mode.average_frame_count` varsa capture sırasında **önceliklidir** (05-UI_SPEC §2). `photo_mode_capture_interval_ms`: frame aralığı. `photo_mode_aggregation`: `"median"` | `"mean"`. `photo_mode_outlier_reject_ratio`: `0` = kapalı; aksi halde medyandan sapma eşiği. `photo_mode_min_valid_frames`: minimum geçerli tespit sayısı.
>
> **`manual_measure`:** Manuel ölçüm snap toleransları (`05-UI_SPEC.md` §5). `GET/PUT /api/settings` ile okunur/yazılır.
>
> **`calibration.ui_circle_*`:** Kalibrasyon ekranındaki referans çemberinin başlangıç çapı, boyut adımı ve konum hareket adımı (piksel). Gerekçe: UI adımları da ortama göre ayarlanabilir olmalı (Konfigürasyon Kuralı).
>
> `result_display` değerleri: `"duration"` (süreli gösterim; süre `result_display_seconds` ile) veya `"until_esc"` (ESC'e kadar kalıcı). Gerekçe: `05-UI_SPEC.md` §2 iki seçenek tanımlar; API/config için ikinci değerin adı burada sabitlenir.
>
> Not: Bu dosya "ölçüm geçmişi" değildir; yalnızca sistemin güncel çalışma ayarlarını tutar (PRD §8 varsayımı).

## 5. Frontend Mimarisi

- Framework yok; modüller arası haberleşme basit event/state paylaşımı (ör. bir `state.js` ya da `main.js` içinde global uygulama state'i) ile yapılır.
- Video/foto görüntüsü bir `<img>` (MJPEG) veya `<video>`/`<canvas>` üzerinde gösterilir; ölçüm çizgileri ayrı bir üstteki `<canvas>` katmanına çizilir (video ile aynı boyut/konum, `position: absolute`).
- Responsive tasarım zorunlu değildir; masaüstü paneli olarak optimize edilir (bkz. `05-UI_SPEC.md`).

## 6. Renk Paleti ve Tipografi (özet — detay `05-UI_SPEC.md`'de)

| Rol | Renk |
|---|---|
| Navbar / birincil mavi | `#0B4F9E` |
| Vurgu / hover mavi | `#1565C0` |
| Zemin beyaz | `#FFFFFF` |
| Açık gri (placeholder/default metin) | `#9AA5B1` |
| Ölçüm çizgisi/etiket rengi | `#0B4F9E` (video üzerinde okunurluk için beyaz kontur/gölge ile) |

Font: sistem fontu / `Inter` veya `Segoe UI` yedeği — kurumsal, sade, okunaklı.

## 7. Teknoloji Seçimleri ve Gerekçe

| Katman | Seçim | Gerekçe |
|---|---|---|
| Backend framework | FastAPI | Async destek, otomatik OpenAPI şeması, hafif |
| CV kütüphanesi | OpenCV (`opencv-python`) | Kontur/şekil tespiti için endüstri standardı |
| Görüntü stream | MJPEG (HTTP multipart) | Basit, tarayıcıda ek kütüphane gerektirmez |
| Ölçüm verisi taşıma | WebSocket | Düşük gecikmeli, sık güncellenen JSON için uygun |
| Frontend | Vanilla HTML/CSS/JS | Bağımlılık yok, hafif, kurulum gerektirmez |
