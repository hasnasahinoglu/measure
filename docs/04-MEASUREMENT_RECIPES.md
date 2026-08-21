# 04 — Ölçüm Reçeteleri

Bu doküman, eski "tek genel CV pipeline + arayüzden parametre ayarı" modelinin
yerine gelen **reçete** modelini anlatır. Arayüzde blur/eşikleme/morfoloji ayarı
yoktur; bu değerler her parçanın kendi modülünde, o parça için kalibre edilmiş
sabitlerdir.

## 1. Reçete nedir?

`app/recipes/parts/` altındaki bir Python modülü. Tek sorumluluğu: verilen bir
karede o parçanın ölçümlerini üretmek. Kare yakalama, çoklu kare medyanı, JPEG
kodlama, HTTP — hiçbiri reçetenin işi değildir.

```python
from app.recipes.base import MeasurementRecipe, RecipeContext, RecipeResult
from app.recipes.parts._common import SilhouetteParams, extract_silhouette, require_largest_contour
from app.recipes.registry import register
from app.vision import geometry as geo

SILHOUETTE = SilhouetteParams(blur_ksize=7, morph_ksize=5, min_area_ratio=0.003)


@register
class RoundDiskRecipe(MeasurementRecipe):
    name = "round_disk"                 # kalıcı kimlik (config + API)
    display_name = "Yuvarlak Disk"      # açılır listede görünen ad
    description = "Tek seviyeli yuvarlak disk — dış çap ölçümü."
    part_thickness_mm = 4.0             # yükseklik telafisinin girdisi

    def measure(self, ctx: RecipeContext) -> RecipeResult:
        binary = extract_silhouette(ctx, SILHOUETTE)
        contour = require_largest_contour(ctx, binary, SILHOUETTE)

        with ctx.steps.timed("6. Dis cap olcumu") as step:
            center, radius = geo.enclosing_circle(contour)
            step.note = f"cap {radius * 2:.1f} px"
            step.image = geo.draw_contours_preview(ctx.frame, [contour])

        return RecipeResult(
            measurements=[
                ctx.circle("outer_diameter", "Dış çap", center, radius * 2.0)
            ]
        )
```

Dosyayı `parts/` altına koymak yeterlidir: `registry.discover()` açılışta modülü
import eder, `@register` sınıfı kayıt defterine ekler ve reçete arayüzdeki açılır
listede görünür. Mevcut hiçbir kod değişmez (OCP).

Adımları tek dosyaya sığmayan reçeteler kendi paketine yazılır
(`app/recipes/disk3/`). Keşif, `app/recipes/` altındaki paketleri de import
eder; paketin `__init__.py`'si reçete sınıfını içe aktardığı sürece kayıt
otomatiktir.

## 2. `RecipeContext` — enjekte edilenler

