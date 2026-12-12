"""Базовый класс экрана и идентификаторы экранов."""


class ScreenId:
    MENU = "menu"
    LEVELS = "levels"
    COLLECTION = "collection"
    SETTINGS = "settings"
    STYLE = "style"
    LOADING = "loading"
    GAME = "game"


class Screen:
    """Экран: получает события, обновляется по dt, рисует в виртуальную поверхность."""

    def __init__(self, app):
        self.app = app

    def bg_theme(self):
        """Номер темы фона (рисует GameManager на весь экран, включая поля)."""
        return self.app.theme_for(0)

    def on_enter(self, **kwargs):
        pass

    def on_exit(self):
        pass

    def handle_event(self, ev):
        pass

    def update(self, dt):
        pass

    def draw(self, surf):
        pass
