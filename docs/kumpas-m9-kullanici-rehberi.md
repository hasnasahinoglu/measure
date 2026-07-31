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
- Diğer her şey (cv_pipeline, photo_mode, manual_measure, calibration) canlı
  okunur, restart gerekmez.

Ayarlar Paneli'nden (M7) de bu alanların çoğunu değiştirebilirsiniz —
elle `config.json` düzenlemek zorunda değilsiniz, panel de aynı dosyaya yazıyor.

---

## 1. Config Alan Referansı

### `server`
| Alan | Ne işe yarar |
|---|---|
| `host`, `port` | Backend'in dinlediği adres |
| `cors_origins` | Frontend'in çalıştığı adres(ler) — buraya eklenmezse tarayıcı konsolunda CORS hatası görürsünüz |

### `camera`
| Alan | Ne işe yarar | Ne zaman değiştirilir |
|---|---|---|
| `device_index` | Kamera index'i (int) veya video dosyası yolu | Yanlış/başka kamera açılıyorsa |
| `capture_backend` | `auto` / `dshow` / `msmf` / `v4l2` | Windows'ta "can't grab frame" hatası → `dshow` deneyin |
| `resolution`, `fps` | Çözünürlük/FPS | Görüntü çok düşük/yüksek kaliteyse, performans sorunuysa |
| `jpeg_quality` | Stream/snapshot JPEG kalitesi | Bant genişliği/kalite dengesi |
| retry/reconnect parametreleri | Kamera koparsa yeniden bağlanma davranışı | Kamera sık kopuyorsa süreleri artırın |

### `calibration`
| Alan | Ne işe yarar |
|---|---|
| `pixels_per_mm` | Piksel→mm dönüşüm katsayısı (1 TL ile hesaplanıyor) |
| referans çap/varsayılan mm değeri | Kalibrasyon ekranındaki varsayılan placeholder |

**Test:** 1 TL'nin gerçek çapı ~23.25 mm. Kalibrasyon sonrası hesaplanan
`pixels_per_mm` ile bir cetvel/başka bilinen ölçüde nesneyi ölçüp tutarlılığı
kontrol edin.

### `cv_pipeline` (M3 + M3-sağlamlaştırma)
| Alan | Ne işe yarar | Sorun → Ayar |
|---|---|---|
| `circularity_threshold` | Bir konturun "çember" mi "düz kenar" mı sayılacağı eşiği | Yuvarlak nesne "line" olarak algılanıyorsa düşürün; düz kenarlı nesne "circle" algılanıyorsa yükseltin |
| `approx_epsilon_ratio` | Poligon yaklaştırma hassasiyeti | Köşeler gereğinden fazla/az algılanıyorsa ayarlayın |
| `min_contour_area` / `max_contour_area` | Çok küçük (gürültü) / çok büyük (arka plan) konturları eleme | Nesne algılanmıyorsa `min` düşürün; arka plan nesne sanılıyorsa `max` girin |
| `min_edge_length_px` | Dik-çizgi algoritmasında minimum kenar uzunluğu | Kısa kenarlar kayboluyorsa düşürün |
| `gaussian_blur_ksize` | Ön işleme bulanıklaştırma | Gürültülü görüntüde artırın |
| `morph_kernel_size`, `morph_close_iterations` | Binary maskedeki boşluk/gürültü temizleme | Nesne içinde sahte delikler varsa `morph_close_iterations` artırın |
| `threshold_method` | `otsu` / `adaptive` | Sabit aydınlatmada `otsu`, değişken aydınlatmada `adaptive` deneyin |
| `adaptive_block_size`, `adaptive_c` | Adaptive threshold parametreleri | `adaptive` seçiliyken ince ayar |
| `use_canny`, `canny_low`, `canny_high` | Kenar tabanlı algılama (alternatif) | Threshold yöntemi işe yaramazsa deneyin |
| `invert_binary` | Zemin/nesne polaritesi | **Nesne hiç algılanmıyorsa ilk denenecek ayar budur** |
| `use_clahe`, `clahe_clip_limit`, `clahe_tile_grid` | Kontrast eşitleme (parlama/gölge) | Metal yüzeyde parlama varsa `true` yapıp deneyin |
| `exclude_border_contours`, `border_margin_px` | Kadraj kenarına değen nesneleri eleme | Kenar nesnesi yanlışlıkla ölçülüyorsa açık tutun |
| `object_selection` | `largest` / `all` | Tek nesne varken `largest`, çoklu nesne saymak için `all` |
| `overlay_smoothing_window` | Canlı ekranda ölçüm titremesini azaltma | Overlay çok titriyorsa artırın (1 = kapalı) |
| `pipeline_hz` | Canlı modda pipeline'ın çalışma hızı | Performans düşükse azaltın |

