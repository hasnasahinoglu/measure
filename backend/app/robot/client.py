"""Fairino FR3 istemcisi — `RobotArm` portunun tek uygulaması.

`.cursorrules` KURAL 1: bu dosya SDK'ya doğrudan dokunan **tek** yerdir ve
`fairino_fr3_sdk/example/` altındaki kalıbı birebir izler:

    from fairino import Robot            # örneklerin import biçimi
    robot = Robot.RPC("192.168.58.2")    # bağlantı __init__ içinde kurulur
    if robot.is_conect: ...              # SDK'daki yazım (is_connect DEĞİL)
    error = robot.MoveL(...)             # komut → tek int hata kodu, 0 = başarı
    error, pose = robot.GetActualTCPPose()   # sorgu → (hata kodu, veri)

SDK bir `fairino` paketi olarak kurulmuş olabilir; kurulu değilse depodaki
vendor kopyası (`fairino_fr3_sdk/Robot.py`) doğrudan dosyadan yüklenir. Her iki
yolda da aynı `RPC` sınıfı kullanılır.
"""

from __future__ import annotations

import importlib.util
import logging
import sys
import threading
from pathlib import Path
from typing import Any, Optional

from app.hardware.interfaces import HardwareError, HardwareUnavailableError, Pose

logger = logging.getLogger(__name__)

SDK_DIR = Path(__file__).resolve().parent / "fairino_fr3_sdk"
SDK_MODULE_PATH = SDK_DIR / "Robot.py"
_VENDOR_MODULE_NAME = "kumpas_fairino_robot_sdk"

_sdk_module: Any = None
_sdk_lock = threading.Lock()