| Alan / metot | Anlam |
|---|---|
| `ctx.frame` | Ham BGR kare (tam çözünürlük) |
| `ctx.unit` | Hedef birim (`mm`/`cm`/`inç`) |
| `ctx.base_mm_per_px` | Kalibrasyon ölçeği |
| `ctx.mm_per_px` | Reçetenin nominal kalınlığına göre düzeltilmiş ölçek |
| `ctx.mm_per_px_at(t)` | `t` mm yüksekliğindeki bir yüzey için ölçek |
| `ctx.to_unit(px, t)` | Piksel uzunluğunu birime çevirir |
| `ctx.circle(id, label, center_px, diameter_px, thickness_mm=…)` | Daire ölçümü üretir |
| `ctx.segment(id, label, from_px, to_px, thickness_mm=…)` | Doğru parçası ölçümü üretir |
| `ctx.steps` | Adım kaydedici (şelale) |
| `ctx.laser_offset_mm` | Lazerden (veya config'ten) gelen Z ofseti |
| `ctx.robot`, `ctx.laser` | Portlar; yalnızca ihtiyaç varsa kullanılır. `robot` bir turda **yalnızca ilk kareye** verilir |
| `ctx.extras` | Config'ten enjekte edilen makineye özgü değerler: `robot_axis_map`, `plane_z_mm` |

Reçete somut donanım sınıfı ya da config dosyası tanımaz — hepsi bağlamdan gelir.

## 3. Ölçüm tipleri

`Measurement.kind` iki değer alır:

- **`circle`** — merkez + çap. `value_px` çaptır, `center_px` doludur.
- **`segment`** — `from_px` → `to_px` doğru parçası. `value_px` uzunluktur.

Düz kenarlı parçalarda çap/çevre yaklaşımı yerine **`cv2.minAreaRect`**
kullanılır (`geo.min_area_rect_axes`): parça hafif dönük yerleştirilse bile en ve
boy doğru çıkar. Eksene hizalı bounding box bu durumda sistematik olarak büyük
ölçer, bu yüzden kullanılmaz.

## 4. Ortak adımlar (`parts/_common.py`)

`extract_silhouette(ctx, params)` şu sırayı uygular ve her adımı şelaleye yazar:

1. Gri tonlama
2. Gürültü azaltma (Gaussian blur, tek sayı çekirdek)
3. Otsu eşikleme + **polarite normalizasyonu** (parça beyaz, zemin siyah)
4. Morfoloji: kapat (delik/boşluk kapama) + aç (gürültü temizleme)

`require_largest_contour` / `require_object_with_holes` konturları filtreler:

- **Alan eşikleri oran olarak verilir** (`min_area_ratio`, `max_area_ratio`).
  Böylece aynı reçete 1 MP önizlemede ve 8 MP ham karede aynı davranır.
- `exclude_border=True` kadraja değen konturları atar: yarısı görünen bir parça
  ölçülmez, sessizce yanlış değer üretmez.

Parça bulunamazsa `MeasurementFailedError` → API `404 NO_OBJECT_DETECTED`.

## 5. Kademeli parçalar (Z ekseni)

Reçetenin asıl gerekçesi budur. `stepped_ring` örneği: dış bilezik 12 mm, iç omuz
6 mm yüksekliktedir; ikisi kameraya farklı mesafededir.

```python
ctx.circle("outer_diameter", "Dış çap", c1, d1, thickness_mm=12.0)
ctx.circle("inner_diameter", "İç delik çapı", c2, d2, thickness_mm=6.0)
```

Her ölçüm kendi yüzeyinin ölçeğiyle hesaplanır (`height_compensation`):

```
çalışma_mesafesi = camera_height_mm − (kalınlık + laser_offset_mm)
mm_per_px(yüzey) = base_mm_per_px × çalışma_mesafesi / reference_distance_mm
```

`camera_height_mm` veya `reference_distance_mm` config'te boşsa telafi
uygulanmaz; ölçek aynen kullanılır (yanlış düzeltmeden iyidir).

### Disk 3: altı adımlı akış

`recipes/disk3/` bu fikrin en geniş uygulamasıdır: parçanın üç çeperi üç ayrı
yükseklikte durur (disk üst yüzeyi, pah bandı, cep tabanı). Akış
`steps.py` içindeki altı fonksiyondan oluşur; `recipe.py` yalnızca sırayı
(`STEPS` demeti) tanımlar.

| Adım | Girdi → Çıktı |
|---|---|
| `rough_center` | kare → kaba merkez (px). Otsu + en büyük kontur; hizalama için yeterli |
| `align_robot` | merkez sapması → robot bağıl hareketi. Kare zaten çekildiği için düzeltme **sonraki** turda görünür (tur tur kapalı çevrim) |
| `subpixel_edges` | kare → üç alt-piksel çeper (`edges.py`: eşik + `fitLine` + `fitEllipse`) |
| `get_laser_targets` | çeperler → düzlemler ve her düzlemde kenarlardan uzak örnek noktalar |
| `measure_z` | hedefler → düzlem Z'leri. Canlı lazer → `laser.manual_plane_z_mm` → 0 mm sırasıyla denenir |
| `calculate_real_dimensions` | çeper + düzlem Z → `ctx.circle/segment(..., thickness_mm=Z)` ile mm ölçümler |

Robot ya da lazer yoksa akış durmaz: hizalama atlanır, Z değerleri config'ten
okunur ve durum `notes` ile operatöre bildirilir. Lazer canlı okumaya
geçtiğinde yalnızca 5. adımın içi değişir.

## 6. Adım kaydı (şelale)

```python
with ctx.steps.timed("6. Dis cap olcumu") as step:
    ...
    step.note = f"cap {d:.1f} px"   # başlığa eklenir
    step.image = onizleme           # atanmazsa adım kaydedilmez
```

- Süre otomatik ölçülür ve yanıtın `steps[].time_ms` alanına yazılır.
- Adım adları **ASCII** yazılır (`"Gurultu azaltma"`): bu metinler OpenCV ile
  görüntü üzerine de basılabildiği için Türkçe karakterler bozulur.
- Adım kaydı yalnızca **temsilci kare** için açılır; diğer karelerde kapalıdır,
  bu yüzden ek bellek/kopya maliyeti yoktur.

## 7. Çoklu kare ve medyan (`vision/aggregate.py`)

`POST /api/measure` N kare yakalar, her kareyi bağımsız ölçer, sonra:

1. Ölçüm kimliği (`id`) bazında **medyan** alınır.
2. Yalnızca birden fazla karede görülen kimlikler tutulur — tek karede beliren
   "hayalet" ölçüm elenir.
3. Medyana en yakın kare **temsilci** seçilir; sonuç fotoğrafı ve şelale bu kareden
   üretilir. Böylece gösterilen görüntü ile sayılar tutarlıdır.
4. Geçerli kare sayısı `min_valid_frames` altındaysa hata (`422`), sonuç
   uydurulmaz.

Medyan (ortalama değil) tercih edilir: tek karedeki parlama/gölge kaynaklı sapma
sonucu etkilemez.

## 8. Etiketleme (`vision/annotate.py`)

- Yazı boyutu, çizgi kalınlığı ve kenar boşluğu **kare boyutuna göre ölçeklenir**;
  4K karede de aynı görsel oranlar korunur.
- Etiket yerleşimi çakışma alanını en küçükleyen adaydan seçilir: üst üste binen
  ölçüm etiketi olmaz, etiketler kare dışına taşmaz.
- Etiket metinleri ASCII'ye çevrilir (OpenCV Türkçe karakter basamaz).
- Çizim daima kopya üzerinde yapılır; ham kare değiştirilmez.

## 9. Yeni reçete yazma listesi

1. `app/recipes/parts/<parca>.py` (ya da adımları çoksa `app/recipes/<parca>/`
   paketi) oluştur, `@register` ile sınıfı kaydet.
2. `name` (kalıcı, değiştirilmez), `display_name`, `description`,
   `part_thickness_mm` alanlarını doldur.
3. Siluet parametrelerini modül düzeyinde bir `SilhouetteParams` sabiti yap;
   eşikleri o parça üzerinde test ederek kalibre et.
4. Ölçümleri `ctx.circle` / `ctx.segment` ile üret; kademeli yüzeyler için
   `thickness_mm` geç.
5. Her anlamlı adımı `ctx.steps.timed(...)` ile kaydet (operatör hatayı burada
   görecek).
6. Belirsizlik varsa `RecipeResult.notes` ile operatöre uyarı bırak (ör. beklenen
   dairesellik tutmadı).
7. `backend/tests/test_recipes.py` (paket ise kendi test dosyası, ör.
   `test_disk3_recipe.py`) içine sentetik kareyle bir test ekle.
