# 06 — Uygulama Görev Listesi (Sıralı)

> Her görev tamamlandığında kutuyu işaretle (`- [x]`). Sıra dışına çıkma; bir görev bir öncekinin çıktısına dayanır. Her görev, ilgili dokümandaki bölüme referans verir.

## Milestone 0 — Backend İskeleti
- [x] `backend/requirements.txt` oluştur (`fastapi`, `uvicorn[standard]`, `opencv-python`, `numpy`, `pydantic`).
- [x] `backend/app/main.py`: FastAPI app, CORS middleware (bkz. `02-ARCHITECTURE.md` §3), router include iskeleti.
- [x] `backend/config.json`: `02-ARCHITECTURE.md` §4'teki şemayla varsayılan dosyayı oluştur.
- [x] `backend/app/models/schemas.py`: `03-API_SPEC.md`'deki tüm request/response şemalarını Pydantic modelleri olarak tanımla.

> **Konfigürasyon notu (M0 sonrası):** `config.json`'a `server` (host, port, allowed_origins) ve `camera` (device_index, capture_backend, width/height, FPS, JPEG kalitesi) bölümleri eklendi. CORS, uvicorn host/port ve kamera parametreleri kodda hardcode edilmez; `app/config_loader.py` üzerinden okunur. Bkz. `AGENTS.md` → Konfigürasyon Kuralı, `02-ARCHITECTURE.md` §4.

## Milestone 1 — Kamera Servisi
- [x] `services/camera_service.py`: `cv2.VideoCapture` açan, arka planda thread ile sürekli okuyan, thread-safe son-frame buffer'ı tutan sınıf.
- [x] `routers/camera.py`: `GET /api/camera/stream` (MJPEG) ve `GET /api/camera/snapshot` (JPEG) endpoint'leri (`03-API_SPEC.md` §1).
- [x] Kamera koparsa `CAMERA_NOT_AVAILABLE` hatasını dönen sağlamlık kontrolü ekle.

## Milestone 2 — Kalibrasyon
- [x] `services/calibration_service.py`: piksel/mm hesaplama + `config.json` okuma/yazma (`04-CV_PIPELINE.md` §5).
- [x] `routers/calibration.py`: `POST /api/calibration/set`, `GET /api/calibration/status` (`03-API_SPEC.md` §2).
- [x] Frontend: `frontend/js/calibration.js` + `index.html`'de kalibrasyon ekranı — referans çemberi overlay, ok butonları, gri placeholder input, birim seçimi (`05-UI_SPEC.md` §3).

## Milestone 3 — CV Pipeline (Çekirdek Ölçüm Mantığı)
- [~] `services/cv_pipeline.py`: ön işleme (`04-CV_PIPELINE.md` §1). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Kontur tespiti + hiyerarşi ayrıştırma (§2). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Şekil sınıflandırma: çember/düz-kenar (§3), sabitler config `cv_pipeline` üzerinden. — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Düz kenar → karşı nokta dik çizgi algoritması (§4). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Birim çevrimi entegrasyonu (§5). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Pipeline için bağımsız birim testleri (statik test görüntüleriyle) — çember, dikdörtgen, rondela. — kodlandı; gerçek donanım doğrulaması bekliyor

## Milestone 4 — Canlı Ölçüm Overlay (SÜPRÜLDÜ → bkz. Milestone 10)
- [x] ~~`WS /ws/measurements`: canlı modda pipeline sonuçlarını periyodik yayınlama~~ — **kaldırıldı**, Milestone 10'da "Vizör + Burst Ölçüm" mimarisiyle değiştirildi (`02-ARCHITECTURE.md`).
- [x] ~~Frontend: `frontend/js/live.js` — video üstü canvas overlay çizimi~~ — **kaldırıldı**; vizör artık overlay içermiyor, ölçüm sonucu ayrı bir panelde gösteriliyor.
- [x] ~~`NO_OBJECT_DETECTED` ve `CALIBRATION_NOT_SET` durumlarının arayüzde ele alınması~~ — burst ölçüm hata akışına taşındı (Milestone 10).

