# 05 — Arayüz Şartnamesi

Saf HTML/CSS/JS (framework yok). Dosyalar: `frontend/index.html`,
`css/style.css`, `js/*.js`. Backend adresi `js/main.js` → `API_BASE`.

## 0. Tema
| Öğe | Değer |
|---|---|
| Ana renk | `#0B4F9E` (navbar, birincil buton, vurgu) |
| Hover | `#1565C0` |
| Zemin | `#FFFFFF`, şelale zemini `#F4F7FB` |
| Kenarlık | `#D7DEE7` |
| Hata | `#C0392B` |
| Yazı tipi | Inter → Segoe UI → system-ui |

Kural: tüm metin Türkçe, tüm sayısal değerler seçili birimle birlikte gösterilir.

## 1. Navbar
Soldan sağa: `☰` (Ayarlar) · **Kumpas** başlığı · **Parça** açılır listesi ·
**Ölçek** · **Ölçüm Adımları**.

- **Parça listesi** `GET /api/recipes` ile doldurulur. Seçenek metni:
  `display_name · kalınlık mm`. Seçim yapılınca
  `POST /api/recipes/{name}/activate` çağrılır ve seçim kalıcı olur.
- Listede reçete oluşturma/silme yoktur — reçeteler backend modülüdür.

## 2. Ayarlar paneli (`☰`)
`GET /api/settings` ile dolar, `PUT /api/settings` ile kısmi kaydedilir.

| Bölüm | Alanlar |
|---|---|
| Genel | Ölçü birimi (mm/cm/inç) |
| Kamera Kalitesi | Yakalama genişlik/yükseklik/FPS/JPEG kalitesi, vizör genişlik/yükseklik/FPS/JPEG kalitesi |
| Ölçüm | Kare sayısı, kareler arası bekleme (ms), min. geçerli kare, adım önizleme genişliği ve JPEG kalitesi |

- Panelde **CV parametresi yoktur** (blur/eşikleme/morfoloji kaldırıldı).
- Donanım (kamera cihazı, robot IP, lazer portu) ve sunucu ayarları panelde
  gösterilmez; `config.json` üzerinden yönetilir.
- Kamera alanı değişince üstte "Kamera yeniden bağlanıyor" banner'ı çıkar.
- `Varsayılanlara Sıfırla` ölçeği korur.

## 3. Canlı ekran (ana ekran)
- **Vizör**: `GET /api/camera/stream` MJPEG. Üzerinde çizim/CV yoktur.
- Alt-orta **"Ölç"** (birincil eylem) → `POST /api/measure`.
- Sağ-alt **"Ölçüm Yap"** → manuel ölçüm ekranı.
- Durum çipi: ölçek tanımsızsa "Ölçek tanımlı değil — üstteki Ölçek sekmesini
  kullanın", reçete yoksa "Reçete seçilmedi".
- Ölçüm sırasında spinner + "Ölçülüyor… kareler yakalanıyor".

### Ölçüm sonucu paneli
Ekranın tamamını kaplayan bir katman olarak açılır (`position: fixed`, `<body>`
seviyesinde) ve **kullanıcı Kapat diyene kadar kalır** (otomatik kapanma yok).
Panel bilinçli olarak vizörden bağımsızdır: kamera yoksa vizör kutusu küçülür,
panel onun içinde olsaydı sonuç fotoğrafı ince bir şeride sıkışırdı. İçerik:

- Annotated sonuç fotoğrafı (`photo_base64`).
- Reçete adı.
- Ölçüm listesi: daire için `Ø değer birim`, doğru parçası için `değer birim`.
- Varsa `notes` uyarı kutusu (ör. dairesellik beklenenin altında).
- Kalite satırı: `Kare: geçerli/yakalanan · medyan · mm/px`.
- **"Ölçüm Adımlarını Gör"** → şelale ekranı.

## 4. Ölçüm adımları ekranı (şelale)
Salt görüntüleme. Son ölçümün `steps` dizisini sırayla kart olarak gösterir:
adım görüntüsü + `n. Adım adı` + süre (ms). Başlıkta reçete adı, sağda
`N adım · toplam X ms` özeti ve "Canlı Ekrana Dön (ESC)".

Ölçüm yapılmadıysa: "Henüz ölçüm yapılmadı — canlı ekranda Ölç butonuna basın."

Burada **hiçbir ayar yoktur**; adımları reçete modülü belirler.

## 5. Manuel ölçüm ekranı
`GET /api/camera/snapshot` ile alınan ham kare üzerinde çalışır.

- İlk tıklama A noktası, ikinci tıklama B noktası →
  `POST /api/measurement/manual`, çizgi ve değeri kalıcı çizilir.
- **Snap**: orijine (son ölçümün daire merkezi, yoksa kare merkezi) ve
  yatay/dikey eksene. Toleranslar `config.json` → `manual_measure`.
- Son ölçümün konturları soluk mavi referans olarak çizilir.
- Butonlar: Geri Al · Silgi (çizgiye tıklayarak sil) · Temizle · Kapat (ESC).
- Ölçek tanımlı değilse üstte uyarı ve ölçüm engellenir.

## 6. Ölçek ekranı
`GET /api/calibration/status` durumunu gösteren kart:

- Durum çipi: "Ölçek tanımlı" / "Ölçek tanımlı değil" (kırmızı).
- Okumalar: mm/px, px/mm, kaynak (manuel/kinematik), kamera yüksekliği,
  güncellenme zamanı.
- **Kinematik Kalibrasyon** bölümü: yöntemi açıklar, "Başlat" butonu bugün
  `501` döner ve mesajı hata satırında gösterilir.
- **Elle Ölçek Girişi**: mm/px (virgül kabul edilir) + opsiyonel kamera
  yüksekliği → `POST /api/calibration/scale`.

Eski kalibrasyon ekranı (fotoğraf çekip ekrandaki çemberi elle nesneye oturtma,
referans nesne adı/çapı, +/− ve ok tuşları) tamamen kaldırılmıştır.

## 7. Ortak davranışlar
- **Toast** (sağ üst): kısa bildirim/hata.
- **Banner** (en üst): kamera yeniden bağlanıyor (uyarı) / backend restart
  gerekli (kritik, kalıcı).
- **ESC**: açık panel veya ekranı kapatır, canlı ekrana döner.
- Tüm hata mesajları backend'in `message` alanından gösterilir; frontend kendi
  metnini uydurmaz.
- 1000 px altı genişlikte navbar sarar, 800 px altında manuel ekran ve sonuç
  paneli tek kolona iner.
