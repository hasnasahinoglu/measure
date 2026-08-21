# Kumpas — Agent Talimatı

Kumpas, Basler kamera + Fairino FR3 robot kol + Panasonic lazer sensörü ile
çalışan bir temassız parça ölçüm sistemidir. Backend FastAPI, frontend saf
HTML/CSS/JS'tir. Kod ve dokümanlar bu mimariye göre yazılmıştır.

## Okuma sırası
`.cursorrules` → `docs/01-PRD.md` → `docs/02-ARCHITECTURE.md` →
`docs/03-API_SPEC.md` → `docs/04-MEASUREMENT_RECIPES.md` →
`docs/05-UI_SPEC.md` → `docs/06-TASKS.md` → `docs/07-TEST_GUIDE.md`.

Bekleyen işler `docs/06-TASKS.md` içindedir; bir görevi bitirince kutusunu
`- [x]` yap. Dokümanlarla çelişen bir tasarım kararı alma; eksik/çelişkili bir
şey görürsen önce ilgili dokümanı gerekçesiyle güncelle, sonra kodu yaz.

## Kesin kararlar
- **Reçeteler kod modülüdür.** Her parça tipinin ölçüm akışı
 `backend/app/recipes/parts/*.py` içinde (adımları çoksa
 `backend/app/recipes/<parça>/` paketinde, ör. `disk3/`) bir
 `MeasurementRecipe` alt sınıfıdır ve `@register` ile kayıt defterine girer. Arayüzde CV parametresi (blur,
  eşikleme, morfoloji) ayarlanmaz; reçete oluşturma/silme ucu yoktur.
- **Kalibrasyon kinematiktir.** Ölçek (mm/px), kamera sabitken robotun bilinen
  bir mesafe kaydırılması ve piksel kaymasının ölçülmesiyle bulunur. Eski
  "referans nesne / hedef kağıdı" kalibrasyonu kaldırılmıştır. Akış henüz
  yazılmadı; matematik `app/camera_robot_calibration/` içinde hazır ve testlidir.
- **Kanonik ölçek `mm_per_px`'tir** (config alan adı: `scale.pixel_to_mm`).
  `pixels_per_mm` kavramı kullanılmaz.
- **Kademeli parçalar:** her yüzey kendi kalınlığına göre düzeltilmiş ölçekle
  ölçülür (`ctx.circle(..., thickness_mm=…)`).
- **Vizör + tetiklenen ölçüm:** canlı akışta CV yok; ölçüm "Ölç" ile N kare
  üzerinde çalışır ve medyan alınır. Eski canlı/foto mod ayrımı yoktur.
- **Ölçüm geçmişi / veritabanı yok.** `config.json` bir veritabanı değil, sistem
  konfigürasyonudur.
- **Donanıma her zaman arayüz üzerinden erişilir**
  (`app/hardware/interfaces.py`). Fairino SDK'sı yalnızca
  `app/robot/client.py` içinden çağrılır — ayrıntılı kural `.cursorrules`
  KURAL 1'de.
- **Fotoğraf birleştirme/yamama kodu yazılmayacak** (mimari izin verir, iş
  kapsam dışı).

## Konfigürasyon kuralı
Makineye veya ortama özgü hiçbir değer kodda hardcode edilmez; tamamı
`backend/config.json` üzerinden okunur (`app/config_loader.py`). Buna host/port,
CORS, kamera kaynağı/çözünürlük/FPS/JPEG kalitesi, robot IP, lazer portu, ölçüm
zamanlaması ve önizleme boyutları dahildir. Yeni ayarlanabilir bir davranış
eklerken önce `docs/02-ARCHITECTURE.md` §4 şemasını güncelle, sonra kodu
config'ten okuyacak şekilde yaz. Fiziksel sabitler (`1 cm = 10 mm`) bunun
dışındadır. `scale` bölümünü yalnızca `scale_service` yazar.

## Çalıştırma
```bash
cd backend && pip install -r requirements.txt && python -m app.main
cd frontend && python -m http.server 5500
cd backend && python -m pytest        # donanım gerekmez
```