## Milestone 5 — Foto Modu (SÜPRÜLDÜ → bkz. Milestone 10)
- [x] ~~`POST /api/measurement/photo`: N-frame toplama + medyan/mean + outlier~~ — **kaldırıldı**, yerine `POST /api/measure` (sabit medyan, burst) geldi.
- [x] ~~Ayarlar paneline foto modu alanlarının bağlanması~~ — yerine `measurement` (burst) ayarları geldi.
- [x] ~~Frontend: foto sonucunun süreli/ESC'e kadar gösterimi mantığı~~ — kaldırıldı; sonuç artık her zaman kullanıcı "Kapat" deyene kadar ekranda kalır.

## Milestone 6 — Manuel Ölçüm Ekranı
- [~] "Ölçüm Yap" butonu ve ekranı (`05-UI_SPEC.md` §5). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] `POST /api/measurement/manual` entegrasyonu (`03-API_SPEC.md` §4). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Frontend: `frontend/js/manual.js` — iki nokta seçimi, çizgi çizimi, Geri Al (undo stack), silgi (çizgi seçip silme). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Snap mantığı: orijine yapışma + yatay/dikey açı hizalama, görsel geri bildirim (`05-UI_SPEC.md` §5, snap davranışı). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] ESC ile canlı ekrana dönüş. — kodlandı; gerçek donanım doğrulaması bekliyor

## Milestone 7 — Ayarlar Paneli (Genel)
- [~] `routers/settings.py`: `GET/PUT /api/settings` (+ `/reset`) tam config (`03-API_SPEC.md` §3). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Frontend: `frontend/js/settings.js` — kategorili tam ayar paneli. — kodlandı; gerçek donanım doğrulaması bekliyor

## Milestone 8 — Görsel Kimlik ve Cilalama
- [~] `frontend/css/style.css`: renk paleti ve tipografi tokenlarının uygulanması (`05-UI_SPEC.md` §0). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Navbar: mavi zemin, ortalanmış beyaz "Kumpas" başlığı, sol ayarlar ikonu (`05-UI_SPEC.md` §1). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Buton hover durumları (özellikle "Ölçüm Yap" butonu: beyaz → mavi). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Bileşen durumları tablosu (`05-UI_SPEC.md` §6) uçtan uca kontrol edilir. — kodlandı; gerçek donanım doğrulaması bekliyor

## Milestone 9 — Uçtan Uca Doğrulama
- [~] Gerçek 1 TL ile kalibrasyon akışının baştan sona test edilmesi. — altyapı hazır; kullanıcı donanım testi bekliyor
- [~] En az bir yuvarlak ve bir düz-kenarlı (dikdörtgen benzeri) test nesnesiyle canlı mod doğrulaması. — altyapı hazır; kullanıcı donanım testi bekliyor
- [~] Foto modunun süreli/ESC senaryolarının ikisinin de test edilmesi. — altyapı hazır; kullanıcı donanım testi bekliyor
- [~] Manuel ölçüm ekranında snap davranışının (orijin + yatay/dikey) doğrulanması. — altyapı hazır; kullanıcı donanım testi bekliyor
- [~] Farklı bir istemciden (ör. `curl`/Postman ile başka bir makineden) API'ye erişimin CORS ile çalıştığının doğrulanması (PRD F15). — altyapı hazır; kullanıcı donanım testi bekliyor

> M9 altyapı: `GET /api/diagnostics`, pipeline/photo/measurement INFO logları,
> net hata mesajları, `docs/07-TEST_GUIDE.md`. Test adımları:
> `docs/kumpas-m9-kullanici-rehberi.md`.

## Milestone 10 — Mimari Sadeleşme: "Vizör + Burst Ölçüm"

> Gerekçe: Yavaş donanımda 4K çözünürlükte gerçek zamanlı (canlı) CV pipeline'ı
> çalıştırmak sistemi zorluyordu. "Canlı Mod / Foto Mod" ayrımı tamamen
> kaldırıldı; yerine endüstriyel kalite kontrol cihazlarındaki "Vizör + Burst
> (çoklu çekim) Ölçüm" mimarisi getirildi. Detaylar: `02-ARCHITECTURE.md`,
> `04-CV_PIPELINE.md` §6.

