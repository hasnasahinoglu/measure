# Kumpas

Tepeden bakan endüstriyel kamera, robot kol ve lazer mesafe sensörü ile metal
parçaların (disk, halka, plaka) çap ve en/boy ölçülerini temassız alan ölçüm
sistemi. Her parça tipinin ölçüm akışı, backend'de **parçaya özel bir reçete
modülüdür**; operatör arayüzde yalnızca parçayı listeden seçip "Ölç" der.

## Donanım
| Bileşen | Model |
|---|---|
| Kamera | Basler a2A2840-14gc BAS (geliştirmede OpenCV kaynağı da kullanılabilir) |
| Robot kol | Fairino FR3 (kendi Python SDK'sı) |
| Lazer | Panasonic HG-F13A-A-P (şu an değer elle girilir, mimari canlı okumaya hazır) |

## Çalıştırma

```bash
# Backend
cd backend
pip install -r requirements.txt
python -m app.main          # host/port: config.json → server

# Frontend (ayrı terminal)
cd frontend
python -m http.server 5500  # → http://localhost:5500

# Testler (donanım gerekmez)
cd backend && python -m pytest
```

Tanı: `curl http://localhost:8000/api/diagnostics`.
Ayrıntı ve sorun giderme: [`docs/07-TEST_GUIDE.md`](docs/07-TEST_GUIDE.md).

## Doküman sırası
1. [`docs/01-PRD.md`](docs/01-PRD.md) — kapsam, gereksinimler, donanım bağlamı
2. [`docs/02-ARCHITECTURE.md`](docs/02-ARCHITECTURE.md) — katmanlar, portlar, config, ölçüm turu
3. [`docs/03-API_SPEC.md`](docs/03-API_SPEC.md) — HTTP sözleşmesi ve hata kodları
4. [`docs/04-MEASUREMENT_RECIPES.md`](docs/04-MEASUREMENT_RECIPES.md) — reçete yazma rehberi
5. [`docs/05-UI_SPEC.md`](docs/05-UI_SPEC.md) — ekranlar ve davranışlar
6. [`docs/06-TASKS.md`](docs/06-TASKS.md) — yapılan / bekleyen işler
7. [`docs/07-TEST_GUIDE.md`](docs/07-TEST_GUIDE.md) — çalıştırma, test, tanı

AI asistanı için: önce [`AGENTS.md`](AGENTS.md) ve
[`.cursorrules`](.cursorrules) (Fairino SDK kuralı burada).

## Klasör yapısı

```
kumpas/
├── AGENTS.md .cursorrules
├── docs/
├── backend/          FastAPI + OpenCV
│   └── app/{hardware,robot,laser,camera_robot_calibration,vision,recipes,services,routers}
└── frontend/         saf HTML/CSS/JS
```

## Teknoloji
- Backend: Python 3.11+, FastAPI, OpenCV, NumPy, Pydantic
- Frontend: saf HTML/CSS/JS (framework yok)
- Test: pytest (donanımsız, sentetik kareler + SDK taklidi)
