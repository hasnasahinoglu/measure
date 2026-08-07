# 05 — Arayüz Spesifikasyonu (UI/UX)

## 0. Renk Paleti ve Tipografi

| Token | Değer | Kullanım |
|---|---|---|
| `--color-primary` | `#0B4F9E` | Navbar arka planı, birincil butonlar, ölçüm çizgileri |
| `--color-primary-hover` | `#1565C0` | Hover durumları |
| `--color-white` | `#FFFFFF` | Zemin, buton varsayılan hali, navbar başlık yazısı |
| `--color-gray-placeholder` | `#9AA5B1` | Input placeholder / varsayılan değer metni (ör. "26,15 mm") |
| `--color-border` | `#D7DEE7` | İnce ayraçlar, input kenarlıkları |
| `--color-danger` | `#C0392B` | Silme/geri alma ikon vurgusu (isteğe bağlı) |

Font: `Inter`, yedek `Segoe UI, system-ui, sans-serif`. Başlıklar `600` kalınlık, gövde metin `400-500`.

## 1. Navbar — Operatör (HMI) Sürümü (M11)

- Yükseklik: ~64px, tam genişlik, arka plan `--color-primary`.
- Sol: `☰` ayarlar ikonu (beyaz, tıklanınca sağdan/üstten açılan sadeleştirilmiş **Ayarlar** paneli, §2).
- Orta: `"Kumpas"` başlığı, beyaz, ortalanmış, `20-24px`, `600` kalınlık.
- Sağ: **sayfa gezinme butonları** (`Kalibrasyon`, `Reçete / Pipeline`) + belirgin bir **Aktif Cisim/Reçete** dropdown'ı ve yanında CRUD butonları:
  - `Kalibrasyon` → Kalibrasyon sayfasını açar (§3) — artık Ayarlar panelinin bir alt maddesi DEĞİL, tamamen bağımsız bir sayfa.
  - `Reçete / Pipeline` → Reçete/Pipeline sayfasını açar (§3b) — geniş ekran, split-screen.
  - **Reçete dropdown'u** (`— Reçete Seçilmedi —` varsayılan): seçim değiştiğinde `POST /api/recipes/{name}/activate` çağrılır; dönen `cv_pipeline`/kalibrasyon **tüm** açık formlara sayfa yenilenmeden anında uygulanır. Başarılı aktivasyonda bir toast bildirimi (§1b) gösterilir: **`Reçete etkinleştirildi: [Reçete İsmi] (Referans: [Referans Objesi İsmi])`** — reçetenin `reference_object` alanı boş/null ise parantez içi kısım hiç gösterilmez, sadece `Reçete etkinleştirildi: [Reçete İsmi]` yazılır (M13).
  - **`Yeni / Farklı Kaydet`**: isim soran bir modal açar (§3c); o anki canlı `cv_pipeline` + `pixels_per_mm` bu isimle kaydedilir.
  - **`Kaydet`**: aktif reçeteyi o anki canlı ayarlarla üzerine yazar (aktif reçete yoksa devre dışı).
  - **`Sil`**: aktif reçeteyi siler (aktif reçete yoksa devre dışı); canlı ayarlar değişmez.

## 1b. Toast Bildirimleri (M13)

Tüm geçici bildirimler (`showToast`, ör. "Reçete etkinleştirildi…", "Kalibrasyon kaydedildi.", hata mesajları) ekranın **sağ üst köşesinde**, navbar'ın hemen altında (`top: navbar-yüksekliği + 12px`, `right: 16px`) sabit konumda görünür. Önceki sürümde ekranın alt-orta kısmındaydı ve alt-orta sabit **"Ölç"** butonuyla görsel olarak çakışıyordu; bu konum operatörün birincil eylem butonunu her zaman görünür/erişilebilir tutar. Bildirim ~2.5 saniye sonra otomatik kaybolur (kalıcı sistem uyarıları için bkz. `app-banner`, ayrı bir bileşendir).

## 2. Ayarlar Paneli (☰ ile açılır) — Sadeleştirilmiş (M11)

