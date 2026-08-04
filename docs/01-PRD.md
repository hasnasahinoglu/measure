# 01 — Ürün Gereksinimleri Dokümanı (PRD)

## Proje Adı
**Kumpas** — OpenCV Tabanlı Nesne Ölçüm Sistemi

## 1. Amaç ve Problem Tanımı
Tepeden bakan sabit bir kamera altına konan metal disklerin (ve genel olarak zeminle kontrast oluşturan herhangi bir nesnenin) iç ve dış çeper ölçülerini otomatik olarak tespit edip bir web panelinde canlı şekilde göstermek. Operatörün elle kumpasla ölçüm yapma ihtiyacını azaltmak, ölçümü hızlandırmak ve görsel olarak doğrulanabilir kılmak.

## 2. Hedef Kullanıcı
- Üretim/kalite kontrol operatörü. Teknik CV bilgisi yok, sade ve hızlı bir arayüz bekliyor.
- Nesneler kamera önünde sabit duruyor (hareket etmiyor); operatör nesneyi yerleştirip anlık sonucu okuyor.

## 3. Kapsam (Bu sürümde var)
- Backend: Python FastAPI, kameraya doğrudan bağlı (USB/CSI), modüler router yapısı.
- Frontend: HTML/CSS/JS, mavi-beyaz resmi tema, navbar başlığı "Kumpas".
- **Mimari — "Vizör + Burst Ölçüm"** (bkz. `02-ARCHITECTURE.md`): canlı akış sadece düşük çözünürlüklü bir vizördür (CV yok); ölçüm yalnızca kullanıcı "Ölç" butonuna bastığında, art arda yakalanan birkaç (burst) ham/4K kareden medyan alınarak üretilir. Eski "Canlı Mod / Foto Mod" ayrımı kaldırılmıştır.
- Referans kalibrasyon: operatörün seçtiği bir referans nesne (ör. 1 TL, bir somun…) üzerinden piksel/mm oranı çıkarma; yakalanan bir fotoğraf üzerinden yapılır (canlı vizör üzerinden değil). Referans nesnenin ismi ve gerçek boyutu serbestçe girilebilir — kodda hardcode bir isim yoktur.
- Otomatik dış/iç kontur ölçümü, "Ölç" ile tetiklenen burst ölçüm sonucunda annotated fotoğraf + sayısal değerler olarak gösterilir.
- Manuel iki nokta arası mesafe ölçümü ("Ölçüm Yap" ekranı), snap/hizalama yardımcılarıyla.
- Ayarlar: ölçü birimi (mm/cm/inç), kamera kalitesi, burst ölçüm parametreleri (kare sayısı, yakalama aralığı, min. geçerli kare) — operatörün kafasını karıştıracak donanım/sunucu ayarları arayüzden kaldırılmıştır (bkz. `05-UI_SPEC.md` §2).
- Kalibrasyon, Ayarlar'dan bağımsız kendi sayfasındadır; referans nesne ismi serbestçe girilebilir, referans çapı doğrudan sayısal olarak yazılabilir, konum butonları basılı tutularak sürekli hareket ettirilebilir (`05-UI_SPEC.md` §3).
- **Reçete (Recipe) yönetimi:** Farklı cisimler için CV pipeline ayarları + kalibrasyon oranı (`pixels_per_mm`) `recipes.json` içinde profil olarak saklanır; navbar'daki dropdown'dan seçilince tüm ayarlar anında (sayfa yenilenmeden) uygulanır, CRUD (Yeni/Farklı Kaydet, Kaydet, Sil) navbar'dan yapılır (`02-ARCHITECTURE.md` §8).
- **Reçete / Pipeline sayfası:** CV pipeline ayarlarının işlem sırasına göre düzenlendiği, değişiklikleri anında bir "Şelale (Waterfall)" önizlemesinde gösteren split-screen bir tuning sayfası (`02-ARCHITECTURE.md` §9, `05-UI_SPEC.md` §3b).
- Ölçüm etiketleri (çap/uzunluk) doğrudan sonuç fotoğrafının üzerine, çakışmayı önleyen akıllı bir yerleşim algoritmasıyla basılır (`04-CV_PIPELINE.md` §8).

