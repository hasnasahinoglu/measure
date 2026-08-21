"""Görüntü işleme primitifleri — reçetelerin kullandığı ortak yapı taşları.

Bu paket **parçadan bağımsızdır** ve config okumaz: her fonksiyon parametrelerini
çağırandan alır. Parçaya özel eşikler (blur çekirdeği, minimum alan…) ilgili
reçete modülünün içinde yaşar (`app/recipes/parts/`).

- `types.py`     — `Measurement` (ölçüm sonucu veri modeli)
- `geometry.py`  — gri/eşik/morfoloji/kontur + çember & minAreaRect ölçümleri
- `annotate.py`  — fotoğraf üstüne çakışmasız etiketli çizim (4K uyumlu ölçek)
- `aggregate.py` — çoklu kare ölçümlerinin medyanı (outlier eleme)
"""
