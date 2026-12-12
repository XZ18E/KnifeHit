"""Экран загрузки: прогресс-бар, вращающееся бревно, подсказки.
Предзагружает всю графику кусками по кадрам (интерфейс не «замерзает»)."""
import math
import time
import pygame
from game.game_state import Screen, ScreenId
from game.utils import ease_out_back
from systems import graphics as gfx
from ui import render
from ui.text import draw_text, gradient_text

TIPS = ["Time your throws: the log keeps spinning!",
        "Apples are currency for new knives.",
        "Every 5th stage is a boss fight.",
        "Touching another knife ends the run.",
        "Try RANDOM in the Knives menu!",
        "Make it yours in the STYLE menu."]
MIN_TIME = 1.1
BUDGET = 0.012           # секунд на кадр под загрузку (остальное — на отрисовку)


class LoadingScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.tasks = []
        self.total = 1
        self.done = 0
        self.t = 0.0
        self.shown = 0.0
        self.leaving = False

    def bg_theme(self):
        return 0

    def on_enter(self, **kw):
        self.tasks = self._build_tasks()
        self.total = len(self.tasks)
        self.done = 0
        self.t = 0.0
        self.shown = 0.0
        self.leaving = False

    def _build_tasks(self):
        app, T = self.app, []
        T.append(lambda: gfx.make_log(118, 0))
        T.append(lambda: gfx.circle_shading(118))
        T.append(lambda: gfx.knife_sprite(app.design("classic")))
        for th in range(len(gfx.THEMES)):
            T.append(lambda th=th: gfx.make_background(th))
        for sk in range(1, 4):
            T.append(lambda sk=sk: gfx.make_log(118, sk))
        T.append(lambda: gfx.target_shadow(118))
        for k in app.catalog.knives:
            T.append(lambda k=k: (gfx.knife_sprite(k), gfx.knife_scaled(k, 54), gfx.knife_scaled(k, 128)))
        T.append(lambda: gfx.knife_sprite(app.design("_obstacle")))
        T.append(lambda: (gfx.make_apple(44), gfx.make_apple_half(-1), gfx.make_apple_half(1)))
        for d in ("pizza", "cheese", "gear", "donut", "melon", "cookie"):
            T.append(lambda d=d: gfx.make_boss(d, 138))
        T.append(lambda: (gfx.circle_shading(138), gfx.target_shadow(138)))
        for name in ("menu", "levels", "collection", "settings", "style", "game"):
            T.append(lambda name=name: app._make(name))
        for name in ("menu", "levels", "collection", "settings", "style"):
            T.append(lambda name=name: self._warm_draw(name))
        return T

    def _warm_draw(self, name):
        """Один раз рисуем экран «вхолостую», чтобы создать кнопки, иконки и кеш текста."""
        scr = self.app.screens.get(name)
        if scr is None:
            return
        scratch = pygame.Surface((540, 960))
        try:
            scr.draw(scratch)
        except Exception:                                      # noqa: BLE001
            pass

    def update(self, dt):
        self.t += dt
        t0 = time.perf_counter()
        while self.tasks and (time.perf_counter() - t0) < BUDGET:
            self.tasks.pop(0)()
            self.done += 1
        target = self.done / self.total
        self.shown += (target - self.shown) * min(1.0, dt * 9)
        if not self.tasks and not self.leaving and self.t >= MIN_TIME and self.shown > 0.985:
            self.leaving = True
            self.app.goto(ScreenId.MENU)

    def draw(self, surf):
        # логотип
        pop = ease_out_back(min(1.0, self.t * 2.2))
        for text, size, y, top, bot in (("KNIFE", 104, 160, (255, 250, 220), (255, 205, 120)),
                                        ("HIT", 138, 270, (255, 190, 90), (240, 90, 30))):
            img = gradient_text(text, size, top, bot, (70, 28, 22))
            sc = max(0.01, pop)
            if sc < 0.999:
                img = pygame.transform.smoothscale(img, (max(2, int(img.get_width() * sc)), max(2, int(img.get_height() * sc))))
            surf.blit(img, img.get_rect(center=(270, y)))
        # вращающееся бревно
        if self.done >= 3:
            cx, cy = 270, 560
            log = gfx.make_log(118, 0)
            ang = -self.t * 70
            img = pygame.transform.rotozoom(log, ang, 0.9)
            spr = gfx.knife_sprite(self.app.design("classic"))
            for i in range(6):
                a = math.radians(i * 60 + self.t * 70)
                d = (math.cos(a), math.sin(a))
                tip = (cx + d[0] * (118 - 30) * 0.9, cy + d[1] * (118 - 30) * 0.9)
                render.draw_knife(surf, spr, tip, d[0], d[1], scale=0.9)
            surf.blit(img, img.get_rect(center=(cx, cy)))
            sh = gfx.circle_shading(118)
            sh = pygame.transform.smoothscale(sh, (int(sh.get_width() * 0.9), int(sh.get_height() * 0.9)))
            surf.blit(sh, sh.get_rect(center=(cx, cy)))
        # прогресс
        w, x0, y0 = 360, 90, 780
        pygame.draw.rect(surf, (18, 12, 40), (x0 - 4, y0 - 4, w + 8, 30), border_radius=15)
        pygame.draw.rect(surf, (70, 62, 120), (x0, y0, w, 22), border_radius=11)
        fw = int(w * min(1.0, self.shown))
        if fw > 6:
            pygame.draw.rect(surf, (240, 120, 30), (x0, y0, fw, 22), border_radius=11)
            pygame.draw.rect(surf, (255, 200, 90), (x0, y0, fw, 11), border_top_left_radius=11, border_top_right_radius=11)
        draw_text(surf, f"Loading  {int(min(1.0, self.shown) * 100)}%", 24, (270, y0 + 52), color=(255, 240, 210))
        tip = TIPS[int(self.t / 2.4) % len(TIPS)]
        draw_text(surf, tip, 20, (270, 900), color=(215, 208, 245), ow=1)