def load_robot_sdk() -> Any:
    """SDK'nın `Robot` modülünü döner (bir kez yüklenir, sonra cache'lenir)."""
    global _sdk_module
    with _sdk_lock:
        if _sdk_module is not None:
            return _sdk_module

        try:  # SDK örneklerinin beklediği kurulum
            from fairino import Robot as installed_sdk  # type: ignore import-not-found

            _sdk_module = installed_sdk
            logger.info("Fairino SDK 'fairino' paketinden yüklendi.")
            return _sdk_module
        except Exception:
            logger.info("'fairino' paketi bulunamadı — depodaki vendor SDK kullanılacak.")

        if not SDK_MODULE_PATH.exists():
            raise HardwareUnavailableError(
                f"Fairino SDK bulunamadı: {SDK_MODULE_PATH}"
            )
        spec = importlib.util.spec_from_file_location(_VENDOR_MODULE_NAME, SDK_MODULE_PATH)
        if spec is None or spec.loader is None:  # pragma: no cover — dosya bozuksa
            raise HardwareUnavailableError(f"Fairino SDK yüklenemedi: {SDK_MODULE_PATH}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[_VENDOR_MODULE_NAME] = module
        try:
            spec.loader.exec_module(module)
        except Exception as exc:  # pragma: no cover — SDK ortam bağımlılıkları
            sys.modules.pop(_VENDOR_MODULE_NAME, None)
            raise HardwareUnavailableError(f"Fairino SDK yüklenemedi: {exc}") from exc
        _sdk_module = module
        return _sdk_module


class FairinoFR3Arm:
    """Fairino FR3 robot kolu adapter'ı.

    Bağlantı kurulur ama servo **otomatik enable edilmez**: fiziksel hareket
    riski taşıyan işlemler ayrı ve açık çağrılar (`enable()`, `move_*`) ile
    yapılır. Her SDK çağrısının dönüşü kontrol edilir; hata kodu asla sessizce
    yutulmaz.
    """

    name = "fairino_fr3"

    def __init__(self, cfg: dict[str, Any]) -> None:
        self._cfg = dict(cfg)
        self._rpc: Any = None
        self._lock = threading.Lock()

    # ---------------------------------------------------------------- yardımcı
    @property
    def ip(self) -> str:
        return str(self._cfg.get("ip", "192.168.58.2"))

    @property
    def tool(self) -> int:
        return int(self._cfg.get("tool", 0))

    @property
    def user(self) -> int:
        return int(self._cfg.get("user", 0))

    @property
    def default_vel(self) -> float:
        return float(self._cfg.get("default_vel", 20.0))

    def _require_rpc(self) -> Any:
        if self._rpc is None:
            raise HardwareUnavailableError("Robot bağlı değil (önce connect()).")
        return self._rpc

    @staticmethod
    def _error_code(ret: Any) -> int:
        """Komut dönüşünden hata kodunu çıkarır (int veya tuple ilk elemanı)."""
        if isinstance(ret, (tuple, list)):
            return int(ret[0]) if ret else -1
        return int(ret)

    def _check(self, ret: Any, what: str) -> None:
        """Komut metodu sözleşmesi: `0` başarı, diğer her şey hata."""
        code = self._error_code(ret)
        if code != 0:
            raise HardwareError(f"{what} başarısız — Fairino hata kodu {code}")

    def _query(self, ret: Any, what: str) -> Any:
        """Sorgu metodu sözleşmesi: `(hata kodu, veri)`."""
        if not isinstance(ret, (tuple, list)) or len(ret) < 2:
            raise HardwareError(f"{what} beklenmeyen yanıt döndürdü: {ret!r}")
        code = int(ret[0])
        if code != 0:
            raise HardwareError(f"{what} başarısız — Fairino hata kodu {code}")
        return ret[1]

    # ------------------------------------------------------------- bağlantı
    def connect(self) -> None:
        sdk = load_robot_sdk()
        with self._lock:
            if self._rpc is not None:
                return
            try:
                rpc = sdk.RPC(self.ip)
            except Exception as exc:
                raise HardwareUnavailableError(
                    f"Robot bağlantısı kurulamadı ({self.ip}): {exc}"
                ) from exc
            # SDK'daki alan adı 'is_conect' (yazım hatası SDK'ya ait, korunur).
            if not bool(getattr(rpc, "is_conect", False)):
                raise HardwareUnavailableError(f"Robot bağlantısı reddedildi ({self.ip}).")
            self._rpc = rpc
            logger.info("Fairino FR3 bağlandı: %s", self.ip)

    def disconnect(self) -> None:
        with self._lock:
            rpc, self._rpc = self._rpc, None
        if rpc is None:
            return
        try:
            rpc.CloseRPC()
        except Exception as exc:  # pragma: no cover — donanıma bağlı
            logger.warning("CloseRPC sırasında hata: %s", exc)

    def is_connected(self) -> bool:
        rpc = self._rpc
        return rpc is not None and bool(getattr(rpc, "is_conect", False))

    # --------------------------------------------------------------- durum
    def get_pose(self) -> Pose:
        """Güncel TCP pozu (mm / derece)."""
        rpc = self._require_rpc()
        data = self._query(rpc.GetActualTCPPose(), "GetActualTCPPose")
        return Pose.from_sequence(data)

    def get_joint_positions(self) -> list[float]:
        """Eksen açıları (derece)."""
        rpc = self._require_rpc()
        data = self._query(rpc.GetActualJointPosDegree(), "GetActualJointPosDegree")
        return [float(v) for v in data]

    # ------------------------------------------------------------- hareket
    def enable(self, state: bool = True) -> None:
        """Servo enable/disable — fiziksel hareket öncesi açıkça çağrılır."""
        rpc = self._require_rpc()
        self._check(rpc.RobotEnable(1 if state else 0), "RobotEnable")

    def set_auto_mode(self) -> None:
        """Otomatik moda geçer (`Mode(0)` — SDK örneklerindeki kullanım)."""
        rpc = self._require_rpc()
        self._check(rpc.Mode(0), "Mode(auto)")

    def move_linear(self, pose: Pose, vel: Optional[float] = None) -> None:
        """Kartezyen doğrusal hareket — `MoveL(desc_pos, tool, user, vel=…)`."""
        rpc = self._require_rpc()
        speed = float(self.default_vel if vel is None else vel)
        self._check(
            rpc.MoveL(pose.as_list(), self.tool, self.user, vel=speed),
            f"MoveL({pose.as_list()})",
        )

    def move_relative(
        self,
        dx: float = 0.0,
        dy: float = 0.0,
        dz: float = 0.0,
        vel: Optional[float] = None,
    ) -> None:
        """Mevcut pozdan bağıl doğrusal hareket.

        Kinematik kalibrasyonun temel adımı: kamera sabitken robotu X/Y'de
        bilinen bir mesafe kaydırıp görüntüdeki piksel kaymasını ölçmek.
        """
        target = self.get_pose().shifted(dx, dy, dz)
        self.move_linear(target, vel=vel)

    def stop(self) -> None:
        rpc = self._require_rpc()
        self._check(rpc.StopMotion(), "StopMotion")

    # ---------------------------------------------------------------- tanı
    def describe(self) -> dict[str, Any]:
        info: dict[str, Any] = {
            "name": self.name,
            "ip": self.ip,
            "tool": self.tool,
            "user": self.user,
            "default_vel": self.default_vel,
            "is_connected": self.is_connected(),
            "pose": None,
        }
        if self.is_connected():
            try:
                pose = self.get_pose()
                info["pose"] = pose.as_list()
            except HardwareError as exc:
                info["error"] = str(exc)
        return info


def create_robot_arm(cfg: dict[str, Any]) -> FairinoFR3Arm:
    """Factory — ileride başka bir robot markası eklenirse tek değişecek yer."""
    return FairinoFR3Arm(cfg)