- [x] Backend: `camera_service.py` ikili çözünürlük modeline geçirildi — sürekli ham/4K okuma (`capture_width/height`) + vizör için resize-only düşük çözünürlük yayını (`viewfinder_width/height`, CV yok).
- [x] Backend: `config.json` sadeleştirildi — `settings.display_mode`, `settings.photo_mode`, `cv_pipeline.pipeline_hz`, `cv_pipeline.overlay_smoothing_window`, `cv_pipeline.photo_mode_*` kaldırıldı; yeni `measurement` bölümü eklendi (`burst_frame_count`, `burst_capture_interval_ms`, `burst_min_valid_frames`).
- [x] Backend: `POST /api/measure` eklendi — 3x (varsayılan) 4K burst yakalama, her kare bağımsız `cv_pipeline` işlemesi, id bazlı medyan (`app/services/burst_measure.py`), medyana en yakın karenin annotated fotoğrafı.
- [x] Backend: `WS /ws/measurements` ve `POST /api/measurement/photo` kaldırıldı; `MeasurementSmoother` ve `photo_mode.py` silindi.
- [x] Backend: `POST /api/calibration/capture` eklendi — kalibrasyon artık canlı vizör yerine yakalanan ham/4K bir fotoğraf üzerinden yapılıyor (aynı çözünürlük uzayı → `pixels_per_mm` tutarlılığı).
- [x] Backend: `GET /api/diagnostics` yeni şemaya (capture/viewfinder resolution, `measurement` bölümü) güncellendi; `websocket` alanı kaldırıldı.
- [x] Frontend: `live.js` yeniden yazıldı — sürekli overlay/WS mantığı kaldırıldı; "Ölç" butonu `POST /api/measure` tetikler, sonuç `#measure-result` panelinde (foto + değer listesi + "Kapat") kullanıcı kapatana kadar gösterilir.
- [x] Frontend: `calibration.js` yeniden yazıldı — çember artık canlı stream yerine `POST /api/calibration/capture` ile alınan statik foto üzerinde çizilir; "Yeniden Çek" butonu eklendi.
- [x] Frontend: Ayarlar paneli — Gösterim Modu / Foto Modu alanları kaldırıldı, kamera alanları capture/viewfinder olarak ikiye ayrıldı, yeni "Ölçüm (Burst)" bölümü eklendi.
- [x] Frontend: `manual.js` — sürekli canlı tespit referansı yerine son "Ölç" sonucunu (`state.lastMeasurement`) kullanacak şekilde güncellendi.
- [x] Dokümanlar güncellendi: `01-PRD.md`, `02-ARCHITECTURE.md`, `03-API_SPEC.md`, `04-CV_PIPELINE.md`, `05-UI_SPEC.md`.
- [x] Backend testleri güncellendi (`test_burst_measure.py` yeni, `test_photo_mode.py` silindi, `test_diagnostics_api.py`/`test_settings_api.py`/`test_cv_pipeline.py` yeni şemaya uyarlandı) — `pytest` tamamı geçiyor.

> **Not:** Mevcut `config.json`'daki eski kalibrasyon oranı (1920×1080 vizör
> çözünürlüğünde hesaplanmıştı) yeni mimaride **geçersizdir** çünkü ölçüm artık
> 4K ham çözünürlükte yapılıyor — `pixels_per_mm` sıfırlandı, kullanıcının
> gerçek donanımda **yeniden kalibrasyon** yapması gerekiyor (Milestone 9 uçtan
> uca doğrulama adımlarıyla birlikte).

## Milestone 11 — Operatör (Endüstriyel HMI) Arayüzüne Geçiş

> Gerekçe: "Geliştirici" arayüzünden operatörün doğrudan kullanacağı bir Endüstriyel
> HMI'a geçiş. Dört adım: (1) fotoğraf-üstü akıllı ölçüm etiketleri, (2) sadeleştirilmiş
> Ayarlar + bağımsız Kalibrasyon sayfası + UX iyileştirmeleri, (3) JSON tabanlı Reçete
> (Recipe) altyapısı ve CRUD, (4) yeni "Reçete / Pipeline" split-screen sayfası + Şelale
> (Waterfall) debug görselleştirici. Detaylar: `02-ARCHITECTURE.md` §5/§8/§9,
> `04-CV_PIPELINE.md` §8/§9, `05-UI_SPEC.md` §1-3c, `03-API_SPEC.md` §6-7.
>
> **Kritik mimari karar — `pixels_per_mm` reçeteye dahildir:** Endüstriyel kameralarda
> optik perspektif (paraksiyel) hatası nedeniyle farklı kalınlık/boydaki parçalar farklı
> piksel/mm oranına sahiptir. Bu yüzden `pixels_per_mm` **global/tek** bir değer değildir;
> her Reçete kendi `pixels_per_mm` + `reference_object` + `reference_real_diameter_mm`
> üçlüsünü taşır ve reçete aktifleştirildiğinde bu üçlü `cv_pipeline` ile birlikte **tek
> adımda** canlı `config.json`'a yazılır — operatörden yeniden kalibrasyon istenmez
> (`04-CV_PIPELINE.md` §6.1, `02-ARCHITECTURE.md` §8).

