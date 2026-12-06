"""Окно и масштабирование: игра рисуется в виртуальной поверхности 540x960,
затем вписывается в окно/экран с чёрными полями (любое разрешение и пропорции)."""
import pygame
import config as C


class Display:
    def __init__(self, fullscreen=False):
        pygame.display.set_caption(C.TITLE)
        self.windowed_size = self._default_window_size()
        self.fullscreen = False
        self.scale = 1.0
        self.off = (0, 0)
        self._scaled = None
        self._create(self.windowed_size, False)
        self.virtual = pygame.Surface((C.VIRTUAL_W, C.VIRTUAL_H)).convert()
        self._set_icon()
        if fullscreen:
            self.set_fullscreen(True)

    @staticmethod
    def _default_window_size():
        try:
            dw, dh = pygame.display.get_desktop_sizes()[0]
        except Exception:                                      # noqa: BLE001
            dw, dh = 1280, 800
        h = max(480, min(C.VIRTUAL_H, int(dh * 0.86)))
        return (int(h * C.VIRTUAL_W / C.VIRTUAL_H), h)

    def _create(self, size, fullscreen):
        if C.IS_ANDROID:
            # Всегда полный экран; SCALED — аппаратное масштабирование видеокартой (быстро на телефонах)
            # с сохранением пропорций; координаты касаний приходят уже в логических 540x960.
            try:
                self.window = pygame.display.set_mode((C.VIRTUAL_W, C.VIRTUAL_H), pygame.FULLSCREEN | pygame.SCALED)
            except pygame.error:
                self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            return
        flags = pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE
        try:
            self.window = pygame.display.set_mode(size, flags, vsync=1)
        except (TypeError, pygame.error):
            self.window = pygame.display.set_mode(size, flags)

    def _set_icon(self):
        try:
            from systems import graphics as g
            ico = pygame.Surface((64, 64), pygame.SRCALPHA)
            pygame.draw.circle(ico, (200, 140, 80), (32, 32), 30)
            pygame.draw.circle(ico, (120, 78, 44), (32, 32), 30, 4)
            ico.blit(g.make_apple(34), (15, 14))
            pygame.display.set_icon(ico)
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

    def present(self):
        win = pygame.display.get_surface()
        ww, wh = win.get_size()
        W, H = C.VIRTUAL_W, C.VIRTUAL_H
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
        s = self.scale or 1.0
        return ((pos[0] - self.off[0]) / s, (pos[1] - self.off[1]) / s)

    def window_size(self):
        return pygame.display.get_surface().get_size()
