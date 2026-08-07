# 04 — Görüntü İşleme Pipeline'ı

## 1. Ön İşleme
1. `cv2.cvtColor` ile gri tonlamaya çevir.
2. (Opsiyonel) `use_clahe=true` ise blur öncesi CLAHE uygula — metal yüzeylerde speküler parlama/gölge kaynaklı sahte boşlukları azaltmak için (`clahe_clip_limit`, `clahe_tile_grid`).
3. `cv2.GaussianBlur` ile gürültü azalt (çekirdek boyutu `gaussian_blur_ksize`).
4. Zemin/nesne kontrastına göre eşikleme: `cv2.adaptiveThreshold` veya `cv2.threshold` + `cv2.THRESH_OTSU`. Alternatif/ek olarak `cv2.Canny`.
5. (Opsiyonel — M13) `use_morphology=true` (varsayılan) ise morfolojik temizlik: `MORPH_CLOSE` (`morph_close_iterations` kez) ardından `MORPH_OPEN`. `use_morphology=false` ise bu adım tamamen atlanır (bypass) ve eşikleme çıktısı doğrudan kontur tespitine (§2) verilir — ince/keskin kenarlı nesnelerde morfolojinin şekli bozduğu durumlarda operatör bu adımı kapatabilir.

## 2. Kontur Tespiti ve Hiyerarşi
- `cv2.findContours(..., cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)` kullanılır. `RETR_CCOMP`, konturları iki seviyeli hiyerarşiye ayırır: dış konturlar ve doğrudan içindeki delikler (iç konturlar) — bu tam olarak "dış çeper / iç çeper" ayrımına karşılık gelir.
- Hiyerarşi dizisinden (`[next, prev, first_child, parent]`), `parent == -1` olan konturlar **dış kontur** adayı, `parent != -1` olanlar o dış konturun **iç kontur**udur.
- Alan eşiği ile gürültü konturları elenir: `min_contour_area` altı yok sayılır; `max_contour_area > 0` ise üstü de yok sayılır (arka planın nesne sanılmasını önlemek için).
- `exclude_border_contours=true` ise görüntü kenarına `border_margin_px` içinde değen dış konturlar elenir (kısmen kadraj dışı nesneler).
- Birden fazla dış kontur: `object_selection = "largest"` (varsayılan, PRD §8 tek nesne) yalnızca en büyüğü alır; `"all"` tüm geçerli dış konturları ölçer (iç konturlar `RETR_CCOMP` parent indeksiyle ilgili dışa bağlanır).

## 3. Şekil Sınıflandırma (Çember mi, Düz Kenarlı mı?)

Her kontur (dış ve iç ayrı ayrı) için:

1. **Dairesellik (circularity) hesapla:**
   `circularity = 4 * π * Area / (Perimeter ** 2)`
   Mükemmel çemberde bu değer `1.0`'a yakındır.
2. **Eşik:** `circularity >= circularity_threshold` → çember olarak sınıflandır. Varsayılan `0.85`; değer `config.json` → `cv_pipeline.circularity_threshold` üzerinden okunur (Konfigürasyon Kuralı — makine/ışık koşullarına göre ayarlanır, koda gömülmez).
3. **Çemberse:** `cv2.minEnclosingCircle(contour)` ile merkez `(cx, cy)` ve yarıçap `r` bulunur; çap = `2r` piksel.

#### 3.1 Çember yarıçapı yöntemi (seçim gerekçesi)
**Seçilen yöntem:** `cv2.minEnclosingCircle` (alan-tabanlı `r = sqrt(A/π)` değil).

**Gerekçe:** Eşikleme sonrası kontur kenarı tırtıklı/eksik olabiliyor; alan-tabanlı yarıçap kontur alanındaki her boşluk/çıkıntıdan etkilenir. Min-enclosing circle, konturu saran en küçük çemberi verdiği için dış çeper ölçümünde daha kararlıdır ve `04-CV_PIPELINE.md` §3 ile uyumludur. Doğrulama için isteğe bağlı `cv2.HoughCircles` çapraz kontrolü ileride eklenebilir.
4. **Çember değilse:** §4'teki `cv2.minAreaRect` tabanlı tek/kesin En-Boy ölçümü uygulanır (çokgen, düz kenar, D-şekli — çember olmayan HER şekil için aynı yol izlenir).

