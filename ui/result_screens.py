"""Оверлеи результата: победа (награды, новый нож) и поражение."""
import math
import pygame
from game.game_state import ScreenId
from game.utils import ease_out_back, ease_out_cubic
from systems import graphics as gfx
from systems.progression import RARITY_COLORS
from ui.text import draw_text
from ui.widgets import Button


class WinOverlay:
    def __init__(self, app, game):
        self.app, self.game = app, game
        s = game.session
        summ = s.summary()
        app.progress.record_session(summ, True)
        self.reward = app.progress.complete_level(game.level_no, game.cfg, summ)
        self.collected = s.apples_collected
        self.is_boss = s.is_boss
        self.t = 0.0
        self.new_knife = self.reward.new_knives[0] if self.reward.new_knives else None
        app.audio.play("win")
        if self.new_knife:
            self._knife_sound = 1.1
        else:
            self._knife_sound = None
        extra = 150 if self.new_knife else 0
        self.h = 470 + extra
        self.y0 = 250 - extra // 2
        by = self.y0 + self.h - 100
        self.next = Button(app, (60, by, 250, 74), "NEXT", game.next_level, "green", "play", 36)
        self.next.pulse = True
        self.menu = Button(app, (324, by + 4, 156, 66), "MENU", lambda: app.goto(ScreenId.MENU), "gray", "home", 24)

    def handle_event(self, ev):
        if self.t > 0.5:
            for b in (self.next, self.menu):
                if b.handle(ev):
                    break
            if ev.kind == "action" and ev.action == "confirm":
                self.game.next_level()
        return True

    def update(self, dt):
        self.t += dt
        if self._knife_sound and self.t > self._knife_sound:
            self.app.audio.play("unlock")
            self._knife_sound = None
        for b in (self.next, self.menu):
            b.update(dt)

    def draw(self, surf):
        dim = pygame.Surface((540, 960), pygame.SRCALPHA)
        dim.fill((8, 4, 24, int(150 * min(1, self.t * 4))))
        surf.blit(dim, (0, 0))
        k = ease_out_back(min(1.0, self.t * 2.4))
        panel = gfx.make_panel(440, self.h, (30, 24, 66, 242), (255, 214, 120, 120), 30)
        scaled = pygame.transform.smoothscale(panel, (max(2, int(440 * k)), max(2, int(self.h * k))))
        surf.blit(scaled, scaled.get_rect(center=(270, self.y0 + self.h // 2)))
        if k < 0.95:
            return
        y = self.y0 + 56
        title = "BOSS DEFEATED!" if self.is_boss else f"STAGE {self.game.level_no} CLEAR!"
        draw_text(surf, title, 46 if self.is_boss else 48, (270, y), color=(255, 226, 120), outline=(90, 40, 10), ow=4)
        y += 74
        shown = min(self.collected, int(max(0, self.t - 0.5) * 14))
        surf.blit(gfx.make_apple(48), (150, y - 24))
        draw_text(surf, f"+{shown}", 44, (214, y), "midleft", color=(255, 240, 200))
        draw_text(surf, "collected", 22, (330, y + 2), "midleft", color=(210, 205, 245), ow=1)
        y += 62
        if self.reward.bonus_apples:
            show = self.t > 0.9
            if show:
                a = min(1.0, (self.t - 0.9) * 4)
                draw_text(surf, f"Stage bonus  +{self.reward.bonus_apples}", 30, (270, y), color=(150, 240, 150), alpha=int(255 * a))
        else:
            draw_text(surf, "Bonus already claimed", 22, (270, y), color=(190, 185, 225), ow=1)
        y += 56
        if self.new_knife and self.t > 1.1:
            d = self.app.catalog.get(self.new_knife)
            rc = RARITY_COLORS[d["rarity"]]
            a = ease_out_cubic((self.t - 1.1) * 2)
            draw_text(surf, "NEW KNIFE UNLOCKED!", 28, (270, y), color=(255, 215, 90), alpha=int(255 * a))
            g = gfx.rarity_glow(rc, 220)
            surf.blit(g, g.get_rect(center=(270, y + 82)))
            spr = gfx.knife_sprite(d)
            img = pygame.transform.rotozoom(spr, 25 + math.sin(self.t * 3) * 8, 1.0 * a)
            surf.blit(img, img.get_rect(center=(190, y + 82)))
            draw_text(surf, d["name"], 28, (350, y + 66), color=(255, 245, 220))
            draw_text(surf, d["rarity"].upper(), 22, (350, y + 100), color=rc)
        for b in (self.next, self.menu):
            b.draw(surf)


class LoseOverlay:
    def __init__(self, app, game):
        self.app, self.game = app, game
        s = game.session
        app.progress.record_session(s.summary(), False)
        app.save.save()
        self.t = 0.0
        if s.lose_reason == "Knives collided!":
            app.audio.play("lose")
        self.y0 = 230
        self.h = 480
        self.retry = Button(app, (80, self.y0 + 330, 380, 76), "RETRY", game.restart, "primary", "restart", 38)
        self.retry.pulse = True
        self.menu = Button(app, (80, self.y0 + 418 - 8, 182, 62), "MENU", lambda: app.goto(ScreenId.MENU), "gray", "home", 24)
        self.levels = Button(app, (278, self.y0 + 418 - 8, 182, 62), "LEVELS", lambda: app.goto(ScreenId.LEVELS), "blue", "levels", 24)
        self.h = 500

    def handle_event(self, ev):
        if self.t > 0.4:
            for b in (self.retry, self.menu, self.levels):
                if b.handle(ev):
                    break
            if ev.kind == "action" and ev.action == "confirm":
                self.game.restart()
        return True

    def update(self, dt):
        self.t += dt
        for b in (self.retry, self.menu, self.levels):
            b.update(dt)

    def draw(self, surf):
        s = self.game.session
        dim = pygame.Surface((540, 960), pygame.SRCALPHA)
        dim.fill((30, 0, 10, int(150 * min(1, self.t * 4))))
        surf.blit(dim, (0, 0))
        k = ease_out_back(min(1.0, self.t * 2.4))
        panel = gfx.make_panel(440, self.h, (36, 20, 60, 242), (255, 110, 110, 120), 30)
        scaled = pygame.transform.smoothscale(panel, (max(2, int(440 * k)), max(2, int(self.h * k))))
        surf.blit(scaled, scaled.get_rect(center=(270, self.y0 + self.h // 2)))
        if k < 0.95:
            return
        draw_text(surf, "GAME OVER", 56, (270, self.y0 + 56), color=(255, 110, 100), outline=(70, 10, 20), ow=4)
        draw_text(surf, s.lose_reason, 26, (270, self.y0 + 110), color=(255, 215, 200), ow=2)
        label = f"Stage {self.game.level_no}"
        draw_text(surf, label, 30, (270, self.y0 + 166), color=(255, 235, 170))
        total = max(1, s.total)
        frac = s.hits / total
        pygame.draw.rect(surf, (16, 10, 36), (100, self.y0 + 202, 340, 26), border_radius=13)
        if frac > 0.02:
            pygame.draw.rect(surf, (255, 170, 50), (104, self.y0 + 206, int(332 * frac), 18), border_radius=9)
        draw_text(surf, f"Hits {s.hits} / {s.total}", 22, (270, self.y0 + 215), ow=2)
        if s.apples_collected:
            surf.blit(gfx.make_apple(40), (186, self.y0 + 246))
            draw_text(surf, f"+{s.apples_collected} kept", 26, (236, self.y0 + 268), "midleft", color=(255, 240, 200))
        for b in (self.retry, self.menu, self.levels):
            b.draw(surf)
