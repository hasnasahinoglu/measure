# 01 — Ürün Gereksinimleri (PRD)

## Proje
**Kumpas** — kamera + robot kol + lazer mesafe sensörü ile temassız parça ölçüm sistemi.

## 1. Problem
Üretim hattındaki metal parçaların (diskler, halkalar, plakalar) iç/dış çap ve
en/boy ölçüleri elle kumpasla alınıyor: yavaş, operatöre bağlı ve kayıt altına
alınamıyor. Kumpas, tepeden bakan bir endüstriyel kamerayla bu ölçümleri
saniyeler içinde, görsel olarak doğrulanabilir biçimde üretir.

## 2. Hedef kullanıcı
Üretim/kalite operatörü. Görüntü işleme bilmez; parçayı yerleştirir, listeden
parçanın adını seçer, "Ölç" der ve sonucu okur. Eşik/blur gibi hiçbir teknik
parametreyi ayarlamaz.

## 3. Donanım
| Bileşen | Model | Not |
|---|---|---|
| Kamera | Basler a2A2840-14gc BAS | GigE, tepeden sabit; `pypylon` ile okunur. Geliştirme PC'sinde OpenCV kaynağı (USB kamera / dosya) da kullanılabilir. |
| Robot kol | Fairino FR3 | Kendi Python SDK'sı ile. Kinematik kalibrasyonda referans hareketi üretir. |
| Lazer | Panasonic HG-F13A-A-P | Parça yüzey yüksekliği (Z) ölçümü. **Şu an okuma güvenilir değil**: değer `config.json` üzerinden elle girilir, mimari canlı okumaya hazırdır. |

## 4. Temel tasarım kararları
1. **Parçaya özel reçeteler.** Her parça tipinin kendi görüntü işleme ve ölçüm
   akışı vardır ve bu akış **backend'de bir Python modülüdür**
   (`app/recipes/parts/*.py`, adımları çoksa `app/recipes/<parça>/` paketi).
   Arayüzde sadece açılır listeden seçilir. Tek bir genel CV pipeline'ı ve onun
   UI formları kaldırılmıştır.
2. **Kademeli parçalar (Z ekseni).** Aynı parçanın farklı yüzeyleri kameraya
   farklı mesafededir; her yüzey kendi kalınlığına göre düzeltilmiş ölçekle
   ölçülür (`camera_robot_calibration/height_compensation.py`).
3. **Kinematik kalibrasyon.** Ölçek (mm/px), robotun bilinen bir mesafe kadar
   kaydırılıp görüntüdeki piksel kaymasının ölçülmesiyle bulunur. Eski
   "referans nesne / hedef kağıdı" kalibrasyonu kaldırılmıştır.
4. **Vizör + tetiklenen ölçüm.** Canlı akış yalnızca kadraj içindir (CV yok);
   ölçüm operatör "Ölç" dediğinde N ham kare üzerinde çalışır ve sonuçların
   medyanı alınır.
5. **Ölçüm geçmişi / veritabanı yok.** Sadece anlık gösterim. `config.json`
   sistem konfigürasyonudur, ölçüm kaydı değildir.

## 5. Kapsam
### Var
- Basler (üretim) ve OpenCV (geliştirme) kamera kaynakları, tek arayüz arkasında.
- Reçete modülleri: yuvarlak disk, kademeli halka, düz kenarlı plaka ve
  Disk 3 (altı adımlı: kaba merkez → robot hizalama → alt-piksel çeperler →
  lazer hedefleri → düzlem Z → gerçek ölçüler).