## 4. minAreaRect Tabanlı En/Boy Ölçümü (Ana Ölçüm Algoritması)

> **Tek ve kesin ölçüm kuralı:** Çember olmayan şekillerde ağırlık merkezinden
> (centroid) kenarlara/köşelere giden **ışınsal (radiating) çizgi çekilmez**.
> Şekil başına, kaç köşesi olursa olsun, **tam olarak 2** ölçüm üretilir: En
> (Width) ve Boy (Height). Bu, önceki `approxPolyDP` + "karşı noktaya dik ışın"
> yaklaşımının yerini almıştır — o yaklaşımda kenardaki ufak morfolojik
> çapaklar `approxPolyDP`'yi 5-6 köşeli sahte bir çokgen üretmeye kışkırtıp
> fazladan (3+) ölçüm çizgisine yol açabiliyordu.

Algoritma (`cv_pipeline.measure_min_area_rect`):
1. `cv2.minAreaRect(contour)` ile konturun tamamını (dış kenardaki tüm noktalar dahil, tek bir çapaklı köşeye değil) saran **en küçük döndürülmüş dikdörtgen** bulunur; `cv2.boxPoints` ile 4 köşesi (`p0..p3`) elde edilir. Bu yöntem çapak/gürültüye karşı `approxPolyDP` tabanlı köşe tespitinden çok daha dayanıklıdır.
2. Karşılıklı kenar çiftlerinin **orta noktaları** birleştirilerek iki eksen oluşturulur:
   - Eksen A: `mid(p0,p1) → mid(p2,p3)` (uzunluğu `|p1-p2|`'dir)
   - Eksen B: `mid(p1,p2) → mid(p3,p0)` (uzunluğu `|p0-p1|`'dir)
   Bu iki eksen her zaman birbirine diktir, dikdörtgenin **merkezinden geçer** ve kutunun bir ucundan diğer ucuna **tam** uzanır (boşlukta yarım kalmaz).
3. Her eksen bir ölçüm kaydı üretir (`{id_prefix}_width`, `{id_prefix}_height`); piksel uzunluğu `pixels_per_mm` ile birime çevrilir.
4. Sonuç: dikdörtgen, çokgen, D-şekli (yarım çember + düz kenar) fark etmeksizin, çember-olmayan her kontur için **tam olarak 2** çizgi çizilir/ölçülür.

> Bu, dikdörtgen/çokgen kenarlar için En/Boy'u (genişlik/yükseklik) verir; yarım-çember+düz-kenar (D-şekli) gibi karma şekillerde de aynı minAreaRect kutusu kullanılır — kullanıcı hâlâ nesnenin genel En/Boy ölçüsünü görür, ancak artık merkezden kenarlara giden ekstra çizgiler çizilmez.

## 5. Kalibrasyon Matematiği

```
pixels_per_unit = pixel_diameter / real_diameter_in_unit
```
Örnek (1 TL, mm cinsinden): `real_diameter_mm = 26.15`, ölçülen `pixel_diameter = 412.5` ise:
```
pixels_per_mm = 412.5 / 26.15 = 15.774
```
Ölçüm anında piksel cinsinden bulunan her uzunluk:
```
value_in_mm = length_px / pixels_per_mm
```
Kullanıcı `cm` veya `inç` seçtiyse, `pixels_per_mm` referans alınarak birim dönüşümü yapılır (`1 cm = 10 mm`, `1 inç = 25.4 mm`):
```
value_in_unit = value_in_mm / mm_per_unit[unit]
```

## 6. Burst Ölçüm — Vizör + Çoklu Çekim Medyan Stratejisi

> **Mimari:** "Canlı Mod / Foto Mod" ayrımı kaldırılmıştır (bkz. `02-ARCHITECTURE.md`).
> Canlı akış (vizör) sadece görüntüdür, CV içermez. Ölçüm SADECE kullanıcı
> "Ölç" butonuna bastığında, `POST /api/measure` ile tetiklenen bir **burst
> (çoklu kare) yakalama** işlemidir.

N = `measurement.burst_frame_count` (varsayılan `3`).
Frame aralığı: `measurement.burst_capture_interval_ms`. Minimum geçerli kare: `measurement.burst_min_valid_frames`.

1. **Burst Capture:** Kamera okuma thread'inin buffer'ından art arda N adet **ham/tam çözünürlük** (ör. 4K) kare yakalanır (`camera_service.capture_burst`). Kareler arası küçük bekleme (`burst_capture_interval_ms`), aynı karenin tekrar okunmasını önler.
2. **Bağımsız İşleme:** Yakalanan her kare, §1–4'teki pipeline'dan **birbirinden bağımsız** olarak geçirilir (aynı `cv_pipeline.process_frame` fonksiyonu, N kez ayrı ayrı çağrılır). Nesne bulunamayan kareler (`NoObjectDetectedError`) atlanır.
3. Geçerli (nesne bulunmuş) kare sayısı < `burst_min_valid_frames` ise hata (`INSUFFICIENT_VALID_FRAMES`).
4. **Outlier Rejection (Medyan):** Kalan geçerli karelerde her ölçüm `id`'si için **medyan** alınır (`app/services/burst_measure.py`). Ayrı bir "aykırı değer eleme" adımına gerek yoktur — medyanın istatistiksel özelliği, ışık parlaması/gürültü yüzünden sapan tek bir kareyi otomatik olarak göz ardı eder. `stddev_by_id`, kare başına tutarlılığı göstermek için response'a eklenir (kalite göstergesi, eleme kriteri değil).
5. **Final Çizimi:** Medyan sonuca **en yakın** ölçümü üreten kare "temsilci kare" seçilir; medyan ölçümler bu karenin üzerine çizilir (`cv_pipeline.annotate_measurements`) ve tek bir 4K JPEG olarak `photo_base64` alanında döndürülür (`POST /api/measure`, bkz. `03-API_SPEC.md` §4).

> Piksel bazında görüntü ortalaması bilinçli olarak kullanılmaz (kontur kenarı bulanıklaşması); medyan, **ölçüm sonuçları** üzerinde alınır, görüntüler üzerinde değil.

### 6.1 Kalibrasyon da aynı mantığı izler

`pixels_per_mm`, canlı vizör üzerinden **değil**, `POST /api/calibration/capture` ile alınan tek bir ham/tam çözünürlük fotoğraf üzerinde hesaplanır (bkz. §5). Böylece kalibrasyon oranı, burst ölçümün çalıştığı çözünürlük uzayıyla birebir tutarlıdır; vizör düşük çözünürlüklü olduğu için doğrudan ondan kalibrasyon yapılması ölçüm hatasına yol açar.

**Otomatik Bul (M13, M14'te düzeltildi):** Referans çemberini nesneye elle oturtma zahmetini azaltmak için `POST /api/calibration/auto-fit` çağrılır. **M14 öncesi** bu endpoint §1-2'nin aktif Reçete'ye bağlı standart fonksiyonlarını (`_pipeline_config`, `preprocess`, `find_objects`) yeniden kullanıyordu — ancak bu, kalibrasyon referans nesnesinin aktif reçetenin ölçtüğü nesneden görsel olarak çok farklı olabileceği gerçeğini göz ardı ediyordu (`invert_binary`/`threshold_method`/`min_contour_area` gibi ayarlar bambaşka bir nesne için kalibre edilmiş olabilir, hatta `RETR_CCOMP` iç/dış kontur ayrımı yüzünden nesne "iç kontur" (delik) sayılıp hiç seçilemeyebiliyordu). **M14** ile `_largest_enclosing_circle_otsu` adında, reçeteden bağımsız, sabit bir fonksiyona geçirildi:

1. Gri tonlama (`to_grayscale`).
2. Sabit `cv2.GaussianBlur((5,5))` — sensör gürültüsünü azaltmak için (reçetenin `gaussian_blur_ksize`'ından bağımsız, her zaman aynı).
3. Sabit **Otsu** eşikleme (`cv2.THRESH_BINARY + cv2.THRESH_OTSU`) — reçetenin `threshold_method`/`invert_binary` ayarından bağımsız, ışığa göre kendi kendine ayarlanır.
4. **Otomatik polarite düzeltmesi:** Otsu çıktısında beyaz piksel sayısı karenin yarısından fazlaysa (`cv2.countNonZero(binary) > binary.size // 2`) maske `cv2.bitwise_not` ile ters çevrilir — kalibrasyon fotoğrafında referans nesnenin kareyi her zaman AZINLIKTA kapladığı varsayılır (tipik kurulum); bu, nesnenin zeminden açık ya da koyu olmasından bağımsız doğru tarafı seçer.
5. `cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)` — sadece en dış konturlar; `RETR_CCOMP` iç/dış ayrımı yoktur, bu yüzden nesne yanlışlıkla "iç kontur" sayılıp elenemez.
6. Alanca (`cv2.contourArea`) en büyük kontur seçilir; `min_contour_area`/`max_contour_area`/`border_margin_px` gibi reçeteye özel filtreler UYGULANMAZ.
7. `cv2.minEnclosingCircle` ile piksel `{cx, cy, r}` + analiz edilen karenin `{raw_width, raw_height}` döner; herhangi bir mm dönüşümü yapılmaz (bu adım kalibrasyon oranından bağımsızdır, sadece piksel-uzayında bir "ilk tahmin"dir).

Frontend bu değerleri, NATURAL (ham) piksel uzayında DEĞİŞTİRMEDEN kalibrasyon çemberinin state'ine yazar (`circleCenterX/Y`, `circleDiameterPx`); ekrana ölçekleme sadece çizim anında `getOverlayScaleX/Y` ile yapılır — `auto-fit` yanıtını AYRICA `displayWidth/rawWidth` ile çarpmak çift ölçeklemeye yol açacağından yapılmaz (`05-UI_SPEC.md` §3). Nesne bulunamazsa istek sessizce başarısız olur, operatör her zaman elle ayarlayabilir.

**Neden `pixels_per_mm` reçeteye özeldir (tek/global değil):** Endüstriyel kameralarda optik perspektif (paraksiyel) hatası vardır — kalın bir parça (ör. 5 cm) ile ince bir parça (ör. 1 mm) kameraya farklı çalışma mesafesinde durur, dolayısıyla aynı fiziksel büyüklük farklı piksel sayısına karşılık gelir. Bu nedenle `pixels_per_mm`, tek bir global `config.json` değeri olarak tutulmaz; her **Reçete** (`recipes.json` kaydı) kendi `pixels_per_mm` + `reference_object` + `reference_real_diameter_mm` üçlüsünü taşır (§8). Reçete değiştirildiğinde operatörden yeniden kalibrasyon **istenmez** — aktivasyon anında bu üçlü doğrudan canlı `config.json`'a yazılır (`calibration_service.apply_recipe_calibration`).

## 7. Performans Notları
- Vizör akışı (`GET /api/camera/stream`) hiçbir CV işlemi içermez; sadece ham frame'in `cv2.resize` ile düşürülüp JPEG'e sıkıştırılmasıdır — bu nedenle yavaş donanımda bile akıcı çalışır.
- CV pipeline'ı yalnızca burst ölçüm sırasında, kısa bir sürede (N kare) çalışır; sürekli/periyodik bir tetikleyiciye (`pipeline_hz` gibi) ihtiyaç yoktur — bu kavram mimari basitleştirmeyle kaldırılmıştır.
- `circularity_threshold` ve diğer CV eşikleri gerçek kamera/zemin/ışık koşullarında kalibre edilir; tamamı `config.json` → `cv_pipeline` bölümünde tutulur ve `cv_pipeline.py` tarafından oradan okunur (magic number / hardcode yok — bkz. `AGENTS.md` Konfigürasyon Kuralı). §4'teki minAreaRect ölçümü `approxPolyDP` kullanmadığından `approx_epsilon_ratio` / `min_edge_length_px` ayarları kaldırılmıştır.

## 8. Akıllı Etiket Yerleşimi (Overlap-Free Labeling) ve 4K Dinamik Ölçekleme

`annotate_measurements` (bkz. `app/services/cv_pipeline.py`), ölçüm çizgilerini/çemberlerini çizdikten sonra her ölçüm için sayısal etiketi (`D 42.3mm`, `L 12.6mm`) doğrudan 4K fotoğrafın üzerine, ilgili çizginin/çemberin **yanına** basar (yalnızca yan paneldeki HTML listesine değil). Hershey fontları Türkçe karakterleri (ç, Ø, °) doğru basmadığından fotoğraf-üstü etiketler **ASCII-güvenli** kısaltma kullanır (`D` = çap/diameter, `L` = uzunluk/length, birim `in`/`cm`/`mm`); yan paneldeki HTML listesi Unicode gösterime devam eder.

**Dinamik font/çizgi ölçeği (`_label_style`):** Font boyutu, kalınlık, etiket dolgusu (padding) ve çizim çizgisi kalınlığı **hardcode değildir** — görüntü yüksekliğine (`frame.shape[0]`) göre dinamik hesaplanan bir çarpana (`scale = max(1.0, height / 1000.0)`) bağlıdır. 1080p/altı görüntülerde eski sabit davranışla aynı sonucu üretir (`scale == 1.0`); 4K (2160px) gibi yüksek çözünürlüklü burst-ölçüm fotoğraflarında tüm görsel öğeler orantılı büyür, böylece yazılar ve ölçüm çizgileri 4K çıktıda da net okunur kalır.

**Çakışma önleme algoritması** (`plan_label_placements`):
1. Her ölçüm için bir **anchor** noktası belirlenir (çemberde üst kenar, çizgide orta nokta) ve etiket metninin piksel cinsinden bounding-box boyutu `cv2.getTextSize` ile hesaplanır.
2. Ölçümler deterministik sırayla (id'ye göre) işlenir; her biri için anchor etrafında halka halka genişleyen aday konumlar (`_candidate_offsets`) denenir.
3. Her adayın önceden yerleştirilmiş etiket kutularıyla **çakışma alanı** (`_overlap_area`) hesaplanır; çakışması sıfır olan ilk aday seçilir. Hiçbiri tamamen boşsa (çok kalabalık sahne), en az çakışan aday kullanılır — algoritma her zaman sonlanır.
4. Etiket anchor'dan belirli bir eşikten daha uzağa kaydırıldıysa, hangi ölçüme ait olduğunu göstermek için ince bir "leader" çizgisi çizilir.
5. Aynı girdi (aynı ölçüm listesi + aynı görüntü boyutu) her zaman aynı yerleşimi üretir — konumlandırma rastgele değildir, tekrarlanabilirlik test edilebilirliği sağlar.

## 9. Reçete / Pipeline Şelale (Waterfall Debug)

"Reçete / Pipeline" sayfasındaki sağ kolon (§8, `05-UI_SPEC.md`), `build_waterfall` fonksiyonunun ürettiği adım-adım görüntüleri gösterir. Bu fonksiyon, §1 Ön İşleme'nin granüler adım fonksiyonlarını (`to_grayscale`, `apply_clahe`, `apply_blur`, `apply_threshold`, `apply_canny_overlay`, `apply_invert`, `apply_morphology`) ve §2 kontur tespitini **sırayla, birbirinden ayrık adımlar olarak** çalıştırır — gerçek ölçüm (`process_frame_debug`) ile TAM AYNI fonksiyonları kullanır, davranış sapması olmaz.

Her adım için: adım adı (Türkçe, sıra numaralı — ör. `"2. Esikleme - Otsu"`), yürütme süresi (`time_ms`, `time.perf_counter` ile ölçülür) ve o adımın çıktısı (BGR görüntü) kaydedilir. Koşullu adımlar (CLAHE, Canny, ters çevirme, **Morfoloji** — M13: `use_morphology=false` ise `"3. Morfoloji - Close/Open"` adımları hiç üretilmez) yalnızca ilgili ayar `cfg`'de açıksa listeye eklenir — böylece operatör kapalı bir adımın "boş" karesini görmez. Kontur bulunamazsa istisna FIRLATILMAZ; o ana kadar üretilen adımlar `detected: false` ile döndürülür (operatör tuning sırasında pipeline'ın **nerede** tıkandığını görebilsin).

`POST /api/debug-pipeline` router'ı (`app/routers/pipeline_debug.py`), bu adımların görüntülerini `pipeline_debug.preview_width_px`'e küçültüp `pipeline_debug.preview_jpeg_quality` ile JPEG/base64'e çevirir — ağ trafiğini ve tarayıcıyı korumak için (bkz. `03-API_SPEC.md` §7). Asıl CV işleme her zaman girdi karesinin orijinal (4K) çözünürlüğünde yapılır; sadece dönen önizleme küçültülür, ölçüm doğruluğu debug modunda da bozulmaz.
