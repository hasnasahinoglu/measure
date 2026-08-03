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