### ADIM 1 — Akıllı Ölçüm Çizimleri (Text Çakışmasını Önle)
- [x] `cv_pipeline.py`: `plan_label_placements` — anchor etrafında halka halka aday konum tarama + bounding-box çakışma testi ile çakışmasız etiket yerleşimi; hiçbir aday tam boş değilse en az çakışanı seçer (algoritma her zaman sonlanır) (`04-CV_PIPELINE.md` §8).
- [x] `cv_pipeline.py`: `annotate_measurements(frame, measurements, unit)` — etiketleri artık sadece yan panele değil, doğrudan fotoğrafın üzerine basar; ASCII-güvenli kısaltmalar (`D`, `L`, `mm`/`cm`/`in`) kullanılır (Hershey fontları Türkçe karakter basmadığı için).
- [x] `routers/measurement.py`: `annotate_measurements` çağrısına `unit` parametresi eklendi.
- [x] Testler: `test_label_placements_do_not_overlap`, `test_label_text_falls_back_to_px_when_uncalibrated`, `test_annotate_measurements_smoke`.

### ADIM 2 — Operatör Dostu UI Temizliği ve Kalibrasyon
- [x] Frontend: `index.html` Ayarlar paneli sadeleştirildi — `device_index`, `capture_backend`, `server.*`, `manual_measure.*` ve tüm `cv_pipeline` alanları kaldırıldı (yalnızca `config.json`'da kalır); kalan üç bölüm: Genel (birim), Kamera Kalitesi, Ölçüm (Burst) (`05-UI_SPEC.md` §2).
- [x] Frontend: Kalibrasyon, Ayarlar panelinden çıkarılıp navbar'daki bağımsız `Kalibrasyon` sayfasına taşındı (`05-UI_SPEC.md` §3).
- [x] Frontend: `calibration.js`/`index.html` — "Referans Nesne İsmi" serbest metin input'u (`1 TL` hardcode kaldırıldı), "Daire Çapı (px)" için doğrudan sayısal input, konum pedi butonları için `attachLongPress` (pointerdown + `setInterval`) ile basılı-tutarak sürekli hareket.
- [x] Backend: `calibration_service.py`/`schemas.py` — `reference_object` alanı `POST /api/calibration/set` request/response ve `GET /api/calibration/status`'a eklendi; varsayılan `"1 TL"` (hardcode değil, `config.json`'dan) (`03-API_SPEC.md` §2).

### ADIM 3 — Cisim/Reçete Yönetimi (Altyapı ve CRUD)
- [x] Backend: `recipes_loader.py` (atomik `recipes.json` okuma/yazma) + `services/recipe_service.py` (`list/create/overwrite/delete/activate`, `RecipeNotFoundError`/`RecipeAlreadyExistsError`) + `routers/recipes.py` (`GET/POST /api/recipes`, `PUT/DELETE /api/recipes/{name}`, `POST /api/recipes/{name}/activate`) (`03-API_SPEC.md` §6, `02-ARCHITECTURE.md` §8).
- [x] Backend: `calibration_service.apply_recipe_calibration()` — reçete aktivasyonunda `pixels_per_mm`/`reference_object`/`reference_real_diameter_mm`'i `settings_service`'in salt-okunur kısıtlamasını atlayarak doğrudan `config.json`'a yazar.
- [x] Backend: `schemas.py` — `RecipeModel`, `RecipeCreateRequest`, `RecipeSavePayload`, `RecipeListResponse`, `RecipeActivateResponse`.
- [x] Frontend: Navbar'a "Aktif Cisim/Reçete" dropdown'u + CRUD butonları (`Yeni / Farklı Kaydet`, `Kaydet (Üzerine Yaz)`, `Sil`) eklendi; seçim değişince tüm formlar sayfa yenilenmeden güncellenir (`recipes.js`: `activateRecipe`, `applyFullConfigEverywhere`) (`05-UI_SPEC.md` §1).
- [x] Frontend: "Yeni / Farklı Kaydet" modalı (`recipe-save-dialog`) — o anki canlı `pixels_per_mm` + `cv_pipeline` reçeteye "mühürlenir" (`buildRecipeSavePayload`) (`05-UI_SPEC.md` §3c).
- [x] Testler: `test_recipes_api.py` — create/list/activate/overwrite/delete + hata durumları (404/409).

