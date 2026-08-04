# 02 — Sistem Mimarisi

> **Mimari geçiş notu:** Bu doküman, "Canlı Mod / Foto Mod" ayrımından
> **"Vizör + Burst Ölçüm"** mimarisine geçişi yansıtır. Gerekçe: yavaş
> donanımda 4K çözünürlükte gerçek zamanlı (her frame'de) CV pipeline'ı
> çalıştırmak sistemi zorluyordu. Artık canlı akış sadece bir **vizör**
> (düşük çözünürlük, CV yok) ve ölçüm yalnızca kullanıcı "Ölç" dediğinde
> tetiklenen bir **burst (çoklu kare) yakalama + medyan** işlemidir.
> Bkz. `04-CV_PIPELINE.md` §6, `06-TASKS.md`.

## 1. Genel Veri Akışı

```
[USB/CSI Kamera — ham/tam çözünürlük, ör. 4K]
      |  cv2.VideoCapture (arka planda ayrı thread, sürekli okur)
      v
[CameraService] --ham frame (buffer)-->
      |
      |---(A) VİZÖR: ham frame'i düşürüp (resize) JPEG'e sıkıştırır, CV YOK
      |         --> GET /api/camera/stream (MJPEG) --> <img> (sadece görüntüleme)
      |
      '---(B) BURST ÖLÇÜM: "Ölç" tetiklenince en güncel N (ör. 3) ham kareyi
                art arda alır --> her biri BAĞIMSIZ olarak [CVPipelineService]'den
                geçer --> id bazlı MEDYAN --> medyana en yakın karenin üzerine
                çizim --> POST /api/measure yanıtı (JSON ölçümler + tek 4K foto)
```

- Kamera her zaman backend'e bağlıdır; frontend kamerayı hiç görmez.
- **Vizör akışı** (`/api/camera/stream`) SADECE görüntüdür: nesneyi kadraja
  yerleştirmek içindir. Üzerinde blur/threshold/contour gibi hiçbir CV işlemi
  yapılmaz; ham frame yalnızca `camera.viewfinder_width/height`'a **resize**
  edilip JPEG'e sıkıştırılır. Sürekli çalışan bir ölçüm döngüsü (WS) yoktur.
- **Burst ölçüm** kullanıcı arayüzdeki "Ölç" butonuna bastığında `POST
  /api/measure` ile tetiklenir; kamera okuma thread'inin buffer'ından art
  arda `measurement.burst_frame_count` (varsayılan 3) ham/tam çözünürlük kare
  alınır, her biri bağımsız olarak pipeline'dan geçirilir, sonuçların id
  bazlı **medyanı** alınır (bkz. `04-CV_PIPELINE.md` §6) ve medyana en yakın
  kareye çizim yapılıp tek bir JPEG olarak döndürülür.
- **Kalibrasyon** da aynı mantıkla, `POST /api/calibration/capture` ile
  alınan tek bir ham/tam çözünürlük fotoğraf üzerinde yapılır — canlı vizör
  üzerinden **değil**. Böylece `pixels_per_mm`, burst ölçümle aynı çözünürlük
  uzayında hesaplanır (vizör düşük çözünürlüklü olduğu için tutarsızlık
  yaratır).
- **Manuel ölçüm** ekranı da `GET /api/camera/snapshot` ile ham/tam çözünürlük
  bir kare alır (kamera zaten sürekli bu çözünürlükte okunduğu için ek bir
  işlem gerekmez).
- **Reçete (Recipe):** Farklı cisimler (Büyük Disk, Küçük Pul…) için `cv_pipeline`
  ayarları + `pixels_per_mm`/referans bilgisi `recipes.json` içinde saklanır ve
  navbar'daki dropdown'dan seçilip **anında** (sayfa yenilenmeden) canlı
  `config.json`'a uygulanır — operatör cisim değiştirdiğinde yeniden kalibrasyon
  yapmaz (bkz. §8, `04-CV_PIPELINE.md` §6.1/§8).
- **Reçete/Pipeline Debug (Şelale):** Ayarlar değiştirilirken tetiklenen
  `POST /api/debug-pipeline`, bellekteki TEK bir 4K test karesini pipeline'ın
  her adımından geçirip küçültülmüş JPEG önizlemeleri + adım sürelerini
  (`time_ms`) döner; `config.json`'ı **değiştirmez** (bkz. §9).

## 2. Klasör Yapısı

```
kumpas/
├── docs/                     # Bu dokümanlar
├── backend/
│   ├── requirements.txt
│   ├── config.json           # Sunucu/kamera + kalibrasyon + kullanıcı ayarları (runtime config, DB DEĞİL)
│   ├── recipes.json          # Reçete (cisim) profilleri — cv_pipeline + pixels_per_mm (DB DEĞİL, §8)
│   └── app/
│       ├── main.py            # FastAPI app, router include, CORS (server.allowed_origins)
│       ├── config_loader.py   # config.json okuma/yazma (makineye özgü değerler burada)
│       ├── config_defaults.py # config.json ilk oluşturma / eksik alan tamamlama varsayılanları
│       ├── recipes_loader.py  # recipes.json atomik okuma/yazma (config_loader ile aynı desen)
│       ├── error_messages.py  # Kullanıcıya giden, eylem önerili hata metinleri
│       ├── routers/
│       │   ├── camera.py           # /api/camera/*  (vizör stream, ham snapshot)
│       │   ├── calibration.py      # /api/calibration/* (capture/set/status)
│       │   ├── measurement.py      # /api/measure, /api/measurement/manual, /api/measurement/debug
│       │   ├── settings.py         # /api/settings/*
│       │   ├── recipes.py          # /api/recipes/* (CRUD + activate) — §8
│       │   ├── pipeline_debug.py   # /api/debug-pipeline/* (şelale/waterfall) — §9
│       │   └── diagnostics.py      # /api/diagnostics (M9 gözlemlenebilirlik)
│       ├── services/
│       │   ├── camera_service.py       # VideoCapture yönetimi, ham+vizör frame buffer, thread
│       │   ├── cv_pipeline.py          # Kontur tespiti, şekil sınıflandırma, ölçüm hesabı (tek kare) + waterfall
│       │   ├── burst_measure.py        # N kareden medyan birleştirme + temsilci kare seçimi
│       │   ├── calibration_service.py  # piksel/mm hesap, config okuma/yazma, reçete aktivasyonu
│       │   ├── recipe_service.py       # Reçete CRUD + activate iş mantığı — §8
│       │   └── pipeline_debug_state.py # Şelale önizlemesi için bellek-içi TEK test karesi — §9
│       └── models/
│           └── schemas.py     # Pydantic request/response şemaları
└── frontend/
    ├── index.html
    ├── css/style.css
    ├── js/
    │   ├── main.js          # Genel state, navbar, banner
    │   ├── video_overlay.js # Ortak MJPEG src + canvas overlay yardımcıları
    │   ├── calibration.js   # Kalibrasyon sayfası (capture + çember + referans isim + onay)
    │   ├── live.js          # Vizör + "Ölç" burst tetikleme + sonuç paneli
    │   ├── manual.js        # "Ölçüm Yap" ekranı: snap, undo, silme
    │   ├── settings.js      # Sadeleştirilmiş Ayarlar paneli + paylaşılan form yardımcıları
    │   └── recipes.js       # Reçete dropdown/CRUD + Reçete/Pipeline sayfası + şelale render — §8/§9
    └── assets/
```

## 3. Backend Katman Sorumlulukları

- **`config_loader.py`**: `config.json` için tek okuma/yazma kapısı. Makineye özgü tüm değerler (host/port, kamera index/backend, çözünürlükler, FPS, JPEG kaliteleri, CORS origin'leri vb.) buradan okunur; kodda hardcode edilmez.
- **`camera_service.py`**: `cv2.VideoCapture` açar, ayrı bir thread'de sürekli **ham/tam çözünürlükte** (`camera.capture_width/height`, ör. 4K) frame okur, en güncel frame'i thread-safe bir buffer'da tutar.
  - `get_latest_frame()`: ham frame — burst ölçüm, kalibrasyon capture, manuel snapshot bunu kullanır.
  - `get_viewfinder_frame()`: ham frame'i `camera.viewfinder_width/height`'a **resize** eder (CV yok) — sadece MJPEG vizör akışı bunu kullanır.
  - `capture_burst(count, interval_ms)`: art arda `count` adet ham frame yakalar (frame'ler arası küçük bekleme, taze kare garantisi için).
  - Cihaz index'i, backend (`capture_backend`), çözünürlükler, FPS ve JPEG kaliteleri `config.json` → `camera` bölümünden gelir.
- **`cv_pipeline.py`**: Saf görüntü işleme mantığı — girdi: **tek** frame (ve kalibrasyon oranı), çıktı: ölçüm listesi (her biri: tip=`circle`/`line`, koordinatlar, piksel değeri, gerçek birim değeri). Bu modül `04-CV_PIPELINE.md`'deki algoritmayı birebir uygular, canlı/foto modu kavramı bilmez — sadece "bir kareyi ölç" işlevi görür. UI'dan tamamen bağımsız, test edilebilir olmalı.
- **`burst_measure.py`**: `cv_pipeline`'ın ürettiği N adet bağımsız ölçüm listesini id bazlı **medyanla** birleştirir (`04-CV_PIPELINE.md` §6) ve medyan sonuca en yakın kareyi "Final Çizimi" için seçer. Outlier eleme AYRI bir adım değildir — medyanın doğal istatistiksel özelliği bunu sağlar.
- **`calibration_service.py`**: Referans çemberin piksel çapını alır (artık `POST /calibration/capture` ile alınan ham fotoğraf üzerinde ölçülür), kullanıcının girdiği gerçek değere böler, `config.json`'a yazar (`config_loader` üzerinden). Diğer servisler kalibrasyon oranını buradan okur. `apply_recipe_calibration()`: bir reçete aktifleştirildiğinde `pixels_per_mm`/`reference_object`/`reference_real_diameter_mm`'i `settings_service`'in salt-okunur kısıtlamalarını atlayarak doğrudan `config.json`'a yazar (§8).
- **`recipe_service.py`**: `recipes.json` üzerinde CRUD (`list/create/overwrite/delete`) ve `activate_recipe()` — aktivasyonda `cv_pipeline`'ı `settings_service.update_full_config` ile, kalibrasyon üçlüsünü `calibration_service.apply_recipe_calibration` ile **tek adımda** canlı config'e uygular. `RecipeNotFoundError` / `RecipeAlreadyExistsError` ile HTTP 404/409'a eşlenir.
- **`pipeline_debug_state.py`**: Şelale (waterfall) önizlemesi için kullanılan **TEK** 4K test karesini bellekte (`np.ndarray`, diskte değil) tutar — bu bir ölçüm geçmişi değildir (AGENTS.md); sunucu yeniden başlatılınca sıfırlanır, gerekirse `POST /api/debug-pipeline` otomatik yeni bir tane yakalar.
- **`routers/*`**: İnce katman — sadece HTTP sözleşmesini karşılar, iş mantığını `services/`e devreder.
- **CORS / sunucu:** `main.py`, `config.json` → `server.allowed_origins` ile CORS'u yapılandırır; uvicorn `host`/`port` değerleri de `server` bölümünden okunur.
- **Ayarların canlı uygulanması:** `PUT /api/settings` sonrası:
  - `camera.*` değiştiyse `CameraService.restart_async()` arka planda VideoCapture'ı yeniden açar (**PUT yanıtını bloklamaz**). Yanıtta `camera_restarting: true` döner; `is_available` geçici olarak false olabilir. Gerekçe: USB/video yeniden açılışı saniyeler sürebilir; senkron timeout+rollback yerine non-blocking tercih edildi (operatör anında HTTP 200 alır, UI banner gösterir).
  - `cv_pipeline`, `measurement`, `manual_measure`, `settings`, `calibration` (UI alanları) bir sonraki ölçüm/capture'da okunur.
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
    "capture_width": 3840,
    "capture_height": 2160,
    "requested_fps": 15,
    "viewfinder_width": 1920,
    "viewfinder_height": 1080,
    "viewfinder_target_fps": 20,
    "viewfinder_jpeg_quality": 80,
    "capture_jpeg_quality": 95
  },
  "calibration": {
    "pixels_per_mm": null,
    "reference_object": "1 TL",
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
  },
  "settings": {
    "unit": "mm"
  },
  "pipeline_debug": {
    "preview_width_px": 1080,
    "preview_jpeg_quality": 80
  }
}
```
> **`camera.device_index`:** USB kamera için tamsayı index (`0`, `1`, …) veya geliştirme/test için video dosya yolu (string). Gerekçe: test PC'si ile geliştirme ortamı farklı kaynak kullanabilir.
>
> **`capture_backend` değerleri:** `"auto"` (OpenCV varsayılanı; `VideoCapture`'a ekstra flag verilmez), `"dshow"` → `cv2.CAP_DSHOW`, `"msmf"` → `cv2.CAP_MSMF`, `"v4l2"` → `cv2.CAP_V4L2`. Geliştirme PC'si ile test PC'si farklı olabileceği için makineye göre `config.json` değiştirilir; koda gömülmez.
>
> **`camera.capture_width/height`:** Kameranın **sürekli** okunduğu ham/tam çözünürlük (ör. 4K = 3840×2160). Burst ölçüm, kalibrasyon fotoğrafı ve manuel ölçüm snapshot'ı bu çözünürlükte çalışır. **`camera.viewfinder_width/height`:** Sadece MJPEG vizör akışı için düşürülmüş (ör. 1080p) çözünürlük; ham frame'den `cv2.resize` ile üretilir, CV işlemi içermez. Donanım yeterince güçlüyse ikisi eşitlenebilir; farklı olması zorunlu değildir, sadece önerilir (Konfigürasyon Kuralı).
>
> **`cv_pipeline`:** Kontur/şekil eşikleri ve ön işleme parametreleri (`04-CV_PIPELINE.md`). `threshold_method`: `"otsu"` | `"adaptive"`. `invert_binary`: nesne/zemin polaritesi. `max_contour_area`: `0` = üst sınır yok. `object_selection`: `"largest"` | `"all"` (çoklu nesne; ölçümler aynı `measurements[]` listesinde `outer_N` id'leriyle). `exclude_border_contours` / `border_margin_px`: kenara değen konturları ele. `use_clahe` + `clahe_*`: speküler parlama toleransı. `morph_close_iterations`: CLOSE tekrar sayısı. Bu bölüm **tek bir karenin** nasıl işleneceğini tanımlar; canlı/foto modu veya frekans kavramı içermez (o sorumluluk kaldırıldı).
>
> **`measurement` (burst ölçüm — `04-CV_PIPELINE.md` §6):** `burst_frame_count`: "Ölç" başına yakalanacak kare sayısı (varsayılan `3`). `burst_capture_interval_ms`: art arda yakalanan kareler arası bekleme (taze kare garantisi). `burst_min_valid_frames`: medyan hesaplamak için gereken minimum geçerli (nesne bulunmuş) kare sayısı; altına düşülürse `INSUFFICIENT_VALID_FRAMES`.
>
> **`manual_measure`:** Manuel ölçüm snap toleransları (`05-UI_SPEC.md` §5). `GET/PUT /api/settings` ile okunur/yazılır.
>
> **`calibration.ui_circle_*`:** Kalibrasyon ekranındaki referans çemberinin başlangıç çapı, boyut adımı ve konum hareket adımı (piksel) — artık canlı vizör üzerinde değil, `POST /calibration/capture` ile alınan ham fotoğraf üzerinde çizilir. `calibration.reference_object` operatörün serbestçe girdiği isimdir (varsayılan `"1 TL"`, hardcode değildir — M11).
>
> **`pipeline_debug`:** Reçete/Pipeline sayfasındaki şelale önizleme görüntülerinin boyutu/kalitesi (§9). Asıl ölçüm/burst pipeline'ı bundan etkilenmez, her zaman 4K'da çalışır — bu ayar sadece frontend'e dönen JPEG önizlemesini küçültür.
>
> **`recipes.json` ile ilişkisi:** `config.json` **her zaman canlı/aktif çalışma durumunu** tutar (§8); `recipes.json` ise farklı cisimler için kaydedilmiş **profillerin** deposudur. Bir reçete aktifleştirildiğinde onun `cv_pipeline` + `pixels_per_mm` + referans alanları `config.json`'a kopyalanır — `config.json` asla `recipes.json`'a geri yazmaz, tek yönlü akıştır (`recipes.json` sadece `POST /api/recipes`, `PUT /api/recipes/{name}`, `DELETE /api/recipes/{name}` ile değişir).
>
> Not: Bu dosyalar "ölçüm geçmişi" değildir; yalnızca sistemin güncel çalışma ayarlarını (`config.json`) ve kaydedilmiş cisim profillerini (`recipes.json`) tutar (PRD §8 varsayımı).

## 5. Frontend Mimarisi

- Framework yok; modüller arası haberleşme basit event/state paylaşımı (`main.js` içindeki global `state` nesnesi) ile yapılır.
- **Navbar (M11):** Sol tarafta sayfa gezinme butonları (`Vizör`, `Manuel Ölçüm`, `Kalibrasyon`, `Reçete / Pipeline`), sağ tarafta belirgin bir **Aktif Reçete** dropdown'ı + CRUD butonları (`Yeni / Farklı Kaydet`, `Kaydet (Üzerine Yaz)`, `Sil`) yer alır (`recipes.js`, §8).
- **Vizör:** `<img id="camera-stream">` doğrudan `/api/camera/stream` MJPEG'ine bağlanır; sürekli akar, üzerinde canvas overlay YOKTUR (CV yok, çizilecek bir şey de yok).
- **Burst ölçüm sonucu:** "Ölç" butonuna basılınca `POST /api/measure` çağrılır; dönen 4K annotated fotoğraf (etiketler artık fotoğrafın üzerinde, `04-CV_PIPELINE.md` §8) + ölçüm değerleri, vizörün üzerine binen bir `#measure-result` panelinde gösterilir ve kullanıcı **"Kapat"** deyene kadar ekranda kalır (otomatik kapanma/süre yoktur — eski "foto modu süreli/ESC" ayrımı kaldırıldı).
- **Kalibrasyon (M11 — bağımsız sayfa):** Ayarlar panelinden tamamen ayrılmış kendi sayfasındadır. `<img id="calibration-stream">` MJPEG'e değil, `POST /calibration/capture` ile alınan tek bir base64 JPEG'e bağlanır; referans çemberi bu statik foto üzerinde `<canvas>` ile çizilir (aynı `video_overlay.js` yardımcıları). Referans nesne ismi serbest metin alanıdır, çap doğrudan sayısal input'a yazılabilir, konum butonları basılı tutulduğunda (`pointerdown` + `setInterval`) sürekli hareket eder (`attachLongPress`, `calibration.js`).
- **Ayarlar (M11 — sadeleştirildi):** Sadece operatörün anlayabileceği/COLD-restart gerektirmeyen alanlar kalır: birim (`settings.unit`), kamera kalitesi (çözünürlük/FPS/JPEG kalitesi) ve burst ölçüm parametreleri. `device_index`, `capture_backend`, `server.*` ve `manual_measure` UI'dan kaldırılmıştır (sadece `config.json`'da kalır, `AGENTS.md` Konfigürasyon Kuralı'na aykırı değildir — hâlâ config'ten okunurlar, sadece HMI'da düzenleme arayüzü yoktur). `cv_pipeline`, Reçete/Pipeline sayfasına taşınmıştır (§9).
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
| Görüntü stream (vizör) | MJPEG (HTTP multipart) | Basit, tarayıcıda ek kütüphane gerektirmez |
| Ölçüm verisi taşıma | Senkron HTTP POST (`/api/measure`) | Burst ölçüm istek/yanıt bazlıdır, sürekli akan bir kanal gerekmez (WS kaldırıldı) |
| Frontend | Vanilla HTML/CSS/JS | Bağımlılık yok, hafif, kurulum gerektirmez |

## 8. Reçete (Recipe) Yönetimi — M11 ADIM 3

**Neden gerekli:** Farklı cisimler (Büyük Disk, Küçük Pul…) farklı `cv_pipeline` ayarları GEREKTİRİR (farklı kontur boyutu, kontrast, dairesellik eşiği…) **ve** farklı `pixels_per_mm` oranı gerektirir — optik perspektif hatası nedeniyle (bkz. `04-CV_PIPELINE.md` §6.1). Bu iki şey birbirinden ayrılamaz; biri değişirken diğeri sabit kalırsa ölçüm hatalı olur. Bu yüzden bir Reçete kaydı **ikisini birlikte** taşır: `{ name, reference_object, reference_real_diameter_mm, pixels_per_mm, cv_pipeline }`.

```
[Navbar Reçete Dropdown] --seç--> POST /api/recipes/{name}/activate
                                        |
                                        v
                          [recipe_service.activate_recipe]
                             |                        |
                             v                        v
                  settings_service               calibration_service
                  .update_full_config             .apply_recipe_calibration
                  (cv_pipeline bölümü)             (pixels_per_mm + reference_object
                             |                      + reference_real_diameter_mm)
                             '-----------> config.json (canlı, TEK adımda) <-----------'
                                        |
                                        v
                          Frontend: applyFullConfigEverywhere()
                          (tüm formlar + state; SAYFA YENİLEME YOK)
```

- **Depolama:** `recipes.json` — `{ "active_recipe_name": string|null, "recipes": [...] }`. Atomik yazım (`recipes_loader.py`, `config_loader.save_config` ile aynı desen: tmp dosya → fsync → `os.replace`).
- **Save As / Yeni Ekle:** Frontend, isim dışında tüm alanları (**o anki canlı** `pixels_per_mm` dahil) `GET /api/settings` + `GET /api/calibration/status`'tan toplar (`collectCurrentCvPipeline`, `buildRecipeSavePayload` — `recipes.js`) ve `POST /api/recipes`'e gönderir. Aynı isim varsa `RECIPE_ALREADY_EXISTS` (409).
- **Kaydet (Üzerine Yaz):** Aktif reçeteyi, o anki canlı ayarlarla `PUT /api/recipes/{name}` ile günceller.
- **Sil:** `DELETE /api/recipes/{name}`; aktif reçete silinirse sadece `active_recipe_name` `null` olur, canlı `config.json` **değişmez** (operatör farkında olmadan ölçüm ayarı kaybetmesin).
- **Aktivasyon = tek yönlü kopya:** Reçeteden `config.json`'a kopyalama olur; ters yönde otomatik senkron YOKTUR. Recalibrasyon (`POST /api/calibration/set`) sadece canlı `config.json`'ı günceller — reçete dosyasına yansıması için operatörün açıkça "Kaydet (Üzerine Yaz)" demesi gerekir.

## 9. Reçete / Pipeline Sayfası ve Şelale (Waterfall) — M11 ADIM 4

Navbar'dan açılan, geniş ekran çalışan bağımsız bir sayfa; iki kolonlu (split-screen) tasarım:

- **Sol kolon (~%30-40):** CV pipeline ayarları, `04-CV_PIPELINE.md` §1-2'deki işlem SIRASINA göre yukarıdan aşağıya dizilir (Ön İşleme → Eşikleme → Morfoloji → Kontur Tespiti). Birbirini dışlayan algoritmalar (`threshold_method`: Otsu/Adaptive) radio-button ile sunulur; seçilmeyenin alanları `data-show-if`/`data-show-if-value` ile gizlenir (aynı mekanizma CLAHE/Canny/invert için de kullanılır). Aktif reçete seçim/kaydetme menüsü de burada tekrarlanır.
- **Sağ kolon (~%60-70):** Bağımsız kaydırılabilir "Kareler Dizisi" (`waterfall-stack`) — her pipeline adımının çıktısını, adım adını ve süresini (`time_ms`) alt alta gösterir.
- **Mekanizma:** Sol kolonda bir ayar değiştiğinde (debounce ile, `schedulePipelineDebugRun` — `recipes.js`), **taslak** (henüz kaydedilmemiş) `cv_pipeline` ayarları `POST /api/debug-pipeline`'a gönderilir. Backend bunları bellekteki TEK bir 4K test karesi (`pipeline_debug_state.py`) üzerinde `build_waterfall` ile adım adım çalıştırır (`04-CV_PIPELINE.md` §9) ve her adımın küçültülmüş/JPEG-optimize base64 görüntüsünü + süresini döner. `config.json` bu istekle **değiştirilmez** — operatör "Kaydet" demeden hiçbir şey kalıcı olmaz.
- **Performans:** Şelale görüntüleri `pipeline_debug.preview_width_px`'e küçültülüp JPEG'e sıkıştırılır (ağ/tarayıcı yükünü sınırlamak için); asıl CV işleme her zaman girdi karesinin orijinal (4K) çözünürlüğünde yapılır.
- **Test karesi kaynağı:** Sayfa açıldığında bellekte kare yoksa `POST /api/debug-pipeline` otomatik bir tane yakalar; operatör "Yeni Test Karesi Çek" ile (`POST /api/debug-pipeline/capture`) istediği an güncelleyebilir.
