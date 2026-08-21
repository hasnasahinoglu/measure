"""Kullanıcıya giden hata mesajları — her biri net bir eylem önerir.

Hata **kodları** `docs/03-API_SPEC.md` ile birebir aynıdır; burada yalnızca
operatörün göreceği metinler tutulur.
"""

SCALE_NOT_SET = (
    "Ölçek (mm/piksel) tanımlı değil. Ölçek sekmesinden değeri girin; kinematik "
    "kalibrasyon devreye girdiğinde bu değer otomatik hesaplanacak."
)

CAMERA_NOT_AVAILABLE = (
    "Kamera bağlantısı yok. Basler kamerasının güç/ağ kablosunu kontrol edin; "
    "sorun sürerse config.json → camera bölümünü (source, serial_number) bir "
    "teknisyene kontrol ettirin."
)

CAMERA_FRAME_UNAVAILABLE = (
    "Kamera karesi alınamadı. Bağlantı kopmuş olabilir; birkaç saniye bekleyip "
    "yeniden deneyin."
)

NO_OBJECT_DETECTED = (
    "Ölçülecek parça bulunamadı. Parçayı kadraja ortalayın, aydınlatmayı "
    "kontrol edin ve navbardan doğru reçetenin seçili olduğundan emin olun. "
    "Hangi adımda bozulduğunu görmek için Ölçüm Adımları sayfasına bakın."
)

RECIPE_NOT_FOUND = "Reçete bulunamadı: {name}"

NO_RECIPES_AVAILABLE = (
    "Hiç reçete kayıtlı değil. backend/app/recipes/parts/ altına bir reçete "
    "modülü eklenmeli."
)

INSUFFICIENT_VALID_FRAMES = (
    "Yeterli geçerli ölçüm karesi yok ({valid}/{required}; yakalanan {captured}). "
    "Parçayı sabit tutun, ışığı iyileştirin veya Ayarlar'da "
    "measurement.min_valid_frames değerini gözden geçirin."
)

INVALID_UNIT = "Desteklenmeyen birim. Geçerli değerler: mm, cm, inç."

ROBOT_UNAVAILABLE = (
    "Robot bağlantısı kurulamadı. FR3 kontrolcüsünün açık ve ağda erişilebilir "
    "olduğunu doğrulayın (config.json → robot.ip)."
)

LASER_UNAVAILABLE = (
    "Lazer sensörü okunamadı. Değer manuel girişten alınacak "
    "(config.json → laser.manual_distance_mm / static_offset_mm)."
)

KINEMATIC_CALIBRATION_NOT_IMPLEMENTED = (
    "Kinematik kalibrasyon akışı henüz uygulanmadı. Şimdilik ölçek değerini "
    "Ölçek sekmesinden elle girin (bkz. docs/06-TASKS.md)."
)