### ADIM 4 — Yeni "Reçete / Pipeline" Sayfası ve Şelale (Waterfall) Görselleştirici
- [x] Backend: `cv_pipeline.py` — `preprocess` granüler adımlara bölündü (`to_grayscale`, `apply_clahe`, `apply_blur`, `apply_threshold`, `apply_canny_overlay`, `apply_invert`, `apply_morphology`); `build_waterfall()` bu adımları sırayla çalıştırıp her adımın görüntüsünü + süresini (`time_ms`) döner, kontur bulunamazsa `detected=False` ile kısmi sonuç döner (hata fırlatmaz) (`04-CV_PIPELINE.md` §9).
- [x] Backend: `services/pipeline_debug_state.py` (bellek-içi TEK 4K test karesi) + `routers/pipeline_debug.py` (`POST /api/debug-pipeline/capture`, `POST /api/debug-pipeline` — küçültülmüş/JPEG-optimize base64 adım görüntüleri) (`03-API_SPEC.md` §7).
- [x] Backend: `schemas.py` — `PipelineDebugConfig`, `PipelineDebugRequest`, `PipelineDebugStep`, `PipelineDebugResponse`, `PipelineDebugCaptureResponse`; `config_defaults.py`/`config.json`'a `pipeline_debug` (`preview_width_px`, `preview_jpeg_quality`) bölümü eklendi; `settings_service._TOP_LEVEL`'e eklendi.
- [x] Frontend: `index.html`'de `Ayarlar → Gelişmiş CV Pipeline` tamamen kaldırıldı; navbar'a "Reçete / Pipeline" sayfası eklendi — sol kolon (%30-40) CV pipeline formu **işlem sırasına göre** (Ön İşleme → Eşikleme → Morfoloji → Kontur Tespiti) ve mutually-exclusive radio-group (`threshold_method`) + koşullu görünürlük (`data-show-if`/`data-show-if-value`); sağ kolon (%60-70) kaydırılabilir Şelale kartları (`05-UI_SPEC.md` §3b).
- [x] Frontend: `recipes.js` — debounce ile `POST /api/debug-pipeline` tetikleme (`schedulePipelineDebugRun`), şelale render (`renderWaterfall`), test karesi yakalama (`captureNewTestFrame`).
- [x] Testler: `test_pipeline_debug_api.py` — capture + debug (kalibreli/kalibresiz/kontursuz) senaryoları; `test_cv_pipeline.py`'e `test_build_waterfall_*` eklendi.

### Dokümantasyon ve Testler
- [x] Dokümanlar güncellendi: `02-ARCHITECTURE.md` (§5/§8/§9, klasör yapısı, `config.json` şeması), `03-API_SPEC.md` (§2 `reference_object`, §3 `pipeline_debug`, yeni §6 Reçete, yeni §7 Pipeline Debug, §8 hata kodları), `04-CV_PIPELINE.md` (§6.1 gerekçe, yeni §8 Akıllı Etiket Yerleşimi, yeni §9 Şelale), `05-UI_SPEC.md` (§1-3c tamamen yeniden yazıldı).
- [x] Backend testleri: `pytest` tüm modüller yeşil (mevcut + yeni `test_recipes_api.py`, `test_pipeline_debug_api.py`, güncellenmiş `test_cv_pipeline.py`/`test_settings_api.py`).
- [~] Frontend JS dosyaları sözdizimi (`node --check`) ile doğrulandı; gerçek donanımda uçtan uca operatör testi (Reçete geçişi, kalibrasyon UX, şelale performansı) bekliyor.

