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
- Referans kalibrasyon: 1 TL üzerinden piksel/mm oranı çıkarma; yakalanan bir fotoğraf üzerinden yapılır (canlı vizör üzerinden değil).
- Otomatik dış/iç kontur ölçümü, "Ölç" ile tetiklenen burst ölçüm sonucunda annotated fotoğraf + sayısal değerler olarak gösterilir.
- Manuel iki nokta arası mesafe ölçümü ("Ölçüm Yap" ekranı), snap/hizalama yardımcılarıyla.
- Ayarlar: ölçü birimi (mm/cm/inç), burst ölçüm parametreleri (kare sayısı, yakalama aralığı, min. geçerli kare).

## 4. Kapsam Dışı (Bu sürümde yok)
- Ölçüm geçmişi / veritabanı kaydı — **kasıtlı olarak yok**, sadece anlık gösterim.
- Kullanıcı hesapları / çoklu operatör yönetimi.
- Çoklu kamera senkron görüntüleme (mimari buna izin verecek şekilde modüler olsa da bu sürümde tek kamera).
- Mobil uygulama; sadece web paneli.

## 5. Fonksiyonel Gereksinimler

| # | Gereksinim |
|---|---|
| F1 | Sistem, backend'e bağlı kameradan düşük çözünürlüklü bir **vizör** görüntüsü alıp frontend'e stream edebilmeli (CV işlemi içermez, sadece kadraj içindir). |
| F2 | Kullanıcı, Ayarlar > Referans Ayarla ile 1 TL üzerinden piksel/mm kalibrasyonu yapabilmeli; kalibrasyon yakalanan bir fotoğraf üzerinden yapılmalı (vizörden değil). |
| F3 | Kalibrasyon ekranında, yakalanan fotoğraf üzerinde bir referans çemberi olmalı, sağdaki oklarla çapı ve konumu değiştirilebilmeli, gerçek boyut girişi (varsayılan 26,15 mm) ve birim seçimi yapılabilmeli. |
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
- Kamera açısı tam dikey (nadir) kabul edilir; perspektif bozulması ihmal edilebilir düzeydedir.
- Tek seferde kamera görüş alanında bir adet ölçülecek nesne bulunur (çoklu nesne tespiti bu sürümün kapsamı dışındadır; mimari buna ileride izin verecek şekilde tasarlanır ama UI tek nesneye göre optimize edilir).
- "Ölçüm geçmişi yok" kararı, kalibrasyon oranı ve kullanıcı ayarları gibi *sistem konfigürasyonunu* kapsamaz; bunlar `config.json` içinde saklanabilir.
