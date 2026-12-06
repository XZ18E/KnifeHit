"""Глобальные константы и пути проекта Knife Hit."""
import os
import sys
from pathlib import Path

TITLE = "Knife Hit"
VIRTUAL_W = 540          # логическое разрешение 9:16 — всё рисуется в нём,
VIRTUAL_H = 960          # а затем масштабируется под окно/экран
FPS = 60
SAVE_VERSION = 1

# python-for-android выставляет эти переменные окружения
IS_ANDROID = ("ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ
              or hasattr(sys, "getandroidapilevel"))

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
SOUND_DIR = ASSETS_DIR / "sounds"
IMAGE_DIR = ASSETS_DIR / "images"
FONT_DIR = ASSETS_DIR / "fonts"


def get_save_dir() -> Path:
    """Папка сохранений: %APPDATA%/KnifeHit (Windows), иначе ~/.local/share/KnifeHit.
    Если туда писать нельзя — папка saves/ рядом с игрой."""
    candidates = []
    if IS_ANDROID:
        priv = os.environ.get("ANDROID_PRIVATE") or os.environ.get("ANDROID_APP_PATH")
        if priv:
            candidates.append(Path(priv) / "KnifeHit")
    if os.name == "nt" and os.environ.get("APPDATA"):
        candidates.append(Path(os.environ["APPDATA"]) / "KnifeHit")
    else:
        candidates.append(Path.home() / ".local" / "share" / "KnifeHit")
    candidates.append(BASE_DIR / "saves")
    for c in candidates:
        try:
            c.mkdir(parents=True, exist_ok=True)
            if os.access(c, os.W_OK):
                return c
        except OSError:
            continue
    return BASE_DIR


# ---------------- геометрия игрового поля ----------------
TARGET_CENTER = (270.0, 370.0)
TARGET_RADIUS = 118.0
BOSS_RADIUS = 138.0
KNIFE_READY_TIP_Y = 720.0     # где «лежит» готовый к броску нож (остриё)

# ---------------- нож ----------------
KNIFE_LEN = 146.0             # полная длина
BLADE_LEN = 80.0
BLADE_HIT_W = 14.0            # ширина хитбокса лезвия
HANDLE_HIT_W = 17.0           # ширина хитбокса рукояти
KNIFE_SPEED = 3000.0          # px/с
STICK_DEPTH = 30.0            # на сколько остриё входит в бревно
SPRITE_W = 48
SPRITE_H = 156
TIP_PAD = 4

# ---------------- яблоки ----------------
APPLE_RADIUS = 20.0
APPLE_OFFSET = 12.0           # центр яблока над поверхностью бревна

FIXED_STEP = 1.0 / 240.0      # шаг подсимуляции для точных столкновений
RANDOM_KNIFE_COST = 50
