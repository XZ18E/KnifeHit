"""Окно и адаптивное масштабирование.

Ширина логического экрана всегда 540. Высота подбирается под пропорции окна
(от 960 до 1300): на вытянутых телефонах (19.5:9, 20:9) картинка занимает весь
экран без чёрных полос. Игровая «дизайн-область» 540x960 лежит по центру и служит
безопасной зоной (вырез камеры, скруглённые углы), а фон рисуется на всю высоту.
Экраны получают именно дизайн-область (design_surface) и координаты в ней.
"""
import pygame
import config as C

DESIGN_W, DESIGN_H = C.VIRTUAL_W, C.VIRTUAL_H
MAX_H = 1300


def height_for_aspect(aspect):
    """aspect = ширина/высота окна -> логическая высота (чётная, 960..1300)."""
    h = int(round(DESIGN_W / max(0.2, aspect)))
    h = max(DESIGN_H, min(MAX_H, h))
    return h + (h & 1)


class Display:
    def __init__(self, fullscreen=False):
        pygame.display.set_caption(C.TITLE)
        self.windowed_size = self._default_window_size()
        self.fullscreen = False
        self.virtual_h = DESIGN_H
        self.margin = 0
        self.scale = 1.0
        self.off = (0, 0)
        self.virtual = None
        self._scaled = None
        self._sub = None
        if C.IS_ANDROID:
            self._create_android()
        else:
            self._create(self.windowed_size, False)
        self._relayout()
        self._set_icon()
        if fullscreen and not C.IS_ANDROID:
            self.set_fullscreen(True)

    # ------------------------------------------------------------ окно
    @staticmethod
    def _default_window_size():
        try:
            dw, dh = pygame.display.get_desktop_sizes()[0]
        except Exception:                                      # noqa: BLE001
            dw, dh = 1280, 800
        h = max(480, min(DESIGN_H, int(dh * 0.86)))
        return (int(h * DESIGN_W / DESIGN_H), h)

    def _create(self, size, fullscreen):
        flags = pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE
        try:
            self.window = pygame.display.set_mode(size, flags, vsync=1)
        except (TypeError, pygame.error):
            self.window = pygame.display.set_mode(size, flags)

    def _create_android(self):
        """Android: логический размер = пропорции физического экрана, SCALED —
        аппаратное масштабирование (дёшево по CPU) без чёрных полос."""
        try:
            a, b = pygame.display.get_desktop_sizes()[0]
            w, h = min(a, b), max(a, b)
            aspect = w / h
        except Exception:                                      # noqa: BLE001
            aspect = DESIGN_W / DESIGN_H
        lh = height_for_aspect(aspect)
        try:
            self.window = pygame.display.set_mode((DESIGN_W, lh), pygame.FULLSCREEN | pygame.SCALED)
        except pygame.error:
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)

    def _set_icon(self):
        try:
            icon = pygame.image.load(str(C.IMAGE_DIR / "icon.png"))
            pygame.display.set_icon(pygame.transform.smoothscale(icon, (64, 64)))
        except Exception:                                      # noqa: BLE001
            pass

    def set_fullscreen(self, on):
        if C.IS_ANDROID or on == self.fullscreen:
            return
        if on:
            self.windowed_size = self.window.get_size()
            self._create((0, 0), True)
        else:
            self._create(self.windowed_size, False)
        self.fullscreen = on
        self._relayout()

    # ---------------------------------------------------------- раскладка
    def window_size(self):
        return pygame.display.get_surface().get_size()

    def _relayout(self):
        """Подгоняет логическую высоту под текущие пропорции окна."""
        ww, wh = self.window_size()
        h = height_for_aspect(ww / max(1, wh))
        if self.virtual is None or h != self.virtual_h:
            self.virtual_h = h
            self.margin = (h - DESIGN_H) // 2
            self.virtual = pygame.Surface((DESIGN_W, h)).convert()
            self._sub = None
            self._scaled = None

    def begin_frame(self):
        """Вызывать до отрисовки кадра: подгоняет раскладку под текущее окно (без чёрного кадра)."""
        self._relayout()

    def design_surface(self):
        """Поверхность 540x960 (дизайн-область внутри полного экрана)."""
        if self._sub is None:
            self._sub = self.virtual.subsurface((0, self.margin, DESIGN_W, DESIGN_H))
        return self._sub

    def present(self):
        self._relayout()
        win = pygame.display.get_surface()
        ww, wh = win.get_size()
        W, H = DESIGN_W, self.virtual_h
        self.scale = min(ww / W, wh / H)
        dw, dh = max(1, int(W * self.scale)), max(1, int(H * self.scale))
        self.off = ((ww - dw) // 2, (wh - dh) // 2)
        if (dw, dh) != (ww, wh):
            win.fill((8, 6, 18))
        if (dw, dh) == (W, H):
            win.blit(self.virtual, self.off)
        else:
            if self._scaled is None or self._scaled.get_size() != (dw, dh):
                self._scaled = pygame.Surface((dw, dh)).convert()
            pygame.transform.smoothscale(self.virtual, (dw, dh), self._scaled)
            win.blit(self._scaled, self.off)
        pygame.display.flip()

    def to_virtual(self, pos):
        """Координаты окна -> координаты дизайн-области 540x960."""
        s = self.scale or 1.0
        return ((pos[0] - self.off[0]) / s, (pos[1] - self.off[1]) / s - self.margin)
