# Kumpas — Güncel Mimari Raporu

Bu belge, deponun **bugünkü** halini anlatır. Tasarım niyeti değil; çalışan
kodun nasıl bağlandığıdır. Daha kısa katman özeti için `02-ARCHITECTURE.md`,
reçete yazım kuralları için `04-MEASUREMENT_RECIPES.md` okunabilir.

**Sistem:** Basler kamera + Fairino FR3 robot kol + Panasonic HG-F13A-A-P lazer
ile temassız parça ölçümü. Backend FastAPI, frontend statik HTML/CSS/JS.
Ölçüm mantığı parçaya özel **reçete** Python sınıflarındadır. Canlı vizörde
görüntü işleme yoktur; ölçüm yalnızca "Ölç" ile tetiklenir.

**Bugünkü çalışma durumu (config.json):**

| Alan | Değer |
|---|---|
| Aktif reçete | `disk3` |
| Kamera | `opencv` + `test_images/disk3/test.png` (geliştirme) |
| Ölçek | `0.04375` mm/px, kaynak `manual` |
| Robot / lazer | kapalı (`enabled: false`) |
| Burst | 3 kare, 80 ms ara, en az 2 geçerli kare |

---

## 1. Klasör Ağacı (Directory Tree)

Vendor SDK örnekleri (`fairino_fr3_sdk/example/`, ~95 script) ve önbellek
klasörleri ağaçta özetlenmiştir; uygulama bunları çalıştırmaz.

```
kumpas/
├── .cursorrules                    Fairino SDK, DIP, reçete, kalibrasyon, config kuralları
├── AGENTS.md                       Asistan okuma sırası ve kesin tasarım kararları
├── README.md                       Çalıştırma ve proje özeti
├── docs/                           Ürün ve mimari belgeler (bu rapor dahil)
│   ├── 01-PRD.md
│   ├── 02-ARCHITECTURE.md
│   ├── 03-API_SPEC.md
│   ├── 04-MEASUREMENT_RECIPES.md
│   ├── 05-UI_SPEC.md
│   ├── 06-TASKS.md
│   ├── 07-TEST_GUIDE.md
│   └── current_architecture.md     Bu dosya
├── frontend/                       Statik operatör arayüzü (build yok)
│   ├── index.html                  Ekran iskeleti: vizör, ölçek, şelale, sonuç overlay
│   ├── css/style.css               Tema ve tam ekran ölçüm paneli
│   └── js/
│       ├── main.js                 Ortak state, ekran geçişi, banner
│       ├── live.js                 Vizör + "Ölç" + sonuç overlay
│       ├── recipes.js              Parça dropdown (GET/POST /api/recipes)
│       ├── scale.js                Ölçek ekranı
│       ├── steps.js                Şelale (son ölçümün adımları)
│       ├── settings.js             Ayarlar paneli
│       ├── manual.js               İki nokta arası manuel ölçüm
│       └── video_overlay.js        MJPEG vizör bağlama
└── backend/                        FastAPI uygulaması ve ölçüm motoru
    ├── config.json                 Makineye özgü tek konfigürasyon (atomik yazılır)
    ├── config_defaults.py          Sıfırlama / şema varsayılanları (app/ altında)
    ├── pytest.ini                  Yalnızca tests/ toplanır (SDK Test*.py hariç)
    ├── requirements.txt
    ├── test_images/                Geliştirme kareleri (disk1/, disk2/, disk3/)
    ├── tests/                      Donanımsız pytest (sentetik kare + kukla robot)
    └── app/
        ├── main.py                 FastAPI, lifespan, router kaydı
        ├── config_loader.py        config.json atomik oku/yaz
        ├── config_defaults.py      Varsayılan şema
        ├── error_messages.py       Operatöre Türkçe hata metinleri
        ├── units.py                mm/cm/inç; kanonik ölçek mm/px
        ├── models/schemas.py       Pydantic: API + config doğrulama
        ├── hardware/               Donanım portları (Protocol) + kamera adapter'ları
        ├── robot/                  Fairino FR3'ün tek sarmalayıcısı + vendor SDK
        ├── laser/                  Lazer adapter + get_laser_offset()
        ├── camera_robot_calibration/  Kinematik ölçek ve pinhole Z telafisi (saf matematik)
        ├── vision/                 Parçadan bağımsız CV, etiket, medyan
        ├── recipes/                Reçete arayüzü, kayıt defteri, somut parçalar
        ├── services/               Orkestrasyon (HTTP ve OpenCV bilmez / karışmaz)
        └── routers/                HTTP sözleşmesi; iş kuralı yok
```

