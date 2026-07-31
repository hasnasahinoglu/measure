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

## 6. Foto Modu — Çoklu Frame Ortalama Stratejisi

N = `settings.photo_mode.average_frame_count` (UI) veya yoksa `cv_pipeline.photo_mode_frame_count`.
Frame aralığı: `photo_mode_capture_interval_ms`. Birleştirme: `photo_mode_aggregation` (`median` varsayılan | `mean`).

1. Ardışık N frame, aralıklarla yakalanır; her biri üzerinde §1–4 pipeline'ı çalıştırılır.
2. Geçerli ölçüm sayısı < `photo_mode_min_valid_frames` ise hata (`INSUFFICIENT_VALID_FRAMES`).
3. `photo_mode_outlier_reject_ratio > 0` ise primary metric (çap/uzunluk px) medyanına göre aykırı frame'ler elenir.
4. Kalan frame'lerde her ölçüm `id`'si için mean veya median birleştirilir; `stddev_by_id` response'a eklenir.
5. Overlay için birleşik değere en yakın sonucu üreten temsilci frame seçilir; kullanıcıya bu JPEG gösterilir.

> Piksel bazında görüntü ortalaması bilinçli olarak kullanılmaz (kontur kenarı bulanıklaşması).

## 7. Performans Notları
- Pipeline, her frame'de çalıştırılmak yerine (canlı modda) saniyede sabit bir aralıkla (ör. 5-10 Hz) tetiklenebilir; bu, `camera_service.py`'deki okuma hızından bağımsız, `cv_pipeline.py` çağrı sıklığını sınırlayan bir zamanlayıcıyla yönetilir.
- `approxPolyDP` epsilon oranı (`approx_epsilon_ratio`), `circularity_threshold` ve diğer CV eşikleri gerçek kamera/zemin/ışık koşullarında kalibre edilir; tamamı `config.json` → `cv_pipeline` bölümünde tutulur ve `cv_pipeline.py` tarafından oradan okunur (magic number / hardcode yok — bkz. `AGENTS.md` Konfigürasyon Kuralı).
