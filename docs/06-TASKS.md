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

## Milestone 4 — Canlı Ölçüm Overlay
- [~] `WS /ws/measurements`: canlı modda pipeline sonuçlarını periyodik yayınlama (`03-API_SPEC.md` §4, `04-CV_PIPELINE.md` §7). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Frontend: `frontend/js/live.js` — video üstü canvas overlay çizimi, çember/çizgi + etiket render (`05-UI_SPEC.md` §4). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] `NO_OBJECT_DETECTED` ve `CALIBRATION_NOT_SET` durumlarının arayüzde ele alınması. — kodlandı; gerçek donanım doğrulaması bekliyor

## Milestone 5 — Foto Modu
- [~] `POST /api/measurement/photo`: N-frame toplama + medyan/mean + outlier (`04-CV_PIPELINE.md` §6). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Ayarlar paneline foto modu alanlarının bağlanması (`05-UI_SPEC.md` §2). — kodlandı; gerçek donanım doğrulaması bekliyor
- [~] Frontend: foto sonucunun süreli/ESC'e kadar gösterimi mantığı. — kodlandı; gerçek donanım doğrulaması bekliyor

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
