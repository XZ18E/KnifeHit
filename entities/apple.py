"""Яблоко на поверхности бревна (собираемый игровой объект)."""
import math
import random
from pygame.math import Vector2
import config as C


class Apple:
    def __init__(self, local_angle):
        self.angle = local_angle          # радианы, в системе бревна
        self.alive = True
        self.phase = random.uniform(0, 6.28)
        self.pop = 0.0                    # анимация появления 0..1

    def update(self, dt):
        self.phase += dt * 3.0
        if self.pop < 1.0:
            self.pop = min(1.0, self.pop + dt * 5.0)

    def world_pos(self, target):
        a = target.rotation + self.angle
        d = Vector2(math.cos(a), math.sin(a))
        return target.center + d * (target.radius + C.APPLE_OFFSET), d
