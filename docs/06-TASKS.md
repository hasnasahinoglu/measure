# 06 — Görev Listesi

> Bu liste, kamera + robot + lazer mimarisine geçişle birlikte sıfırlandı. Eski
> milestone günlüğü (canlı/foto mod, referans nesne kalibrasyonu, UI'dan CV
> parametresi ayarlama, `recipes.json` profilleri) tamamen geçersizdir ve
> kaldırılmıştır. Tamamlanan işi `- [x]`, bekleyeni `- [ ]` olarak işaretle.

## A — Temel kurallar ve SDK
- [x] `.cursorrules`: Fairino SDK kuralı (önce `api_signatures.md` ve
      `fairino_fr3_sdk/example/`), donanım erişimi arayüz üzerinden, reçete ve
      konfigürasyon kuralları.
- [x] `app/robot/extract_signatures.py`: `ast` ile SDK'dan sınıf/fonksiyon
      imzaları + açıklama çıkarımı → `api_signatures.md` (SDK açıklamaları
      `def`'ten önce serbest string olarak yazıldığı için özel ele alınır).

## B — Donanım katmanı
- [x] `hardware/interfaces.py`: `FrameSource`, `RobotArm`, `LaserSensor`
      portları, `HardwareError`/`HardwareUnavailableError`, `Pose`,
      `LaserReading`.
- [x] `hardware/camera_sources.py`: `BaslerFrameSource` (pypylon,
      `LatestImageOnly`, Bayer→BGR) ve `OpenCvFrameSource` (USB/dosya) + factory.
- [x] Basler GigE aktarım ayarları config'ten uygulanıyor: paket boyutu,
      paketler arası gecikme, tampon sayısı, yeniden gönderim isteği, aktarım
      boyutu, kare tutma süresi.
- [x] `robot/client.py`: `FairinoFR3Arm` — SDK yükleme, bağlanma, poz okuma,
      `MoveL`, bağıl hareket, dur; komut/sorgu dönüş sözleşmesi tek yerde.
- [x] `laser/driver.py`: `ManualLaserSensor` + `PanasonicHgF13aSensor` (seri;
      okunamazsa config'teki manuel değere düşer) + factory.
- [x] `laser/laser_offset.py`: `get_laser_offset()` — canlı okuma varsa onu,
      yoksa `config.json → laser.static_offset_mm` değerini döner.

## C — Ölçek ve kalibrasyon matematiği
- [x] `camera_robot_calibration/pixel_to_mm.py`: piksel kayması → eksen bazlı
      mm/px, eksenler arası sapma raporu.
- [x] `camera_robot_calibration/height_compensation.py`: çalışma mesafesi ve
      kalınlığa göre ölçek düzeltmesi (pinhole).
- [x] `services/scale_service.py`: mm/px tek yazma yolu (manuel / kinematik).
- [ ] **Kinematik kalibrasyon akışı**: robotu X ve Y'de bilinen mesafe kaydır,
      kareleri karşılaştırıp piksel kaymasını ölç, `scale_service.apply_kinematic`
      ile kaydet. `POST /api/calibration/kinematic` bugün `501` dönüyor.

## D — Görüntü çekirdeği ve reçeteler
- [x] `vision/types.py`, `vision/geometry.py` (blur/Otsu/polarite/morfoloji/
      kontur/delik/çember/minAreaRect), `vision/annotate.py` (çözünürlükle
      ölçeklenen, çakışmayan etiketler), `vision/aggregate.py` (medyan +
      temsilci kare).
- [x] `recipes/base.py`: `MeasurementRecipe`, `RecipeContext`, `StepRecorder`.
- [x] `recipes/registry.py`: `@register` + otomatik keşif (`parts/` modülleri ve
      `recipes/<parça>/` paketleri).
- [x] `recipes/parts/`: `round_disk`, `stepped_ring` (iki Z seviyesi),
      `rect_plate` (minAreaRect).
- [x] `recipes/disk3/`: altı adımlı akış (kaba merkez → robot hizalama →
      alt-piksel çeperler → lazer hedefleri → düzlem Z → gerçek ölçüler),
      `edges.py` içinde `fitLine`/`fitEllipse` ile alt-piksel çeper çıkarımı.
- [ ] Gerçek parçalarla siluet/çeper eşiklerinin kalibrasyonu (reçetelerin
      `SilhouetteParams` ve `disk3/edges.py` sabitleri).
- [ ] Disk 3 düzlem yükseklikleri: `laser.manual_plane_z_mm` değerleri gerçek
      parçadan ölçülüp girilecek (lazer canlı okuyana kadar).

## E — Servisler ve API
- [x] `camera_service` `FrameSource` üzerinden çalışacak şekilde uyarlandı.
- [x] `robot_service`, `laser_service`, `recipe_service`,
      `measurement_service` (N kare → reçete → medyan → şelale → annotated foto).
- [x] `settings_service`: doğrulanmış kısmi güncelleme; `scale` yamayla yazılamaz.
- [x] Router'lar: `camera`, `calibration` (status/scale/kinematic),
      `measurement` (`/measure`, `/measurement/manual`), `recipes`
      (list/activate), `settings`, `diagnostics`.
- [x] `error_messages.py` yeni terminolojiyle güncellendi.

## F — Eski sistemin kaldırılması
- [x] Silinen backend dosyaları: `services/cv_pipeline.py`,
      `services/burst_measure.py`, `services/calibration_service.py`,
      `services/calibration_capture_state.py`,
      `services/pipeline_debug_state.py`, `routers/pipeline_debug.py`,
      `recipes_loader.py`, `recipes.json`.
- [x] Silinen uçlar: kalibrasyon `capture`/`auto-fit`/`set`/`reset`, pipeline
      debug, reçete CRUD.
- [x] Frontend: CV parametre formları, "Reçete / Pipeline" tuning sayfası, reçete
      CRUD butonları ve kaydetme modalı, eski kalibrasyon ekranı
      (`js/calibration.js`) kaldırıldı.
- [x] `config.json`: `calibration` ve `cv_pipeline` bölümleri yerine `scale`,
      `robot`, `laser`; `measurement` yeniden adlandırıldı.

## G — Frontend
- [x] Navbar'da parça (reçete) açılır listesi — backend modüllerinden dolar.
- [x] Ölçek ekranı: durum + elle mm/px girişi + kinematik yer tutucu.
- [x] Ölçüm adımları (şelale) ekranı: salt görüntüleme, adım + süre.
- [x] Ölçüm sonucu paneli: reçete adı, değerler, notlar, kalite satırı.
- [x] Manuel ölçüm ekranı yeni ölçüm şemasına (`kind`, `value_px`) uyarlandı.
- [x] Ayarlar paneli: yalnızca birim, kamera kalitesi, ölçüm parametreleri.

## H — Testler ve doğrulama
- [x] `tests/conftest.py`: geçici `config.json`, sentetik kareler (disk/halka/
      dikdörtgen), kamera mock'u — donanım gerektirmez.
- [x] `tests/test_units_and_calibration_math.py`, `test_recipe_registry.py`,
      `test_recipes.py`, `test_vision.py`, `test_api.py`, `test_hardware.py`
      (SDK taklidiyle robot istemcisi), `test_disk3_recipe.py` (kukla robotla
      hizalama, düzlem telafisi, altı adım).
- [x] `pytest.ini`: yalnızca `tests/` toplanır (SDK'nın `example/Test*.py`
      dosyaları test değildir).
- [ ] Gerçek donanımla uçtan uca doğrulama: Basler kamera, FR3 bağlantısı,
      ölçüm doğruluğu (±0,2 mm hedefi).

## I — Sonraki adımlar (mimari hazır, kod yok)
- [ ] Lazerden canlı Z okuma (`PanasonicHgF13aSensor` seri protokolü). Disk 3'ün
      5. adımı okumayı zaten çağırıyor; canlı veri gelince manuel değerler devre
      dışı kalır.
- [ ] `robot.camera_axis_map` işaret/eksen eşlemesinin gerçek hücrede
      doğrulanması (hizalama hareketinin yönü).
- [ ] Büyük parçalar için kare birleştirme/yamama (yeni reçete + `vision/`
      yardımcıları). **Bu sürümde kod yazılmayacak.**
- [ ] Robotun ölçüm sırasında konumlandırma yapması (çoklu bakış açısı).