## 4. Kapsam Dışı (Bu sürümde yok)
- Ölçüm geçmişi / veritabanı kaydı — **kasıtlı olarak yok**, sadece anlık gösterim.
- Kullanıcı hesapları / çoklu operatör yönetimi.
- Çoklu kamera senkron görüntüleme (mimari buna izin verecek şekilde modüler olsa da bu sürümde tek kamera).
- Mobil uygulama; sadece web paneli.

## 5. Fonksiyonel Gereksinimler

| # | Gereksinim |
|---|---|
| F1 | Sistem, backend'e bağlı kameradan düşük çözünürlüklü bir **vizör** görüntüsü alıp frontend'e stream edebilmeli (CV işlemi içermez, sadece kadraj içindir). |
| F2 | Kullanıcı, navbar'daki bağımsız **Kalibrasyon** sayfasından, kendi belirlediği bir referans nesne (varsayılan öneri 1 TL) üzerinden piksel/mm kalibrasyonu yapabilmeli; kalibrasyon yakalanan bir fotoğraf üzerinden yapılmalı (vizörden değil). |
| F3 | Kalibrasyon ekranında, yakalanan fotoğraf üzerinde bir referans çemberi olmalı; çapı hem +/− butonlarıyla hem doğrudan sayısal girişle, konumu hem ok/pedle hem **basılı tutarak sürekli hareketle** değiştirilebilmeli; referans nesne ismi serbest metin, gerçek boyut girişi (varsayılan 26,15 mm) ve birim seçimi yapılabilmeli. |
| F4 | Kalibrasyon onaylandığında piksel/mm oranı hesaplanıp sistem konfigürasyonuna kaydedilmeli. |
| F5 | Kullanıcı "Ölç" butonuna bastığında, birkaç (burst) ham/4K kare yakalanıp her biri bağımsız işlenerek dış ve iç konturlar tespit edilmeli, sonuçların medyanı alınmalı. |
| F6 | Tespit edilen kontur çemberse: merkez noktası + çap, ölçüm sonucu fotoğrafında ve değer listesinde gösterilmeli. |
| F7 | Tespit edilen kontur çember değilse (düz kenarlı): kenar orta noktasından karşı konturdaki (aynı çeper üzerindeki) noktaya dik çizgi çekilip mesafe gösterilmeli. |
| F8 | Ölçüm sonuçları, seçili birime (mm/cm/inç) göre çevrilip gösterilmeli. |
| F9 | Ölçüm sonucu (annotated fotoğraf + değerler), kullanıcı "Kapat" demeden ekranda kalmalı (otomatik zamanlayıcı yok). |
| F10 | Burst ölçüm parametreleri (kare sayısı, yakalama aralığı, min. geçerli kare) Ayarlar'dan yapılandırılabilmeli. |
| F11 | Kullanıcı "Ölçüm Yap" ekranında yakalanan foto üzerinde iki nokta seçip aralarındaki mesafeyi ölçebilmeli. |
| F12 | Manuel ölçüm ekranında Geri Al ve Sil (silgi) işlevleri çalışmalı. |
| F13 | Manuel ölçüm ekranında orijine ve yatay/dikey eksene snap desteği olmalı. |
| F14 | Manuel ölçüm ekranından ESC ile ana (vizör) görünüme dönülebilmeli. |
| F15 | Sistem, farklı istemci sistemlerden (CORS destekli) API isteklerini kabul edebilmeli. |
| F16 | Ölçüm sonucu fotoğrafındaki etiketler (çap/uzunluk) birbirinin üzerine binmemeli; çakışma riski varsa otomatik olarak kaydırılmalı. |
| F17 | Kullanıcı, farklı cisimler için CV pipeline ayarları + kalibrasyon oranını bir **Reçete** olarak kaydedip (Yeni/Farklı Kaydet, Kaydet, Sil) navbar'daki dropdown'dan seçerek anında (sayfa yenilenmeden) etkinleştirebilmeli; etkinleştirme kalibrasyonu da (`pixels_per_mm`) birlikte uygulamalı, yeniden kalibrasyon istenmemeli. |
| F18 | Kullanıcı, "Reçete / Pipeline" sayfasında CV ayarlarını değiştirirken, sağ tarafta pipeline'ın her adımının çıktısını (ve süresini) gösteren bir "Şelale" önizlemesi görebilmeli; bu değişiklikler kaydedilmeden `config.json`'a yazılmamalı. |
| F19 | Ayarlar sayfası, sadece operatörün anlayabileceği/COLD-restart gerektirmeyen alanları (birim, kamera kalitesi, burst parametreleri) göstermeli; donanım/sunucu ayarları ve CV pipeline arayüzden kaldırılmalı. |

