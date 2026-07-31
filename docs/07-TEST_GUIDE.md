# 07 — Nasıl Çalıştırılır (M9 altyapı)

> Donanım test adımları, config ayarları ve sorun giderme için
> **`docs/kumpas-m9-kullanici-rehberi.md`** dosyasını kullanın.
> Bu sayfa yalnızca çalıştırma ve tanı kontrolünü kapsar.

## Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Alternatif: `python -m app.main` (host/port `config.json` → `server` bölümünden).

Ölçüm pipeline logları INFO seviyesinde terminale yazılır (`app.services.cv_pipeline`,
`app.services.photo_mode`, `app.routers.measurement`).

## Frontend

Ayrı bir terminalde:

```bash
cd frontend
python -m http.server 5500
```

Tarayıcıda: `http://localhost:5500`  
(`frontend/js/main.js` içindeki `API_BASE` backend adresine işaret etmeli;
varsayılan `http://localhost:8000`.)

## Tanı: `/api/diagnostics`

Backend ayaktayken:

```bash
curl http://localhost:8000/api/diagnostics
```

veya tarayıcıda aynı URL. Tek JSON'da kamera, kalibrasyon, pipeline/photo/manual
özeti ve aktif WS bağlantı sayısı döner. Detaylı şema: `docs/03-API_SPEC.md` →
`GET /api/diagnostics`.

Hızlı sağlık: `GET /api/health` (`camera_available` alanı).

## Loglara bakma

| Ne arıyorsunuz? | Logger adı / satır öneki |
|---|---|
| Kullanılan eşikler (`invert_binary`, `circularity_threshold`, …) | `app.services.cv_pipeline` → `cv_pipeline config:` |
| Kontur eleme (min_area / max_area / border) | `cv_pipeline contours:` |
| Ölçüm sonucu / neden yok | `cv_pipeline result:` |
| Foto N-frame birleştirme | `app.services.photo_mode` → `photo_mode` |
| Foto/manuel istek girişi | `app.routers.measurement` → `measurement.photo` / `.manual` |
| WS istemci sayısı değişimi | `ws/measurements: client connected/disconnected` |

Algılama sorunu: önce `/api/diagnostics`, sonra terminalde `rejected_*` ve
`invert_binary` satırlarına bakın; görsel doğrulama için
`POST /api/measurement/debug` (`kumpas-m9-kullanici-rehberi.md`).
