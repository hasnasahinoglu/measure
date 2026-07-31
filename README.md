# Kumpas

OpenCV tabanlı, tepeden bakan kamera ile metal disklerin (ve genel geometrik nesnelerin) iç/dış çeper ölçülerini otomatik tespit edip web panelinde gösteren ölçüm sistemi.

## Proje Durumu

Dokümantasyon + backend/frontend implementasyonu tamamlandı (M0–M8).  
**M9:** Uçtan uca donanım doğrulaması kullanıcı tarafından yapılır; altyapı
(`/api/diagnostics`, pipeline INFO logları) hazır.

## Çalıştırma (kısa)

Ayrıntı: [`docs/07-TEST_GUIDE.md`](docs/07-TEST_GUIDE.md).  
Donanım test planı / config: [`docs/kumpas-m9-kullanici-rehberi.md`](docs/kumpas-m9-kullanici-rehberi.md).

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Frontend (ayrı terminal)
cd frontend
python -m http.server 5500
# → http://localhost:5500
```

Tanı: `curl http://localhost:8000/api/diagnostics`

## Nereden Başlamalı?

AI asistanı: önce **`AGENTS.md`**.

İnsan okuma sırası:
1. `docs/01-PRD.md`
2. `docs/02-ARCHITECTURE.md`
3. `docs/03-API_SPEC.md`
4. `docs/04-CV_PIPELINE.md`
5. `docs/05-UI_SPEC.md`
6. `docs/06-TASKS.md`
7. `docs/07-TEST_GUIDE.md` — çalıştırma / tanı
8. `docs/kumpas-m9-kullanici-rehberi.md` — donanım test + config

## Klasör Yapısı

```
kumpas/
├── AGENTS.md
├── docs/
├── backend/          # FastAPI + OpenCV
└── frontend/         # HTML/CSS/JS
```

## Teknoloji

- Backend: Python 3.11+, FastAPI, OpenCV
- Frontend: Saf HTML/CSS/JS (framework yok)
