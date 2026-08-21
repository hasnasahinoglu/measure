# 02 — Mimari

## 1. Katmanlar

```
frontend/ (statik HTML+CSS+JS)
    │ HTTP/JSON + MJPEG
    ▼
routers/      HTTP sözleşmesi, hata kodu eşlemesi. İş kuralı YOK.
    ▼
services/     Orkestrasyon: kare yakalama, ölçek, robot/lazer yaşam döngüsü.
    ▼
recipes/      Parçaya özel ölçüm akışları (kod modülü) + kayıt defteri.
    ▼
vision/       Parçadan bağımsız CV/geometri, etiketleme, medyan birleştirme.
    ▼
hardware/     Portlar (Protocol) + adapter'lar: kamera, robot, lazer.
```

Kural: bir katman yalnızca bir alt katmanı tanır. `recipes/` HTTP bilmez,
`vision/` config bilmez, `routers/` OpenCV bilmez.

## 2. Klasör yapısı

```
backend/
  config.json                 tek konfigürasyon dosyası (makineye özgü her şey)
  pytest.ini
  app/
    main.py                   FastAPI kurulumu, lifespan, router kaydı
    config_loader.py          atomik oku/yaz (tmp → fsync → replace)
    config_defaults.py        varsayılan config şeması
    error_messages.py         operatöre gösterilen Türkçe mesajlar
    units.py                  mm/cm/inç dönüşümü (kanonik ölçek: mm/px)
    models/schemas.py         Pydantic: API + config doğrulaması
    hardware/
      interfaces.py           FrameSource, RobotArm, LaserSensor (Protocol)
      camera_sources.py       BaslerFrameSource, OpenCvFrameSource + factory
    robot/
      client.py               FairinoFR3Arm — SDK sarmalayıcı (tek giriş noktası)
      extract_signatures.py   SDK imza çıkarıcı (AST) → api_signatures.md
      api_signatures.md       SDK'nın token-verimli özeti
      fairino_fr3_sdk/        satıcı SDK'sı + example/ (referans, çalıştırılmaz)
    laser/
      driver.py               ManualLaserSensor, PanasonicHgF13aSensor + factory
      laser_offset.py         get_laser_offset() — statik veya canlı Z ofseti
    camera_robot_calibration/
      pixel_to_mm.py          kinematik kalibrasyon matematiği (saf fonksiyon)
      height_compensation.py  kalınlığa göre ölçek düzeltmesi (pinhole)
    vision/
      types.py                Measurement (circle | segment)
      geometry.py             blur/otsu/morfoloji/kontur/çember/minAreaRect
      annotate.py             ölçekli etiket + çakışmayan yerleşim
      aggregate.py            medyan birleştirme + temsilci kare seçimi
    recipes/
      base.py                 MeasurementRecipe, RecipeContext, StepRecorder
      registry.py             @register dekoratörü + otomatik keşif
      parts/                  tek dosyalık reçeteler (round_disk, stepped_ring, rect_plate)
      disk3/                  çok modüllü reçete: recipe.py + steps.py + edges.py
    services/
      camera_service.py       kare üretimi, vizör, thread yaşam döngüsü
      scale_service.py        mm/px tek kaynağı (manuel / kinematik)
      robot_service.py        FR3 bağlantısı (lazy, config ile kapalı)
      laser_service.py        lazer sensörü + Z ofseti
      recipe_service.py       aktif reçete durumu
      measurement_service.py  ölçüm turu orkestrasyonu
      settings_service.py     doğrulanmış kısmi config güncelleme
    routers/
      camera.py calibration.py measurement.py recipes.py settings.py diagnostics.py
  tests/                      pytest (donanımsız, sentetik kareler)
frontend/
  index.html
  css/style.css
  js/ main.js video_overlay.js settings.js recipes.js scale.js steps.js live.js manual.js
```

## 3. Donanım soyutlaması (portlar ve adapter'lar)

`hardware/interfaces.py` üç port tanımlar:

| Port | Sözleşme | Adapter'lar |
|---|---|---|
| `FrameSource` | `open/close/is_open/read/describe` | `BaslerFrameSource`, `OpenCvFrameSource` |
| `RobotArm` | `connect/disconnect/get_pose/move_linear/move_relative/stop` | `FairinoFR3Arm` |
| `LaserSensor` | `connect/disconnect/read_distance_mm/describe` | `PanasonicHgF13aSensor`, `ManualLaserSensor` |

Hangi adapter'ın kullanılacağını `config.json` belirler (`camera.source`,
`robot.enabled`, `laser.enabled`). Sürücü kütüphanesi kurulu değilse veya cihaz
yoksa `HardwareUnavailableError` fırlatılır: uygulama ayakta kalır, ilgili uç
`503` döner, tanı ekranında sebep görünür.

Yeni bir kamera eklemek için `FrameSource` uygulayan bir sınıf yazıp factory'ye
kaydetmek yeterlidir; üst katmanların hiçbiri değişmez.