### `photo_mode` (M5)
| Alan | Ne işe yarar |
|---|---|
| `photo_mode_frame_count` | Kaç frame yakalanıp ortalanacak (default 10) |
| `photo_mode_capture_interval_ms` | Frame'ler arası bekleme (default 50ms) |
| `photo_mode_aggregation` | `mean` / `median` (default median — aykırı değere dayanıklı) |
| `photo_mode_outlier_reject_ratio` | Aykırı frame'leri eleme oranı (0 = kapalı) |
| `photo_mode_min_valid_frames` | Yetersizse `INSUFFICIENT_VALID_FRAMES` (422) hatası döner |

**Not:** UI'daki `settings.photo_mode.average_frame_count` varsa öncelikli,
yoksa `cv_pipeline.photo_mode_frame_count` kullanılıyor — ikisinin de aynı
değeri gösterdiğinden emin olun, karışıklık burada çıkabilir.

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
| mod (canlı/foto) | Aktif ölçüm modu |

---

## 2. Sıralı Test Planı (M2 → M9 birleşik)

### Adım 1 — Kalibrasyon (M2)
1. Kalibrasyon ekranını açın, video responsive mi, çember tam video üzerinde
   ortalanmış mı kontrol edin.
2. 1 TL ile kalibre edin, `pixels_per_mm` config'e yazıldı mı bakın.

### Adım 2 — Foto modu tekli ölçüm (M3 çekirdek + M5)
1. Tek bir **yuvarlak** nesneyi (madeni para, disk) kameraya koyun.
2. `POST /api/measurement/photo` çağırın veya UI'dan "Foto Ölç".
3. `contour_type: "circle"` ve `diameter_value` gerçek değere yakın mı
   (±%2-3 tolerans makul) kontrol edin.
4. `quality` alanındaki `frames_captured/valid/used/rejected` ve `stddev`
   mantıklı mı bakın — stddev çok yüksekse ışık/titreşim sorunu olabilir.
5. Aynısını **düz kenarlı** bir nesneyle tekrarlayın, `contour_type: "line"`
   bekleyin.
6. Elinizde varsa bir **rondela/pul** (iç+dış çeper) ile deneyin,
   `outer_0` / `outer_0_inner_1` gibi eşleşen id'leri kontrol edin.

**Algılama sorunu çıkarsa:** önce `invert_binary`, sonra `use_clahe`,
sonra `circularity_threshold`/`approx_epsilon_ratio` deneyin (yukarıdaki
tablo). Görsel doğrulama için debug endpoint'ini kullanın:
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

### Adım 4 — Canlı mod (M4)
1. Canlı ekranı açın, `WS /ws/measurements` bağlanıyor mu (overlay geliyor mu).
2. Kalibre edilmiş nesneyi hafifçe oynatın, overlay ne kadar titriyor —
   çok titriyorsa `overlay_smoothing_window`'u artırın.
