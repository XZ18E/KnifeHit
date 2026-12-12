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


BUNDLED_SCALE = 1.14           # Lilita One визуально мельче Arial Black


def get_font(size):
    global _font_path
    if _font_path == "unset":
        _font_path = _find_font_path()
    f = _fonts.get(size)
    if f is None:
        bundled = bool(_font_path) and str(C.FONT_DIR) in str(_font_path)
        px = int(size * BUNDLED_SCALE) if bundled else (size if _font_path else int(size * 1.2))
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


def gradient_text(text, size, top, bottom, outline=(60, 24, 20), ow=None, shine=True):
    """Текст с вертикальным градиентом, обводкой и бликом (для логотипа/заголовков)."""
    ow = max(2, size // 17) if ow is None else ow
    key = ("grad", text, size, top, bottom, outline, ow, shine)
    img = _cache.get(key)
    if img is not None:
        return img
    font = get_font(size)
    base = font.render(text, True, (255, 255, 255))
    w, h = base.get_size()
    grad = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        pygame.draw.line(grad, c, (0, y), (w, y))
    if shine:                                  # блик на верхней половине букв
        hl = pygame.Surface((w, h // 2), pygame.SRCALPHA)
        hl.fill((255, 255, 255, 50))
        grad.blit(hl, (0, 0))
    grad.blit(base, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    edge = font.render(text, True, outline)
    out = pygame.Surface((w + 2 * ow, h + 2 * ow + ow + 3), pygame.SRCALPHA)
    offs = [(dx, dy) for dx in range(-ow, ow + 1) for dy in range(-ow, ow + 1) if dx * dx + dy * dy <= ow * ow + 1]
    for dx, dy in offs:
        out.blit(edge, (ow + dx, ow + dy + ow + 3))
    for dx, dy in offs:
        out.blit(edge, (ow + dx, ow + dy))
    out.blit(grad, (ow, ow))
    if len(_cache) > 700:
        _cache.clear()
    _cache[key] = out
    return out
