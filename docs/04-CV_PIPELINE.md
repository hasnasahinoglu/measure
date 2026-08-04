# 04 — Görüntü İşleme Pipeline'ı

## 1. Ön İşleme
1. `cv2.cvtColor` ile gri tonlamaya çevir.
2. (Opsiyonel) `use_clahe=true` ise blur öncesi CLAHE uygula — metal yüzeylerde speküler parlama/gölge kaynaklı sahte boşlukları azaltmak için (`clahe_clip_limit`, `clahe_tile_grid`).
3. `cv2.GaussianBlur` ile gürültü azalt (çekirdek boyutu `gaussian_blur_ksize`).
4. Zemin/nesne kontrastına göre eşikleme: `cv2.adaptiveThreshold` veya `cv2.threshold` + `cv2.THRESH_OTSU`. Alternatif/ek olarak `cv2.Canny`.
5. Morfolojik temizlik: `MORPH_CLOSE` (`morph_close_iterations` kez) ardından `MORPH_OPEN`.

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
4. **Çember değilse (düz kenarlı):**
   - `epsilon = 0.01 * cv2.arcLength(contour, True)` ile `cv2.approxPolyDP(contour, epsilon, True)` uygulanır → köşe noktaları elde edilir.
   - Ardışık köşe çiftleri kenarları oluşturur. Her kenarın uzunluğu hesaplanır; belirli bir minimum uzunluk eşiğinin altındaki kenarlar (gürültü/köşe yuvarlatması kaynaklı) elenir.
   - Yarım-çember + düz kenar gibi karma şekillerde: `approxPolyDP` sonucunda ortaya çıkan **düz** segmentler (yeterince uzun, düşük eğrilikli) kenar olarak işlenir; eğrisel kalan kısımlar (köşe sayısı arttıkça küçük segmentlere bölünen yay) kenar olarak değerlendirilmez, sadece düz kenarlardan ölçüm üretilir (kullanıcı gereksinimi: "düz çizgi ise... karşı noktaya çizgi çekilir").

## 4. Düz Kenardan Karşı Noktaya Dik Çizgi (Ana Ölçüm Algoritması)

Kullanıcı gereksinimi: *"düz çizgi tespit edilirse, orta noktasından karşıya, aynı çeper üzerindeki karşı konturun noktasına dik bir çizgi çekilip mesafe yazılır."*

Algoritma:
1. Tespit edilen düz kenarın iki ucu `P1`, `P2`. Orta nokta: `M = (P1 + P2) / 2`.
2. Kenar yön vektörü: `d = P2 - P1`, normalize et.
3. Kenara **dik** (normal) vektör: `n = (-d.y, d.x)` (iki yönden kontur merkezine (nesnenin ağırlık merkezine) doğru olanı seç — dışarı değil, karşı kenara doğru içeri baksın).
4. `M` noktasından `n` yönünde bir ışın (ray) oluştur, bu ışının **aynı konturla** (dış kenar ölçülüyorsa dış konturla, iç kenar ölçülüyorsa iç konturla) ikinci kesişim noktasını bul:
   - Pratikte: kontur noktaları listesi üzerinde, `M + t*n` (t artan) parametrik ışına en yakın noktayı tara (nearest-point-to-ray taraması) veya `cv2.pointPolygonTest`/manuel doğru-segment kesişim testleriyle konturun kenar segmentleriyle ışının kesiştiği noktayı bul.
5. Bulunan karşı nokta `Q` ile `M` arasındaki piksel mesafesi `|MQ|` hesaplanır.
6. `M`'den `Q`'ya çizilen çizgi, overlay olarak gösterilir; mesafe etiketi çizginin ortasına yakın konumlandırılır.

> Bu, dikdörtgen kenarlar için karşılıklı kenar mesafesini (ör. genişlik/yükseklik), yarım-çember+düz-kenar şekillerde ise düz kenarın karşı taraftaki eğrisel/düz sınıra olan mesafesini verir.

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

**Neden `pixels_per_mm` reçeteye özeldir (tek/global değil):** Endüstriyel kameralarda optik perspektif (paraksiyel) hatası vardır — kalın bir parça (ör. 5 cm) ile ince bir parça (ör. 1 mm) kameraya farklı çalışma mesafesinde durur, dolayısıyla aynı fiziksel büyüklük farklı piksel sayısına karşılık gelir. Bu nedenle `pixels_per_mm`, tek bir global `config.json` değeri olarak tutulmaz; her **Reçete** (`recipes.json` kaydı) kendi `pixels_per_mm` + `reference_object` + `reference_real_diameter_mm` üçlüsünü taşır (§8). Reçete değiştirildiğinde operatörden yeniden kalibrasyon **istenmez** — aktivasyon anında bu üçlü doğrudan canlı `config.json`'a yazılır (`calibration_service.apply_recipe_calibration`).

