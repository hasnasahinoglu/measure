# Kumpas — Agent Talimatı

Bu depo, "Kumpas" adlı OpenCV tabanlı nesne ölçüm sisteminin **tam dokümantasyonu** ve **başlangıç iskeleti** ile birlikte gelir. Kod henüz yazılmadı — dosya yapısı ve klasörler hazır, dokümanlar tamamlanmış durumda.

## Sana Düşen Görev

1. `docs/` klasöründeki dokümanları **sırayla oku**: `01-PRD.md` → `02-ARCHITECTURE.md` → `03-API_SPEC.md` → `04-CV_PIPELINE.md` → `05-UI_SPEC.md` → `06-TASKS.md`.
2. `docs/06-TASKS.md` içindeki görevleri **birebir sırayla** uygula. Bir görevi atlamadan, bir öncekini bitirmeden bir sonrakine geçme.
3. Her görevi tamamladığında `docs/06-TASKS.md` içindeki ilgili kutuyu `- [x]` olarak işaretle.
4. Kod, `backend/` ve `frontend/` altındaki mevcut iskelet klasör/dosya yapısına uygun şekilde yazılmalı (bkz. `02-ARCHITECTURE.md` §2 — klasör yapısı zaten oluşturuldu, sadece dosya içerikleri dolduracaksın).
5. Dokümanlarla çelişen hiçbir tasarım/mimari karar alma. Bir çelişki/eksiklik fark edersen: önce ilgili dokümanı güncelle (değişikliği ve gerekçesini kısaca belirt), sonra koda geç.
6. Dokümanlarda "sen karar ver" diye bırakılmış hiçbir açık nokta yoktur — tüm kararlar netleştirilmiştir. İnce ayar gereken sayısal eşikler test edilerek kalibre edilir; değerler `config.json`'da tutulur (aşağıdaki Konfigürasyon Kuralı).

## Konfigürasyon Kuralı
Geliştirme PC'si ile test PC'si / kamera farklı olabilir. **Makineye veya ortama özgü hiçbir değer kodda hardcode edilmez** — tamamı `backend/config.json` üzerinden okunur (`app/config_loader.py`). Buna host/port, CORS origin'leri, kamera index/backend, çözünürlük, FPS, JPEG kalitesi, CV eşikleri, zamanlama ve UI adım/boyut değerleri dahildir. Yeni ayarlanabilir bir davranış eklerken önce ilgili dokümandaki `config.json` şemasını güncelle, sonra kodu config'ten okuyacak şekilde yaz. Fiziksel birim dönüşüm sabitleri (`1 cm = 10 mm` gibi) bunun dışındadır.

## Kesin Kararlar (özet — detaylar docs/ içinde)
- Kamera doğrudan backend'e bağlı (USB/CSI), `cv2.VideoCapture`; cihaz parametreleri `config.json` → `camera`.
- Hem canlı hem foto (N-frame ortalama) ölçüm modu var, ayarlardan seçilir.
- **Ölçüm geçmişi / veritabanı yok.** Sadece anlık gösterim. `config.json` bir veritabanı değildir; sunucu/kamera, kalibrasyon oranı ve kullanıcı ayarlarını tutan sistem konfigürasyon dosyasıdır.
- Backend: Python FastAPI, modüler router+service katmanları.
- Frontend: saf HTML/CSS/JS, mavi-beyaz resmi tema.

## Çalıştırma (implementasyon sonrası)
```bash
cd backend
pip install -r requirements.txt
python -m app.main
```
`host` / `port` değerleri `config.json` → `server` bölümünden okunur. Frontend için `frontend/index.html` dosyasını bir statik sunucu (ör. `python -m http.server`) ile veya doğrudan tarayıcıda açarak servis et; `frontend/js/main.js` içinde backend URL'sini yapılandır.