### Ana klasörlerin görevi

| Klasör | Ne işe yarar |
|---|---|
| `docs/` | Ürün, API, UI, görev ve test belgelerinin tek yeri. |
| `frontend/` | Operatör paneli: vizör, reçete seçimi, ölçek, ölçüm sonucu ve şelale. |
| `backend/app/` | Tüm uygulama kodu; katmanlar aşağı doğru bağımlıdır. |
| `backend/app/routers/` | HTTP uçları: istek doğrular, servisi çağırır, hata kodunu eşler. |
| `backend/app/services/` | Ölçüm turu, kamera thread'i, ölçek/robot/lazer yaşam döngüsü. |
| `backend/app/recipes/` | Parçaya özel ölçüm akışları ve `@register` kayıt defteri. |
| `backend/app/recipes/parts/` | Tek dosyalık reçeteler: `round_disk`, `stepped_ring`, `rect_plate`. |
| `backend/app/recipes/disk3/` | Çok modüllü Disk 3 reçetesi (6 adımlı durum makinesi). |
| `backend/app/vision/` | Blur/Otsu/kontur/çember/minAreaRect, etiket çizimi, medyan birleştirme. |
| `backend/app/hardware/` | `FrameSource` / `RobotArm` / `LaserSensor` portları ve Basler/OpenCV kamera. |
| `backend/app/robot/` | Fairino SDK'ya dokunan **tek** yer (`client.py`); vendor kopyası düzenlenmez. |
| `backend/app/laser/` | Manuel veya Panasonic sürücü; `get_laser_offset()` çağıranı canlı/statik ayrımından kurtarır. |
| `backend/app/camera_robot_calibration/` | mm/px hesabı ve yükseklik telafisi; robot hareket akışı henüz yok. |
| `backend/tests/` | Donanım açmadan çalışan testler. |
| `backend/test_images/` | Kamerasız geliştirme için sabit fotoğraflar. |

### Backend uygulama katmanları (bağımlılık yönü)

```
frontend  ──HTTP/JSON + MJPEG──►  routers  ──►  services
                                      │
                                      ▼
                                   recipes  ──►  vision
                                      │
                                      ▼
                     hardware / robot / laser   (Protocol + adapter)
```

Bir katman yalnızca bir alt katmanı tanır: reçete HTTP bilmez, `vision` config
okumaz, router OpenCV çağırmaz.

---

## 2. Çekirdek Servisler ve Registry Mantığı

Uygulama açılışında `app/main.py` → `lifespan`:

1. `registry.discover()` — reçeteler içe aktarılır.
2. `camera_service.start()` — `FrameSource` açılır, okuma thread'i başlar.
3. Kapanışta kamera durur; robot ve lazer `shutdown()` ile serbest bırakılır.

Robot ve lazer **lazy** bağlanır: `robot.enabled` kapalıysa kol hiç açılmaz.
Lazer kapalıyken bile `ManualLaserSensor` vardır; ölçüm "lazer var mı" diye
sormaz, `get_offset_mm()` çağırır.

### 2.1 Reçete kayıt defteri (`recipes/registry.py`)

Reçeteler veri değildir; Python sınıfıdır. UI yalnızca listeden **seçer**.
CRUD ucu yoktur.

**Keşif (`discover`)** iki yerleşimi tarar:

| Yerleşim | Örnek | Nasıl kaydolur |
|---|---|---|
| `app.recipes.parts.<modül>` | `round_disk.py` | Modül import → sınıftaki `@register` |
| `app.recipes.<paket>` (yalnız paketler) | `disk3/` | Paket `__init__.py` reçeteyi import eder → `@register` |

Atlanan isimler: `_` ile başlayanlar ve altyapı (`base`, `registry`, `parts`).
Bozuk bir reçete keşfi düşürmez; loglanır, diğerleri yüklenir.

**Kayıt:** `@register` sınıfın `name` alanını anahtar yapar. Aynı ada ikinci
sınıf `DuplicateRecipeError` üretir. `get(name)` tek örnek (singleton) döner.