> **Kaldırılanlar (M11):** "Referans Ayarla" (artık bağımsız Kalibrasyon sayfası, §3), donanım ayarları
> (`device_index`, `capture_backend`), sunucu ayarları (`host`/`port`/CORS) ve manuel ölçüm hassasiyet
> alanları (`manual_measure.*`). Bunlar COLD restart gerektirir veya operatörü karıştırır; sadece
> `backend/config.json` içinde kalır (Konfigürasyon Kuralı'na aykırı değil — hâlâ config'ten okunur,
> sadece HMI düzenleme arayüzü sunmaz). CV Pipeline ayarları Reçete/Pipeline sayfasına taşınmıştır (§3b).
>
> Not: "Gösterim Modu" (Canlı/Foto) ve foto modu süre/ESC alanları da kaldırılmıştır
> — mimari artık tek bir akış: Vizör + "Ölç" ile burst ölçüm (`02-ARCHITECTURE.md`).
> Ölçüm sonucu her zaman kullanıcı "Kapat" deyene kadar ekranda kalır.

Kalan üç bölüm (`<details>` ile açılır/kapanır kartlar):
1. **Genel** → Ölçü Birimi dropdown: `mm | cm | inç`.
2. **Kamera Kalitesi** → Yakalama (burst/kalibrasyon, ham/4K) genişlik/yükseklik/FPS/JPEG kalitesi; Vizör (düşük çözünürlük, sadece görüntü) genişlik/yükseklik/FPS/JPEG kalitesi. Not: kamera alanları kaydedilince servis arka planda yeniden bağlanır.
3. **Ölçüm (Burst)** → kare sayısı (varsayılan `3`), yakalama aralığı (ms), minimum geçerli kare — `config.json` → `measurement`.

Panelin altında bir bilgi notu, donanım/sunucu ayarlarının ve CV pipeline'ın nereye taşındığını hatırlatır. Panel dışına tıklanınca veya tekrar ☰ ikonuna tıklanınca kapanır.

## 3. Kalibrasyon Sayfası — Bağımsız Sekme (M11)

> Kalibrasyon canlı vizör üzerinden **değil**, yakalanan bir fotoğraf üzerinden yapılır (`02-ARCHITECTURE.md` §1, `04-CV_PIPELINE.md` §6.1). Navbar'daki **`Kalibrasyon`** butonuyla açılır — Ayarlar panelinin bir parçası değildir.

**Layout:** Solda, `POST /api/calibration/capture` ile yakalanan **statik fotoğraf** (büyük) — ekran açılışında otomatik çekilir. Üzerinde:
- Referans çemberi (ince mavi çizgi, `--color-primary`) + merkez noktası (küçük dolu daire). Açılışta fotoğrafın merkezinde başlar; konum pedi / klavye ok tuşlarıyla foto içinde taşınabilir (nesne merkezde değilse hizalama için).
- Fotoğraf çekilirken (veya "Yeniden Çek" sırasında) yükleniyor overlay'i (§6) gösterilir.
- **Otomatik Bul (M13, M14'te sağlamlaştırıldı):** Fotoğraf yüklendiği/değiştiği anda frontend arka planda `POST /api/calibration/auto-fit`'i çağırır (`03-API_SPEC.md` §2, `04-CV_PIPELINE.md` §6.1 — sabit Otsu + otomatik polarite düzeltmesi, aktif Reçete ayarlarından bağımsız); dönen `cx`/`cy`/`r` değerleri **değiştirilmeden** (NATURAL/ham piksel uzayında) çemberin state'ine yazılır, `raw_width`/`raw_height` ise clamp/kırpma için kullanılır (`img.naturalWidth`'in henüz decode olmamış olma riskine karşı) — operatör elle konumlandırmaya **başlamadan önce** çember genellikle zaten nesnenin dış çeperine oturmuş olur. Nesne henüz yerleştirilmemişse veya algılanamazsa istek sessizce yoksayılır (konsola uyarı düşer, kullanıcıya hata gösterilmez); operatör konum pedi/klavye ile her zaman elle ince ayar yapabilir — bu bir kolaylıktır, zorunlu adım değildir.

