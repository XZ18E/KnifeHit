"""Мишень-бревно: вращение, отдача, воткнутые ножи, яблоки."""
import math
from dataclasses import dataclass
from pygame.math import Vector2
import config as C


class RotationController:
    """Профиль вращения: constant / alternate / sine / stopgo (градусы/с).
    Скорость сглаживается ограничением углового ускорения."""

    def __init__(self, cfg=None, omega=None):
        self.cfg = dict(cfg or {"type": "constant", "speed": 90})
        self.t = 0.0
        self.omega = self.goal() if omega is None else omega

    def goal(self):
        c, t = self.cfg, self.t
        typ = c.get("type", "constant")
        if typ == "alternate":
            period = max(0.5, float(c.get("period", 3.0)))
            s = float(c.get("speed", 120))
            return s if int(t // period) % 2 == 0 else -s
        if typ == "sine":
            period = max(0.5, float(c.get("period", 4.0)))
            return float(c.get("base", 0)) + float(c.get("amp", 120)) * math.sin(2 * math.pi * t / period)
        if typ == "stopgo":
            go, stop = float(c.get("go", 1.2)), float(c.get("stop", 0.7))
            return float(c.get("speed", 180)) if (t % (go + stop)) < go else 0.0
        return float(c.get("speed", 90))

    def step(self, dt):
        self.t += dt
        m = float(self.cfg.get("accel", 700)) * dt
        d = self.goal() - self.omega
        self.omega += max(-m, min(m, d))
        return self.omega


@dataclass
class StuckKnife:
    local_angle: float                 # радианы, направление «наружу» в системе бревна
    design: str
    obstacle: bool = False
    wobble: float = 0.0                # градусы (затухающее покачивание)
    wobble_v: float = 0.0
    flash: float = 0.0


class Target:
    kind = "log"

    def __init__(self, radius=C.TARGET_RADIUS, skin=0, rotation_cfg=None):
        self.radius = radius
        self.skin = skin
        self.base_center = Vector2(C.TARGET_CENTER)
        self.offset = Vector2()
        self.offset_vel = Vector2()
        self.rotation = 0.0            # радианы
        self.rot = RotationController(rotation_cfg)
        self.knives = []
        self.apples = []
        self.flash = 0.0

    @property
    def center(self):
        return self.base_center + self.offset

    @property
    def omega(self):
        return self.rot.omega

    def set_rotation(self, cfg):
        self.rot = RotationController(cfg, omega=self.rot.omega)

    def step_rotation(self, h):
        self.rotation += math.radians(self.rot.step(h)) * h

    def update_visual(self, dt):
        # пружина отдачи
        acc = -460.0 * self.offset - 26.0 * self.offset_vel
        self.offset_vel += acc * dt
        self.offset += self.offset_vel * dt
        self.flash = max(0.0, self.flash - dt * 6.0)
        for sk in self.knives:
            sk.wobble_v += (-900.0 * sk.wobble - 18.0 * sk.wobble_v) * dt
            sk.wobble += sk.wobble_v * dt
            sk.flash = max(0.0, sk.flash - dt * 2.5)
        for a in self.apples:
            a.update(dt)

    def recoil(self, impulse=260.0):
        self.offset_vel.y -= impulse
        self.flash = 1.0

    def add_knife(self, local_angle, design, obstacle=False, wobble=7.0):
        sk = StuckKnife(local_angle, design, obstacle)
        sk.wobble_v = wobble * 40.0 * (1 if (len(self.knives) % 2) else -1)
        self.knives.append(sk)
        return sk

    def knife_pose(self, sk):
        """(остриё, единичный вектор «наружу» = от острия к рукояти)."""
        a = self.rotation + sk.local_angle
        d = Vector2(math.cos(a), math.sin(a))
        return self.center + d * (self.radius - C.STICK_DEPTH), d
