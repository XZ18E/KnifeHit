"""Бот для автоматической проверки проходимости уровней (без графики)."""
import math
import random
import config as C
from game.utils import ang_dist
from game.level_session import LevelSession

FLIGHT = (C.KNIFE_READY_TIP_Y - (C.TARGET_CENTER[1] + C.TARGET_RADIUS - C.STICK_DEPTH)) / C.KNIFE_SPEED


def safe_to_throw(s, margin_deg=14.0):
    t = s.target
    omega = math.radians(t.rot.omega)
    margin = math.radians(margin_deg)
    for sk in t.knives:
        a = t.rotation + sk.local_angle + omega * FLIGHT
        if ang_dist(a, math.pi / 2) < margin:
            return False
    return True


def apple_aligned(s, tol_deg=6.0):
    t = s.target
    omega = math.radians(t.rot.omega)
    for ap in t.apples:
        if ap.alive and ang_dist(t.rotation + ap.angle + omega * FLIGHT, math.pi / 2) < math.radians(tol_deg):
            return True
    return False


def play(level, knife="classic", seed=1, max_time=240.0, margin=14.0):
    s = LevelSession(level, knife, random.Random(seed))
    dt = 1 / 60
    t = 0.0
    while not s.finished and t < max_time:
        want_apple = (s.special and s.special.get("type") == "collect_apples"
                      and s.apples_collected < int(s.special["count"]))
        if (s.state == "playing" and s.flying is None and s.knives_left > 0 and safe_to_throw(s, margin)
                and (not want_apple or apple_aligned(s))):
            s.throw()
        s.update(dt)
        s.pop_events()
        t += dt
    return s
