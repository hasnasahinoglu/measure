# 07 — Çalıştırma, Test ve Sorun Giderme

## 1. Backend

```bash
cd backend
pip install -r requirements.txt
python -m app.main
```

Host/port `config.json` → `server` bölümünden okunur. Alternatif:
`uvicorn app.main:app --reload`.

Basler kamera için ek olarak `pip install pypylon`; kurulu değilse
`camera.source = "opencv"` ile geliştirme yapılır. Kurulu olmayan sürücü
uygulamayı çökertmez, kamera "unavailable" raporlanır.

### Kamerasız geliştirme
`config.json` → `camera`:
```json
{ "source": "opencv", "device_index": "test_images/disk3/disk3_1.png" }
```
Göreli yollar backend köküne göre çözülür. Dosya kaynağı sona gelince başa
sarar, böylece vizör ve ölçüm akışı kamerasız test edilebilir.

## 2. Frontend

```bash
cd frontend
python -m http.server 5500
```
Tarayıcı: `http://localhost:5500`. Backend adresi `frontend/js/main.js` →
`API_BASE` (varsayılan `http://localhost:8000`).

## 3. Testler

```bash
cd backend
python -m pytest
```

Testler **donanım gerektirmez**: `tests/conftest.py` her teste geçici bir
`config.json` verir, kamerayı sentetik karelerle (disk / halka / dikdörtgen)
değiştirir; robot testleri SDK'nın çağrı sözleşmesini taklit eden bir sahte
modül kullanır.

| Dosya | Kapsam |
|---|---|
| `test_units_and_calibration_math.py` | Birim dönüşümü, kinematik ölçek, yükseklik telafisi |
| `test_vision.py` | Medyan birleştirme, etiket yerleşimi, geometri primitifleri |
| `test_recipe_registry.py` | Reçete keşfi, çözümleme, çift kayıt hatası |
| `test_recipes.py` | Tek dosyalık reçetelerin ölçüm doğruluğu, adım kaydı, hata yolları |
| `test_disk3_recipe.py` | Disk 3: çeper çıkarımı, altı adım, kukla robotla hizalama, düzlem telafisi |
| `test_api.py` | Ölçüm/reçete/ölçek/ayar/tanı uçları, hata kodları |
| `test_hardware.py` | Lazer ofseti, FR3 istemcisi, kamera kaynak factory'si |

`pytest.ini` yalnızca `tests/` klasörünü toplar — SDK'nın
`fairino_fr3_sdk/example/Test*.py` dosyaları satıcı örneğidir, test değildir ve
gerçek robota bağlanmaya çalışır.

## 4. Tanı

```bash
curl http://localhost:8000/api/health
curl http://localhost:8000/api/diagnostics
```

`/api/diagnostics` tek JSON'da kamera (çözünürlük, son hata), ölçek, robot,
lazer, reçeteler ve ölçüm ayarlarını döner. Şema: `03-API_SPEC.md` §6.

## 5. Log okuma

Loglar INFO seviyesinde terminale yazılır.

| Ne arıyorsunuz? | Logger |
|---|---|
| Keşfedilen reçeteler | `app.recipes.registry` |
| Ölçüm turu (reçete, kare sayısı, mm/px, lazer ofseti) | `app.services.measurement_service` → `measure:` |
| Ölçüm neden başarısız | aynı logger → `measure: NO_OBJECT_DETECTED` |
| Kamera açılma/kopma | `app.services.camera_service` |
| Manuel ölçüm istekleri | `app.routers.measurement` |

## 6. Sık görülen durumlar

| Belirti | Sebep / çözüm |
|---|---|
| `503 CAMERA_NOT_AVAILABLE` | Kaynak yolu/index hatalı ya da kamera başka bir uygulamada açık. `/api/diagnostics` → `camera.last_error`. |
| `400 SCALE_NOT_SET` | Ölçek girilmemiş. Ölçek ekranından mm/px gir. |
| `404 NO_OBJECT_DETECTED` | Kontrast düşük, parça kadraja değiyor veya reçetenin alan eşiği parçaya uygun değil. Şelale ekranında hangi adımda bozulduğuna bak. |
| `422 INSUFFICIENT_VALID_FRAMES` | Kareler arasında parça oynuyor veya parlama var. `frame_interval_ms` artır, aydınlatmayı düzelt. |
| `501 NOT_IMPLEMENTED` | Kinematik kalibrasyon akışı henüz yazılmadı; elle ölçek girişini kullan. |
| Ölçüm değeri sistematik olarak sapıyor | Kademeli parçada `camera_height_mm` / `reference_distance_mm` girilmemiş olabilir; girilmezse yükseklik telafisi uygulanmaz. |