### Fairino FR3
Tüm SDK erişimi `robot/client.py` içinden geçer. SDK'nın çağrı sözleşmesi
(komutlar `int` hata kodu, sorgular `(kod, veri)` tuple'ı) tek yerde ele alınır.
SDK ile kod yazmadan önce `robot/api_signatures.md` ve
`robot/fairino_fr3_sdk/example/` incelenir — bkz. `.cursorrules` KURAL 1.

## 4. Konfigürasyon

Tek dosya: `backend/config.json`. Makineye/ortama özgü hiçbir değer kodda
hardcode edilmez. Yazma atomiktir (`config.json.tmp` → `os.replace`), böylece
yarıda kesilen bir kayıt dosyayı bozmaz.

```json
{
  "server":  { "host", "port", "allowed_origins" },
  "camera":  { "source", "device_index", "capture_backend", "serial_number",
               "exposure_time_us", "gain_db", "grab_timeout_ms",
               "packet_size_bytes", "inter_packet_delay", "max_num_buffer",
               "max_transfer_size", "frame_retention_us", "enable_resend_request",
               "capture_width", "capture_height", "requested_fps",
               "viewfinder_width", "viewfinder_height", "viewfinder_target_fps",
               "viewfinder_jpeg_quality", "capture_jpeg_quality" },
  "scale":   { "pixel_to_mm", "source", "camera_height_mm",
               "reference_distance_mm", "updated_at",
               "mm_per_px_x", "mm_per_px_y" },
  "robot":   { "enabled", "ip", "tool", "user", "default_vel", "auto_connect",
               "camera_axis_map": { "swap_xy", "sign_x", "sign_y" } },
  "laser":   { "enabled", "port", "baudrate", "read_timeout_s",
               "manual_distance_mm", "static_offset_mm",
               "manual_plane_z_mm": { "<düzlem kimliği>": "yükseklik_mm" } },
  "measurement": { "active_recipe", "frame_count", "frame_interval_ms",
                   "min_valid_frames", "step_preview_width_px",
                   "step_preview_jpeg_quality" },
  "manual_measure": { "snap_origin_tolerance_px", "snap_axis_tolerance_deg",
                      "line_hit_tolerance_px" },
  "settings": { "unit" }
}
```

`scale` bölümü yalnızca `scale_service` tarafından yazılır; Ayarlar panelinden
gelen bir yama içinde `scale` varsa sessizce atılır (tek yazma yolu kuralı).

`camera` altındaki GigE aktarım alanları (paket boyutu, paketler arası gecikme,
tampon sayısı, aktarım boyutu, kare tutma süresi, yeniden gönderim isteği)
yalnızca `source="basler"` için geçerlidir ve ağ donanımına göre ayarlanır;
`0` yazmak "kameranın kendi varsayılanına dokunma" anlamına gelir.

`robot.camera_axis_map`, görüntüdeki piksel kaymasını robot eksenlerine çeviren
montaj bilgisidir; `laser.manual_plane_z_mm`, lazer canlı okumaya geçene kadar
reçete düzlemlerinin yüksekliklerini elle taşır. İkisi de reçetelere
`RecipeContext.extras` ile enjekte edilir — reçete `config.json` okumaz.

**Ölçeğin kanonik birimi `mm_per_px`'tir** (bir pikselin kaç mm'ye karşılık
geldiği). Config alanının adı geriye dönük olarak `pixel_to_mm` olarak kalmıştır
ve aynı şeyi ifade eder. `pixels_per_mm` kavramı kaldırılmıştır.

## 5. Ölçek ve kalibrasyon

### Kinematik kalibrasyon (tek geçerli otomatik yöntem)
Kamera sabitken robot X ekseninde bilinen `Δx` mm, ardından Y ekseninde `Δy` mm
kaydırılır. Aynı özellik noktasının görüntüdeki kayması piksel olarak ölçülür:

```
mm_per_px_x = Δx / |piksel kayması_x|
mm_per_px_y = Δy / |piksel kayması_y|
mm_per_px   = (mm_per_px_x + mm_per_px_y) / 2
```

Matematik `camera_robot_calibration/pixel_to_mm.py` içinde saf fonksiyonlar
olarak hazır ve testlidir (eksenler arası sapma da raporlanır). Robot hareketini
sürüp piksel kaymasını ölçen **akış** henüz uygulanmadı;
`POST /api/calibration/kinematic` bugün `501` döner. O gelene kadar ölçek
`POST /api/calibration/scale` ile elle girilir.

Eski "referans nesne / hedef kağıdı bulma / ekrandaki daireyi elle oturtma"
akışı ve ilgili tüm uçlar kaldırılmıştır.

### Yükseklik telafisi
Kalibrasyon belirli bir çalışma mesafesinde yapılır. Parça kalınlığı kadar
yükselen bir yüzey kameraya daha yakındır, dolayısıyla daha büyük görünür.
Pinhole modeliyle:

