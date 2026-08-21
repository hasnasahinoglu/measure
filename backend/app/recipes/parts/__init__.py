"""Somut ölçüm reçeteleri.

Bu paketteki her modül `@register` ile bir `MeasurementRecipe` kaydeder ve
otomatik olarak arayüzdeki açılır listede görünür. Alt çizgi ile başlayan
modüller (`_common.py`) keşif dışıdır — paylaşılan yardımcılar oraya konur.

Yeni parça eklemek: bu klasöre `<parca_adi>.py` dosyası aç, `MeasurementRecipe`
alt sınıfı yaz, `@register` ile işaretle. Başka hiçbir dosya değişmez.
"""