**Çözümleme zinciri:**

```
recipe_service.resolve_recipe(istek_adı)
    → ad varsa registry.get(ad)
    → yoksa config.measurement.active_recipe
    → o da geçersizse kayıtlı ilk reçete
```

Aktif reçete `POST /api/recipes/{name}/activate` ile
`config.json → measurement.active_recipe` içine yazılır.

Bugün keşfedilen reçeteler: `disk3`, `rect_plate`, `round_disk`, `stepped_ring`.

### 2.2 Donanım bağlantıları

Üç port `hardware/interfaces.py` içindedir. Reçete/servis somut sürücü
(`pypylon`, `fairino`, `serial`) import etmez.

| Port | Adapter | Kim seçer |
|---|---|---|
| `FrameSource` | `BaslerFrameSource` (pypylon, GigE ayarları config'ten) veya `OpenCvFrameSource` (USB/dosya) | `camera.source` |
| `RobotArm` | `FairinoFR3Arm` (`robot/client.py`) | `robot.enabled`; bağlanamazsa `get_arm()` → `None` |
| `LaserSensor` | `PanasonicHgF13aSensor` veya `ManualLaserSensor` | `laser.enabled`; okuma başarısızsa statik ofset |

**Kamera servisi:** tek thread `read()` ile son kareyi tamponlar.

- Vizör (`GET /api/camera/stream`): düşük çözünürlük MJPEG, CV yok.
- Ölçüm (`capture_burst`): N ham/tam çözünürlük kare.

**Robot istemcisi:** SDK sözleşmesi tek yerde: komutlar `int` hata kodu
(`0` başarı), sorgular `(kod, veri)`. Alan adı SDK'daki gibi `is_conect`.
Hareket: `MoveL` / `move_relative`. Servo otomatik enable edilmez.

**Lazer ofseti:** `get_laser_offset()` önce canlı okuma, yoksa
`laser.static_offset_mm`. Disk 3 düzlem yükseklikleri ayrıdır:
`laser.manual_plane_z_mm` → `ctx.extras["plane_z_mm"]`.

### 2.3 Diğer çekirdek servisler

| Servis | Sorumluluk |
|---|---|
| `measurement_service` | Ölçüm turunun orkestrası (aşağıdaki veri akışı). |
| `scale_service` | `mm/px` tek yazma yolu. Ayarlar yaması `scale` yazamaz. Kinematik uç `501`. |
| `recipe_service` | Aktif reçete + dropdown üst verisi. |
| `settings_service` | Doğrulanmış kısmi `config.json` güncelleme. |

`RecipeContext`, reçeteye kare, ölçek, birim, `StepRecorder`, lazer ofseti,
(varsa) robot/lazer portu ve `extras` enjekte eder. Reçete `config.json` okumaz.

`extras` bugün:

- `robot_axis_map` ← `robot.camera_axis_map` (`swap_xy`, `sign_x`, `sign_y`)
- `plane_z_mm` ← `laser.manual_plane_z_mm`

---

## 3. Veri Akışı (Data Flow)

Operatör "Ölç"e bastığı andan ekrana kadar çağrı sırası:

```
[1]  frontend/js/live.js          #measure-btn click → runMeasure()
      ölçek yoksa toast, istek atılmaz
      POST {API_BASE}/api/measure
           { recipe: state.activeRecipe, include_steps: true }

[2]  routers/measurement.py       measure()
      asyncio.to_thread(measurement_service.run, recipe, include_steps)
      Hata eşlemesi:
        RecipeNotFoundError          → 404 RECIPE_NOT_FOUND
        ScaleNotSetError             → 400 SCALE_NOT_SET
        CameraUnavailableError       → 503 CAMERA_NOT_AVAILABLE
        InsufficientValidFramesError → 422 INSUFFICIENT_VALID_FRAMES
        MeasurementFailedError       → 404 NO_OBJECT_DETECTED

[3]  services/measurement_service.py  MeasurementService.run()
      recipe_service.resolve_recipe()     → MeasurementRecipe
      scale_service.require_mm_per_px()   → mm/px (yoksa durur)
      laser_service.get_offset_mm()
      camera_service.capture_burst(N, interval)
      robot_service.get_arm()             → yoksa None
      _recipe_extras()                    → axis_map + plane_z

[4]  Her kare için RecipeContext + recipe.measure(ctx)
      Adım kaydı KAPALI (StepRecorder enabled=False)
      Robot YALNIZCA ilk kareye verilir (hizalama bir kez)
      Başarısız kare atılır; hepsi düşerse 404

[5]  vision/aggregate.combine_samples()
      Ölçüm id'sine göre medyan
      Medyana en yakın kare = temsilci
      Geçerli kare < min_valid_frames → 422

[6]  Temsilci kare, adım kaydı AÇIK, robotsuz ikinci geçiş
      Şelale görselleri (Disk 3'te 6 adım)
      vision/annotate.annotate() → etiketli fotoğraf
      JPEG + adımlar küçültülüp base64

[7]  Router JSON döner:
      recipe, unit, measurements, photo_base64, steps, quality, scale, notes

[8]  live.js showMeasureResult()
      state.lastMeasurement = data
      #measure-result (position:fixed, body) açılır
      fotoğraf + değer listesi + notlar + kalite
      renderSteps() şelaleyi doldurur
```

```
  Operatör                Frontend                 Backend
     │                       │                        │
     │  tık "Ölç"            │                        │
     ├──────────────────────►│ runMeasure()            │
     │                       ├──── POST /api/measure ─►│
     │                       │                        ├─ recipe / scale / laser
     │                       │                        ├─ capture_burst (N kare)
     │                       │                        ├─ measure × N (robot: 1. kare)
     │                       │                        ├─ medyan + temsilci
     │                       │                        ├─ measure × 1 (şelale)
     │                       │                        ├─ annotate + JPEG
     │                       │◄──── JSON ─────────────┤
     │  overlay + sayılar    │ showMeasureResult()     │
     ◄───────────────────────┤                        │
```

**Notlar**

- Vizör (`/api/camera/stream`) bu akışın parçası değildir; yalnızca kadrajdır.
- Hizalama bu turun karesini değiştirmez; bir sonraki "Ölç"te parça ortalanmış olur.
- Şelale ikinci geçişte robotsuz çalışır: fiziksel hareket tekrarlanmaz.
- Sonuç paneli vizör kutusundan bağımsızdır (`z-index: 40`, tam ekran).

---

## 4. Disk 3 Reçetesinin Anatomisi

Paket: `backend/app/recipes/disk3/`.

| Dosya | Rol |
|---|---|
| `__init__.py` | `Disk3Recipe` import eder; keşif bunu yükler. |
| `recipe.py` | `@register` sınıfı; yalnızca `STEPS` sırasını çalıştırır. |
| `steps.py` | Altı adım + `Disk3State`. |
| `edges.py` | Alt-piksel çeper çıkarımı (Disk 3 eşikleri). |
| `disk3_imgpros.py` | Aynı `edges.py`'yi çağıran görsel doğrulama aracı; ölçüm yolu değil. |

`recipe.measure(ctx)`:

```python
state = Disk3State(gray=geo.to_grayscale(ctx.frame))
for step in STEPS:
    step(ctx, state)
return RecipeResult(measurements=state.measurements, notes=state.notes)
```

`STEPS = (rough_center, align_robot, subpixel_edges, get_laser_targets, measure_z, calculate_real_dimensions)`

Adımlar birbirini doğrudan çağırmaz. Ortak taşıyıcı `Disk3State`:

| Alan | Kim yazar | Kim okur |
|---|---|---|
| `gray` | `measure()` (başlangıç) | 1–6 |
| `center_px` | 1. `rough_center` | 2. `align_robot` |
| `offset_px`, `is_aligned` | 2 | notlar / şelale |
| `edges` (`Disk3Edges`) | 3. `subpixel_edges` | 4 ve 6 |
| `planes` (`Plane` + `LaserTarget` + `z_mm`) | 4 hedefleri, 5 Z'yi | 6 |
| `measurements` | 6 | `RecipeResult` |
| `notes` | 2–6 | `RecipeResult` |

```
  ctx.frame
      │
      ▼
  Disk3State.gray
      │
      ├─[1] rough_center ──────────► center_px
      │                                    │
      ├─[2] align_robot ◄──────────────────┘
      │         │  ctx.robot.move_relative (varsa, sapmanın tersi)
      │         ▼
      ├─[3] subpixel_edges ── edges.py.extract_edges(gray)
      │         │
      │         ▼  edges.outer / .chamfer / .pocket
      ├─[4] get_laser_targets
      │         │
      │         ▼  planes[] + targets[]
      ├─[5] measure_z
      │         │  lazer canlı → manual_plane_z_mm → 0
      │         ▼  plane.z_mm
      └─[6] calculate_real_dimensions
                │  ctx.circle / ctx.segment(..., thickness_mm=z)
                ▼
           measurements[]  →  RecipeResult
```

### Adım 1 — `rough_center`

**Amaç:** Hizalama için kaba merkez (alt-piksel değil).

Otsu + polarite + en büyük dış kontur + `minEnclosingCircle` → `state.center_px`.
Disk yoksa `MeasurementFailedError`.

### Adım 2 — `align_robot`

**Amaç:** Parçayı kare merkezine getirmek.

`center_px − kare_merkezi` → `pixel_shift_to_robot_mm` (`mm_per_px` +
`robot_axis_map`). Sapma ≤ 8 px ise hareket yok. Robot yoksa not düşülür.
Hesap > 50 mm ise güvenlik için uygulanmaz. Aksi halde
`ctx.robot.move_relative(dx=-dx_mm, dy=-dy_mm)`.

Bu turun fotoğrafı değişmez.

### Adım 3 — `subpixel_edges`

**Amaç:** Üç çeperi `edges.py` ile çıkarmak.

`extract_edges(gray)` → `Disk3Edges`:

| Çeper | Yöntem | Sonuç |
|---|---|---|
| Dış | eşik 150 + `fitEllipse` | `CircleEdge` (zorunlu) |
| Cep | eşik 45 + `fitLine` kesişimleri | `RectEdge` (opsiyonel) |
| Pah | Canny + cebi çevreleyen dikdörtgen | `RectEdge` (opsiyonel) |

Dış çeper yoksa ölçüm durur. Pah/cep yoksa o düzlem atlanır, not düşülür.

### Adım 4 — `get_laser_targets`

**Amaç:** Kenardan uzak örnek noktalar.

- `disk_top`: dış ile iç arasındaki halkada 4 çapraz nokta
- `chamfer`: pah ile cep arası 4 kenar ortası
- `pocket_floor`: cep merkezi + 4 ara nokta

### Adım 5 — `measure_z`

**Amaç:** Her düzlemin Z'si (mm).

Öncelik: canlı lazer (`_probe_with_laser`: robota git, oku, geri gel) →
`ctx.extras["plane_z_mm"]` → `0.0`. Bugün lazer/robot kapalı olduğu için
config değerleri (hepsi 0) kullanılır. Lazer devreye girince yalnızca bu adımın
içi değişir.

### Adım 6 — `calculate_real_dimensions`

**Amaç:** Çeper + düzlem Z → mm.

| Ölçüm id | Tür | Düzlem |
|---|---|---|
| `outer_diameter` | `circle` | `disk_top` |
| `chamfer_width` / `chamfer_height` | `segment` | `chamfer` |
| `pocket_width` / `pocket_height` | `segment` | `pocket_floor` |

`thickness_mm=plane.z_mm` → `height_compensation` (pinhole). Kamera yüksekliği /
referans mesafe boşsa (bugünkü config) ölçek aynen kullanılır.

`requires_robot` / `requires_laser` ikisi de `False`: donanım yokken reçete
çalışır.

---

## 5. Kısa durum özeti

| Konu | Durum |
|---|---|
| Reçete altyapısı + Disk 3 6 adım | Çalışıyor |
| Ölçüm: burst + medyan + şelale + overlay | Çalışıyor |
| Basler GigE ayarları config'ten | Kod hazır; mevcut config OpenCV dosya kaynağı |
| Robot hizalama / lazer Z | Mimari bağlı; donanım kapalı, değerler manuel/0 |
| Kinematik kalibrasyon akışı | Matematik hazır; `POST /api/calibration/kinematic` → 501 |
| Canlı lazer protokolü | Sürücü iskeleti var; okuma doğrulanmadı |
| Fotoğraf birleştirme / yamama | Kapsam dışı, kod yok |
| Ölçüm geçmişi / veritabanı | Yok; `config.json` sistem ayarıdır |
