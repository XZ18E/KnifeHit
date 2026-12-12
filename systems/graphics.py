"""Процедурная графика игры: бревно, боссы, яблоки, фоны, кнопки, иконки.
Всё рисуется кодом (с суперсэмплингом для гладких краёв) и кэшируется."""
import math
import random
import pygame
from pygame import Surface, SRCALPHA
import config as C
from game.utils import mix, lighten, darken
from systems import knife_art, asset_cache

_cache = {}


def cached(key, fn, disk=True, opaque=False):
    """Кеш в памяти -> кеш на диске -> рисуем заново (и сохраняем на диск)."""
    v = _cache.get(key)
    if v is None:
        if disk:
            v = asset_cache.load(key, opaque)
        if v is None:
            v = fn()
            if disk:
                asset_cache.store(key, v)
        _cache[key] = v
    return v


def new_surface(w, h):
    return Surface((int(w), int(h)), SRCALPHA)


def supersample(w, h, draw, S=3):
    big = Surface((int(w * S), int(h * S)), SRCALPHA)
    draw(big, S)
    return pygame.transform.smoothscale(big, (int(w), int(h)))


def vgradient(w, h, top, bottom):
    s = Surface((w, h))
    for y in range(h):
        pygame.draw.line(s, mix(top, bottom, y / max(1, h - 1)), (0, y), (w, y))
    return s