**Sağ panel (dikey, görüntünün sağında):**
- En üstte **"Yeniden Çek"** butonu (ikincil buton) — nesne henüz yerleştirilmemişse veya foto bulanıksa yeni bir kare yakalar.
- **"Referans Nesne İsmi"** metin input'u (ör. `1 TL`, `M8 Somun`) — operatör serbestçe kendi referans nesnesinin adını yazar; kod içinde hardcode bir isim (eski "1 TL" varsayımı) YOKTUR, sadece placeholder/varsayılan olarak önerilir.
- **"Daire Çapı (px)"**: `−` / `+` butonları **VE** doğrudan sayısal input (`inputmode="numeric"`) — operatör her tıklamak zorunda kalmadan klavyeden değeri yazabilir. `−`/`+` her tıklamada `ui_circle_step_px` adımıyla değiştirir.
- **"Konum" pedi** (▲ ◀ ▶ ▼) — **basılı tutulunca (mouse/touch `pointerdown`) sürekli hareket eder** (`ui_circle_move_step_px` adımıyla, tekrarlı `setInterval`); tek tıklama da tek adım hareket ettirir. Klavye ok tuşları da desteklenir. Çember foto dışına çıkmaz.
- Altında: gerçek boyut input kutusu — varsayılan/placeholder olarak açık gri (`--color-gray-placeholder`) renkte **"26,15 mm"** yazılı; kullanıcı odaklanıp kendi değerini girebilir veya olduğu gibi bırakabilir.
- Input'un yanında birim dropdown'u (`mm | cm | inç`), varsayılan `mm`.
- En altta **"Kalibrasyonu Onayla"** butonu (birincil mavi buton) — tıklanınca `POST /api/calibration/set` çağrılır (fotoğrafın piksel uzayındaki çap + referans nesne ismi gönderilir); ardından **"İptal"** ile sayfa kapatılabilir.

**Akış:** Operatör Kalibrasyon sayfasını açar → sistem otomatik bir fotoğraf çeker → operatör referans nesnesinin adını yazar ve nesneyi çemberin olduğu bölgeye koyar (gerekirse "Yeniden Çek") → konum pedi ile (basılı tutarak) çemberi nesnenin dış kenarına oturtur, çapı sayısal olarak ince ayarlar → gerekiyorsa gerçek değeri değiştirir → Onayla'ya basar → sistem `pixels_per_mm` hesaplayıp `config.json`'a kaydeder → kısa bir başarı bildirimi (toast) gösterilir → ekran otomatik olarak ana (vizör) ekrana döner.

> **Not — Reçete ile ilişki:** Bu sayfada onaylanan kalibrasyon sadece **canlı** `config.json`'ı günceller. Bunun bir Reçeteye kalıcı olarak yansıması için operatörün navbar'dan `Kaydet (Üzerine Yaz)` veya `Yeni / Farklı Kaydet` demesi gerekir (§1, `02-ARCHITECTURE.md` §8).

## 3b. Reçete / Pipeline Sayfası — Split-Screen + Şelale (M11)

> Navbar'daki **`Reçete / Pipeline`** butonuyla açılır; geniş ekran, iki kolonlu bağımsız bir sayfadır. `Ayarlar → Gelişmiş CV Pipeline` artık YOKTUR — bu ayarların tek yeri burasıdır.

**Sol kolon (~%30-40 genişlik, kaydırılabilir):**
- Başlıkta aktif reçete adı (`Aktif: Büyük Disk` / `— (kaydedilmemiş) —`) ve `Yeni Test Karesi Çek` / `Canlı Ekrana Dön` butonları.
- CV Pipeline formu, **işlem sırasına göre** dört `<details>` kartı halinde yukarıdan aşağıya dizilir:
  1. **Ön İşleme** — CLAHE aç/kapa (açıksa `clahe_clip_limit`/`clahe_tile_grid` görünür), `gaussian_blur_ksize`.
  2. **Eşikleme (Threshold)** — **radio-button grubu** "Eşikleme Tipi (birbirini dışlar)": `Otsu` | `Adaptive`; seçime göre sadece ilgili alanlar (`adaptive_block_size`/`adaptive_c`) görünür. Ardından Canny aç/kapa (açıksa `canny_low`/`canny_high`), ters çevirme checkbox'ı.
  3. **Morfoloji** — `use_morphology` (aç/kapa checkbox, M13); açıksa `morph_kernel_size`, `morph_close_iterations` görünür. Kapatıldığında bu iki alan gizlenir VE şelale önizlemesi morfolojisiz (Close/Open adımları atlanmış) hâli gösterir — bazı ince/keskin kenarlı nesnelerde morfolojinin şekli bozmadığından emin olmak için kapatılabilir.
  4. **Kontur Tespiti** — `circularity_threshold`, `min_contour_area`, `max_contour_area`, kenar hariç tutma (açıksa `border_margin_px`), `object_selection` (`largest`/`all`). (`approx_epsilon_ratio`/`min_edge_length_px` kaldırıldı — çember olmayan şekiller artık `approxPolyDP` değil, çapağa dayanıklı `cv2.minAreaRect` ile ölçülür; bkz. `04-CV_PIPELINE.md` §4.)
