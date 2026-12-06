"""Виджеты интерфейса: кнопки (с анимацией), переключатели, слайдеры, прокрутка."""
import math
import time
import pygame
from game.input_manager import DOWN, UP, MOVE, WHEEL
from game.utils import clamp, lerp
from systems import graphics as gfx
from ui.text import draw_text, text_width


class Button:
    def __init__(self, app, rect, text="", callback=None, style="primary", icon=None, size=34, sound="click"):
        self.app = app
        self.rect = pygame.Rect(rect)
        self.text, self.callback, self.style, self.icon = text, callback, style, icon
        self.size, self.sound = size, sound
        self.enabled = True
        self.visible = True
        self.pressed = False
        self.hover = False
        self.scale = 1.0
        self.pulse = False
        self._t = 0.0
        self._cache = {}

    def _render(self, hover):
        key = (self.text, self.style, self.icon, hover, self.enabled, self.size, self.rect.size)
        img = self._cache.get(key)
        if img is None:
            style = self.style if self.enabled else "gray"
            w, h = self.rect.size
            img = gfx.make_button(w, h, style, hover and self.enabled).copy()
            body_cy = (h - max(4, h // 12)) // 2 + 1
            icon_s = int(h * 0.5)
            tw = text_width(self.text, self.size) if self.text else 0
            total = tw + (icon_s + (10 if self.text else 0) if self.icon else 0)
            x = (w - total) // 2
            if self.icon:
                ic = gfx.draw_icon(self.icon, icon_s)
                img.blit(ic, (x, body_cy - icon_s // 2))
                x += icon_s + (10 if self.text else 0)
            if self.text:
                draw_text(img, self.text, self.size, (x + tw // 2, body_cy), outline=(40, 20, 30))
            if not self.enabled:
                img.set_alpha(190)
            self._cache[key] = img
        return img

    def handle(self, ev):
        if not (self.visible and self.enabled):
            return False
        if ev.kind == DOWN and self.rect.collidepoint(ev.pos):
            self.pressed = True
            return True
        if ev.kind == MOVE:
            self.hover = self.rect.collidepoint(ev.pos)
        elif ev.kind == UP:
            was = self.pressed
            self.pressed = False
            if was and self.rect.collidepoint(ev.pos):
                if self.sound:
                    self.app.audio.play(self.sound)
                if self.callback:
                    self.callback()
                return True
            return was
        return False

    def update(self, dt):
        self._t += dt
        target = 0.93 if self.pressed else (1.04 if self.hover else 1.0)
        if self.pulse and not self.pressed:
            target = 1.0 + 0.04 * math.sin(self._t * 5.0)
        self.scale += (target - self.scale) * min(1.0, dt * 18)

    def draw(self, surf):
        if not self.visible:
            return
        img = self._render(self.hover and not self.pressed)
        if abs(self.scale - 1.0) > 0.004:
            img = pygame.transform.smoothscale(img, (max(1, int(img.get_width() * self.scale)),
                                                     max(1, int(img.get_height() * self.scale))))
        surf.blit(img, img.get_rect(center=self.rect.center))


class Toggle:
    """Строка настроек: подпись + иконка слева, переключатель справа."""

    def __init__(self, app, rect, label, icon, getter, setter):
        self.app, self.rect = app, pygame.Rect(rect)
        self.label, self.icon, self.getter, self.setter = label, icon, getter, setter
        self.knob = 1.0 if getter() else 0.0
        self.pressed = False

    def handle(self, ev):
        if ev.kind == DOWN and self.rect.collidepoint(ev.pos):
            self.pressed = True
            return True
        if ev.kind == UP:
            was, self.pressed = self.pressed, False
            if was and self.rect.collidepoint(ev.pos):
                self.setter(not self.getter())
                self.app.audio.play("click")
                return True
        return False

    def update(self, dt):
        self.knob += ((1.0 if self.getter() else 0.0) - self.knob) * min(1.0, dt * 16)

    def draw(self, surf):
        r = self.rect
        surf.blit(gfx.make_panel(r.w, r.h, (255, 255, 255, 22), (255, 255, 255, 40), 20), r)
        surf.blit(gfx.draw_icon(self.icon, 34), (r.x + 18, r.centery - 17))
        draw_text(surf, self.label, 28, (r.x + 66, r.centery), "midleft")
        sw, sh = 84, 44
        sx, sy = r.right - sw - 18, r.centery - sh // 2
        on = self.knob
        col = tuple(int(lerp(a, b, on)) for a, b in zip((90, 90, 120), (80, 210, 100)))
        pygame.draw.rect(surf, (20, 14, 40), (sx - 2, sy - 2, sw + 4, sh + 4), border_radius=sh // 2 + 2)
        pygame.draw.rect(surf, col, (sx, sy, sw, sh), border_radius=sh // 2)
        kx = sx + 4 + (sw - sh) * on + sh // 2 - 4
        pygame.draw.circle(surf, (30, 20, 50), (int(kx), sy + sh // 2 + 2), sh // 2 - 3)
        pygame.draw.circle(surf, (255, 255, 255), (int(kx), sy + sh // 2), sh // 2 - 3)


class Slider:
    def __init__(self, app, rect, getter, setter, on_release=None):
        self.app, self.rect = app, pygame.Rect(rect)
        self.getter, self.setter, self.on_release = getter, setter, on_release
        self.drag = False

    def _set_from(self, x):
        self.setter(clamp((x - self.rect.x) / self.rect.w, 0.0, 1.0))

    def handle(self, ev):
        if ev.kind == DOWN and self.rect.inflate(30, 40).collidepoint(ev.pos):
            self.drag = True
            self._set_from(ev.pos[0])
            return True
        if ev.kind == MOVE and self.drag:
            self._set_from(ev.pos[0])
            return True
        if ev.kind == UP and self.drag:
            self.drag = False
            if self.on_release:
                self.on_release()
            return True
        return False

    def update(self, dt):
        pass

    def draw(self, surf):
        r, v = self.rect, self.getter()
        pygame.draw.rect(surf, (20, 14, 40), r.inflate(6, 6), border_radius=r.h // 2 + 3)
        pygame.draw.rect(surf, (80, 80, 120), r, border_radius=r.h // 2)
        if v > 0.01:
            pygame.draw.rect(surf, (255, 190, 60), (r.x, r.y, max(r.h, int(r.w * v)), r.h), border_radius=r.h // 2)
        kx = r.x + r.w * v
        pygame.draw.circle(surf, (30, 20, 50), (int(kx), r.centery + 2), r.h + 4)
        pygame.draw.circle(surf, (255, 255, 255), (int(kx), r.centery), r.h + 4)
        pygame.draw.circle(surf, (255, 170, 40), (int(kx), r.centery), r.h - 2)


class ScrollArea:
    """Вертикальная прокрутка перетаскиванием, колесом и с инерцией; отличает клик от драга."""

    def __init__(self, rect, content_h):
        self.rect = pygame.Rect(rect)
        self.content_h = content_h
        self.offset = 0.0
        self.vel = 0.0
        self.dragging = False
        self.moved = False
        self._down = (0, 0)
        self._last = (0, 0)
        self._last_t = 0.0

    @property
    def max_offset(self):
        return max(0.0, self.content_h - self.rect.h)

    def down(self, pos):
        if not self.rect.collidepoint(pos):
            return False
        self.dragging, self.moved, self.vel = True, False, 0.0
        self._down = self._last = pos
        self._last_t = time.perf_counter()
        return True

    def move(self, pos):
        if not self.dragging:
            return
        if abs(pos[1] - self._down[1]) > 10:
            self.moved = True
        if self.moved:
            now = time.perf_counter()
            dy = pos[1] - self._last[1]
            dt = max(1e-3, now - self._last_t)
            self.offset = clamp(self.offset - dy, -60, self.max_offset + 60)
            self.vel = lerp(self.vel, -dy / dt, 0.4)
            self._last_t = now
        self._last = pos

    def up(self, pos):
        """Возвращает позицию клика (если это был клик, а не прокрутка)."""
        was, self.dragging = self.dragging, False
        if was and not self.moved and self.rect.collidepoint(pos):
            return pos
        return None

    def wheel(self, v):
        self.offset = clamp(self.offset - v * 70, 0, self.max_offset)
        self.vel = 0.0

    def update(self, dt):
        if self.dragging:
            return
        self.offset += self.vel * dt
        self.vel *= math.exp(-5.0 * dt)
        if abs(self.vel) < 8:
            self.vel = 0.0
        if self.offset < 0:
            self.offset += (0 - self.offset) * min(1, dt * 14)
            self.vel = 0
        elif self.offset > self.max_offset:
            self.offset += (self.max_offset - self.offset) * min(1, dt * 14)
            self.vel = 0

    def to_content(self, pos):
        return (pos[0] - self.rect.x, pos[1] - self.rect.y + self.offset)


def draw_apple_counter(app, surf, right, cy, value, bump=0.0):
    """Плашка с яблоками справа-сверху."""
    txt = str(value)
    tw = text_width(txt, 34)
    w = tw + 96
    r = pygame.Rect(right - w, cy - 27, w, 54)
    surf.blit(gfx.make_panel(r.w, r.h, (20, 14, 44, 190), (255, 255, 255, 40), 27), r)
    ic = gfx.make_apple(44)
    s = 1.0 + 0.25 * bump
    ic = pygame.transform.smoothscale(ic, (int(44 * s), int(44 * s))) if bump > 0.01 else ic
    surf.blit(ic, ic.get_rect(center=(r.x + 32, r.centery + 1)))
    draw_text(surf, txt, 34, (r.right - 20, r.centery + 1), "midright", color=(255, 240, 200))
    return r


def draw_header(app, surf, title, apples=None, bump=0.0):
    draw_text(surf, title, 52, (270, 62), "center", color=(255, 235, 170))
    if apples is not None:
        draw_apple_counter(app, surf, 524, 62 if False else 128, apples, bump)