3. Kamerayı geçici olarak sökün/kabloyu çekin: UI çökmeden
   "camera_unavailable" durumunu gösteriyor mu kontrol edin, sonra kamerayı
   takıp otomatik toparlanıyor mu bakın.

### Adım 5 — Manuel ölçüm (M6)
1. Kalibrasyon yokken bu ekrana girin, "Ölç" engellenip uyarı çıkıyor mu
   kontrol edin.
2. Kalibrasyon varken bilinen mesafeli iki nokta (örn. bir cetvelin 5 cm'i)
   işaretleyin, sonucu gerçek değerle karşılaştırın.
3. Snap davranışını test edin: bir konturun köşesine yaklaşınca yapışıyor mu,
   yatay/dikey eksene hizalanıyor mu (yeşil eksen göstergesi).
4. Birkaç çizgi art arda çizin (çoklu ölçüm), Geri Al / Silgi / ESC
   butonlarını deneyin.

### Adım 6 — Ayarlar Paneli (M7)
1. Panelden birkaç `cv_pipeline` eşiğini değiştirip kaydedin, Adım 2'yi
   tekrarlayıp etkisini görün.
2. `camera.device_index`'i değiştirip "camera_restarting" bildirimi
   çıkıyor mu, kamera gerçekten yeniden bağlanıyor mu kontrol edin.
3. `server.port`'u değiştirip `restart_required` bildirimi çıkıyor mu
   kontrol edin (backend'i elle yeniden başlatmanız gerekecek).
4. "Varsayılanlara Sıfırla" butonunu deneyin.

### Adım 7 — Görsel tutarlılık (M8)
1. Tüm ekranlar arasında gezinin (canlı, kalibrasyon, foto, manuel, ayarlar):
   renk paleti, buton stilleri, spacing tutarlı mı.
2. Hata/boş durumları (kamera yok, kalibrasyon yok, WS koptu) her ekranda
   benzer görsel dille mi gösteriliyor.
3. Klavye ile gezinme (ESC ile geri dönüş) her ekranda tutarlı mı.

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
| Metal parlaması ölçümü bozuyor | `cv_pipeline.use_clahe: true` |
| Canlı overlay çok titriyor | `cv_pipeline.overlay_smoothing_window` (artır) |
| Foto modu sonucu tutarsız (yüksek stddev) | `photo_mode_frame_count` artır, `photo_mode_aggregation: median` |
| Kamera "can't grab frame" (Windows) | `camera.capture_backend: dshow` |
| Kamera sık kopuyor | `camera` retry/reconnect parametrelerini artır |
| Manuel ölçümde snap çok agresif/pasif | `manual_measure.snap_origin_tolerance_px` |

---

## 4. Tamamlama Kontrol Listesi

- [ ] Kalibrasyon (1 TL) doğru sonuç veriyor
- [ ] Foto modu — tekli yuvarlak nesne doğru
- [ ] Foto modu — tekli düz kenarlı nesne doğru
- [ ] Foto modu — rondela (iç+dış çeper) doğru eşleşiyor
- [ ] Çoklu nesne (`object_selection: all`) doğru listeliyor
- [ ] Kenar nesnesi elenme davranışı doğru
- [ ] Canlı overlay doğru konumda, titreme kabul edilebilir
- [ ] Kamera kopma/toparlanma senaryosu UI'yı çökertmiyor
- [ ] Manuel ölçüm — bilinen mesafe ile doğrulandı
- [ ] Manuel ölçüm — snap davranışı çalışıyor
- [ ] Ayarlar paneli — kaydetme, camera restart, server restart_required
- [ ] Görsel tutarlılık tüm ekranlarda sağlanmış

Her madde geçtikçe `docs/06-TASKS.md`'deki ilgili milestone'u `[~]`'den
kesin `[x]`'e çevirtin (kod yazan AI'ya tek satırlık bir onay promptuyla
yeterli: "M3-M8 gerçek donanımda doğrulandı, TASKS.md'de hepsini [x] yap").
