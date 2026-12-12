"""Главный менеджер приложения: окно, ввод, экраны, переходы, сервисы."""
import logging
import pygame
import config as C
from game.display import Display
from game.input_manager import InputManager, DOWN, UP, MOVE, WHEEL, ACTION
from game.game_state import ScreenId
from game.level_manager import LevelManager
from systems.save_manager import SaveManager
from systems.audio_manager import AudioManager
from systems.progression import Progression, KnifeCatalog
from systems import knife_art, graphics as gfx
from ui import render
from ui.ambient import Ambient

log = logging.getLogger("knifehit")
FADE_TIME = 0.16


class GameManager:
    def __init__(self):
        pygame.init()
        self.save = SaveManager()
        self.save.load()
        self.display = Display(self.save.data["settings"].get("fullscreen", False))
        self.input = InputManager(self.display)
        self.audio = AudioManager(self.save)
        self.levels = LevelManager()
        self.catalog = KnifeCatalog()
        self.progress = Progression(self.save, self.levels, self.catalog)
        self.clock = pygame.time.Clock()
        self.ambient = Ambient()
        self.screens = {}
        self.current = None
        self.current_name = None
        self._pending = None
        self._fade = 0.0
        self._fade_dir = 0
        self.goto(ScreenId.LOADING, fade=False)

    # --------------------------------------------------------- сервисы
    def design(self, kid):
        if kid == "_obstacle":
            return knife_art.OBSTACLE
        return self.catalog.get(kid)

    def theme_for(self, default):
        """Тема фона с учётом персонализации (settings.theme: -1 = авто)."""
        t = self.save.data["settings"].get("theme", -1)
        return default if t < 0 else t

    def log_skin_for(self, default):
        k = self.save.data["settings"].get("log_skin", -1)
        return default if k < 0 else k

    def start_level(self, n):
        self.goto(ScreenId.GAME, level=int(n))

    def set_fullscreen(self, on):
        self.display.set_fullscreen(on)
        self.save.data["settings"]["fullscreen"] = bool(on)
        self.save.mark()

    # --------------------------------------------------------- экраны
    def _make(self, name):
        if name not in self.screens:
            if name == ScreenId.LOADING:
                from ui.loading_screen import LoadingScreen as cls
            elif name == ScreenId.STYLE:
                from ui.style_menu import StyleMenu as cls
            elif name == ScreenId.MENU:
                from ui.main_menu import MainMenu as cls
            elif name == ScreenId.LEVELS:
                from ui.level_menu import LevelMenu as cls
            elif name == ScreenId.COLLECTION:
                from ui.collection_menu import CollectionMenu as cls
            elif name == ScreenId.SETTINGS:
                from ui.settings_menu import SettingsMenu as cls
            else:
                from ui.game_screen import GameScreen as cls
            self.screens[name] = cls(self)
        return self.screens[name]

    def goto(self, name, fade=True, **kwargs):
        if self.current is None or not fade:
            self._switch(name, kwargs)
            return
        if self._pending is None:
            self._pending = (name, kwargs)
            self._fade_dir = 1

    def _switch(self, name, kwargs):
        if self.current:
            self.current.on_exit()
        self.current_name = name
        self.current = self._make(name)
        self.current.on_enter(**kwargs)

    # --------------------------------------------------------- цикл
    @property
    def busy(self):
        return self._fade_dir != 0

    def handle_event(self, ev):
        if ev.kind == ACTION and ev.action == "fullscreen":
            self.set_fullscreen(not self.display.fullscreen)
            return
        if ev.kind == ACTION and ev.action == "focus_lost":
            self.save.save()                     # приложение свернули — сохраняемся
        if self.busy:
            return
        self.current.handle_event(ev)

    def update(self, dt):
        if self._fade_dir:
            self._fade += self._fade_dir * dt / FADE_TIME
            if self._fade_dir > 0 and self._fade >= 1.0:
                self._fade = 1.0
                if self._pending:
                    self._switch(*self._pending)
                    self._pending = None
                self._fade_dir = -1
            elif self._fade_dir < 0 and self._fade <= 0.0:
                self._fade, self._fade_dir = 0.0, 0
        self.ambient.update(dt)
        self.current.update(dt)

    def draw(self):
        self.display.begin_frame()
        full = self.display.virtual
        theme = self.current.bg_theme()
        gfx.draw_background(full, theme, self.display.virtual_h)   # фон на весь экран, без полос
        self.ambient.draw(full, theme, self.display.virtual_h)
        design = self.display.design_surface()
        self.current.draw(design)
        if self._fade > 0.001:
            render.tint(design, (0, 0, 0), 255 * self._fade)

    def run(self):
        self.audio.play_music()
        while not self.input.quit_requested:
            dt = min(self.clock.tick(C.FPS) / 1000.0, 0.05)
            for ev in self.input.poll():
                self.handle_event(ev)
            self.update(dt)
            self.draw()
            self.display.present()
            self.save.autosave()
        self.shutdown()

    def shutdown(self):
        try:
            if self.current:
                self.current.on_exit()
            self.save.save()
        finally:
            pygame.quit()
