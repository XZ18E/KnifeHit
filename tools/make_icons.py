"""Рисует иконку приложения и заставку: python tools/make_icons.py
Создаёт assets/images/: icon.png (512), icon_fg.png + icon_bg.png (адаптивная иконка Android, 432),
presplash.png (нативная заставка Android до запуска Python)."""
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import pygame                                                    # noqa: E402

pygame.init()
pygame.display.set_mode((64, 64))
from systems import graphics as gfx                              # noqa: E402
from systems.progression import KnifeCatalog                     # noqa: E402
from ui import render                                            # noqa: E402
from ui.text import gradient_text                                # noqa: E402

OUT = ROOT / "assets" / "images"
OUT.mkdir(parents=True, exist_ok=True)
cat = KnifeCatalog()
LOG = gfx.make_log(118, 0)
SHADE = gfx.circle_shading(118)


def composition(size, sc, knives=("classic", "katana", "solar", "dagger", "classic", "trident", "sword", "kris"), apple=True):
    """Бревно с ножами и яблоком по центру прозрачной поверхности size x size."""
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size / 2
    glow = gfx.soft_blob(int(size * 0.95), (255, 190, 100), 120, 1.3)
    s.blit(glow, glow.get_rect(center=(c, c)))
    n = len(knives)
    for i, kid in enumerate(knives):
        a = math.radians(-90 + i * 360 / n + 14)
        d = (math.cos(a), math.sin(a))
        tip = (c + d[0] * (118 - 30) * sc, c + d[1] * (118 - 30) * sc)
        render.draw_knife(s, gfx.knife_sprite(cat.get(kid)), tip, d[0], d[1], scale=sc)
    sh = gfx.target_shadow(118)
    sh = pygame.transform.smoothscale(sh, (int(sh.get_width() * sc), int(sh.get_height() * sc)))
    log = pygame.transform.smoothscale(LOG, (int(LOG.get_width() * sc), int(LOG.get_height() * sc)))
    shade = pygame.transform.smoothscale(SHADE, log.get_size())
    s.blit(log, log.get_rect(center=(c, c)))
    s.blit(shade, shade.get_rect(center=(c, c)))
    if apple:
        ap = gfx.make_apple(44)
        ap = pygame.transform.smoothscale(ap, (int(70 * sc * 1.2), int(70 * sc * 1.2)))
        s.blit(ap, ap.get_rect(center=(c + 28 * sc, c - 4 * sc)))
    return s


def gradient_bg(w, h, top, bot, bokeh=True):
    s = pygame.Surface((w, h))
    for y in range(h):
        t = y / (h - 1)
        pygame.draw.line(s, tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)), (0, y), (w, y))
    if bokeh:
        ov = pygame.Surface((w, h), pygame.SRCALPHA)
        import random
        rng = random.Random(4)
        for _ in range(14):
            pygame.draw.circle(ov, (255, 200, 130, rng.randint(14, 34)), (rng.randint(0, w), rng.randint(0, h)), rng.randint(w // 14, w // 5))
        s.blit(ov, (0, 0))
    return s


TOP, BOT = (92, 70, 168), (214, 96, 80)

# --- иконка 512 (с закруглёнными углами для десктопа/превью)
size = 512
bg = gradient_bg(size, size, TOP, BOT).convert_alpha()
bg.blit(composition(size, 0.80), (0, 0))
mask = pygame.Surface((size, size), pygame.SRCALPHA)
pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, size, size), border_radius=112)
bg.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
pygame.image.save(bg, str(OUT / "icon.png"))

# --- адаптивная иконка 432: передний план в «безопасной зоне» 288px по центру
pygame.image.save(composition(432, 0.58), str(OUT / "icon_fg.png"))
pygame.image.save(gradient_bg(432, 432, TOP, BOT), str(OUT / "icon_bg.png"))

# --- нативная заставка (показывается, пока стартует Python): логотип на цветном фоне
W, H = 640, 760
sp = pygame.Surface((W, H), pygame.SRCALPHA)
t1 = gradient_text("KNIFE", 120, (255, 250, 220), (255, 205, 120), (70, 28, 22))
t2 = gradient_text("HIT", 150, (255, 190, 90), (240, 90, 30), (70, 28, 22))
sp.blit(t1, t1.get_rect(center=(W // 2, 120)))
sp.blit(t2, t2.get_rect(center=(W // 2, 245)))
sp.blit(composition(420, 0.66), (W // 2 - 210, 330))
pygame.image.save(sp, str(OUT / "presplash.png"))
print("иконки созданы:", sorted(p.name for p in OUT.glob("*.png")))
