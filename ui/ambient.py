"""Лёгкий «живой» фон: медленно всплывающие световые пятна (боке)."""
import math
import random
import pygame
from systems import graphics as gfx

_glow = {}


def _glow_sprite(size, color):
    key = (size, color)
    g = _glow.get(key)
    if g is None:
        g = gfx.soft_blob(size, color, 95, 1.3)
        _glow[key] = g
    return g


class Ambient:
    def __init__(self, count=16, seed=3):
        rng = random.Random(seed)
        self.items = [{
            "x": rng.uniform(0, 540), "y": rng.uniform(0, 1300), "size": rng.choice((26, 38, 52, 70)),
            "v": rng.uniform(10, 34), "ph": rng.uniform(0, 6.28), "sw": rng.uniform(8, 26),
        } for _ in range(count)]
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        for p in self.items:
            p["y"] -= p["v"] * dt
            if p["y"] < -80:
                p["y"] = 1300 + 60
                p["x"] = random.uniform(0, 540)

    def draw(self, surf, theme_idx, virtual_h):
        accent = gfx.THEMES[theme_idx % len(gfx.THEMES)]["accent"]
        off = (gfx.ART_H - virtual_h) // 2
        for p in self.items:
            y = p["y"] - off
            if y < -90 or y > virtual_h + 90:
                continue
            g = _glow_sprite(p["size"], accent)
            surf.blit(g, g.get_rect(center=(p["x"] + math.sin(self.t * 0.4 + p["ph"]) * p["sw"], y)))