```
çalışma_mesafesi = kamera_yüksekliği − (kalınlık + lazer_ofseti)
mm_per_px(yüzey)  = mm_per_px(referans) × çalışma_mesafesi / referans_mesafe
```

`camera_height_mm` veya `reference_distance_mm` girilmemişse telafi uygulanmaz
(ölçek aynen kullanılır) — sessiz yanlış düzeltme yapmaktan iyidir.

## 6. Reçeteler

Bir reçete tek bir soruya cevap verir: *"Bu parçanın bu karesinde hangi ölçümler
var?"* Kare yakalama, medyan, JPEG kodlama, HTTP hiçbiri reçetenin işi değildir.

```python
@register
class RoundDiskRecipe(MeasurementRecipe):
    name = "round_disk"
    display_name = "Yuvarlak Disk"
    part_thickness_mm = 4.0

    def measure(self, ctx: RecipeContext) -> RecipeResult:
        ...
```

- `@register` (registry.py) sınıfı kayıt defterine ekler; `registry.discover()`
  açılışta hem `recipes/parts/` altındaki modülleri hem `recipes/<parça>/`
  paketlerini import eder. Yeni dosya/paket eklemek onu otomatik olarak
  arayüzdeki açılır listeye sokar. Basit reçeteler tek dosyaya yazılır; adımları
  çok olanlar kendi paketine (`disk3/` gibi) bölünür.
- `RecipeContext` bağımlılıkları enjekte eder: kare, ölçek, birim, adım
  kaydedici, lazer ofseti, kalınlık, (varsa) robot/lazer portları. Reçete somut
  donanım sınıfı tanımaz (DIP).
- `ctx.circle(...)` / `ctx.segment(...)` ölçümü doğru ölçek ve birimle üretir;
  `thickness_mm` verilerek kademeli yüzeyler ayrı ayrı telafi edilir.
- `ctx.steps.timed("...")` her adımın görüntüsünü ve süresini kaydeder — şelale
  ekranı bunları gösterir. Adım kaydı yalnızca temsilci kare için açılır.
- Parça/kenar bulunamazsa `MeasurementFailedError` fırlatılır → API `404
  NO_OBJECT_DETECTED`.

Detay ve yazım rehberi: `04-MEASUREMENT_RECIPES.md`.

## 7. Ölçüm turu (`POST /api/measure`)

```
1. Reçete çözülür (istekte yoksa aktif reçete).
2. Ölçek (mm/px) + lazer Z ofseti toplanır.       ScaleNotSetError → 400
3. Kameradan N ham kare alınır.                    kare yoksa → 503
4. Her kare bağımsız reçeteden geçer.              hiçbiri ölçülemezse → 404
5. Ölçüm kimliği bazında medyan alınır;
   medyana en yakın kare "temsilci" seçilir.       az geçerli kare → 422
6. Temsilci kare, adım kaydı açık şekilde tekrar işlenir → şelale.
7. Temsilci kare üzerine etiketler çizilir → sonuç fotoğrafı (JPEG/base64).
```

Medyan, tek karedeki parlama/gürültüden doğan sapmayı eler; kaç karenin geçerli
sayıldığı yanıtın `quality` bloğunda raporlanır (sessiz düzeltme yok).

Robot yalnızca **ilk** karenin bağlamına verilir: hizalama gibi fiziksel
hareketler bir turda bir kez yapılır, her kare için tekrarlanmaz. Notlar da ilk
geçerli kareden alınır, çünkü donanım komutları o karede verilmiştir.

## 8. Kamera servisi

- Arka planda tek bir thread kareleri okur; son kare bellekte tutulur.
- **Vizör** akışı (`/api/camera/stream`) düşük çözünürlüklü MJPEG'dir ve üzerinde
  hiçbir CV/overlay yoktur — yalnızca kadraj içindir.
- **Yakalama** (`capture_burst`, `/api/camera/snapshot`) ham/tam çözünürlüktedir;
  ölçüm daima ham kare üzerinde yapılır.
- Kamera ayarları değişince servis arka planda yeniden bağlanır; istek anında
  bloklanmaz (`camera_restarting: true`).

## 9. Hata yönetimi

Tüm hatalar `{ "error": true, "code": "...", "message": "..." }` biçimindedir.
`message` operatöre gösterilecek Türkçe metindir ve tek yerde tutulur
(`error_messages.py`). Kodlar: `03-API_SPEC.md` §7.

## 10. Genişletme noktaları (yazılmadı, mimari hazır)

| Senaryo | Nereye eklenecek |
|---|---|
| Kinematik kalibrasyon akışı | `services/` içinde yeni bir kalibrasyon servisi; matematik hazır |
| Lazerden canlı okuma | `laser/driver.py` → `PanasonicHgF13aSensor._parse` |
| Büyük parça için kare birleştirme | Yeni bir reçete + `vision/` içinde birleştirme yardımcıları; `RecipeContext.extras` ile robot pozları taşınır |
| Çoklu parça ölçümü | Reçete birden fazla `Measurement` döndürebilir; UI listesi hazır |