- N kare yakalama + reçete ile ölçüm + medyan birleştirme + sapan kare eleme.
- Sonuç fotoğrafı üzerine çakışmayan etiketlerle çizim (4K'da da okunabilir).
- Ölçüm adımları şelalesi: reçetenin her adımının çıktısı ve süresi.
- İki nokta arası manuel ölçüm (snap yardımlı).
- Ölçek durumu görüntüleme + elle ölçek girişi (kinematik akış gelene kadar).
- Robot ve lazer için soyut arayüzler + FR3 istemcisi ve lazer sürücü iskeleti.
- Tanı (diagnostics) ucu: kamera/ölçek/robot/lazer/reçete durumu tek yerde.

### Yok (bilinçli)
- Ölçüm geçmişi, veritabanı, kullanıcı hesapları.
- Fotoğraf birleştirme/yamama (büyük parçalar için; mimari izin verir, kod yok).
- Kinematik kalibrasyon **akışı** (matematiği hazır ve testli, robot hareketi
  henüz bağlanmadı).
- Lazerden canlı okuma (sürücü var, seri protokol doğrulanmadı).

## 6. Fonksiyonel gereksinimler
| # | Gereksinim | Durum |
|---|---|---|
| F1 | Kameradan düşük çözünürlüklü vizör akışı (CV yok) | ✅ |
| F2 | Kamera kaynağı config'ten seçilebilir (Basler/OpenCV) | ✅ |
| F3 | Reçeteler backend modülü olarak otomatik keşfedilir | ✅ |
| F4 | Operatör açılır listeden aktif reçeteyi seçer, seçim kalıcıdır | ✅ |
| F5 | "Ölç": N kare yakalanır, her kare bağımsız ölçülür, medyan alınır | ✅ |
| F6 | Yetersiz geçerli kare varsa ölçüm reddedilir (sessiz hata yok) | ✅ |
| F7 | Daire ölçümleri merkez + çap, düz kenarlar minAreaRect ekseni olarak üretilir | ✅ |
| F8 | Kademeli parçada her yüzey kendi Z seviyesinin ölçeğiyle ölçülür | ✅ |
| F9 | Sonuçlar seçili birime (mm/cm/inç) çevrilir | ✅ |
| F10 | Sonuç fotoğrafındaki etiketler çakışmaz ve çözünürlükle ölçeklenir | ✅ |
| F11 | Reçetenin ölçüm adımları şelale ekranında görüntülenir | ✅ |
| F12 | Manuel iki nokta ölçümü + orijine/eksene snap | ✅ |
| F13 | Ölçek tanımlı değilse ölçüm net bir hata ile reddedilir | ✅ |
| F14 | Ölçek elle girilebilir; kinematik kalibrasyon ucu sözleşmesiyle tanımlıdır | ✅ (kinematik 501) |
| F15 | Robot ve lazer arayüz arkasındadır; yokken uygulama ayakta kalır | ✅ |
| F16 | Ayarlar paneli yalnızca operatöre uygun alanları gösterir | ✅ |
| F17 | Tüm makineye özgü değerler `config.json`'dan okunur | ✅ |
| F18 | Reçete parçayı robotla kadraj merkezine hizalar (Disk 3) | ✅ (eksen eşlemesi hücrede doğrulanacak) |
| F19 | Düzlem yükseklikleri lazer okuyana kadar config'ten elle girilir | ✅ |
| F20 | Kinematik kalibrasyon akışı (robot kaydırma + piksel kayması) | ⏳ |
| F21 | Lazerden canlı Z okuma | ⏳ |
| F22 | Büyük parçalar için kare birleştirme (stitching) | ⏳ |

## 7. Fonksiyonel olmayan gereksinimler
- **Performans:** vizör CV içermediği için akıcıdır; ölçüm turu (N kare + reçete)
  birkaç saniyede sonuç döner. Şelale görselleri önizleme boyutuna küçültülür.
- **Doğruluk:** hedef ±0,2 mm. Medyan birleştirme tek kare gürültüsünü, yükseklik
  telafisi kademeli parçalardaki sistematik ölçek hatasını azaltır.
- **Genişletilebilirlik (SOLID):** yeni parça = yeni reçete modülü; yeni kamera =
  yeni `FrameSource`. Mevcut kod değişmez (OCP).
- **Dayanıklılık:** donanım yoksa/kopmuşsa uygulama çökmez; ilgili uç `503` ve
  tanı ekranında sebep döner.
- **Taşınabilirlik:** tek mini PC üzerinde backend + kamera; frontend statik dosya.

## 8. Başarı kriterleri
- Parça yerleştirilip "Ölç" denince birkaç saniyede annotated fotoğraf + değerler.
- Yeni bir parça tipi eklemek tek dosya (bir reçete modülü) yazmakla mümkün.
- Kalibrasyon oranı bir kez ayarlandıktan sonra parça değişiminde yeniden
  kalibrasyon gerekmez; parça kalınlığı reçeteden gelir.

## 9. Varsayımlar
- Kamera optik ekseni zemine dik kabul edilir; eğiklikten doğan perspektif hatası
  ihmal edilir. Kalınlıktan doğan büyütme farkı ihmal **edilmez** — telafi edilir.
- Zemin ile parça arasında yeterli kontrast operatör tarafından sağlanır.
- Görüş alanında tek ölçülecek parça bulunur.