## 6. Fonksiyonel Olmayan Gereksinimler
- **Performans:** Vizör akışı yavaş donanımda bile akıcı olmalı (CV içermediği için); burst ölçüm birkaç saniye içinde (N kare yakalama + işleme) sonuç dönmeli.
- **Doğruluk:** Kalibrasyon sonrası ölçüm hatası hedefi ±0.2 mm civarı (referans nesne, kamera çözünürlüğü ve mesafeye bağlı olarak `04-CV_PIPELINE.md`'de detaylandırılır). Burst ölçümde medyan alınması, tekil kare gürültüsünden kaynaklanan hataları azaltır.
- **Modülerlik:** Backend, yeni bir kamera kaynağı veya yeni bir şekil tespit algoritması eklemeyi kolaylaştıracak şekilde katmanlı olmalı (`services/` katmanı).
- **Taşınabilirlik:** Sistem, tek bir masaüstü/mini PC üzerinde kamera + backend birlikte çalışacak şekilde tasarlanmalı.

## 7. Başarı Kriterleri
- Operatör, 1 TL ile kalibrasyonu 30 saniyeden kısa sürede tamamlayabiliyor.
- Standart bir metal disk kamera altına konup "Ölç" butonuna basıldığında birkaç saniye içinde ölçüm sonucu (fotoğraf + değerler) beliriyor.
- Manuel ölçüm ekranında snap sayesinde yatay/dikey çizgi çekimi belirgin şekilde kolaylaşıyor.

## 8. Varsayımlar
- Zemin rengi, ölçülecek metal disklerle yeterli kontrastı sağlayacak şekilde operatör tarafından seçilmiştir (ör. koyu zemin + parlak metal).
- Kamera açısı tam dikey (nadir) kabul edilir; **açısal** perspektif bozulması (kameranın eğik durmasından kaynaklanan) ihmal edilebilir düzeydedir. Bu, farklı kalınlıktaki nesnelerin kameraya farklı **çalışma mesafesinde** durmasından kaynaklanan büyütme (paraksiyel ölçek) farkıyla **çelişmez** — o etki gerçektir ve tam olarak bu nedenle `pixels_per_mm` global değil, her Reçete'ye özeldir (bkz. F17, `04-CV_PIPELINE.md` §6.1).
- Tek seferde kamera görüş alanında bir adet ölçülecek nesne bulunur (çoklu nesne tespiti bu sürümün kapsamı dışındadır; mimari buna ileride izin verecek şekilde tasarlanır ama UI tek nesneye göre optimize edilir).
- "Ölçüm geçmişi yok" kararı, kalibrasyon oranı ve kullanıcı ayarları gibi *sistem konfigürasyonunu* kapsamaz; bunlar `config.json` (canlı ayarlar) ve `recipes.json` (kaydedilmiş cisim profilleri) içinde saklanabilir — ikisi de bir ölçüm/işlem geçmişi değildir.
