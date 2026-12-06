"""Единая точка ввода. Преобразует события мыши/клавиатуры/касаний в
InputEvent в виртуальных координатах. Для мобильной версии достаточно,
что FINGER*-события уже обрабатываются и приходят как обычные указатели."""
from dataclasses import dataclass
import pygame
import config as C

DOWN, UP, MOVE, ACTION, WHEEL = "down", "up", "move", "action", "wheel"


@dataclass
class InputEvent:
    kind: str
    pos: tuple = None
    action: str = None
    value: float = 0.0


class InputManager:
    def __init__(self, display):
        self.display = display
        self.quit_requested = False
        self.pointer = (-999, -999)

    @staticmethod
    def _mouse_ok(e):
        """На ПК игнорируем «мышь», порождённую касанием (берём FINGER*, чтобы не было дублей).
        На Android берём именно её: SDL уже пересчитал координаты в логические."""
        return C.IS_ANDROID or not getattr(e, "touch", False)

    def _finger_pos(self, e):
        ww, wh = self.display.window_size()
        return self.display.to_virtual((e.x * ww, e.y * wh))

    def poll(self):
        out = []
        for e in pygame.event.get():
            t = e.type
            if t == pygame.QUIT:
                self.quit_requested = True
            elif t == pygame.MOUSEBUTTONDOWN and e.button == 1 and self._mouse_ok(e):
                self.pointer = self.display.to_virtual(e.pos)
                out.append(InputEvent(DOWN, self.pointer))
            elif t == pygame.MOUSEBUTTONUP and e.button == 1 and self._mouse_ok(e):
                self.pointer = self.display.to_virtual(e.pos)
                out.append(InputEvent(UP, self.pointer))
            elif t == pygame.MOUSEMOTION and self._mouse_ok(e):
                self.pointer = self.display.to_virtual(e.pos)
                out.append(InputEvent(MOVE, self.pointer))
            elif t == pygame.MOUSEWHEEL:
                out.append(InputEvent(WHEEL, self.pointer, value=float(e.y)))
            elif t == pygame.FINGERDOWN and not C.IS_ANDROID:
                self.pointer = self._finger_pos(e)
                out.append(InputEvent(DOWN, self.pointer))
            elif t == pygame.FINGERUP and not C.IS_ANDROID:
                self.pointer = self._finger_pos(e)
                out.append(InputEvent(UP, self.pointer))
            elif t == pygame.FINGERMOTION and not C.IS_ANDROID:
                self.pointer = self._finger_pos(e)
                out.append(InputEvent(MOVE, self.pointer))
            elif t == pygame.KEYDOWN:
                if e.key == pygame.K_SPACE:
                    out.append(InputEvent(ACTION, action="throw"))
                elif e.key in (pygame.K_ESCAPE, pygame.K_AC_BACK):
                    out.append(InputEvent(ACTION, action="back"))
                elif e.key == pygame.K_p:
                    out.append(InputEvent(ACTION, action="pause"))
                elif e.key == pygame.K_F11 or (e.key == pygame.K_RETURN and e.mod & pygame.KMOD_ALT):
                    out.append(InputEvent(ACTION, action="fullscreen"))
                elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    out.append(InputEvent(ACTION, action="confirm"))
            elif t in (getattr(pygame, "WINDOWFOCUSLOST", -1), getattr(pygame, "APP_WILLENTERBACKGROUND", -2)):
                out.append(InputEvent(ACTION, action="focus_lost"))
        return out