- Bu sıralama, `04-CV_PIPELINE.md` §1-2'deki gerçek işlem akışıyla birebir eşleşir — operatör "önce ne, sonra ne" mantığını görsel olarak takip eder.
- Bir alan değiştiğinde (debounce ile) sağdaki şelale otomatik yeniden hesaplanır; formda **"Kaydet"**/"Kaydet" butonu YOKTUR — kaydetme her zaman navbar'daki Reçete CRUD butonlarıyla yapılır (§1).

**Sağ kolon (~%60-70 genişlik, bağımsız kaydırılabilir):**
- **"Şelale (Waterfall) Önizleme"** başlığı + durum metni (`waterfall-status`: "Hesaplanıyor…" / "Nesne bulunamadı" / hata).
- Alt alta dizilmiş kartlar (`waterfall-stack`): her kart bir pipeline adımının görüntüsü + adım adı (ör. `"2. Eşikleme - Otsu"`) + süresi (`X.X ms`). Operatör aşağı kaydırarak Ön İşleme'den Ölçüm Sonucu'na kadar tüm adımların görsel etkisini ve hangi adımın sistemi yavaşlattığını (`time_ms`) görebilir.
- Görüntüler backend'de küçültülüp (`pipeline_debug.preview_width_px`) JPEG'e sıkıştırılmıştır — tarayıcı/ağ yükü sınırlıdır (`03-API_SPEC.md` §7).

## 3c. Reçete Kaydet Modalı ("Yeni / Farklı Kaydet")

- Navbar'daki `Yeni / Farklı Kaydet` butonuna basılınca ortada bir modal açılır: **"Reçete Adı"** metin input'u + bir bilgi notu ("Anlık CV Pipeline ayarları ve `pixels_per_mm` (`X.XX`) bu reçeteye kaydedilecek").
- **"Kaydet"** (birincil) → `POST /api/recipes`; aynı isim varsa satır içi hata (`field-error`) gösterilir, modal açık kalır. **"İptal"** (ikincil) → modal kapanır, hiçbir şey kaydedilmez.

## 4. Ana Ekran — Vizör + "Ölç"

> Mimari: "Canlı Mod / Foto Mod" ayrımı yoktur (`02-ARCHITECTURE.md`). Tek bir sürekli **vizör** akışı vardır; ölçüm sadece "Ölç" butonuyla tetiklenir.

- Tam ekran/geniş alanda **vizör**: sürekli akan, düşük çözünürlüklü MJPEG görüntüsü. Üzerinde hiçbir overlay/çizim yoktur (CV çalışmaz) — sadece nesneyi kadraja yerleştirmek içindir.
- Alt ortada büyük, dolgun, **birincil mavi** (`--color-primary`) yuvarlak buton: **"Ölç"**. Tıklanınca `POST /api/measure` tetiklenir; yakalama sürerken yükleniyor overlay'i ("Ölçülüyor… kareler yakalanıyor") gösterilir.
- Ölçüm tamamlanınca, vizörün **üzerine binen** bir **"Ölçüm Sonucu"** paneli açılır:
  - Solda: annotated 4K fotoğraf. Ölçüm çizgileri/çemberleri **VE** sayısal etiketler (ör. `D 42.3mm`, `L 12.6mm`) doğrudan fotoğrafın üzerine, ilgili çizginin/çemberin yanına çizilmiştir (akıllı, çakışmasız yerleşim — `04-CV_PIPELINE.md` §8). Fotoğraf-üstü etiketler ASCII-güvenli kısaltma kullanır (`D`=çap, `L`=uzunluk, birim `mm`/`cm`/`in`); Türkçe karakter/simge (Ø, °, ç) içermez.
  - Sağda: ölçüm değerlerinin **tam** (Unicode) listesi (ör. `Ø 42.3 mm · outer`, `12.6 mm · inner`) ve kare kalitesi özeti (kaç kare kullanıldı, sapma).
  - Panelin altında **"Kapat"** butonu (birincil mavi) — kullanıcı kapatana kadar (veya ESC ile) panel ekranda kalır; otomatik zamanlayıcı yoktur.