## 7. Performans Notları
- Vizör akışı (`GET /api/camera/stream`) hiçbir CV işlemi içermez; sadece ham frame'in `cv2.resize` ile düşürülüp JPEG'e sıkıştırılmasıdır — bu nedenle yavaş donanımda bile akıcı çalışır.
- CV pipeline'ı yalnızca burst ölçüm sırasında, kısa bir sürede (N kare) çalışır; sürekli/periyodik bir tetikleyiciye (`pipeline_hz` gibi) ihtiyaç yoktur — bu kavram mimari basitleştirmeyle kaldırılmıştır.
- `approxPolyDP` epsilon oranı (`approx_epsilon_ratio`), `circularity_threshold` ve diğer CV eşikleri gerçek kamera/zemin/ışık koşullarında kalibre edilir; tamamı `config.json` → `cv_pipeline` bölümünde tutulur ve `cv_pipeline.py` tarafından oradan okunur (magic number / hardcode yok — bkz. `AGENTS.md` Konfigürasyon Kuralı).

## 8. Akıllı Etiket Yerleşimi (Overlap-Free Labeling)

`annotate_measurements` (bkz. `app/services/cv_pipeline.py`), ölçüm çizgilerini/çemberlerini çizdikten sonra her ölçüm için sayısal etiketi (`D 42.3mm`, `L 12.6mm`) doğrudan 4K fotoğrafın üzerine, ilgili çizginin/çemberin **yanına** basar (yalnızca yan paneldeki HTML listesine değil). Hershey fontları Türkçe karakterleri (ç, Ø, °) doğru basmadığından fotoğraf-üstü etiketler **ASCII-güvenli** kısaltma kullanır (`D` = çap/diameter, `L` = uzunluk/length, birim `in`/`cm`/`mm`); yan paneldeki HTML listesi Unicode gösterime devam eder.

**Çakışma önleme algoritması** (`plan_label_placements`):
1. Her ölçüm için bir **anchor** noktası belirlenir (çemberde üst kenar, çizgide orta nokta) ve etiket metninin piksel cinsinden bounding-box boyutu `cv2.getTextSize` ile hesaplanır.
2. Ölçümler deterministik sırayla (id'ye göre) işlenir; her biri için anchor etrafında halka halka genişleyen aday konumlar (`_candidate_offsets`) denenir.
3. Her adayın önceden yerleştirilmiş etiket kutularıyla **çakışma alanı** (`_overlap_area`) hesaplanır; çakışması sıfır olan ilk aday seçilir. Hiçbiri tamamen boşsa (çok kalabalık sahne), en az çakışan aday kullanılır — algoritma her zaman sonlanır.
4. Etiket anchor'dan belirli bir eşikten daha uzağa kaydırıldıysa, hangi ölçüme ait olduğunu göstermek için ince bir "leader" çizgisi çizilir.
5. Aynı girdi (aynı ölçüm listesi + aynı görüntü boyutu) her zaman aynı yerleşimi üretir — konumlandırma rastgele değildir, tekrarlanabilirlik test edilebilirliği sağlar.

## 9. Reçete / Pipeline Şelale (Waterfall Debug)

"Reçete / Pipeline" sayfasındaki sağ kolon (§8, `05-UI_SPEC.md`), `build_waterfall` fonksiyonunun ürettiği adım-adım görüntüleri gösterir. Bu fonksiyon, §1 Ön İşleme'nin granüler adım fonksiyonlarını (`to_grayscale`, `apply_clahe`, `apply_blur`, `apply_threshold`, `apply_canny_overlay`, `apply_invert`, `apply_morphology`) ve §2 kontur tespitini **sırayla, birbirinden ayrık adımlar olarak** çalıştırır — gerçek ölçüm (`process_frame_debug`) ile TAM AYNI fonksiyonları kullanır, davranış sapması olmaz.

Her adım için: adım adı (Türkçe, sıra numaralı — ör. `"2. Esikleme - Otsu"`), yürütme süresi (`time_ms`, `time.perf_counter` ile ölçülür) ve o adımın çıktısı (BGR görüntü) kaydedilir. Koşullu adımlar (CLAHE, Canny, ters çevirme) yalnızca ilgili ayar `cfg`'de açıksa listeye eklenir — böylece operatör kapalı bir adımın "boş" karesini görmez. Kontur bulunamazsa istisna FIRLATILMAZ; o ana kadar üretilen adımlar `detected: false` ile döndürülür (operatör tuning sırasında pipeline'ın **nerede** tıkandığını görebilsin).

`POST /api/debug-pipeline` router'ı (`app/routers/pipeline_debug.py`), bu adımların görüntülerini `pipeline_debug.preview_width_px`'e küçültüp `pipeline_debug.preview_jpeg_quality` ile JPEG/base64'e çevirir — ağ trafiğini ve tarayıcıyı korumak için (bkz. `03-API_SPEC.md` §7). Asıl CV işleme her zaman girdi karesinin orijinal (4K) çözünürlüğünde yapılır; sadece dönen önizleme küçültülür, ölçüm doğruluğu debug modunda da bozulmaz.
