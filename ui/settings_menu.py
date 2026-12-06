"""Настройки: музыка/звуки (отдельно), громкость, полный экран, сброс прогресса."""
import pygame
from game.game_state import Screen, ScreenId
from game.input_manager import DOWN, UP, MOVE
from systems import graphics as gfx
from ui.text import draw_text
from ui.widgets import Button, Toggle, Slider
import config as C


class SettingsMenu(Screen):
    def __init__(self, app):
        super().__init__(app)
        a = app
        s = lambda: a.save.data["settings"]
        self.back = Button(a, (16, 16, 66, 62), "", lambda: a.goto(ScreenId.MENU), "gray", "back")
        self.toggles = [
            Toggle(a, (40, 130, 460, 70), "Music", "music", lambda: s()["music"], a.audio.set_music_enabled),
            Toggle(a, (40, 214, 460, 70), "Sound FX", "sound", lambda: s()["sfx"], a.audio.set_sfx_enabled),
            Toggle(a, (40, 298, 460, 70), "Fullscreen (F11)", "levels", lambda: a.display.fullscreen, a.set_fullscreen),
        ]
        if C.IS_ANDROID:
            self.toggles.pop()                 # полноэкранный режим на телефоне всегда включён
        self.sliders = [
            Slider(a, (60, 450, 420, 14), lambda: s()["music_volume"], a.audio.set_music_volume),
            Slider(a, (60, 540, 420, 14), lambda: s()["sfx_volume"], a.audio.set_sfx_volume,
                   on_release=lambda: a.audio.play("hit")),
        ]
        self.reset_btn = Button(a, (110, 640, 320, 66), "RESET PROGRESS", self._ask_reset, "red", None, 26)
        self.confirm = False
        self.yes = Button(a, (110, 520, 150, 62), "YES", self._do_reset, "red", None, 30)
        self.no = Button(a, (280, 520, 150, 62), "NO", lambda: setattr(self, "confirm", False), "gray", None, 30)

    def on_enter(self, **kw):
        self.confirm = False

    def _ask_reset(self):
        self.confirm = True

    def _do_reset(self):
        self.app.save.reset()
        self.app.progress.d["settings"].update(self.app.save.data["settings"])
        self.app.audio.apply_settings()
        self.confirm = False
        for sc in ("menu", "levels", "collection"):
            self.app.screens.pop(sc, None)

    def handle_event(self, ev):
        if self.confirm:
            for b in (self.yes, self.no):
                if b.handle(ev):
                    return
            if ev.kind == "action" and ev.action == "back":
                self.confirm = False
            return
        for w in self.toggles + self.sliders + [self.reset_btn, self.back]:
            if w.handle(ev):
                return
        if ev.kind == "action" and ev.action == "back":
            self.app.save.save()
            self.app.goto(ScreenId.MENU)

    def update(self, dt):
        for w in self.toggles + [self.back, self.reset_btn, self.yes, self.no]:
            w.update(dt)

    def on_exit(self):
        self.app.save.save()

    def draw(self, surf):
        surf.blit(gfx.make_background(5), (0, 0))
        draw_text(surf, "SETTINGS", 50, (270, 54), color=(255, 235, 170))
        for t in self.toggles:
            t.draw(surf)
        s = self.app.save.data["settings"]
        draw_text(surf, f"Music volume  {int(s['music_volume'] * 100)}%", 26, (60, 410), "midleft")
        draw_text(surf, f"Effects volume  {int(s['sfx_volume'] * 100)}%", 26, (60, 500), "midleft")
        for sl in self.sliders:
            sl.draw(surf)
        self.reset_btn.draw(surf)
        draw_text(surf, "Save file:", 18, (270, 760), color=(200, 195, 235), ow=1)
        path = str(self.app.save.path)
        if len(path) > 46:
            path = "..." + path[-43:]
        draw_text(surf, path, 16, (270, 784), color=(170, 165, 215), ow=1)
        draw_text(surf, "Tap / Space — throw    Back / Esc / P — pause", 18, (270, 850), color=(200, 195, 235), ow=1)
        draw_text(surf, "Knife Hit  •  made with Python + Pygame", 18, (270, 900), color=(150, 145, 195), ow=1)
        self.back.draw(surf)
        if self.confirm:
            dim = pygame.Surface((540, 960), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 170))
            surf.blit(dim, (0, 0))
            surf.blit(gfx.make_panel(420, 270, (30, 24, 66, 245), (255, 120, 120, 120), 28), (60, 400))
            draw_text(surf, "Reset ALL progress?", 34, (270, 450), color=(255, 200, 190))
            draw_text(surf, "Apples, levels and knives", 22, (270, 488), color=(220, 215, 255), ow=1)
            self.yes.draw(surf)
            self.no.draw(surf)