- Kalibrasyon yapılmamışsa "Ölç" butonu devre dışı kalmaz ama basıldığında `CALIBRATION_NOT_SET` uyarısı gösterilir; ayrıca ekranda durum ipucu (`status-chip`) ile "Kalibrasyon gerekli — Kalibrasyon sekmesini kullanın" görünür (navbar'daki bağımsız `Kalibrasyon` sayfasına yönlendirme, §3).
- Sağ altta sabit, yuvarlak köşeli, varsayılan **beyaz** zeminli, üzerine gelince (`hover`) **`--color-primary`** mavisine dönen buton: **"Ölçüm Yap"** (manuel iki nokta ölçümü, §5). (Metin rengi de hover'da beyaza döner.)

## 5. Manuel Ölçüm Ekranı ("Ölçüm Yap")

- "Ölçüm Yap" butonuna basılınca açılır; arka planda o anki foto (`GET /api/camera/snapshot`, ham/tam çözünürlük) sabitlenir. Eğer son bir "Ölç" (burst) sonucu varsa, o ölçümün konturları hafif/soluk renkte referans olarak gösterilir (opsiyonel, sadece ipucu amaçlı — canlı/sürekli tespit yoktur).
- Operatör görüntü üzerinde tıklayarak birinci noktayı, sonra ikinci noktayı seçer → aralarına çizgi çizilir, ortasına mesafe etiketi eklenir (`POST /api/measurement/manual` ile gerçek değer hesaplanır).
- Birden fazla çizgi çekilebilir (her çizgi kendi id'siyle canvas üzerinde tutulur).

**Sağ panel:**
- **"Geri Al"** butonu: son eklenen çizgiyi kaldırır (undo stack, çoklu geri alma).
- **Silgi ikonu**: aktifleştirilince, kullanıcı bir çizgiye tıklayarak o çizgiyi siler (hover'da silinecek çizgi kırmızımsı vurgulanabilir).

**Snap Davranışı:**
- İkinci nokta sürüklenirken/seçilirken:
  - Nokta, orijin (referans merkez veya son "Ölç" sonucundaki kontur merkezi, yoksa foto merkezi) noktasına belirli bir piksel toleransı (ör. 10px ekran pikseli) içine girerse, noktayı orijine "yapıştır" ve görsel olarak ince bir kılavuz çizgisi/renk vurgusu göster.
  - Çizilmekte olan çizginin açısı yataya veya dikeye yakınsa (ör. ±3° tolerans), çizgiyi tam `0°`/`90°`'ye hizala; hizalandığında çizgi rengi kısa süreliğine değişerek (ör. yeşilimsi) geri bildirim versin.
- **ESC tuşu**: manuel ölçüm ekranından çıkar, ana (vizör) ekranına geri döner; bu ekrandaki çizimler kaydedilmediği için kaybolur (ölçüm geçmişi tutulmuyor — PRD kararı).

## 6. Bileşen Durumları (özet)

| Bileşen | Boş/Varsayılan | Aktif/Dolu | Hata |
|---|---|---|---|
| Kalibrasyon input | Açık gri "26,15 mm" | Kullanıcı değeri, normal renk | Kırmızı kenarlık + kısa hata metni (ör. sayısal olmayan giriş) |
| "Ölç" butonu / vizör | Vizör akıyor, overlay yok | Yükleniyor overlay'i ("Ölçülüyor…") → Ölçüm Sonucu paneli | `CALIBRATION_NOT_SET`/`NO_OBJECT_DETECTED`/`CAMERA_NOT_AVAILABLE` → toast + durum ipucu |
| Ölçüm Yap butonu | Beyaz zemin, mavi kenarlık/metin | Hover: mavi zemin, beyaz metin | — |
| Navbar Reçete dropdown'u | `— Reçete Seçilmedi —`, `Kaydet`/`Sil` disabled | Reçete seçili, `Kaydet`/`Sil` aktif, tüm formlar güncel | Aktivasyon hatası → toast (`RECIPE_NOT_FOUND` beklenmez, dropdown zaten mevcut listeden gelir) |
| Reçete kaydet modalı | Boş isim input'u | Geçerli isim, "Kaydet" aktif | Aynı isim varsa satır içi hata, modal açık kalır (`RECIPE_ALREADY_EXISTS`) |
| Konum pedi (▲◀▶▼) | Statik, tıklanabilir | Basılı tutulunca sürekli hareket (`setInterval`) | Çember foto sınırına ulaşınca hareket sınırlanır (hata göstermez) |
| Şelale kartı (`waterfall-stack`) | "Hesaplanıyor…" durum metni | Adım görüntüsü + `time_ms` | Kontur yok → o ana kadarki adımlar + "Nesne bulunamadı" durum metni |
