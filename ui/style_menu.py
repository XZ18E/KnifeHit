"""Персонализация: фон и вид бревна. Изменения видны сразу (фон экрана — живой предпросмотр)."""
import math
import pygame
from game.game_state import Screen, ScreenId
from game.input_manager import DOWN, UP
from systems import graphics as gfx
from ui import render
from ui.text import draw_text
from ui.widgets import Button

LOG_NAMES = ["Oak", "Birch", "Cherry", "Pine"]


class StyleMenu(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.back = Button(app, (16, 16, 66, 62), "", lambda: app.goto(ScreenId.MENU), "gray", "back")
        self.knife_btn = Button(app, (130, 850, 280, 66), "CHANGE KNIFE", lambda: app.goto(ScreenId.COLLECTION),
                                "blue", "knife", 26)
        self.t = 0.0
        self.down = None

    def bg_theme(self):
        return self.app.theme_for(5)

    @property
    def s(self):
        return self.app.save.data["settings"]

    def _theme_rect(self, i):                       # i: 0 = Auto, 1..6 = темы
        return pygame.Rect(36 + i * 68, 160, 60, 92)

    def _log_rect(self, i):                         # 0 = Auto, 1..4 = виды
        return pygame.Rect(34 + i * 94, 340, 86, 112)

    def handle_event(self, ev):
        if self.back.handle(ev) or self.knife_btn.handle(ev):
            return
        if ev.kind == "action" and ev.action == "back":
            self.app.goto(ScreenId.MENU)
        elif ev.kind == DOWN:
            self.down = ev.pos
        elif ev.kind == UP and self.down is not None:
            self.down = None
            for i in range(7):
                if self._theme_rect(i).collidepoint(ev.pos):
                    self.s["theme"] = i - 1
                    self._changed()
                    return
            for i in range(5):
                if self._log_rect(i).collidepoint(ev.pos):
                    self.s["log_skin"] = i - 1
                    self._changed()
                    return

    def _changed(self):
        self.app.save.mark()
        self.app.save.save()
        self.app.audio.play("unlock", 0.5)

    def update(self, dt):
        self.t += dt
        self.back.update(dt)
        self.knife_btn.update(dt)

    def draw(self, surf):
        draw_text(surf, "STYLE", 50, (270, 54), color=(255, 235, 170))
        draw_text(surf, "BACKGROUND", 24, (36, 132), "midleft", color=(235, 228, 255))
        cur_t = self.s["theme"]
        for i in range(7):
            r = self._theme_rect(i)
            sel = (cur_t == i - 1)
            if i == 0:
                for y in range(r.h):
                    pygame.draw.line(surf, ((90 + y), 110, 200 - y), (r.x, r.y + y), (r.right - 1, r.y + y))
                draw_text(surf, "AUTO", 17, r.center)
            else:
                t = gfx.THEMES[i - 1]
                strip = pygame.Surface(r.size)
                for y in range(r.h):
                    c = tuple(int(t["top"][k] + (t["bottom"][k] - t["top"][k]) * y / r.h) for k in range(3))
                    pygame.draw.line(strip, c, (0, y), (r.w, y))
                surf.blit(strip, r)
                pygame.draw.circle(surf, t["accent"], (r.centerx, r.y + 26), 12)
            pygame.draw.rect(surf, (255, 255, 255) if sel else (20, 14, 44), r.inflate(6, 6) if sel else r, 4 if sel else 2,
                             border_radius=14)
            if i > 0:
                draw_text(surf, gfx.THEME_NAMES[i - 1], 14, (r.centerx, r.bottom + 14), ow=1)
            if sel:
                surf.blit(gfx.draw_icon("check", 26, (130, 255, 150)), (r.centerx - 13, r.bottom - 34))
        draw_text(surf, "LOG STYLE", 24, (36, 318), "midleft", color=(235, 228, 255))
        cur_s = self.s["log_skin"]
        for i in range(5):
            r = self._log_rect(i)
            sel = (cur_s == i - 1)
            pygame.draw.rect(surf, (20, 14, 44), r, border_radius=16)
            pygame.draw.rect(surf, (52, 46, 98), r.inflate(-4, -4), border_radius=14)
            if i == 0:
                draw_text(surf, "AUTO", 20, (r.centerx, r.centery - 8))
            else:
                log = gfx.make_log(118, i - 1)
                small = pygame.transform.smoothscale(log, (68, 68))
                surf.blit(small, small.get_rect(center=(r.centerx, r.centery - 8)))
                draw_text(surf, LOG_NAMES[i - 1], 14, (r.centerx, r.bottom - 14), ow=1)
            if sel:
                pygame.draw.rect(surf, (255, 255, 255), r.inflate(6, 6), 4, border_radius=18)
        draw_text(surf, "AUTO changes the look every 5 stages", 18, (270, 484), color=(205, 198, 240), ow=1)
        # предпросмотр: бревно с выбранным ножом
        skin = 0 if cur_s < 0 else cur_s
        cx, cy = 270, 668
        log = gfx.make_log(118, skin)
        design = self.app.design(self.app.progress.selected())
        spr = gfx.knife_sprite(design)
        sh = gfx.target_shadow(118)
        surf.blit(sh, sh.get_rect(center=(cx + 6, cy + 14)))
        rot = self.t * 28
        for i in range(8):
            a = math.radians(i * 45 + rot)
            d = (math.cos(a), math.sin(a))
            render.draw_knife(surf, spr, (cx + d[0] * 88, cy + d[1] * 88), d[0], d[1], scale=0.62)
        img = pygame.transform.rotozoom(log, -rot, 0.62)
        surf.blit(img, img.get_rect(center=(cx, cy)))
        sh2 = gfx.circle_shading(118)
        sh2 = pygame.transform.smoothscale(sh2, (int(sh2.get_width() * 0.62), int(sh2.get_height() * 0.62)))
        surf.blit(sh2, sh2.get_rect(center=(cx, cy)))
        self.knife_btn.draw(surf)
        self.back.draw(surf)