def soft_blob(size, color, max_alpha, power=2.0):
    """Мягкое круглое пятно (радиальный градиент по альфе)."""
    s = new_surface(size, size)
    c = size // 2
    steps = max(8, c // 2)
    for i in range(steps, 0, -1):
        r = int(c * i / steps)
        a = int(max_alpha * (1 - i / steps) ** power)
        pygame.draw.circle(s, (*color[:3], a), (c, c), r)
    return s


# =====================================================================
# Фоны
# =====================================================================
THEMES = [
    {"top": (58, 62, 128), "bottom": (130, 72, 150), "accent": (255, 200, 120)},
    {"top": (22, 96, 110), "bottom": (18, 38, 74), "accent": (120, 240, 230)},
    {"top": (130, 52, 70), "bottom": (44, 20, 56), "accent": (255, 150, 140)},
    {"top": (52, 108, 70), "bottom": (18, 46, 44), "accent": (190, 255, 150)},
    {"top": (200, 118, 62), "bottom": (96, 42, 62), "accent": (255, 220, 140)},
    {"top": (44, 56, 84), "bottom": (14, 14, 32), "accent": (150, 180, 255)},
]


ART_H = 1300                                   # высота арта фона: хватает для самых вытянутых телефонов
ART_OFF = (ART_H - C.VIRTUAL_H) // 2          # смещение «дизайн-области» 540x960 внутри арта
THEME_NAMES = ["Dusk", "Lagoon", "Ember", "Forest", "Sunset", "Midnight"]


def make_background(theme):
    """Фон 540x1300: градиент, боке, лучи, кольца вокруг мишени, ромбовидный узор, виньетка."""
    def build():
        t = THEMES[theme % len(THEMES)]
        w, h = C.VIRTUAL_W, ART_H
        bg = vgradient(w, h, t["top"], t["bottom"])
        rng = random.Random(theme * 31 + 7)
        ov = new_surface(w, h)
        for i in range(-3, 9):                                 # диагональные лучи
            x = i * 90
            pygame.draw.polygon(ov, (*t["accent"], 9), [(x, 0), (x + 46, 0), (x + 46 + 380, h), (x + 380, h)])
        for gx in range(0, w + 60, 54):                        # лёгкий ромбовидный узор
            for gy in range(0, h + 60, 54):
                ox = 27 if (gy // 54) % 2 else 0
                pygame.draw.polygon(ov, (255, 255, 255, 11), [(gx + ox, gy - 4), (gx + ox + 4, gy), (gx + ox, gy + 4), (gx + ox - 4, gy)])
        for _ in range(24):                                    # боке
            r = rng.randint(26, 100)
            pygame.draw.circle(ov, (*t["accent"], rng.randint(8, 22)), (rng.randint(0, w), rng.randint(0, h)), r)
        cx, cy = C.TARGET_CENTER[0], C.TARGET_CENTER[1] + ART_OFF
        for rr, a in ((205, 22), (265, 15), (335, 10), (415, 7)):   # «волны» вокруг мишени
            pygame.draw.circle(ov, (*t["accent"], a), (cx, cy), rr, 3)
        bg.blit(ov, (0, 0))
        spot = soft_blob(900, t["accent"], 78, 1.6)
        bg.blit(spot, (cx - 450, cy - 450))
        floor = soft_blob(700, t["accent"], 46, 1.4)           # тёплое свечение снизу
        bg.blit(floor, (270 - 350, ART_H - 330))
        bg.blit(vignette((w, h)), (0, 0))
        return bg
    return cached(("bg2", theme % len(THEMES)), build, opaque=True)


def draw_background(surf, theme, virtual_h):
    """Рисует фон на всю виртуальную поверхность 540xvirtual_h (дизайн-область по центру)."""
    art = make_background(theme)
    surf.blit(art, (0, -((ART_H - virtual_h) // 2)))


def vignette(size):
    def build():
        w, h = size
        s = new_surface(w, h)
        steps = 44
        for i in range(steps):
            k = i / steps
            a = int(125 * (1 - k) ** 2)
            r = pygame.Rect(0, 0, int(w * (1.55 - 0.55 * k)), int(h * (1.35 - 0.35 * k)))
            r.center = (w // 2, h // 2)
            pygame.draw.ellipse(s, (0, 0, 14, a), r)
        return s
    return cached(("vignette", size), build, disk=False)


# =====================================================================
# Бревно
# =====================================================================
LOG_SKINS = [
    {"light": (226, 176, 112), "mid": (196, 140, 84), "dark": (150, 98, 54), "bark": (96, 60, 34), "bark2": (126, 82, 46)},
    {"light": (236, 196, 140), "mid": (212, 160, 104), "dark": (166, 112, 70), "bark": (110, 70, 44), "bark2": (140, 96, 58)},
    {"light": (206, 150, 110), "mid": (176, 112, 76), "dark": (132, 78, 52), "bark": (84, 48, 34), "bark2": (112, 66, 44)},
    {"light": (222, 190, 130), "mid": (190, 154, 96), "dark": (140, 108, 62), "bark": (92, 70, 40), "bark2": (120, 92, 52)},
]


def make_log(radius, skin=0):
    def build():
        sk = LOG_SKINS[skin % len(LOG_SKINS)]
        size = int(radius * 2 + 10)
        S = 2
        c = size * S // 2
        r = int(radius * S)
        rng = random.Random(int(radius) * 13 + skin)
        s = new_surface(size * S, size * S)
        pygame.draw.circle(s, darken(sk["bark"], 0.35), (c, c), r)
        pygame.draw.circle(s, sk["bark"], (c, c), r - 2 * S)
        for _ in range(110):                                   # кора
            a = rng.uniform(0, 6.283)
            r1, r2 = r - rng.uniform(5, 12) * S, r - rng.uniform(0, 3) * S
            pygame.draw.line(s, sk["bark2"] if rng.random() < 0.5 else darken(sk["bark"], 0.25),
                             (c + math.cos(a) * r1, c + math.sin(a) * r1), (c + math.cos(a) * r2, c + math.sin(a) * r2), S)
        rf = r - 11 * S
        n = 36
        for i in range(n):                                     # торец: радиальный градиент
            k = i / n
            rr = int(rf * (1 - k))
            pygame.draw.circle(s, mix(sk["dark"], sk["light"], k ** 0.8), (c, c), rr)
        pygame.draw.circle(s, darken(sk["dark"], 0.35), (c, c), rf, S)
        for i in range(1, 11):                                 # годовые кольца
            rr = rf * i / 11
            ox, oy = rng.uniform(-1.5, 1.5) * S, rng.uniform(-1.5, 1.5) * S
            pygame.draw.circle(s, mix(sk["mid"], sk["dark"], 0.5 + 0.4 * rng.random()), (c + ox, c + oy), int(rr), max(1, S // 2 + (i % 2)))
        for _ in range(7):                                     # трещины
            a = rng.uniform(0, 6.283)
            r1, r2 = rf * rng.uniform(0.25, 0.5), rf * rng.uniform(0.7, 0.95)
            mid = (c + math.cos(a + 0.08) * (r1 + r2) / 2, c + math.sin(a + 0.08) * (r1 + r2) / 2)
            pygame.draw.lines(s, darken(sk["dark"], 0.45), False,
                              [(c + math.cos(a) * r1, c + math.sin(a) * r1), mid,
                               (c + math.cos(a) * r2, c + math.sin(a) * r2)], max(1, S // 2))
        for _ in range(2):                                     # сучки
            a, rr = rng.uniform(0, 6.283), rf * rng.uniform(0.35, 0.7)
            kx, ky = c + math.cos(a) * rr, c + math.sin(a) * rr
            for j, kk in enumerate((11, 8, 5)):
                e = pygame.Rect(0, 0, kk * S * 1.3, kk * S)
                e.center = (kx, ky)
                pygame.draw.ellipse(s, mix(sk["dark"], (60, 36, 20), 0.4 + j * 0.25), e, 0 if j == 2 else max(1, S // 2))
        pygame.draw.circle(s, darken(sk["dark"], 0.3), (c, c), 5 * S)
        return pygame.transform.smoothscale(s, (size, size))
    return cached(("log", int(radius), skin % len(LOG_SKINS)), build)


def circle_shading(radius):
    """Статичное освещение поверх вращающейся мишени (блик слева-сверху, тень справа-снизу)."""
    def build():
        size = int(radius * 2 + 10)
        out = new_surface(size, size)
        hl = soft_blob(int(radius * 1.8), (255, 255, 255), 70, 1.3)
        sh = soft_blob(int(radius * 2.2), (10, 0, 30), 110, 1.1)
        out.blit(sh, (size // 2 - sh.get_width() // 2 + radius * 0.28, size // 2 - sh.get_height() // 2 + radius * 0.32))
        out.blit(hl, (size // 2 - hl.get_width() // 2 - radius * 0.28, size // 2 - hl.get_height() // 2 - radius * 0.30))
        mask = new_surface(size, size)
        pygame.draw.circle(mask, (255, 255, 255, 255), (size // 2, size // 2), int(radius))
        out.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        return out
    return cached(("shade", int(radius)), build)


def target_shadow(radius):
    return cached(("tshadow", int(radius)), lambda: soft_blob(int(radius * 2.5), (0, 0, 20), 120, 0.9))


# =====================================================================
# Боссы
# =====================================================================
def make_boss(design, radius):
    def build():
        size = int((radius + 14) * 2)
        S = 2
        c = size * S // 2
        r = radius * S
        rng = random.Random(sum(ord(ch) * (i + 3) for i, ch in enumerate(design)))
        s = new_surface(size * S, size * S)
        line = max(1, S)
        if design == "pizza":
            pygame.draw.circle(s, (170, 108, 46), (c, c), r)
            pygame.draw.circle(s, (226, 160, 78), (c, c), r - 3 * S)
            pygame.draw.circle(s, (240, 190, 100), (c, c), int(r * 0.9))
            pygame.draw.circle(s, (196, 52, 36), (c, c), int(r * 0.84))
            pygame.draw.circle(s, (255, 214, 92), (c, c), int(r * 0.79))
            for _ in range(30):
                a, d = rng.uniform(0, 6.28), r * math.sqrt(rng.random()) * 0.74
                pygame.draw.circle(s, (255, 232, 130) if rng.random() < 0.5 else (240, 190, 70),
                                   (c + math.cos(a) * d, c + math.sin(a) * d), rng.randint(6, 16) * S // 2)
            for i in range(9):
                a = i / 9 * 6.283 + 0.3
                d = r * (0.28 if i % 3 == 0 else 0.55)
                px, py = c + math.cos(a) * d, c + math.sin(a) * d
                pygame.draw.circle(s, (130, 24, 30), (px, py), int(r * 0.12))
                pygame.draw.circle(s, (200, 50, 52), (px, py), int(r * 0.105))
                pygame.draw.circle(s, (226, 96, 86), (px - 3 * S, py - 3 * S), int(r * 0.03))
            for i in range(14):
                a = rng.uniform(0, 6.28)
                d = r * rng.uniform(0.2, 0.7)
                pygame.draw.circle(s, (60, 140, 60), (c + math.cos(a) * d, c + math.sin(a) * d), 3 * S)
            for i in range(8):
                a = i / 8 * 6.283
                pygame.draw.line(s, (214, 150, 60), (c, c), (c + math.cos(a) * r * 0.9, c + math.sin(a) * r * 0.9), line)
        elif design == "cheese":
            pygame.draw.circle(s, (176, 112, 30), (c, c), r)
            pygame.draw.circle(s, (232, 164, 44), (c, c), r - 3 * S)
            pygame.draw.circle(s, (255, 214, 82), (c, c), int(r * 0.9))
            pygame.draw.circle(s, (255, 228, 120), (c - r * 0.05, c - r * 0.05), int(r * 0.78))
            for _ in range(11):
                a, d = rng.uniform(0, 6.28), r * math.sqrt(rng.random()) * 0.75
                hx, hy, hr = c + math.cos(a) * d, c + math.sin(a) * d, rng.randint(9, 24) * S
                pygame.draw.circle(s, (214, 148, 30), (hx, hy), hr)
                pygame.draw.circle(s, (246, 190, 60), (hx + hr * 0.12, hy + hr * 0.12), int(hr * 0.82))
                pygame.draw.circle(s, (176, 112, 24), (hx + hr * 0.2, hy + hr * 0.2), int(hr * 0.5))
        elif design == "gear":
            teeth = 14
            pts = []
            for i in range(teeth * 4):
                a = i / (teeth * 4) * 6.283
                rr = (r + 8 * S) if (i % 4) in (1, 2) else (r - 5 * S)
                pts.append((c + math.cos(a) * rr, c + math.sin(a) * rr))
            pygame.draw.polygon(s, (60, 70, 92), pts)
            pygame.draw.polygon(s, (150, 164, 188), [(c + (x - c) * 0.97, c + (y - c) * 0.97) for x, y in pts])
            pygame.draw.circle(s, (108, 122, 148), (c, c), int(r * 0.9))
            pygame.draw.circle(s, (176, 190, 214), (c, c), int(r * 0.84))
            pygame.draw.circle(s, (240, 150, 50), (c, c), int(r * 0.66), 5 * S)
            pygame.draw.circle(s, (130, 144, 170), (c, c), int(r * 0.58))
            for i in range(8):
                a = i / 8 * 6.283
                bx, by = c + math.cos(a) * r * 0.74, c + math.sin(a) * r * 0.74
                pygame.draw.circle(s, (70, 80, 100), (bx, by), 6 * S)
                pygame.draw.circle(s, (200, 212, 232), (bx - S, by - S), 4 * S)
            pygame.draw.circle(s, (80, 90, 112), (c, c), int(r * 0.22))
            pygame.draw.circle(s, (30, 34, 48), (c, c), int(r * 0.12))
        elif design == "donut":
            pygame.draw.circle(s, (170, 110, 56), (c, c), r)
            pygame.draw.circle(s, (226, 168, 98), (c, c), r - 3 * S)
            pts = []
            for i in range(90):
                a = i / 90 * 6.283
                rr = r * (0.88 + 0.045 * math.sin(a * 7) + 0.03 * math.sin(a * 11 + 1))
                pts.append((c + math.cos(a) * rr, c + math.sin(a) * rr))
            pygame.draw.polygon(s, (214, 80, 140), pts)
            pygame.draw.polygon(s, (250, 140, 190), [(c + (x - c) * 0.94, c + (y - c) * 0.94) for x, y in pts])
            for _ in range(70):
                a, d = rng.uniform(0, 6.28), r * (0.38 + 0.5 * rng.random())
                x, y = c + math.cos(a) * d, c + math.sin(a) * d
                ang = rng.uniform(0, 3.14)
                col = rng.choice([(255, 240, 90), (110, 220, 255), (255, 255, 255), (130, 240, 130), (255, 130, 90)])
                pygame.draw.line(s, col, (x, y), (x + math.cos(ang) * 8 * S, y + math.sin(ang) * 8 * S), 3 * S)
            pygame.draw.circle(s, (56, 30, 36), (c, c), int(r * 0.3))
            pygame.draw.circle(s, (120, 70, 60), (c, c), int(r * 0.3), 3 * S)
        elif design == "melon":
            pygame.draw.circle(s, (24, 92, 44), (c, c), r)
            for i in range(14):
                a0, a1 = i / 14 * 6.283, (i + 0.5) / 14 * 6.283
                pygame.draw.polygon(s, (70, 160, 70), [(c, c), (c + math.cos(a0) * r, c + math.sin(a0) * r),
                                                       (c + math.cos(a1) * r, c + math.sin(a1) * r)])
            pygame.draw.circle(s, (36, 120, 56), (c, c), int(r * 0.93))
            pygame.draw.circle(s, (232, 244, 200), (c, c), int(r * 0.88))
            for i in range(30, 0, -1):
                pygame.draw.circle(s, mix((255, 120, 120), (226, 48, 66), i / 30), (c, c), int(r * 0.8 * i / 30) + 1)
            for ring, cnt in ((0.55, 9), (0.28, 5)):
                for i in range(cnt):
                    a = i / cnt * 6.283 + ring
                    sx, sy = c + math.cos(a) * r * ring, c + math.sin(a) * r * ring
                    e = pygame.Rect(0, 0, 8 * S, 13 * S)
                    e.center = (sx, sy)
                    pygame.draw.ellipse(s, (30, 20, 24), e)
        else:                                                  # cookie
            pts = []
            for i in range(80):
                a = i / 80 * 6.283
                rr = r * (0.97 + 0.025 * math.sin(a * 9) + 0.015 * math.sin(a * 17))
                pts.append((c + math.cos(a) * rr, c + math.sin(a) * rr))
            pygame.draw.polygon(s, (150, 96, 50), pts)
            pygame.draw.polygon(s, (214, 156, 90), [(c + (x - c) * 0.96, c + (y - c) * 0.96) for x, y in pts])
            pygame.draw.circle(s, (230, 180, 112), (c - r * 0.05, c - r * 0.05), int(r * 0.78))
            for _ in range(14):
                a, d = rng.uniform(0, 6.28), r * math.sqrt(rng.random()) * 0.78
                x, y = c + math.cos(a) * d, c + math.sin(a) * d
                rr = rng.randint(9, 17) * S
                poly = [(x + math.cos(k) * rr * rng.uniform(0.7, 1.1), y + math.sin(k) * rr * rng.uniform(0.7, 1.1))
                        for k in [i * 6.283 / 6 + rng.random() for i in range(6)]]
                poly.sort(key=lambda p: math.atan2(p[1] - y, p[0] - x))
                pygame.draw.polygon(s, (66, 36, 24), poly)
                pygame.draw.polygon(s, (110, 66, 44), [(x + (px - x) * 0.6 - 2, y + (py - y) * 0.6 - 2) for px, py in poly])
            for _ in range(40):
                a, d = rng.uniform(0, 6.28), r * math.sqrt(rng.random()) * 0.85
                pygame.draw.circle(s, (246, 214, 160), (c + math.cos(a) * d, c + math.sin(a) * d), 2 * S)
        return pygame.transform.smoothscale(s, (size, size))
    return cached(("boss", design, int(radius)), build)


# =====================================================================
# Яблоко
# =====================================================================
def make_apple(size=44):
    def build():
        S = 4
        s = new_surface(size * S, size * S)
        c = size * S // 2
        r = int(size * S * 0.38)
        cy = c + 2 * S
        pygame.draw.circle(s, (120, 20, 34), (c - r * 0.35, cy), r)
        pygame.draw.circle(s, (120, 20, 34), (c + r * 0.35, cy), r)
        for i in range(r, 0, -2):
            k = i / r
            pygame.draw.circle(s, mix((255, 120, 110), (206, 38, 54), min(1, k * 1.05)), (c - r * 0.3 - (r - i) * 0.12, cy - (r - i) * 0.12), int(i * 0.98))
            pygame.draw.circle(s, mix((255, 120, 110), (206, 38, 54), min(1, k * 1.05)), (c + r * 0.3 - (r - i) * 0.12, cy - (r - i) * 0.12), int(i * 0.98))
        pygame.draw.ellipse(s, (255, 190, 190), pygame.Rect(c - r * 0.95, cy - r * 0.7, r * 0.55, r * 0.34))
        pygame.draw.line(s, (96, 56, 28), (c, cy - r * 0.8), (c + 3 * S, cy - r * 1.35), 3 * S)
        leaf = [(c + 3 * S, cy - r * 1.2), (c + 14 * S, cy - r * 1.55), (c + 18 * S, cy - r * 1.1), (c + 8 * S, cy - r * 0.95)]
        pygame.draw.polygon(s, (76, 190, 84), leaf)
        pygame.draw.line(s, (40, 130, 56), leaf[0], (c + 15 * S, cy - r * 1.25), S)
        return pygame.transform.smoothscale(s, (size, size))
    return cached(("apple", size), build)


def make_apple_half(side, size=44):
    def build():
        full = make_apple(size)
        half = full.copy()
        mask = new_surface(size, size)
        if side < 0:
            pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, size // 2, size))
        else:
            pygame.draw.rect(mask, (255, 255, 255, 255), (size // 2, 0, size - size // 2, size))
        half.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        x = size // 2 - (1 if side < 0 else 0)
        pygame.draw.line(half, (255, 244, 200), (x, 12), (x, size - 8), 3)
        pygame.draw.circle(half, (90, 50, 30), (x + (-4 if side < 0 else 4), size // 2 + 2), 2)
        return half
    return cached(("apple_half", side, size), build)


def apple_icon(size=30):
    return make_apple(size + 6)


# =====================================================================
# UI: кнопки, панели, иконки
# =====================================================================
BUTTON_STYLES = {
    "primary": ((255, 190, 60), (240, 120, 24), (130, 60, 10)),
    "green": ((130, 232, 100), (46, 164, 66), (20, 80, 34)),
    "blue": ((110, 186, 255), (52, 108, 226), (24, 48, 120)),
    "red": ((255, 120, 108), (206, 46, 56), (110, 20, 32)),
    "gray": ((142, 150, 182), (78, 88, 124), (36, 42, 70)),
    "dark": ((70, 70, 112), (40, 40, 76), (20, 20, 44)),
}


def make_button(w, h, style="primary", hover=False):
    def build():
        top, bot, edge = BUTTON_STYLES.get(style, BUTTON_STYLES["primary"])
        if hover:
            top, bot = lighten(top, 0.18), lighten(bot, 0.12)
        S = 2
        lip = max(4, h // 12)
        W, Hh = w * S, h * S
        s = new_surface(W, Hh)
        rad = int(h * 0.28 * S)
        body_h = Hh - lip * S
        pygame.draw.rect(s, edge, (0, lip * S, W, Hh - lip * S), border_radius=rad)
        body = new_surface(W, body_h)
        for y in range(body_h):
            pygame.draw.line(body, mix(top, bot, y / max(1, body_h)), (0, y), (W, y))
        mask = new_surface(W, body_h)
        pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, W, body_h), border_radius=rad)
        body.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        s.blit(body, (0, 0))
        gloss = new_surface(W, body_h)
        pygame.draw.rect(gloss, (255, 255, 255, 60), (4 * S, 3 * S, W - 8 * S, body_h // 2 - 2 * S), border_radius=rad // 2)
        s.blit(gloss, (0, 0))
        pygame.draw.rect(s, edge, (0, 0, W, body_h), max(1, S * 2), border_radius=rad)
        return pygame.transform.smoothscale(s, (w, h))
    return cached(("btn", w, h, style, hover), build)


def make_panel(w, h, fill=(30, 28, 66, 225), border=(255, 255, 255, 50), radius=26):
    def build():
        S = 2
        s = new_surface(w * S, h * S)
        pygame.draw.rect(s, fill, (0, 0, w * S, h * S), border_radius=radius * S)
        pygame.draw.rect(s, border, (0, 0, w * S, h * S), 3 * S, border_radius=radius * S)
        return pygame.transform.smoothscale(s, (w, h))
    return cached(("panel", w, h, fill, border, radius), build)


def draw_icon(name, size, color=(255, 255, 255)):
    def build():
        S = 4
        s = new_surface(size * S, size * S)
        z = size * S
        c = z / 2
        dark = (30, 20, 50)
        if name == "pause":
            for x in (0.3, 0.58):
                pygame.draw.rect(s, color, (z * x, z * 0.22, z * 0.14, z * 0.56), border_radius=int(z * 0.04))
        elif name == "play":
            pygame.draw.polygon(s, color, [(z * 0.3, z * 0.2), (z * 0.8, c), (z * 0.3, z * 0.8)])
        elif name == "back":
            pygame.draw.polygon(s, color, [(z * 0.2, c), (z * 0.52, z * 0.2), (z * 0.52, z * 0.4), (z * 0.82, z * 0.4),
                                          (z * 0.82, z * 0.6), (z * 0.52, z * 0.6), (z * 0.52, z * 0.8)])
        elif name == "home":
            pygame.draw.polygon(s, color, [(c, z * 0.15), (z * 0.88, z * 0.5), (z * 0.76, z * 0.5), (z * 0.76, z * 0.85),
                                          (z * 0.24, z * 0.85), (z * 0.24, z * 0.5), (z * 0.12, z * 0.5)])
            pygame.draw.rect(s, dark, (z * 0.43, z * 0.58, z * 0.14, z * 0.27))
        elif name == "restart":
            pygame.draw.arc(s, color, pygame.Rect(z * 0.18, z * 0.18, z * 0.64, z * 0.64), 0.6, 5.6, int(z * 0.12))
            pygame.draw.polygon(s, color, [(z * 0.66, z * 0.08), (z * 0.9, z * 0.38), (z * 0.58, z * 0.34)])
        elif name == "gear":
            for i in range(8):
                a = i / 8 * 6.283
                pygame.draw.line(s, color, (c + math.cos(a) * z * 0.25, c + math.sin(a) * z * 0.25),
                                 (c + math.cos(a) * z * 0.42, c + math.sin(a) * z * 0.42), int(z * 0.16))
            pygame.draw.circle(s, color, (c, c), int(z * 0.32))
            pygame.draw.circle(s, dark, (c, c), int(z * 0.13))
        elif name == "lock":
            pygame.draw.arc(s, color, pygame.Rect(z * 0.28, z * 0.1, z * 0.44, z * 0.5), 0, 3.15, int(z * 0.09))
            pygame.draw.rect(s, color, (z * 0.2, z * 0.42, z * 0.6, z * 0.44), border_radius=int(z * 0.07))
            pygame.draw.circle(s, dark, (c, z * 0.62), int(z * 0.07))
            pygame.draw.rect(s, dark, (c - z * 0.03, z * 0.62, z * 0.06, z * 0.14))
        elif name == "skull":
            pygame.draw.circle(s, color, (c, z * 0.42), int(z * 0.32))
            pygame.draw.rect(s, color, (z * 0.32, z * 0.55, z * 0.36, z * 0.3), border_radius=int(z * 0.05))
            for x in (0.36, 0.64):
                pygame.draw.circle(s, dark, (z * x, z * 0.44), int(z * 0.09))
            pygame.draw.polygon(s, dark, [(c, z * 0.54), (c - z * 0.04, z * 0.62), (c + z * 0.04, z * 0.62)])
            for x in (0.42, 0.5, 0.58):
                pygame.draw.line(s, dark, (z * x, z * 0.72), (z * x, z * 0.85), int(z * 0.03))
        elif name == "check":
            pygame.draw.lines(s, color, False, [(z * 0.2, z * 0.52), (z * 0.42, z * 0.72), (z * 0.8, z * 0.28)], int(z * 0.14))
        elif name == "star":
            pts = []
            for i in range(10):
                a = -1.5708 + i * 0.6283
                rr = z * (0.42 if i % 2 == 0 else 0.18)
                pts.append((c + math.cos(a) * rr, c + math.sin(a) * rr))
            pygame.draw.polygon(s, color, pts)
        elif name == "sound":
            pygame.draw.polygon(s, color, [(z * 0.15, z * 0.38), (z * 0.32, z * 0.38), (z * 0.55, z * 0.18), (z * 0.55, z * 0.82),
                                          (z * 0.32, z * 0.62), (z * 0.15, z * 0.62)])
            for rr in (0.2, 0.34):
                pygame.draw.arc(s, color, pygame.Rect(z * (0.5 - rr * 0.3), z * (0.5 - rr), z * rr * 1.6, z * rr * 2), -0.9, 0.9, int(z * 0.07))
        elif name == "music":
            pygame.draw.circle(s, color, (z * 0.33, z * 0.72), int(z * 0.14))
            pygame.draw.circle(s, color, (z * 0.7, z * 0.64), int(z * 0.14))
            pygame.draw.line(s, color, (z * 0.46, z * 0.72), (z * 0.46, z * 0.2), int(z * 0.07))
            pygame.draw.line(s, color, (z * 0.83, z * 0.64), (z * 0.83, z * 0.12), int(z * 0.07))
            pygame.draw.polygon(s, color, [(z * 0.46, z * 0.2), (z * 0.83, z * 0.12), (z * 0.83, z * 0.26), (z * 0.46, z * 0.34)])
        elif name == "levels":
            for i in range(3):
                for j in range(3):
                    pygame.draw.rect(s, color, (z * (0.15 + i * 0.29), z * (0.15 + j * 0.29), z * 0.22, z * 0.22), border_radius=int(z * 0.04))
        elif name == "cross":
            pygame.draw.line(s, color, (z * 0.25, z * 0.25), (z * 0.75, z * 0.75), int(z * 0.13))
            pygame.draw.line(s, color, (z * 0.75, z * 0.25), (z * 0.25, z * 0.75), int(z * 0.13))
        elif name == "knife":
            pygame.draw.polygon(s, color, [(z * 0.5, z * 0.05), (z * 0.62, z * 0.5), (z * 0.38, z * 0.5)])
            pygame.draw.rect(s, color, (z * 0.3, z * 0.5, z * 0.4, z * 0.08))
            pygame.draw.rect(s, color, (z * 0.43, z * 0.6, z * 0.14, z * 0.3), border_radius=int(z * 0.04))
        elif name == "dice":
            pygame.draw.rect(s, color, (z * 0.14, z * 0.14, z * 0.72, z * 0.72), border_radius=int(z * 0.14))
            for x, y in ((0.3, 0.3), (0.7, 0.3), (0.5, 0.5), (0.3, 0.7), (0.7, 0.7)):
                pygame.draw.circle(s, dark, (z * x, z * y), int(z * 0.065))
        return pygame.transform.smoothscale(s, (size, size))
    return cached(("icon", name, size, tuple(color)), build)


def knife_sprite(design):
    return knife_art.make_knife(design)


def knife_scaled(design, height):
    spr = knife_art.make_knife(design)
    h = int(height)
    w = max(2, int(spr.get_width() * h / spr.get_height()))
    return cached(("knife_s", design.get("id"), h), lambda: pygame.transform.smoothscale(spr, (w, h)), disk=False)


def rarity_glow(color, size):
    return cached(("rglow", tuple(color), size), lambda: soft_blob(size, color, 130, 1.2), disk=False)
