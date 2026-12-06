"""Небольшие математические и цветовые утилиты."""
import math


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ease_out_cubic(t):
    t = clamp(t, 0.0, 1.0)
    return 1 - (1 - t) ** 3


def ease_in_cubic(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * t


def ease_out_back(t, s=1.70158):
    t = clamp(t, 0.0, 1.0) - 1
    return 1 + t * t * ((s + 1) * t + s)


def ease_out_elastic(t):
    t = clamp(t, 0.0, 1.0)
    if t in (0.0, 1.0):
        return t
    return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi) / 3) + 1


def norm_angle(a):
    """Нормализация угла в (-pi, pi]."""
    return (a + math.pi) % (2 * math.pi) - math.pi


def ang_dist(a, b):
    return abs(norm_angle(a - b))


def mix(c1, c2, t):
    n = min(len(c1), len(c2))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(n))


def lighten(c, t):
    return mix(c[:3], (255, 255, 255), t)


def darken(c, t):
    return mix(c[:3], (0, 0, 0), t)
