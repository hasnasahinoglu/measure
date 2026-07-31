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
- Referans kalibrasyon modu (1 TL üzerinden piksel/mm oranı çıkarma).
- Canlı frame üzerinde otomatik dış/iç kontur ölçümü ve overlay gösterimi.
- Foto (N-frame ortalaması) üzerinden ölçüm modu, ayarlardan seçilebilir.
- Manuel iki nokta arası mesafe ölçümü ("Ölçüm Yap" ekranı), snap/hizalama yardımcılarıyla.
- Ayarlar: ölçü birimi (mm/cm/inç), gösterim modu, foto modu parametreleri.

## 4. Kapsam Dışı (Bu sürümde yok)
- Ölçüm geçmişi / veritabanı kaydı — **kasıtlı olarak yok**, sadece anlık gösterim.
- Kullanıcı hesapları / çoklu operatör yönetimi.
- Çoklu kamera senkron görüntüleme (mimari buna izin verecek şekilde modüler olsa da bu sürümde tek kamera).
- Mobil uygulama; sadece web paneli.

## 5. Fonksiyonel Gereksinimler

| # | Gereksinim |
|---|---|
| F1 | Sistem, backend'e bağlı kameradan canlı görüntü alıp frontend'e stream edebilmeli. |
| F2 | Kullanıcı, Ayarlar > Referans Ayarla ile 1 TL üzerinden piksel/mm kalibrasyonu yapabilmeli. |
| F3 | Kalibrasyon ekranında ortada sabit bir referans çemberi olmalı, sağdaki oklarla çapı değiştirilebilmeli, gerçek boyut girişi (varsayılan 26,15 mm) ve birim seçimi yapılabilmeli. |
| F4 | Kalibrasyon onaylandığında piksel/mm oranı hesaplanıp sistem konfigürasyonuna kaydedilmeli. |
| F5 | Nesne kamera görüş alanına girdiğinde dış ve iç konturlar otomatik tespit edilmeli. |
| F6 | Tespit edilen kontur çemberse: merkez noktası + çap overlay olarak gösterilmeli. |
| F7 | Tespit edilen kontur çember değilse (düz kenarlı): kenar orta noktasından karşı konturdaki (aynı çeper üzerindeki) noktaya dik çizgi çekilip mesafe gösterilmeli. |
| F8 | Ölçüm sonuçları, seçili birime (mm/cm/inç) göre çevrilip gösterilmeli. |
| F9 | Kullanıcı, Ayarlar'dan canlı/foto gösterim modu arasında geçiş yapabilmeli. |
| F10 | Foto modunda: N frame ortalaması alınmalı, sonuç ayarlanan süre kadar veya ESC'e kadar ekranda kalmalı. |
| F11 | Kullanıcı "Ölçüm Yap" ekranında yakalanan foto üzerinde iki nokta seçip aralarındaki mesafeyi ölçebilmeli. |
| F12 | Manuel ölçüm ekranında Geri Al ve Sil (silgi) işlevleri çalışmalı. |
| F13 | Manuel ölçüm ekranında orijine ve yatay/dikey eksene snap desteği olmalı. |
| F14 | Manuel ölçüm ekranından ESC ile canlı görünüme dönülebilmeli. |
| F15 | Sistem, farklı istemci sistemlerden (CORS destekli) API isteklerini kabul edebilmeli. |

## 6. Fonksiyonel Olmayan Gereksinimler
- **Performans:** Canlı moddaki overlay gecikmesi kullanılabilirliği bozmayacak seviyede olmalı (hedef: ~10-15 FPS üzeri işlenmiş görüntü).
- **Doğruluk:** Kalibrasyon sonrası ölçüm hatası hedefi ±0.2 mm civarı (referans nesne, kamera çözünürlüğü ve mesafeye bağlı olarak `04-CV_PIPELINE.md`'de detaylandırılır).
- **Modülerlik:** Backend, yeni bir kamera kaynağı veya yeni bir şekil tespit algoritması eklemeyi kolaylaştıracak şekilde katmanlı olmalı (`services/` katmanı).
- **Taşınabilirlik:** Sistem, tek bir masaüstü/mini PC üzerinde kamera + backend birlikte çalışacak şekilde tasarlanmalı.

## 7. Başarı Kriterleri
- Operatör, 1 TL ile kalibrasyonu 30 saniyeden kısa sürede tamamlayabiliyor.
- Standart bir metal disk kamera altına konduğunda 1 saniye içinde ölçüm overlay'i beliriyor.
- Manuel ölçüm ekranında snap sayesinde yatay/dikey çizgi çekimi belirgin şekilde kolaylaşıyor.

## 8. Varsayımlar
- Zemin rengi, ölçülecek metal disklerle yeterli kontrastı sağlayacak şekilde operatör tarafından seçilmiştir (ör. koyu zemin + parlak metal).
- Kamera açısı tam dikey (nadir) kabul edilir; perspektif bozulması ihmal edilebilir düzeydedir.
- Tek seferde kamera görüş alanında bir adet ölçülecek nesne bulunur (çoklu nesne tespiti bu sürümün kapsamı dışındadır; mimari buna ileride izin verecek şekilde tasarlanır ama UI tek nesneye göre optimize edilir).
- "Ölçüm geçmişi yok" kararı, kalibrasyon oranı ve kullanıcı ayarları gibi *sistem konfigürasyonunu* kapsamaz; bunlar `config.json` içinde saklanabilir.
