"""
Kullanıcıya giden hata mesajları — net eylem önerisi (M9 gözlemlenebilirlik).
Kodlar docs/03-API_SPEC.md §5 ile aynı kalır; sadece message metinleri.
"""

CALIBRATION_NOT_SET = (
    "Kalibrasyon yapılmamış. Önce Ayarlar → Referans Ayarla ekranına gidin "
    "ve referans nesneyi (ör. 1 TL) ile kalibre edin."
)

CAMERA_NOT_AVAILABLE = (
    "Kamera bağlantısı yok. USB/CSI kablosunu ve Ayarlar → Kamera "
    "(device_index / capture_backend) ayarını kontrol edin; gerekirse "
    "kamerayı yeniden bağlayıp ayarları kaydedin."
)

CAMERA_FRAME_UNAVAILABLE = (
    "Kamera karesi alınamadı. Bağlantı kopmuş olabilir; birkaç saniye bekleyip "
    "yeniden deneyin veya Ayarlar → Kamera cihazını doğrulayın."
)

NO_OBJECT_DETECTED = (
    "Ölçülecek nesne bulunamadı. Nesneyi kadraja ortalayın; hâlâ yoksa "
    "aydınlatmayı kontrol edin veya Ayarlar → CV Pipeline içinde "
    "invert_binary / threshold_method değerlerini deneyin "
    "(ayrıntı için backend loglarına bakın)."
)

NO_OBJECT_DETECTED_PHOTO = (
    "Foto ölçümünde hiç geçerli frame yok — nesne algılanamadı. "
    "Nesneyi sabitleyin, aydınlatmayı iyileştirin veya "
    "invert_binary / min_contour_area ayarlarını kontrol edin."
)

INSUFFICIENT_VALID_FRAMES = (
    "Yeterli geçerli ölçüm frame'i yok ({valid}/{required}; yakalanan {captured}). "
    "Nesneyi sabit tutun, ışığı iyileştirin veya Ayarlar'da ortalama frame "
    "sayısını / photo_mode_min_valid_frames değerini gözden geçirin."
)

INVALID_UNIT = "Desteklenmeyen birim. Geçerli değerler: mm, cm, inç."

EMPTY_IMAGE = "Boş görüntü yüklendi. Geçerli bir JPEG/PNG dosyası seçin."

UNREADABLE_IMAGE = (
    "Görüntü çözümlenemedi. Dosyanın bozuk olmadığından ve JPEG/PNG "
    "olduğundan emin olun."
)
