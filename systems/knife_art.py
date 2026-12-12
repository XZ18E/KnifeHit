"""Процедурная отрисовка ножей (остриё вверх). Каждый дизайн задаётся словарём
из data/knives.json: форма клинка, палитры, гарда, навершие, камень, свечение."""
import colorsys
import math
import pygame
from pygame import Surface, SRCALPHA
import config as C
from game.utils import mix, lighten, darken

S = 3                                    # суперсэмплинг
W, H, TIP, CX = C.SPRITE_W, C.SPRITE_H, C.TIP_PAD, C.SPRITE_W // 2
BLADE, GUARD, HANDLE, POMMEL = C.BLADE_LEN, 8.0, 48.0, 10.0

OBSTACLE = {"id": "_obstacle", "shape": "classic", "blade": ["#aeb6c2", "#5d6674"],
            "handle": ["#4a4f5a", "#262a33"], "guard": {"type": "bar", "color": "#777f8c"},
            "pommel": {"type": "ball", "color": "#777f8c"}, "wrap": None, "gem": None, "glow": None,
            "rainbow": False}

# (ключевые точки полуширины: t от острия 0..1 -> px), изгиб dx(t), серрейтор
PROFILES = {
    "classic": ([(0, 0), (0.1, 3.5), (0.25, 6), (0.5, 7), (1, 7)], None, False),
    "paring": ([(0, 0), (0.12, 3), (0.3, 5), (1, 5)], None, False),
    "clip": ([(0, 0), (0.08, 3), (0.2, 5.5), (0.45, 7.5), (0.8, 7.5), (1, 7)], lambda t: 2.0 * (1 - t) ** 2, False),
    "serrated": ([(0, 0), (0.1, 3.5), (0.25, 5.5), (1, 6)], None, True),
    "utility": ([(0, 0), (0.5, 5), (1, 6.5)], None, False),
    "dagger": ([(0, 0), (0.25, 5), (0.55, 8.5), (0.8, 7.5), (1, 5.5)], None, False),
    "cleaver": ([(0, 6.5), (0.04, 9.5), (1, 9.5)], None, False),
    "kunai": ([(0, 0), (0.3, 6.5), (0.6, 7.5), (1, 4)], None, False),
    "chef": ([(0, 0), (0.12, 4), (0.4, 8), (1, 9)], lambda t: 2.5 * (1 - t) ** 2, False),
    "bowie": ([(0, 0), (0.08, 3), (0.25, 8), (0.9, 8.5), (1, 8)], None, False),
    "scimitar": ([(0, 0), (0.2, 4.5), (0.5, 7.5), (0.85, 7), (1, 6)], lambda t: 8 * (1 - t) ** 2, False),
    "kris": ([(0, 0), (0.1, 3), (1, 6.5)], lambda t: 3.5 * math.sin(t * 3 * math.pi), False),
    "tanto": ([(0, 2), (0.12, 6.5), (1, 7)], None, False),
    "machete": ([(0, 0), (0.1, 5), (0.3, 7), (0.85, 9), (1, 8)], lambda t: 4 * (1 - t) ** 2, False),
    "rapier": ([(0, 0), (0.15, 2), (1, 3.5)], None, False),
    "katana": ([(0, 0), (0.06, 3), (0.2, 4.5), (1, 4.5)], lambda t: 6 * (1 - t) ** 2, False),
    "sword": ([(0, 0), (0.06, 3.5), (0.15, 6), (1, 6.5)], None, False),
    "spike": ([(0, 0), (1, 7)], None, False),
    "glaive": ([(0, 0), (0.2, 6), (0.45, 9), (0.7, 6.5), (1, 4)], None, False),
}
FULLER = {"sword", "katana", "rapier", "machete", "dagger", "bowie", "tanto", "glaive", "kris", "classic", "chef"}


def col(c):
    """Цвет из '#rgb' / '#rrggbb' / (r,g,b); при ошибке — серый (игра не падает)."""
    try:
        if isinstance(c, str):
            h = c.strip().lstrip("#")
            if len(h) == 3:
                h = "".join(ch * 2 for ch in h)
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        return tuple(int(v) for v in c[:3])
    except (ValueError, TypeError, IndexError):
        return (150, 150, 160)


