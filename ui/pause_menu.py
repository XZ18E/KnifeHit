"""Оверлей паузы."""
import pygame
from game.game_state import ScreenId
from systems import graphics as gfx
from ui.text import draw_text
from ui.widgets import Button, Toggle


class PauseMenu:
    def __init__(self, app, game):
        self.app, self.game = app, game
        self.t = 0.0
        a = app
        s = lambda: a.save.data["settings"]
        self.resume = Button(a, (120, 330, 300, 70), "RESUME", game.resume, "green", "play", 32)
        self.restart = Button(a, (120, 416, 300, 66), "RESTART", game.restart, "blue", "restart", 28)
        self.menu = Button(a, (120, 498, 300, 66), "MENU", lambda: a.goto(ScreenId.MENU), "gray", "home", 28)
        self.tm = Toggle(a, (80, 590, 380, 58), "Music", "music", lambda: s()["music"], a.audio.set_music_enabled)
        self.ts = Toggle(a, (80, 658, 380, 58), "Sound FX", "sound", lambda: s()["sfx"], a.audio.set_sfx_enabled)
        self.widgets = [self.resume, self.restart, self.menu, self.tm, self.ts]

    def handle_event(self, ev):
        for w in self.widgets:
            if w.handle(ev):
                return True
        if ev.kind == "action" and ev.action in ("back", "pause"):
            self.game.resume()
        return True

    def update(self, dt):
        self.t = min(1.0, self.t + dt * 6)
        for w in self.widgets:
            w.update(dt)

    def draw(self, surf):
        dim = pygame.Surface((540, 960), pygame.SRCALPHA)
        dim.fill((8, 4, 24, int(170 * self.t)))
        surf.blit(dim, (0, 0))
        surf.blit(gfx.make_panel(440, 500, (30, 24, 66, 240), (255, 255, 255, 60), 30), (50, 240))
        draw_text(surf, "PAUSED", 56, (270, 285), color=(255, 235, 170))
        for w in self.widgets:
            w.draw(surf)
