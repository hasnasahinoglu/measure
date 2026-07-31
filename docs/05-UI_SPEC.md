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

Dikey liste / dropdown:
1. **Referans Ayarla** → Kalibrasyon ekranına yönlendirir (bkz. §3).
2. **Ölçü Birimi** → dropdown: `mm | cm | inç`.
3. **Gösterim Modu** → radio/segment: `Canlı | Foto`.
4. Eğer `Foto` seçiliyse, aşağıda ek alanlar açılır:
   - **Ortalama Frame Sayısı**: sayısal input (varsayılan `5`).
   - **Sonuç Gösterim Süresi**: radio: `Süreli (saniye input, varsayılan 5)` / `ESC'e kadar kalıcı`.

Panel dışına tıklanınca veya tekrar ikona tıklanınca kapanır.

## 3. Kalibrasyon Ekranı ("Referans Ayarla")

**Layout:** Ortada canlı kamera görüntüsü (büyük), üzerinde:
- Referans çemberi (ince mavi çizgi, `--color-primary`) + merkez noktası (küçük dolu daire). Açılışta frame merkezinde başlar; konum butonları / ok tuşlarıyla frame içinde taşınabilir (nesne merkezde değilse hizalama için).

**Sağ panel (dikey, görüntünün sağında):**
- Üstte: çapı büyüt/küçült butonları (+ / −), her tıklamada çember çapı `ui_circle_step_px` adımıyla değişir.
- Konum pedi (▲ ◀ ▶ ▼) ve klavye ok tuşları: çemberi `ui_circle_move_step_px` adımıyla taşır; çember frame dışına çıkmaz.
- Altında: gerçek boyut input kutusu — varsayılan/placeholder olarak açık gri (`--color-gray-placeholder`) renkte **"26,15 mm"** yazılı; kullanıcı odaklanıp kendi değerini girebilir veya olduğu gibi bırakabilir (1 TL kullanılıyorsa).
- Input'un yanında birim dropdown'u (`mm | cm | inç`), varsayılan `mm`.
- En altta **"Kalibrasyonu Onayla"** butonu (birincil mavi buton) — tıklanınca `POST /api/calibration/set` çağrılır.

**Akış:** Operatör 1 TL'yi çemberin olduğu bölgeye koyar → ok butonlarıyla çemberi 1 TL'nin dış kenarına oturtur → gerekiyorsa gerçek değeri değiştirir → Onayla'ya basar → sistem `pixels_per_mm` hesaplayıp kaydeder → kısa bir başarı bildirimi (toast) gösterilir → ekran otomatik olarak canlı ölçüm ekranına döner.

## 4. Canlı / Foto Ölçüm Ekranı (Ana Ekran)

- Tam ekran/geniş alanda video (canlı mod: sürekli akan görüntü; foto mod: çekilen statik foto) gösterilir.
- Üzerinde `<canvas>` overlay: tespit edilen her dış/iç kontur için:
  - Çemberse: çemberin kendisi ince çizgiyle, merkez noktası işaretli, yanında `Ø 42.3 mm` gibi bir etiket (etiket, video üzerinde okunur olması için beyaz arka planlı küçük bir rozet/badge içinde).
  - Düz kenarsa: orta noktadan karşı noktaya çizilen çizgi + yanında `12.6 mm` etiketi.
- Foto modunda: sonuç göründükten sonra, ayarlanan süre dolunca (veya ESC'e basılınca) otomatik olarak canlı görünüme (veya bir sonraki foto tetiklemesine hazır boş ekrana) döner.
- Sağ altta sabit, yuvarlak köşeli, varsayılan **beyaz** zeminli, üzerine gelince (`hover`) **`--color-primary`** mavisine dönen buton: **"Ölçüm Yap"**. (Metin rengi de hover'da beyaza döner.)

## 5. Manuel Ölçüm Ekranı ("Ölçüm Yap")

- "Ölçüm Yap" butonuna basılınca açılır; arka planda o anki foto (`GET /api/camera/snapshot`) sabitlenir, üzerinde tespit edilmiş kontur noktaları hafif/soluk renkte gösterilir (referans amaçlı, opsiyonel görünürlük aç/kapa da düşünülebilir).
- Operatör görüntü üzerinde tıklayarak birinci noktayı, sonra ikinci noktayı seçer → aralarına çizgi çizilir, ortasına mesafe etiketi eklenir (`POST /api/measurement/manual` ile gerçek değer hesaplanır).
- Birden fazla çizgi çekilebilir (her çizgi kendi id'siyle canvas üzerinde tutulur).

**Sağ panel:**
- **"Geri Al"** butonu: son eklenen çizgiyi kaldırır (undo stack, çoklu geri alma).
- **Silgi ikonu**: aktifleştirilince, kullanıcı bir çizgiye tıklayarak o çizgiyi siler (hover'da silinecek çizgi kırmızımsı vurgulanabilir).

**Snap Davranışı:**
- İkinci nokta sürüklenirken/seçilirken:
  - Nokta, orijin (referans merkez veya son tespit edilen kontur merkezi) noktasına belirli bir piksel toleransı (ör. 10px ekran pikseli) içine girerse, noktayı orijine "yapıştır" ve görsel olarak ince bir kılavuz çizgisi/renk vurgusu göster.
  - Çizilmekte olan çizginin açısı yataya veya dikeye yakınsa (ör. ±3° tolerans), çizgiyi tam `0°`/`90°`'ye hizala; hizalandığında çizgi rengi kısa süreliğine değişerek (ör. yeşilimsi) geri bildirim versin.
- **ESC tuşu**: manuel ölçüm ekranından çıkar, canlı/foto ekranına geri döner; bu ekrandaki çizimler kaydedilmediği için kaybolur (ölçüm geçmişi tutulmuyor — PRD kararı).

## 6. Bileşen Durumları (özet)

| Bileşen | Boş/Varsayılan | Aktif/Dolu | Hata |
|---|---|---|---|
| Kalibrasyon input | Açık gri "26,15 mm" | Kullanıcı değeri, normal renk | Kırmızı kenarlık + kısa hata metni (ör. sayısal olmayan giriş) |
| Ölçüm overlay | Görünmez (nesne yok) | Çizgi + etiket | `NO_OBJECT_DETECTED` durumunda ekranda küçük bir "Nesne bekleniyor" ipucu |
| Ölçüm Yap butonu | Beyaz zemin, mavi kenarlık/metin | Hover: mavi zemin, beyaz metin | — |
