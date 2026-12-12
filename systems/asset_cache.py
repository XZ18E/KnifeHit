"""Дисковый кеш процедурной графики.

Спрайты рисуются кодом, и на телефоне это медленно (секунды при первом открытии
экрана). Готовые PNG лежат в assets/images/cache (поставляются с игрой) и
в папке сохранений (дозаписываются). Ключ кеша включает CACHE_VERSION:
меняете графику — увеличьте версию и выполните  python tools/warm_cache.py
"""
import hashlib
import logging
import os
import pygame
import config as C

log = logging.getLogger("knifehit.cache")

CACHE_VERSION = "v3"
_user_dir = None


def shipped_dir():
    return C.IMAGE_DIR / "cache"


def user_dir():
    global _user_dir
    if _user_dir is None:
        try:
            d = C.get_save_dir() / "cache"
            d.mkdir(parents=True, exist_ok=True)
            _user_dir = d
        except OSError:
            _user_dir = False
    return _user_dir or None


def filename(key):
    text = CACHE_VERSION + repr(key)
    head = str(key[0]) if isinstance(key, tuple) and key else "x"
    head = "".join(ch for ch in head if ch.isalnum() or ch in "_-")[:16]
    return f"{head}-{hashlib.sha1(text.encode('utf-8')).hexdigest()[:16]}.png"


def _has_display():
    try:
        return pygame.display.get_surface() is not None
    except pygame.error:
        return False


def load(key, opaque=False):
    name = filename(key)
    for d in (shipped_dir(), user_dir()):
        if d is None:
            continue
        p = d / name
        if p.is_file():
            try:
                img = pygame.image.load(str(p))
                if _has_display():
                    img = img.convert() if opaque else img.convert_alpha()
                return img
            except (pygame.error, OSError) as e:
                log.warning("Кеш %s повреждён: %s", name, e)
    return None


def store(key, surf):
    """Пишет в папку игры при WARM=1 (сборка кеша), иначе в папку сохранений."""
    d = shipped_dir() if os.environ.get("KNIFEHIT_WARM") == "1" else user_dir()
    if d is None:
        return
    try:
        d.mkdir(parents=True, exist_ok=True)
        pygame.image.save(surf, str(d / filename(key)))
    except (pygame.error, OSError) as e:
        log.debug("Не удалось записать кеш: %s", e)
