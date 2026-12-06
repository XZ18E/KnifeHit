"""Ножи: летящий и падающий (после столкновения/разрушения)."""
import math
from pygame.math import Vector2
import config as C

SPRITE_CENTER_FROM_TIP = C.SPRITE_H / 2 - C.TIP_PAD
GRAVITY = 2300.0


def sprite_rotation(bx, by):
    """Угол (градусы, против часовой для pygame.transform.rotate), при котором
    спрайт «остриём вверх» смотрит рукоятью в направлении (bx,by)."""
    return 90.0 - math.degrees(math.atan2(by, bx))


class Knife:
    """Нож в полёте к мишени (всегда летит строго вверх)."""
    __slots__ = ("design", "tip", "trail_t")

    def __init__(self, design, tip):
        self.design = design
        self.tip = Vector2(tip)
        self.trail_t = 0.0


class FallingKnife:
    """Нож, который отскочил/упал: простая баллистика + вращение."""
    __slots__ = ("design", "pos", "vel", "angle", "spin", "life")

    def __init__(self, design, pos, vel, angle, spin):
        self.design = design
        self.pos = Vector2(pos)          # центр спрайта
        self.vel = Vector2(vel)
        self.angle = angle               # градусы
        self.spin = spin
        self.life = 2.4

    def update(self, dt):
        self.vel.y += GRAVITY * dt
        self.pos += self.vel * dt
        self.angle += self.spin * dt
        self.life -= dt