## Milestone 12 — 4K Ölçüm Hassasiyeti Düzeltmeleri (Dinamik Ölçek + minAreaRect)

> Gerçek donanım (4K burst ölçüm) testleri iki sorun ortaya çıkardı: (1)
> fotoğraf-üstü yazı/çizgi kalınlığı 4K çözünürlükte okunamayacak kadar küçük
> kalıyordu; (2) düz kenarlı nesnelerde kenar çapağı/gürültüsü `approxPolyDP`'yi
> fazladan köşe üretmeye kışkırtıp 3+ ölçüm çizgisine yol açıyordu. Detaylar:
> `04-CV_PIPELINE.md` §4, §8.

### Düzeltme 1 — Dinamik Font ve Çizgi Ölçekleme
- [x] `cv_pipeline.py`: `_label_style(frame_shape)` eklendi — `scale = max(1.0, height/1000.0)` referans alınarak font ölçeği, kalınlık, etiket dolgusu (`pad_x`/`pad_y`), çizim çizgisi kalınlığı, nokta yarıçapı ve leader/kutu çerçeve kalınlığı dinamik hesaplanır (1080p ve altında eski sabit davranışla aynı sonucu üretir).
- [x] `_text_box_size`, `_draw_label`, `plan_label_placements`, `annotate_measurements` — sabit `_LABEL_FONT_SCALE`/`_LABEL_FONT_THICKNESS`/`_LABEL_PAD_X`/`_LABEL_PAD_Y` yerine `style` sözlüğü kullanacak şekilde güncellendi; `base_step` (etiket aday ofset adımı) da ölçeğe göre büyür.

### Düzeltme 2 — minAreaRect Zorlaması ve Tek/Kesin Ölçüm Kuralı
- [x] `cv_pipeline.py`: `straight_edges`, `opposite_point_on_contour`, `_ray_segment_intersection`, `measure_straight_edges`, `contour_centroid` (artık kullanılmıyor) SİLİNDİ; yerine `measure_min_area_rect(contour, id_prefix, pixels_per_mm, unit)` eklendi — `cv2.minAreaRect` + `cv2.boxPoints` ile şekli saran sanal dikdörtgen bulunur, karşılıklı kenar orta noktaları birleştirilerek **tam olarak 2** eksen (En/Boy, `{id}_width`/`{id}_height`) üretilir; merkezden kenara/köşeye giden ışınsal çizgi YOKTUR.
- [x] `classify_and_measure` — çember değilse `measure_min_area_rect` çağırır (eski `measure_straight_edges` çağrısı kaldırıldı).
- [x] Artık kullanılmayan `approx_epsilon_ratio` / `min_edge_length_px` config alanları `schemas.py` (`CvPipelineConfig`), `config_defaults.py`, `config.json`, `routers/diagnostics.py`'den ve Reçete/Pipeline formundan (`index.html` §4 Kontur Tespiti) kaldırıldı (operatöre etkisiz/"dead" ayar gösterilmez — AGENTS.md Konfigürasyon Kuralı).
- [x] Testler: `test_rectangle_perpendicular_dimensions` tam olarak 2 çizgi bekleyecek şekilde güncellendi; yeni `test_rectangle_with_burr_still_yields_two_lines` (çapaklı dikdörtgen hâlâ 2 çizgi üretir) ve `test_min_area_rect_lines_span_full_extent_through_center` (eksenler kutunun merkezinden geçip uçtan uca uzanır) eklendi.
- [x] Dokümanlar güncellendi: `04-CV_PIPELINE.md` §3/§4/§7/§8, `02-ARCHITECTURE.md` (config şeması), `05-UI_SPEC.md` §3b, `kumpas-m9-kullanici-rehberi.md` (config tablosu + M12 notu + test adımları).
- [x] `pytest` tüm modüller yeşil (34/34); `test_recipes_api.py` fixture'ı gerçek kullanıcı verisiyle (kayıtlı `recipes.json`) çalışacak şekilde sağlamlaştırıldı (test öncesi boş duruma sıfırlanır, sonrasında orijinal geri yüklenir).

## Milestone 13 — Toast Konumu, Opsiyonel Morfoloji, Kalibrasyon Otomatik-Bul

