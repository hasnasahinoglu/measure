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

## 1. Navbar

- Yükseklik: ~64px, tam genişlik, arka plan `--color-primary`.
- Sol: ayarlar ikonu (dişli veya hamburger, beyaz ikon, tıklanınca sol/üstten açılan dropdown/panel).
- Orta: `"Kumpas"` başlığı, beyaz, ortalanmış, `20-24px`, `600` kalınlık.
- Sağ: (bu sürümde boş bırakılabilir veya durum göstergesi — ör. "Kalibre Edildi ✓" küçük etiket — eklenebilir, zorunlu değil.)

## 2. Ayarlar Paneli (Navbar solundaki ikon ile açılır)

> Not: "Gösterim Modu" (Canlı/Foto) ve foto modu süre/ESC alanları kaldırılmıştır
> — mimari artık tek bir akış: Vizör + "Ölç" ile burst ölçüm (`02-ARCHITECTURE.md`).
> Ölçüm sonucu her zaman kullanıcı "Kapat" deyene kadar ekranda kalır.

Dikey liste / dropdown:
1. **Referans Ayarla** → Kalibrasyon ekranına yönlendirir (bkz. §3).
2. **Ölçü Birimi** → dropdown: `mm | cm | inç`.
3. **Ölçüm (Burst)** → gelişmiş alanlar: kare sayısı (varsayılan `3`), yakalama aralığı (ms), minimum geçerli kare — `config.json` → `measurement`.

Panel dışına tıklanınca veya tekrar ikona tıklanınca kapanır.

## 3. Kalibrasyon Ekranı ("Referans Ayarla")

> Kalibrasyon canlı vizör üzerinden **değil**, yakalanan bir fotoğraf üzerinden yapılır (`02-ARCHITECTURE.md` §1, `04-CV_PIPELINE.md` §6.1).

**Layout:** Ortada, `POST /api/calibration/capture` ile yakalanan **statik fotoğraf** (büyük) — ekran açılışında otomatik çekilir. Üzerinde:
- Referans çemberi (ince mavi çizgi, `--color-primary`) + merkez noktası (küçük dolu daire). Açılışta fotoğrafın merkezinde başlar; konum butonları / ok tuşlarıyla foto içinde taşınabilir (nesne merkezde değilse hizalama için).
- Fotoğraf çekilirken (veya "Yeniden Çek" sırasında) yükleniyor overlay'i (`05-UI_SPEC.md` §6) gösterilir.

**Sağ panel (dikey, görüntünün sağında):**
- En üstte **"Yeniden Çek"** butonu (ikincil buton) — nesne henüz yerleştirilmemişse veya foto bulanıksa yeni bir kare yakalar.
- Çapı büyüt/küçült butonları (+ / −), her tıklamada çember çapı `ui_circle_step_px` adımıyla değişir.
- Konum pedi (▲ ◀ ▶ ▼) ve klavye ok tuşları: çemberi `ui_circle_move_step_px` adımıyla taşır; çember foto dışına çıkmaz.
- Altında: gerçek boyut input kutusu — varsayılan/placeholder olarak açık gri (`--color-gray-placeholder`) renkte **"26,15 mm"** yazılı; kullanıcı odaklanıp kendi değerini girebilir veya olduğu gibi bırakabilir (1 TL kullanılıyorsa).
- Input'un yanında birim dropdown'u (`mm | cm | inç`), varsayılan `mm`.
- En altta **"Kalibrasyonu Onayla"** butonu (birincil mavi buton) — tıklanınca `POST /api/calibration/set` çağrılır (fotoğrafın piksel uzayındaki çap gönderilir).

**Akış:** Operatör kalibrasyon ekranını açar → sistem otomatik bir fotoğraf çeker → operatör 1 TL'yi çemberin olduğu bölgeye koyar (gerekirse "Yeniden Çek") → ok butonlarıyla çemberi 1 TL'nin dış kenarına oturtur → gerekiyorsa gerçek değeri değiştirir → Onayla'ya basar → sistem `pixels_per_mm` hesaplayıp kaydeder → kısa bir başarı bildirimi (toast) gösterilir → ekran otomatik olarak ana (vizör) ekrana döner.

## 4. Ana Ekran — Vizör + "Ölç"

> Mimari: "Canlı Mod / Foto Mod" ayrımı yoktur (`02-ARCHITECTURE.md`). Tek bir sürekli **vizör** akışı vardır; ölçüm sadece "Ölç" butonuyla tetiklenir.

- Tam ekran/geniş alanda **vizör**: sürekli akan, düşük çözünürlüklü MJPEG görüntüsü. Üzerinde hiçbir overlay/çizim yoktur (CV çalışmaz) — sadece nesneyi kadraja yerleştirmek içindir.
- Alt ortada büyük, dolgun, **birincil mavi** (`--color-primary`) yuvarlak buton: **"Ölç"**. Tıklanınca `POST /api/measure` tetiklenir; yakalama sürerken yükleniyor overlay'i ("Ölçülüyor… kareler yakalanıyor") gösterilir.
- Ölçüm tamamlanınca, vizörün **üzerine binen** bir **"Ölçüm Sonucu"** paneli açılır:
  - Solda: annotated 4K fotoğraf (üzerinde backend tarafından çizilmiş çember/çizgiler).
  - Sağda: ölçüm değerlerinin listesi (ör. `Ø 42.3 mm · outer`, `12.6 mm · inner`) ve kare kalitesi özeti (kaç kare kullanıldı, sapma).
  - Panelin altında **"Kapat"** butonu (birincil mavi) — kullanıcı kapatana kadar (veya ESC ile) panel ekranda kalır; otomatik zamanlayıcı yoktur.
- Kalibrasyon yapılmamışsa "Ölç" butonu devre dışı kalmaz ama basıldığında `CALIBRATION_NOT_SET` uyarısı gösterilir; ayrıca ekranda durum ipucu (`status-chip`) ile "Kalibrasyon gerekli — Ayarlar → Referans Ayarla" görünür.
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