def _interp(pts, t):
    for (t0, w0), (t1, w1) in zip(pts, pts[1:]):
        if t <= t1:
            k = 0 if t1 == t0 else (t - t0) / (t1 - t0)
            return w0 + (w1 - w0) * k
    return pts[-1][1]


def _outline_points(shape, n=32):
    pts, bend, serr = PROFILES.get(shape, PROFILES["classic"])
    if serr:
        n = 40
    y0 = TIP
    right, left, center = [], [], []
    for k in range(n + 1):
        t = k / n
        w = _interp(pts, t)
        dx = bend(t) if bend else 0.0
        y = (y0 + t * BLADE) * S
        wr = w + (1.6 if serr and k % 2 == 0 and 0 < k < n else 0.0)
        right.append(((CX + dx + wr) * S, y))
        left.append(((CX + dx - w) * S, y))
        center.append(((CX + dx) * S, y))
    return right, left, center


def _shade(surf, rect_pts, c1, c2):
    pygame.draw.polygon(surf, c1, rect_pts)


def _draw_blade(surf, d, hi, lo, outline):
    shape = d.get("shape", "classic")
    if shape == "trident":
        return _draw_trident(surf, hi, lo, outline)
    right, left, center = _outline_points(shape)
    poly = right + left[::-1]
    if d.get("rainbow"):
        n = len(right) - 1
        for k in range(n):
            h = (k / n * 0.9 + 0.55) % 1.0
            c = tuple(int(v * 255) for v in colorsys.hsv_to_rgb(h, 0.55, 1.0))
            cd = darken(c, 0.28)
            pygame.draw.polygon(surf, cd, [right[k], right[k + 1], center[k + 1], center[k]])
            pygame.draw.polygon(surf, c, [left[k], left[k + 1], center[k + 1], center[k]])
    else:
        pygame.draw.polygon(surf, lo, poly)
        pygame.draw.polygon(surf, hi, left + center[::-1])
    if shape in FULLER:                                   # дол (канавка)
        a, b = int(len(center) * 0.18), int(len(center) * 0.9)
        pygame.draw.lines(surf, darken(lo, 0.25), False, center[a:b], max(1, int(0.9 * S)))
    pygame.draw.lines(surf, lighten(hi, 0.55), False, left[2:-1], max(1, int(0.9 * S)))   # блик кромки
    if shape == "cleaver":
        cx, cy = CX * S, (TIP + BLADE * 0.55) * S
        pygame.draw.circle(surf, (0, 0, 0, 0), (cx - 1, cy), int(3.4 * S))
        pygame.draw.circle(surf, outline, (cx - 1, cy), int(3.4 * S), max(1, S // 2 + 1))
    pygame.draw.polygon(surf, outline, poly, max(1, int(1.3 * S)))


def _draw_trident(surf, hi, lo, outline):
    y0, yb = TIP * S, (TIP + BLADE) * S
    cx = CX * S
    # центральный зубец
    mid = [(cx, y0), (cx + 3.2 * S, y0 + 12 * S), (cx + 2.4 * S, yb), (cx - 2.4 * S, yb), (cx - 3.2 * S, y0 + 12 * S)]
    pygame.draw.polygon(surf, lo, mid)
    pygame.draw.polygon(surf, hi, [mid[0], mid[4], mid[3], (cx, yb)])
    pygame.draw.polygon(surf, outline, mid, max(1, int(1.2 * S)))
    for sgn in (-1, 1):                                   # боковые зубцы
        path = [(cx + sgn * 2 * S, yb - 4 * S), (cx + sgn * 11 * S, yb - 14 * S),
                (cx + sgn * 12.5 * S, y0 + 30 * S), (cx + sgn * 11 * S, y0 + 14 * S)]
        pygame.draw.lines(surf, outline, False, path, int(5.2 * S))
        pygame.draw.lines(surf, lo if sgn > 0 else hi, False, path, int(3.2 * S))
        tip = [(cx + sgn * 11 * S, y0 + 20 * S), (cx + sgn * 14.5 * S, y0 + 20 * S), (cx + sgn * 11 * S, y0 + 4 * S)]
        pygame.draw.polygon(surf, hi if sgn < 0 else lo, tip)
        pygame.draw.polygon(surf, outline, tip, max(1, int(1.1 * S)))
    bar = pygame.Rect(cx - 12.5 * S, yb - 10 * S, 25 * S, 5 * S)
    pygame.draw.rect(surf, lo, bar, border_radius=int(2 * S))
    pygame.draw.rect(surf, outline, bar, max(1, S), border_radius=int(2 * S))


def _draw_guard(surf, d, outline):
    g = d.get("guard") or {}
    typ, c = g.get("type", "bar"), col(g.get("color", "#c9a24a"))
    cx = CX * S
    gy = (TIP + BLADE) * S
    h = GUARD * S
    light, dark = lighten(c, 0.4), darken(c, 0.3)
    if typ == "disc":
        r = pygame.Rect(0, 0, 30 * S, h + 2 * S)
        r.center = (cx, gy + h / 2)
        pygame.draw.ellipse(surf, dark, r)
        pygame.draw.ellipse(surf, c, r.inflate(-3 * S, -3 * S))
        pygame.draw.ellipse(surf, light, pygame.Rect(r.x + 5 * S, r.y + S, r.w - 14 * S, 2 * S))
        pygame.draw.ellipse(surf, outline, r, max(1, int(1.2 * S)))
    elif typ == "wings":
        pts = [(cx - 19 * S, gy + 1 * S), (cx - 6 * S, gy - 1.5 * S), (cx + 6 * S, gy - 1.5 * S), (cx + 19 * S, gy + 1 * S),
               (cx + 11 * S, gy + h + 2 * S), (cx - 11 * S, gy + h + 2 * S)]
        pygame.draw.polygon(surf, c, pts)
        pygame.draw.polygon(surf, light, [pts[0], pts[1], (cx, gy + h * 0.5), (cx - 9 * S, gy + h * 0.5)])
        pygame.draw.polygon(surf, outline, pts, max(1, int(1.2 * S)))
    elif typ == "hook":
        r = pygame.Rect(cx - 15 * S, gy, 30 * S, h)
        pygame.draw.rect(surf, c, r, border_radius=int(3 * S))
        for sgn in (-1, 1):
            tip = [(cx + sgn * 15 * S, gy), (cx + sgn * 15 * S, gy - 7 * S), (cx + sgn * 10 * S, gy)]
            pygame.draw.polygon(surf, c, tip)
            pygame.draw.polygon(surf, outline, tip, max(1, S))
        pygame.draw.rect(surf, light, (r.x + 2 * S, r.y + S, r.w - 4 * S, 2 * S), border_radius=S)
        pygame.draw.rect(surf, outline, r, max(1, int(1.2 * S)), border_radius=int(3 * S))
    else:                                                  # bar
        r = pygame.Rect(cx - 14 * S, gy, 28 * S, h)
        pygame.draw.rect(surf, c, r, border_radius=int(3 * S))
        pygame.draw.rect(surf, light, (r.x + 2 * S, r.y + S, r.w - 4 * S, 2 * S), border_radius=S)
        pygame.draw.rect(surf, dark, (r.x + 2 * S, r.bottom - 3 * S, r.w - 4 * S, 2 * S), border_radius=S)
        pygame.draw.rect(surf, outline, r, max(1, int(1.2 * S)), border_radius=int(3 * S))
    if d.get("gem") and typ in ("disc", "wings", "hook", "bar"):
        gcol = col(d["gem"])
        pygame.draw.circle(surf, outline, (cx, gy + h / 2), int(3.3 * S))
        pygame.draw.circle(surf, gcol, (cx, gy + h / 2), int(2.4 * S))
        pygame.draw.circle(surf, lighten(gcol, 0.7), (cx - S * 0.8, gy + h / 2 - S * 0.8), max(1, int(0.8 * S)))


def _draw_handle(surf, d, outline):
    h0, h1 = col(d["handle"][0]), col(d["handle"][1])
    cx = CX * S
    y1 = (TIP + BLADE + GUARD) * S
    y2 = y1 + HANDLE * S
    hw = 7 * S
    for xi in range(-hw, hw + 1):
        k = abs(xi) / hw
        c = mix(lighten(h0, 0.18), h1, k ** 1.4)
        pygame.draw.line(surf, c, (cx + xi, y1), (cx + xi, y2))
    wrap = col(d["wrap"]) if d.get("wrap") else darken(h1, 0.35)
    step = 6 * S
    y = y1 + 3 * S
    while y < y2 - 3 * S:
        pygame.draw.line(surf, wrap, (cx - hw, y + 3 * S), (cx + hw, y - 2 * S), max(1, int(1.4 * S)))
        y += step
    pygame.draw.rect(surf, outline, pygame.Rect(cx - hw, y1, 2 * hw + 1, y2 - y1), max(1, int(1.2 * S)),
                     border_radius=int(2 * S))
    return y2


def _draw_pommel(surf, d, y2, outline):
    p = d.get("pommel") or {}
    typ, c = p.get("type", "ball"), col(p.get("color", "#c9a24a"))
    cx = CX * S
    if typ == "none":
        r = pygame.Rect(cx - 6.5 * S, y2 - 1 * S, 13 * S, 4 * S)
        pygame.draw.rect(surf, darken(col(d["handle"][1]), 0.2), r, border_radius=int(2 * S))
        pygame.draw.rect(surf, outline, r, max(1, S), border_radius=int(2 * S))
        return
    cy = y2 + 4 * S
    if typ == "ring":
        pygame.draw.circle(surf, outline, (cx, cy + S), int(6 * S))
        pygame.draw.circle(surf, c, (cx, cy + S), int(5 * S))
        pygame.draw.circle(surf, (0, 0, 0, 0), (cx, cy + S), int(2.6 * S))
        pygame.draw.circle(surf, outline, (cx, cy + S), int(2.6 * S), max(1, S // 2 + 1))
    elif typ == "gem":
        gcol = col(d.get("gem") or p.get("color", "#66ccff"))
        pts = [(cx, y2 - 1 * S), (cx + 6 * S, cy + S), (cx, y2 + 10 * S), (cx - 6 * S, cy + S)]
        pygame.draw.polygon(surf, gcol, pts)
        pygame.draw.polygon(surf, lighten(gcol, 0.55), [pts[0], pts[3], (cx, cy + S)])
        pygame.draw.polygon(surf, outline, pts, max(1, int(1.2 * S)))
    elif typ == "spike":
        pts = [(cx - 5 * S, y2 - 1 * S), (cx + 5 * S, y2 - 1 * S), (cx, y2 + 10 * S)]
        pygame.draw.polygon(surf, c, pts)
        pygame.draw.polygon(surf, lighten(c, 0.4), [pts[0], pts[2], (cx, y2 - 1 * S)])
        pygame.draw.polygon(surf, outline, pts, max(1, int(1.2 * S)))
    else:                                                  # ball
        pygame.draw.circle(surf, outline, (cx, cy), int(6 * S))
        pygame.draw.circle(surf, c, (cx, cy), int(5 * S))
        pygame.draw.circle(surf, lighten(c, 0.6), (cx - 1.6 * S, cy - 1.6 * S), int(1.7 * S))


def _draw_glow(surf, glow):
    gcol = col(glow)
    cx, cy = CX * S, (TIP + 70) * S
    for i in range(10, 0, -1):
        a = int(10 + (10 - i) * 4)
        r = pygame.Rect(0, 0, int((14 + i * 3.0) * S), int((60 + i * 8.5) * S))
        r.center = (cx, cy)
        pygame.draw.ellipse(surf, (*gcol, min(a, 70)), r)


_sprite_cache = {}


def make_knife(d):
    import json
    from systems import asset_cache
    sig = json.dumps(d, sort_keys=True, default=str)
    key = ("knife", d.get("id"), sig)
    mem = d.get("id")
    spr = _sprite_cache.get((mem, sig))
    if spr is not None:
        return spr
    spr = asset_cache.load(key)
    if spr is not None:
        _sprite_cache[(mem, sig)] = spr
        return spr
    big = Surface((W * S, H * S), SRCALPHA)
    hi, lo = col(d["blade"][0]), col(d["blade"][1])
    outline = darken(lo, 0.65)
    if d.get("glow"):
        _draw_glow(big, d["glow"])
    _draw_blade(big, d, hi, lo, outline)
    _draw_guard(big, d, outline)
    y2 = _draw_handle(big, d, outline)
    _draw_pommel(big, d, y2, outline)
    spr = pygame.transform.smoothscale(big, (W, H))
    _sprite_cache[(mem, sig)] = spr
    asset_cache.store(key, spr)
    return spr


def obstacle_design():
    return OBSTACLE