> Gerçek donanım/operatör testinden gelen üç iyileştirme talebi: (1) toast
> bildirimi alt-orta "Ölç" butonuyla çakışıyordu ve reçete aktivasyon mesajı
> statikti; (2) morfoloji adımı her zaman zorunluydu, bazı ince/keskin kenarlı
> nesnelerde şekli bozabiliyordu; (3) kalibrasyon çemberini nesneye elle
> oturtmak operatör için zahmetliydi. Detaylar: `05-UI_SPEC.md` §1/§1b/§3,
> `04-CV_PIPELINE.md` §1/§6.1/§9.

### 1 — Toast Konumu ve Dinamik Reçete Mesajı
- [x] `style.css`: `.toast` alt-orta (`bottom`+`translateX(-50%)`) yerine sağ üst köşeye (`top: navbar-yüksekliği + 12px`, `right: 16px`) taşındı — artık alt-orta sabit `.fab-button-measure` ("Ölç") ile çakışmıyor (`05-UI_SPEC.md` §1b).
- [x] `recipes.js`: `activateRecipe` — toast mesajı statik `"... (pixels_per_mm dahil)"` yerine dinamik `Reçete etkinleştirildi: [Reçete İsmi] (Referans: [Referans Objesi İsmi])` formatına çevrildi; `reference_object` boş/null ise parantez kısmı hiç eklenmez.

### 2 — Morfoloji Adımının İsteğe Bağlı (Toggle) Yapılması
- [x] `schemas.py` (`CvPipelineConfig`) + `config_defaults.py` + `config.json`: `use_morphology: bool = True` alanı eklendi.
- [x] `cv_pipeline.py`: `preprocess()` ve `build_waterfall()` içindeki morfoloji bloğu `if cfg.get("use_morphology", True):` koşuluna alındı; `false` ise adım tamamen atlanır (binary maske doğrudan eşiklemeden kontur tespitine geçer), şelalede `"3. Morfoloji - Close/Open"` adımları hiç üretilmez.
- [x] `routers/diagnostics.py`: `_cv_pipeline_summary` anahtar listesine `use_morphology` eklendi.
- [x] Frontend (`index.html`, Reçete/Pipeline sayfası §3 Morfoloji): "Morfoloji uygula" checkbox'ı eklendi (`data-path="cv_pipeline.use_morphology"`); kapatıldığında `morph_kernel_size`/`morph_close_iterations` alanları mevcut `data-show-if` mekanizmasıyla gizlenir ve şelale önizlemesi otomatik yeniden hesaplanır.
- [x] Testler: `test_cv_pipeline.py` → `test_preprocess_skips_morphology_when_disabled`, `test_build_waterfall_omits_morphology_steps_when_disabled`.

### 3 — Kalibrasyon Ekranı Otomasyonu (Auto-Fit)
- [x] Backend: `routers/calibration.py` → `POST /api/calibration/auto-fit` — sıfırdan CV mantığı yazılmadı; mevcut `cv_pipeline._pipeline_config()` / `preprocess()` / `find_objects()` çağrılır, en büyük (alan) dış kontur için `cv2.minEnclosingCircle` hesaplanır, `{cx, cy, r}` piksel olarak döner (ölçüm/birim dönüşümü yok). Kamera yoksa 503, nesne yoksa 404.
- [x] `schemas.py`: `CalibrationAutoFitResponse` eklendi.
- [x] Frontend: `calibration.js` → `autoFitCalibrationCircle()` — `captureCalibrationPhoto()` başarılı olduğu her an (ilk açılış + "Yeniden Çek") arka planda çağrılır; dönen `cx`/`cy`/`r` doğrudan çemberin state'ine (`circleCenterX`/`circleCenterY`/`circleDiameterPx`) yazılır. Hata/nesne-yok durumunda sessizce yoksayılır — operatör her zaman elle konumlandırabilir.
- [x] Testler: `test_calibration_api.py` (yeni dosya) → kamerasız 503, en büyük konturu bulma (küçük gürültü konturunu değil), nesne yoksa 404.
- [x] Dokümanlar güncellendi: `03-API_SPEC.md` §2 (`auto-fit` endpoint), `04-CV_PIPELINE.md` §1/§6.1/§9, `05-UI_SPEC.md` §1/§1b/§3, `02-ARCHITECTURE.md` (config şeması `use_morphology`).
- [x] `pytest` tüm modüller yeşil (39/39).

