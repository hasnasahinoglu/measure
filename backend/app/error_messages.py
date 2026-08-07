"""
Kullanıcıya giden hata mesajları — net eylem önerisi (M9 gözlemlenebilirlik).
Kodlar docs/03-API_SPEC.md §5 ile aynı kalır; sadece message metinleri.
"""

CALIBRATION_NOT_SET = (
    "Kalibrasyon yapılmamış. Üstteki Kalibrasyon (Referans Ayarla) "
    "sekmesinden referans nesneyi kalibre edin veya navbardan uygun "
    "bir Reçete seçin."
)

CAMERA_NOT_AVAILABLE = (
    "Kamera bağlantısı yok. USB/CSI kablosunu kontrol edin; sorun sürerse "
    "device_index / capture_backend ayarlarını (config.json) bir "
    "teknisyene kontrol ettirin."
)

CAMERA_FRAME_UNAVAILABLE = (
    "Kamera karesi alınamadı. Bağlantı kopmuş olabilir; birkaç saniye bekleyip "
    "yeniden deneyin veya kamera bağlantısını doğrulayın."
)

NO_OBJECT_DETECTED = (
    "Ölçülecek nesne bulunamadı. Nesneyi kadraja ortalayın; hâlâ yoksa "
    "aydınlatmayı kontrol edin veya üstteki Reçete / Pipeline sekmesinde "
    "invert_binary / threshold_method değerlerini deneyin "
    "(ayrıntı için backend loglarına bakın)."
)

CALIBRATION_AUTO_FIT_NO_OBJECT = (
    "Otomatik Bul: referans nesne fotoğrafta algılanamadı. Nesnenin net, "
    "kadrajın içinde ve zeminle kontrastlı olduğundan emin olun; gerekirse "
    "'Yeniden Çek' ile fotoğrafı yenileyin veya çemberi elle konumlandırın."
)

RECIPE_NOT_FOUND = "Reçete bulunamadı: {name}"

RECIPE_ALREADY_EXISTS = (
    "\"{name}\" adında bir reçete zaten var. Farklı bir isim seçin veya "
    "\"Kaydet (Üzerine Yaz)\" kullanın."
)

NO_OBJECT_DETECTED_PHOTO = (
    "Burst ölçümde hiç geçerli kare yok — nesne algılanamadı. "
    "Nesneyi sabitleyin, aydınlatmayı iyileştirin veya "
    "invert_binary / min_contour_area ayarlarını kontrol edin."
)

INSUFFICIENT_VALID_FRAMES = (
    "Yeterli geçerli ölçüm karesi yok ({valid}/{required}; yakalanan {captured}). "
    "Nesneyi sabit tutun, ışığı iyileştirin veya Ayarlar'da "
    "measurement.burst_min_valid_frames değerini gözden geçirin."
)

INVALID_UNIT = "Desteklenmeyen birim. Geçerli değerler: mm, cm, inç."

EMPTY_IMAGE = "Boş görüntü yüklendi. Geçerli bir JPEG/PNG dosyası seçin."

UNREADABLE_IMAGE = (
    "Görüntü çözümlenemedi. Dosyanın bozuk olmadığından ve JPEG/PNG "
    "olduğundan emin olun."
)
