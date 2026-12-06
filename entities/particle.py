"""Частицы, осколки и всплывающие тексты."""
import math
import random
import pygame
from pygame.math import Vector2


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max", "size", "color", "kind",
                 "gravity", "drag", "angle", "spin")

    def __init__(self, x, y, vx, vy, life, size, color, kind="dot", gravity=0.0, drag=0.0, spin=0.0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max = life
        self.size = size
        self.color = color
        self.kind = kind
        self.gravity = gravity
        self.drag = drag
        self.angle = random.uniform(0, 6.28)
        self.spin = spin


class Shard:
    """Кусок разбитой мишени / половинка яблока (картинка + баллистика)."""
    __slots__ = ("surf", "pos", "vel", "angle", "spin", "life", "gravity")

    def __init__(self, surf, pos, vel, angle=0.0, spin=0.0, life=1.6, gravity=2000.0):
        self.surf, self.pos, self.vel = surf, Vector2(pos), Vector2(vel)
        self.angle, self.spin, self.life, self.gravity = angle, spin, life, gravity

    def update(self, dt):
        self.vel.y += self.gravity * dt
        self.pos += self.vel * dt
        self.angle += self.spin * dt
        self.life -= dt


class FloatingText:
    __slots__ = ("text", "pos", "color", "life", "max", "size")

    def __init__(self, text, pos, color=(255, 255, 255), life=0.9, size=34):
        self.text, self.pos, self.color = text, Vector2(pos), color
        self.life = self.max = life
        self.size = size


WOOD_COLORS = [(196, 140, 84), (160, 104, 58), (222, 172, 112), (120, 78, 44)]


class ParticleSystem:
    def __init__(self, limit=700):
        self.items = []
        self.shards = []
        self.texts = []
        self.limit = limit

    def _add(self, p):
        if len(self.items) < self.limit:
            self.items.append(p)

    # ---------- генераторы эффектов ----------
    def wood(self, x, y, nx, ny, n=12, colors=None):
        cols = colors or WOOD_COLORS
        base = math.atan2(ny, nx)
        for _ in range(n):
            a = base + random.uniform(-1.1, 1.1)
            s = random.uniform(120, 470)
            self._add(Particle(x, y, math.cos(a) * s, math.sin(a) * s, random.uniform(0.35, 0.75),
                               random.uniform(3, 7), random.choice(cols), "chip", 900, 1.5,
                               random.uniform(-14, 14)))

    def juice(self, x, y, color=(235, 60, 70), n=18):
        for _ in range(n):
            a = random.uniform(0, 6.28)
            s = random.uniform(80, 420)
            self._add(Particle(x, y, math.cos(a) * s, math.sin(a) * s - 120, random.uniform(0.3, 0.7),
                               random.uniform(3, 7), color, "dot", 1100, 1.2))

    def sparks(self, x, y, n=16, color=(255, 230, 150)):
        for _ in range(n):
            a = random.uniform(0, 6.28)
            s = random.uniform(200, 700)
            self._add(Particle(x, y, math.cos(a) * s, math.sin(a) * s, random.uniform(0.15, 0.4),
                               random.uniform(2, 4), color, "spark", 600, 2.0))

    def confetti(self, x, y, n=40, spread=1.0):
        cols = [(255, 90, 90), (255, 200, 60), (90, 220, 120), (90, 170, 255), (210, 120, 255)]
        for _ in range(n):
            a = random.uniform(-3.14, 0) * spread - 0.0
            s = random.uniform(250, 800)
            self._add(Particle(x, y, math.cos(a) * s, math.sin(a) * s, random.uniform(0.9, 1.7),
                               random.uniform(5, 9), random.choice(cols), "confetti", 700, 1.3,
                               random.uniform(-9, 9)))

    def ring(self, x, y, color=(255, 255, 255), size=90):
        self._add(Particle(x, y, 0, 0, 0.35, size, color, "ring"))

    def text(self, text, pos, color=(255, 255, 255), size=34, life=0.9):
        self.texts.append(FloatingText(text, pos, color, life, size))

    def shard(self, shard):
        self.shards.append(shard)

    # ---------- обновление ----------
    def update(self, dt):
        alive = []
        for p in self.items:
            p.life -= dt
            if p.life <= 0:
                continue
            if p.drag:
                k = max(0.0, 1.0 - p.drag * dt)
                p.vx *= k
                p.vy *= k
            p.vy += p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.angle += p.spin * dt
            alive.append(p)
        self.items = alive
        for s in self.shards:
            s.update(dt)
        self.shards = [s for s in self.shards if s.life > 0 and s.pos.y < 1300]
        for t in self.texts:
            t.life -= dt
            t.pos.y -= 70 * dt
        self.texts = [t for t in self.texts if t.life > 0]

    # ---------- отрисовка ----------
    def draw(self, surf, ox=0, oy=0):
        for p in self.items:
            f = p.life / p.max
            x, y = p.x + ox, p.y + oy
            if p.kind == "dot":
                r = max(1, int(p.size * (0.4 + 0.6 * f)))
                pygame.draw.circle(surf, p.color, (int(x), int(y)), r)
            elif p.kind == "chip":
                s = p.size * (0.5 + 0.5 * f)
                ca, sa = math.cos(p.angle), math.sin(p.angle)
                pts = [(x + ca * s - sa * s * 0.5, y + sa * s + ca * s * 0.5),
                       (x - ca * s - sa * s * 0.5, y - sa * s + ca * s * 0.5),
                       (x - ca * s + sa * s * 0.5, y - sa * s - ca * s * 0.5),
                       (x + ca * s + sa * s * 0.5, y + sa * s - ca * s * 0.5)]
                pygame.draw.polygon(surf, p.color, pts)
            elif p.kind == "spark":
                ln = 0.018
                pygame.draw.line(surf, p.color, (x, y), (x - p.vx * ln, y - p.vy * ln),
                                 max(1, int(p.size * f + 0.5)))
            elif p.kind == "confetti":
                s = p.size * (0.5 + 0.5 * f)
                w = abs(math.cos(p.angle * 1.7)) * s + 1
                ca, sa = math.cos(p.angle), math.sin(p.angle)
                pts = [(x + ca * s - sa * w, y + sa * s + ca * w), (x - ca * s - sa * w, y - sa * s + ca * w),
                       (x - ca * s + sa * w, y - sa * s - ca * w), (x + ca * s + sa * w, y + sa * s - ca * w)]
                pygame.draw.polygon(surf, p.color, pts)
            elif p.kind == "ring":
                k = 1.0 - f
                pygame.draw.circle(surf, p.color, (int(x), int(y)), int(p.size * (0.3 + 0.9 * k)),
                                   max(1, int(6 * f)))
        for s in self.shards:
            img = pygame.transform.rotate(s.surf, s.angle)
            surf.blit(img, img.get_rect(center=(s.pos.x + ox, s.pos.y + oy)))
        if self.texts:
            from ui.text import draw_text
            for t in self.texts:
                f = t.life / t.max
                size = int(t.size * (1.0 + 0.25 * (1 - f) if f > 0.8 else 1.0))
                draw_text(surf, t.text, size, (t.pos.x + ox, t.pos.y + oy), color=t.color)