## Milestone 14 — Kalibrasyon Otomatik-Bul Düzeltmesi (Reçeteden Bağımsız Otsu)

> Gerçek donanım testinde M13'teki "Otomatik Bul" çemberi hâlâ nesneye
> oturmuyordu. Kök neden: endpoint aktif Reçete'nin `cv_pipeline` ayarlarını
> (`_pipeline_config`/`preprocess`/`find_objects`) yeniden kullanıyordu, ama
> kalibrasyon referans nesnesi (ör. madeni para) aktif reçetenin ölçtüğü
> nesneden (`invert_binary`/`threshold_method`/dar `min_contour_area` gibi o
> nesneye özel ayarlarla) tamamen farklı görünebiliyordu — hatta nesne
> `RETR_CCOMP` hiyerarşisinde "iç kontur" (delik) sayılıp bulunamıyordu.
> Detaylar: `03-API_SPEC.md` §2, `04-CV_PIPELINE.md` §6.1.

- [x] Backend: `routers/calibration.py` → `_largest_enclosing_circle_otsu(frame)` eklendi (eski `_largest_enclosing_circle(frame, cfg)` kaldırıldı) — aktif Reçete'nin `cv_pipeline` ayarlarından TAMAMEN BAĞIMSIZ: gri ton → sabit `GaussianBlur(5x5)` → sabit **Otsu** eşikleme → beyaz piksel çoğunluktaysa maskeyi ters çeviren **otomatik polarite düzeltmesi** (nesnenin kareyi azınlıkta kapladığı varsayımıyla, açık/koyu zemin farketmeksizin doğru tarafı seçer) → `cv2.findContours(..., cv2.RETR_EXTERNAL, ...)` (iç/dış hiyerarşi karmaşası yok) → alanca en büyük kontur → `cv2.minEnclosingCircle`.
- [x] `schemas.py`: `CalibrationAutoFitResponse`'a `raw_width`/`raw_height` (int) eklendi — analiz edilen ham karenin piksel boyutu.
- [x] `routers/calibration.py`: `/auto-fit` yanıtına `raw_width`/`raw_height` eklendi (frame.shape'ten); 404 mesajı yeni `error_messages.CALIBRATION_AUTO_FIT_NO_OBJECT`'e çevrildi (kalibrasyona özel, `cv_pipeline` ayarı önerisi içermez).
- [x] Frontend: `calibration.js` → `clampCircleInFrame(width, height)` artık `img` yerine açık genişlik/yükseklik parametresi alıyor (imza değişikliği; tüm çağrı yerleri güncellendi) — `autoFitCalibrationCircle()` artık backend'den gelen `raw_width`/`raw_height`'i kullanıyor, `img.naturalWidth`'in henüz decode edilmemiş olma riskine (yarış durumu) bağımlı değil. `cx`/`cy`/`r` NATURAL piksel uzayında DEĞİŞTİRİLMEDEN saklanıyor — ekstra bir `displayWidth/rawWidth` çarpanı UYGULANMIYOR (çift ölçekleme + yanlış `pixel_diameter` göndermeyi önlemek için; ölçekleme zaten çizim anında `getOverlayScaleX/Y` ile yapılıyor). Hata ayıklama için `console.warn` eklendi.
- [x] Testler: `test_calibration_api.py` yeniden yazıldı — `cv_pipeline` config kurulumu kaldırıldı (artık ilgisiz); parlak-nesne/koyu-zemin VE koyu-nesne/parlak-zemin (polarite düzeltmesi) senaryoları, `raw_width`/`raw_height` doğrulaması, ve aktif reçetenin aşırı uç ayarlarının (`invert_binary=true`, `threshold_method=adaptive`, `min_contour_area=10_000_000`) auto-fit'i ETKİLEMEDİĞİNİ kanıtlayan özel bir regresyon testi eklendi.
- [x] Dokümanlar güncellendi: `03-API_SPEC.md` §2, `04-CV_PIPELINE.md` §6.1, `05-UI_SPEC.md` §3, `kumpas-m9-kullanici-rehberi.md`.
- [x] `pytest` tüm modüller yeşil (41/41).
