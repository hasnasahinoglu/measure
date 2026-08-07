# Kumpas — M9 Kullanıcı Test ve Config Rehberi

Bu doküman, M3'ten M8'e kadar kodlanmış ama **hiçbiri gerçek donanımda
doğrulanmamış** özellikleri tek bir turda test etmeniz için hazırlandı.
Sırasıyla ilerleyin; bir adımda sorun çıkarsa "Sorun Giderme" bölümündeki
ilgili config alanına bakıp `config.json`'da değiştirip tekrar deneyin —
kod değişikliği gerekmeden çoğu sorun burada çözülür.

Çalıştırma komutları ve `GET /api/diagnostics` için bakın: `docs/07-TEST_GUIDE.md`.

---

## 0. Genel Kural

Her ayar `backend/config.json` içinde. Bir alanı değiştirdikten sonra:
- `camera.*` değiştiyseniz → backend'in kamerayı yeniden başlatması gerekir
  (M7'de bu otomatikleştirildi, "camera_restarting" bildirimini bekleyin).
- `server.*` değiştiyseniz → backend'i **elle** yeniden başlatmanız gerekir
  (`restart_required` uyarısı çıkar).
- Diğer her şey (cv_pipeline, measurement, manual_measure, calibration) canlı
  okunur, restart gerekmez.

Ayarlar Paneli'nden birim, kamera kalitesi ve burst ölçüm alanlarını
değiştirebilirsiniz — elle `config.json` düzenlemek zorunda değilsiniz, panel
de aynı dosyaya yazıyor. **M11 notu:** `device_index`, `capture_backend`,
`server.*` ve `manual_measure.*` artık Ayarlar Paneli'nde YOKTUR (sadece
`config.json`'da elle değiştirilir); `cv_pipeline` ise Ayarlar'dan çıkıp
navbar'daki bağımsız **"Reçete / Pipeline"** sayfasına taşındı (bkz. Adım 6).

---

## 1. Config Alan Referansı

### `server`
| Alan | Ne işe yarar |
|---|---|
| `host`, `port` | Backend'in dinlediği adres |
| `allowed_origins` | Frontend'in çalıştığı adres(ler) — buraya eklenmezse tarayıcı konsolunda CORS hatası görürsünüz |

> **M11:** Bu bölüm Ayarlar Paneli'nde YOKTUR, sadece `config.json`'da elle değiştirilir (değişiklik process restart gerektirir).

### `camera`
Kamera artık **ikili çözünürlük** modeliyle çalışır: arka planda sürekli
`capture_width/height` (ör. 4K) çözünürlüğünde ham kare okunur; vizör akışı bu
karelerin `viewfinder_width/height`'a (ör. 1080p) küçültülmüş, CV işlemsiz
halidir.

| Alan | Ne işe yarar | Ne zaman değiştirilir |
|---|---|---|
| `device_index` | Kamera index'i (int) veya video dosyası yolu | Yanlış/başka kamera açılıyorsa (**M11:** sadece `config.json`'da, Ayarlar Paneli'nde yok) |
| `capture_backend` | `auto` / `dshow` / `msmf` / `v4l2` | Windows'ta "can't grab frame" hatası → `dshow` deneyin (**M11:** sadece `config.json`'da) |
| `capture_width`, `capture_height`, `requested_fps` | Burst ölçüm/kalibrasyon için ham yakalama çözünürlüğü/FPS | Kamera 4K desteklemiyorsa düşürün; performans sorunuysa `requested_fps` azaltın |
| `viewfinder_width`, `viewfinder_height`, `viewfinder_target_fps`, `viewfinder_jpeg_quality` | Sadece kadraj için düşük çözünürlüklü vizör akışı | Vizör donuk/yavaşsa çözünürlük veya FPS düşürün |
| `capture_jpeg_quality` | Burst/kalibrasyon fotoğraflarının JPEG kalitesi | Bant genişliği/kalite dengesi |
| retry/reconnect parametreleri | Kamera koparsa yeniden bağlanma davranışı | Kamera sık kopuyorsa süreleri artırın |

### `calibration`
| Alan | Ne işe yarar |
|---|---|
| `pixels_per_mm` | Piksel→mm dönüşüm katsayısı (referans nesneyle hesaplanıyor) |
| `reference_object` | Operatörün kalibrasyon ekranında serbestçe girdiği referans nesne ismi (varsayılan öneri `"1 TL"`, hardcode değil — **M11**) |
| referans çap/varsayılan mm değeri | Kalibrasyon ekranındaki varsayılan placeholder |

**Test:** 1 TL'nin gerçek çapı ~23.25 mm. Kalibrasyon sonrası hesaplanan
`pixels_per_mm` ile bir cetvel/başka bilinen ölçüde nesneyi ölçüp tutarlılığı
kontrol edin.

> **M11 — Reçete ile ilişki:** Farklı kalınlıktaki cisimler farklı `pixels_per_mm`
> gerektirebilir (optik perspektif/çalışma mesafesi farkı, `04-CV_PIPELINE.md` §6.1).
> Bu yüzden her Reçete kendi `pixels_per_mm`'ini taşır; reçete değiştiğinde
> yeniden kalibrasyon YAPMANIZ gerekmez, aktivasyon bunu otomatik uygular.

### `cv_pipeline` (M3 + M3-sağlamlaştırma)
| Alan | Ne işe yarar | Sorun → Ayar |
|---|---|---|
| `circularity_threshold` | Bir konturun "çember" mi "düz kenar" mı sayılacağı eşiği | Yuvarlak nesne "line" olarak algılanıyorsa düşürün; düz kenarlı nesne "circle" algılanıyorsa yükseltin |
| `min_contour_area` / `max_contour_area` | Çok küçük (gürültü) / çok büyük (arka plan) konturları eleme | Nesne algılanmıyorsa `min` düşürün; arka plan nesne sanılıyorsa `max` girin |
| `gaussian_blur_ksize` | Ön işleme bulanıklaştırma | Gürültülü görüntüde artırın |
| `use_morphology` | Morfoloji (Close+Open) adımını aç/kapat (**M13**, varsayılan `true`) | İnce/keskin kenarlı nesnenin şekli morfoloji ile bozuluyorsa `false` yapıp deneyin |
| `morph_kernel_size`, `morph_close_iterations` | Binary maskedeki boşluk/gürültü temizleme (`use_morphology=true` iken geçerli) | Nesne içinde sahte delikler varsa `morph_close_iterations` artırın |
| `threshold_method` | `otsu` / `adaptive` | Sabit aydınlatmada `otsu`, değişken aydınlatmada `adaptive` deneyin |
| `adaptive_block_size`, `adaptive_c` | Adaptive threshold parametreleri | `adaptive` seçiliyken ince ayar |
| `use_canny`, `canny_low`, `canny_high` | Kenar tabanlı algılama (alternatif) | Threshold yöntemi işe yaramazsa deneyin |
| `invert_binary` | Zemin/nesne polaritesi | **Nesne hiç algılanmıyorsa ilk denenecek ayar budur** |
| `use_clahe`, `clahe_clip_limit`, `clahe_tile_grid` | Kontrast eşitleme (parlama/gölge) | Metal yüzeyde parlama varsa `true` yapıp deneyin |
| `exclude_border_contours`, `border_margin_px` | Kadraj kenarına değen nesneleri eleme | Kenar nesnesi yanlışlıkla ölçülüyorsa açık tutun |
| `object_selection` | `largest` / `all` | Tek nesne varken `largest`, çoklu nesne saymak için `all` |

> Not: `cv_pipeline` artık yalnızca burst ölçümdeki her bir kareye uygulanır;
> sürekli çalışan bir "canlı pipeline" veya overlay yumuşatma yoktur
> (`overlay_smoothing_window`, `pipeline_hz` kaldırıldı).
>
> **M12 (Ölçüm hassasiyeti düzeltmesi):** `approx_epsilon_ratio` /
> `min_edge_length_px` ayarları KALDIRILDI. Çember olmayan şekiller artık
> `approxPolyDP` ile değil, çapak/gürültüye dayanıklı `cv2.minAreaRect` ile
> ölçülür — şekil başına her zaman tam olarak 2 çizgi (En, Boy) üretilir,
> ağırlık merkezinden kenarlara giden ek çizgiler çekilmez
> (`04-CV_PIPELINE.md` §4). Ayrıca fotoğraf üstü yazı/çizgi kalınlığı artık
> görüntü çözünürlüğüne göre otomatik büyür (§8) — 4K fotoğrafta da okunur
> kalır, ek bir ayar gerekmez.
>
> **M13:** Morfoloji artık isteğe bağlı (`use_morphology`, checkbox olarak
> Reçete/Pipeline sayfasında). Kapatıldığında şelalede `"3. Morfoloji"` kartları
> hiç görünmez ve eşikleme çıktısı doğrudan kontur tespitine geçer. Ayrıca
> Kalibrasyon ekranı artık fotoğraf her değiştiğinde arka planda
> `POST /api/calibration/auto-fit` çağırıp çemberi nesnenin dış çeperine
> otomatik oturtur (`04-CV_PIPELINE.md` §6.1) — elle konumlandırma hâlâ mümkün
> ve gerektiğinde kullanılabilir.
>
> **M14 (Otomatik Bul düzeltmesi):** M13'teki `auto-fit` aktif Reçete'nin
> `cv_pipeline` ayarlarını (threshold/invert/alan filtreleri) kullandığından,
> kalibrasyon referans nesnesi aktif reçeteninkinden farklı görününce çember
> hiç oturmuyordu. **M14** bunu, reçeteden tamamen bağımsız SABİT bir mantığa
> çevirdi: gri ton → hafif blur → **Otsu** eşikleme → beyaz/siyah hangisinin
> "nesne" olduğunu otomatik tespit eden **polarite düzeltmesi** → en dış
> konturlardan en büyüğü → `minEnclosingCircle`. Artık hangi reçete yüklü
> olursa olsun, hangi nesne açık/koyu zeminde olursa olsun aynı şekilde
> çalışır — `cv_pipeline` ayarlarını değiştirmenize gerek yoktur.
>
> **M11:** Bu alanları artık Ayarlar Paneli'nden değil, navbar'daki **"Reçete /
> Pipeline"** sayfasından değiştirirsiniz — değişiklik yaptığınız anda sağdaki
> Şelale (Waterfall) önizlemesinde canlı olarak görürsünüz (kaydetmeden önce
> `config.json`'a yazılmaz). Farklı cisimler için bu ayarları + o anki
> `pixels_per_mm`'i bir Reçete olarak saklayabilirsiniz (navbar CRUD butonları).

### `measurement` (M10 — Burst Ölçüm)
| Alan | Ne işe yarar |
|---|---|
| `burst_frame_count` | "Ölç" basıldığında kaç 4K kare yakalanıp bağımsız işleneceği (default 3) |
| `burst_capture_interval_ms` | Kareler arası bekleme (default 80ms) |
| `burst_min_valid_frames` | Yetersizse `INSUFFICIENT_VALID_FRAMES` (422) hatası döner (default 2) |

Sonuç, geçerli karelerin ölçümlerinden **id bazlı medyan** alınarak hesaplanır
(mean değil — aykırı/gürültülü kareye karşı dayanıklı) ve medyana en yakın
karenin üzerine çizim yapılıp tek bir 4K fotoğraf olarak döner
(`04-CV_PIPELINE.md` §6).

### `manual_measure` (M6)
| Alan | Ne işe yarar |
|---|---|
| `snap_origin_tolerance_px` | İlk noktanın referans konturun köşesine "yapışma" mesafesi |
| `snap_axis_tolerance_deg` | Yatay/dikey eksene yapışma toleransı |
| `line_hit_tolerance_px` | Çizilen çizgiye tıklayarak seçme toleransı |

### `settings` (genel/UI)
| Alan | Ne işe yarar |
|---|---|
| `unit` | mm/cm/inç — tüm ekranlarda ortak |

> Not: Eski `display_mode` (canlı/foto) ayrımı kaldırıldı — tek bir ekran
> modeli var: "Vizör + Ölç" (bkz. `05-UI_SPEC.md` §4).

---

## 2. Sıralı Test Planı (M2 → M9 birleşik)

### Adım 1 — Kalibrasyon (M2, foto-tabanlı)
1. Kalibrasyon ekranını açın; `POST /api/calibration/capture` ile alınan
   statik 4K fotoğraf yükleniyor mu, çember foto üzerinde ortalanmış mı
   kontrol edin. Gerekirse "Yeniden Çek" ile fotoğrafı yenileyin.
1b. **Otomatik Bul (M13, M14'te düzeltildi):** Referans nesne fotoğrafta
   görünür haldeyse, foto yüklendikten kısa bir süre sonra çemberin
   **kendiliğinden** nesnenin dış çeperine oturup oturmadığını gözlemleyin
   (arka planda `POST /api/calibration/auto-fit` çağrılır — sabit Otsu +
   polarite düzeltmesi kullanır, hangi Reçete aktif olursa olsun aynı şekilde
   çalışmalıdır). Nesne henüz yerleştirilmemişse çember hareket etmez
   (sessizce yoksayılır, tarayıcı konsoluna `[kalibrasyon] Otomatik Bul...`
   uyarısı düşer) — bu bir hata değildir, elle konumlandırmaya devam
   edebilirsiniz. Çember hiç oturmuyorsa: nesnenin zeminle net kontrastlı
   olduğundan emin olun ve tarayıcı konsolunu (F12) kontrol edin.
2. 1 TL ile kalibre edin, `pixels_per_mm` config'e yazıldı mı bakın.

### Adım 2 — Burst ölçüm tekli (M3 çekirdek + M10)
1. Tek bir **yuvarlak** nesneyi (madeni para, disk) kameraya koyun.
2. `POST /api/measure` çağırın veya UI'dan "Ölç" butonuna basın.
3. `contour_type: "circle"` ve `diameter_value` gerçek değere yakın mı
   (±%2-3 tolerans makul) kontrol edin.
4. `quality` alanındaki `frames_captured/frames_valid/frames_no_detection` ve
   `stddev_by_id` mantıklı mı bakın — stddev çok yüksekse ışık/titreşim
   sorunu olabilir.
5. Aynısını **düz kenarlı** bir nesneyle tekrarlayın, `contour_type: "line"`
   bekleyin — çember olmayan her nesne için TAM OLARAK 2 çizgi (En/Boy,
   `..._width` / `..._height`) dönmelidir; kenarda çapak varsa bile fazladan
   çizgi görmemelisiniz (M12, `minAreaRect`).
6. Elinizde varsa bir **rondela/pul** (iç+dış çeper) ile deneyin,
   `outer_0` / `outer_0_inner_1` gibi eşleşen id'leri kontrol edin.
7. Sonuç panelinin ekranda "Kapat" demeden kalıcı durduğunu doğrulayın
   (otomatik kapanma olmamalı).

**Algılama sorunu çıkarsa:** önce `invert_binary`, sonra `use_clahe`,
sonra `circularity_threshold` deneyin (yukarıdaki tablo). Görsel doğrulama
için debug endpoint'ini kullanın:
```
curl -X POST "http://localhost:8000/api/measurement/debug?unit=mm" -F "file=@foto.jpg"
```
Dönen `annotated_png_base64` ve `binary_mask_png_base64`'ü kaydedip açın,
kontur nesneyi doğru sarıyor mu görsel olarak kontrol edin.

### Adım 3 — Çoklu nesne (M3 sağlamlaştırma)
1. İki nesneyi aynı anda kameraya koyun, `object_selection: "all"` yapın.
2. İkisi de `measurements[]` içinde ayrı ayrı listeleniyor mu kontrol edin.
3. Bir nesneyi kadraj kenarına doğru itin, `exclude_border_contours: true`
   iken elenip elenmediğini kontrol edin.

### Adım 4 — Vizör akışı (M4 → M10)
1. Ana ekranı açın, vizör akışının (MJPEG, düşük çözünürlük) akıcı geldiğini
   ve üzerinde herhangi bir CV çizimi/overlay OLMADIĞINI doğrulayın (vizör
   sadece kadraj için).
2. Kamerayı geçici olarak sökün/kabloyu çekin: UI çökmeden
   "camera_unavailable" durumunu gösteriyor mu kontrol edin, sonra kamerayı
   takıp otomatik toparlanıyor mu bakın.
3. "Ölç" butonuna basarken vizörün donmadığını, burst yakalama sırasında
   yükleniyor göstergesinin (loading) çalıştığını kontrol edin.

### Adım 5 — Manuel ölçüm (M6)
1. Kalibrasyon yokken bu ekrana girin, "Ölç" engellenip uyarı çıkıyor mu
   kontrol edin.
2. Kalibrasyon varken bilinen mesafeli iki nokta (örn. bir cetvelin 5 cm'i)
   işaretleyin, sonucu gerçek değerle karşılaştırın.
3. Snap davranışını test edin: bir konturun köşesine yaklaşınca yapışıyor mu,
   yatay/dikey eksene hizalanıyor mu (yeşil eksen göstergesi).
4. Birkaç çizgi art arda çizin (çoklu ölçüm), Geri Al / Silgi / ESC
   butonlarını deneyin.

### Adım 6 — Ayarlar Paneli (M7, M11'de sadeleştirildi)
1. Panelden birim/kamera kalitesi/burst alanlarını değiştirip kaydedin;
   `device_index`/`capture_backend`/`server.*`/`manual_measure.*`/`cv_pipeline`
   alanlarının panelde OLMADIĞINI doğrulayın (M11 — bunlar artık sadece
   `config.json`'da veya Reçete/Pipeline sayfasında).
2. `camera.*` alanlarını değiştirip "camera_restarting" bildirimi çıkıyor mu,
   kamera gerçekten yeniden bağlanıyor mu kontrol edin.
3. `config.json`'da elle `server.port`'u değiştirip backend'i yeniden
   başlatmanız gerektiğini doğrulayın.
4. "Varsayılanlara Sıfırla" butonunu deneyin.

### Adım 7 — Reçete Yönetimi ve Pipeline Şelalesi (M11)
1. Navbar'daki **"Reçete / Pipeline"** sayfasını açın; bellekte test karesi
   yoksa otomatik bir 4K kare yakalandığını, sağda şelale kartlarının
   (Griye Çevirme → Blur → Eşikleme → Morfoloji → Kontur Tespiti → Ölçüm)
   sırayla göründüğünü doğrulayın.
2. Sol kolonda `threshold_method`'u `Otsu` ↔ `Adaptive` arasında değiştirin;
   ilgili alanların (adaptive_block_size/adaptive_c) gösterilip/gizlendiğini
   ve sağdaki şelalenin debounce ile güncellendiğini kontrol edin.
2b. **M13:** "Morfoloji" bölümündeki "Morfoloji uygula" checkbox'ını kapatın;
   `morph_kernel_size`/`morph_close_iterations` alanlarının gizlendiğini ve
   şelalede `"3. Morfoloji - Close/Open"` kartlarının artık HİÇ görünmediğini
   (bir sonraki kart doğrudan Kontur Tespiti'ne geçmeli) doğrulayın.
3. Navbar'dan **"Yeni / Farklı Kaydet"** ile bir reçete oluşturun (ör.
   "Test Reçetesi"); o anki `pixels_per_mm` değerinin reçeteye kaydedildiğini
   (`GET /api/recipes` ile) doğrulayın.
4. Kalibrasyonu değiştirip (farklı bir `pixels_per_mm` üretecek şekilde) başka
   bir reçete daha kaydedin; navbar dropdown'undan ilk reçeteye geri dönüp
   `pixels_per_mm`'in **otomatik** olarak o reçetenin değerine döndüğünü,
   yeniden kalibrasyon istenmediğini doğrulayın. **M13:** Bu sırada çıkan
   bildirimin ekranın **sağ üst köşesinde** (navbar'ın altında, "Ölç" butonunu
   kapatmadan) göründüğünü ve `Reçete etkinleştirildi: [İsim] (Referans:
   [Referans Nesne İsmi])` formatında (referans nesnesi yoksa sadece isim)
   olduğunu doğrulayın.
5. Aktif reçeteyi **"Sil"** ile silin; canlı ayarların (config.json)
   değişmediğini, sadece navbar seçiminin sıfırlandığını doğrulayın.

### Adım 8 — Görsel tutarlılık (M8, M11)
1. Tüm ekranlar arasında gezinin (ana/vizör, kalibrasyon, ayarlar, manuel,
   reçete/pipeline): renk paleti, buton stilleri, spacing tutarlı mı.
2. Hata/boş durumları (kamera yok, kalibrasyon yok, yetersiz kare, reçete
   bulunamadı) her ekranda benzer görsel dille mi gösteriliyor.
3. Klavye ile gezinme (ESC ile geri dönüş) her ekranda tutarlı mı.
4. Ölçüm sonucu fotoğrafındaki etiketlerin (D/L) birbirinin üzerine binmediğini,
   sıkışık iki ölçüm yan yana olduğunda otomatik kaydığını doğrulayın (M11
   Adım 1, `04-CV_PIPELINE.md` §8).

---

## 3. Sorun Giderme Hızlı Tablo

| Belirti | Önce bakılacak config |
|---|---|
| Nesne hiç algılanmıyor | `cv_pipeline.invert_binary` |
| Yuvarlak nesne "line" çıkıyor | `cv_pipeline.circularity_threshold` (düşür) |
| Düz kenarlı nesne "circle" çıkıyor | `cv_pipeline.circularity_threshold` (yükselt) |
| Arka plan nesne sanılıyor | `cv_pipeline.max_contour_area` |
| Küçük nesne algılanmıyor | `cv_pipeline.min_contour_area` (düşür) |
| Nesne içinde sahte delik/boşluk | `cv_pipeline.morph_close_iterations` |
| Morfoloji ince/keskin kenarlı nesnenin şeklini bozuyor | `cv_pipeline.use_morphology: false` (M13, adımı tamamen atlar) |
| Kalibrasyon çemberi otomatik oturmuyor/yanlış nesneye oturuyor | **M14:** auto-fit artık `cv_pipeline` ayarlarından bağımsız (sabit Otsu + polarite düzeltmesi); önce nesnenin zeminle net kontrastlı ve kadraj içinde olduğundan emin olun, tarayıcı konsolunu (F12) kontrol edin — hâlâ sorun varsa elle konumlandırıp devam edin |
| Metal parlaması ölçümü bozuyor | `cv_pipeline.use_clahe: true` |
| Burst ölçüm sonucu tutarsız (yüksek stddev) | `measurement.burst_frame_count` artır (daha çok kare → daha sağlam medyan) |
| Burst sırasında sık `INSUFFICIENT_VALID_FRAMES` | `measurement.burst_min_valid_frames` düşür veya `burst_capture_interval_ms` artır |
| Kamera "can't grab frame" (Windows) | `camera.capture_backend: dshow` |
| Kamera sık kopuyor | `camera` retry/reconnect parametrelerini artır |
| Manuel ölçümde snap çok agresif/pasif | `manual_measure.snap_origin_tolerance_px` |
| Reçete aktifleştirilince ölçüm yanlış çıkıyor | O reçetenin `pixels_per_mm`'i kaydedilirken canlı kalibrasyon yanlış olabilir — reçeteyi silip yeniden kalibre ederek "Farklı Kaydet" yapın |
| Şelale önizlemesi çok yavaş/ağ trafiği yüksek | `pipeline_debug.preview_width_px` / `preview_jpeg_quality` düşürün (asıl ölçüm 4K'da kalır) |

---

## 4. Tamamlama Kontrol Listesi

- [ ] Kalibrasyon (1 TL, foto-tabanlı) doğru sonuç veriyor
- [ ] Burst ölçüm — tekli yuvarlak nesne doğru
- [ ] Burst ölçüm — tekli düz kenarlı nesne doğru
- [ ] Burst ölçüm — rondela (iç+dış çeper) doğru eşleşiyor
- [ ] Çoklu nesne (`object_selection: all`) doğru listeliyor
- [ ] Kenar nesnesi elenme davranışı doğru
- [ ] Vizör akışı CV içermiyor, akıcı; ölçüm sonucu "Kapat"a kadar kalıcı
- [ ] Kamera kopma/toparlanma senaryosu UI'yı çökertmiyor
- [ ] Manuel ölçüm — bilinen mesafe ile doğrulandı
- [ ] Manuel ölçüm — snap davranışı çalışıyor
- [ ] Ayarlar paneli — kaydetme, camera restart, server restart_required
- [ ] Reçete CRUD (Yeni/Farklı Kaydet, Kaydet, Sil) ve `pixels_per_mm`'in reçeteyle birlikte doğru uygulanması
- [ ] Reçete/Pipeline sayfası — şelale önizlemesi debounce ile güncelleniyor, radio-group koşullu alanlar doğru
- [ ] Ölçüm sonucu fotoğrafındaki etiketler çakışmıyor (akıllı yerleşim)
- [ ] Görsel tutarlılık tüm ekranlarda sağlanmış (vizör, kalibrasyon, ayarlar, manuel, reçete/pipeline)
- [ ] Toast bildirimleri sağ üst köşede, "Ölç" butonunu kapatmıyor; reçete aktivasyon mesajı dinamik (isim + referans) (M13)
- [ ] `use_morphology: false` iken morfoloji adımı gerçekten atlanıyor (şelalede kart yok) (M13)
- [ ] Kalibrasyon ekranında "Otomatik Bul" çemberi nesneye pikselsel olarak oturtuyor — açık VE koyu zeminli nesnelerle, farklı Reçeteler aktifken de test edildi (M13/M14)

Her madde geçtikçe `docs/06-TASKS.md`'deki ilgili milestone'u `[~]`'den
kesin `[x]`'e çevirtin (kod yazan AI'ya tek satırlık bir onay promptuyla
yeterli: "M3-M8 gerçek donanımda doğrulandı, TASKS.md'de hepsini [x] yap").
