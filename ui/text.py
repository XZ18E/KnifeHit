"""Рендер текста с обводкой и кэшем."""
import pygame
import config as C

_font_path = "unset"
_fonts = {}
_cache = {}


def _find_font_path():
    for pat in ("*.ttf", "*.otf"):
        for p in sorted(C.FONT_DIR.glob(pat)):
            return str(p)
    for name in ("arialblack", "impact", "segoeuiblack", "verdana", "arial"):
        try:
            p = pygame.font.match_font(name)
        except Exception:                                      # noqa: BLE001
            p = None
        if p:
            return p
    return None


def get_font(size):
    global _font_path
    if _font_path == "unset":
        _font_path = _find_font_path()
    f = _fonts.get(size)
    if f is None:
        px = size if _font_path else int(size * 1.2)
        try:
            f = pygame.font.Font(_font_path, px)
        except Exception:                                      # noqa: BLE001
            f = pygame.font.Font(None, int(size * 1.2))
        _fonts[size] = f
    return f


def render(text, size, color=(255, 255, 255), outline=(35, 20, 45), ow=None, shadow=True):
    ow = max(1, size // 14) if ow is None else ow
    key = (text, size, color, outline, ow, shadow)
    img = _cache.get(key)
    if img is not None:
        return img
    font = get_font(size)
    base = font.render(text, True, color)
    if not outline:
        img = base
    else:
        w, h = base.get_size()
        sh = ow + 2 if shadow else 0
        img = pygame.Surface((w + 2 * ow, h + 2 * ow + sh), pygame.SRCALPHA)
        edge = font.render(text, True, outline)
        offs = [(dx, dy) for dx in range(-ow, ow + 1) for dy in range(-ow, ow + 1) if dx * dx + dy * dy <= ow * ow + 1]
        if shadow:
            for dx, dy in offs:
                img.blit(edge, (ow + dx, ow + dy + sh))
        for dx, dy in offs:
            img.blit(edge, (ow + dx, ow + dy))
        img.blit(base, (ow, ow))
    if len(_cache) > 700:
        _cache.clear()
    _cache[key] = img
    return img


def draw_text(surf, text, size, pos, anchor="center", color=(255, 255, 255), outline=(35, 20, 45),
              ow=None, shadow=True, alpha=255):
    img = render(str(text), int(size), tuple(color), outline, ow, shadow)
    if alpha < 255:
        img = img.copy()
        img.set_alpha(alpha)
    r = img.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
    surf.blit(img, r)
    return r


def text_width(text, size):
    return get_font(int(size)).size(str(text))[0]
