"""Детерминированный генератор уровней. Используется и для создания
data/levels.json (tools/generate_levels.py), и как запасной вариант для
уровней за пределами файла (игра фактически бесконечна)."""
import random

THEMES = 6
BOSS_DESIGNS = [("pizza", "PIZZA"), ("cheese", "CHEESE"), ("gear", "GEARHEAD"),
                ("donut", "DONUT"), ("melon", "WATERMELON"), ("cookie", "COOKIE")]


def _adist(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def scatter(rng, count, avoid=(), min_sep=24.0):
    """count углов (градусы), разнесённых между собой и от avoid не менее min_sep."""
    res = []
    sep = float(min_sep)
    while len(res) < count and sep > 4:
        tries = 0
        while len(res) < count and tries < 400:
            tries += 1
            a = rng.uniform(0, 360)
            if all(_adist(a, b) >= sep for b in list(res) + list(avoid)):
                res.append(round(a, 1))
        sep *= 0.85          # не получилось уложиться — слегка сжимаем требования
    return res


def _rotation(n, rng, hard=False, boost=0.0):
    base = min(75 + n * 2.2, 175) + (22 if hard else 0) + boost
    base = min(round(base + rng.uniform(-8, 8)), 205)
    sign = rng.choice([-1, 1])
    if n <= 2:
        return {"type": "constant", "speed": sign * (70 + 10 * n)}
    kinds = ["constant"]
    if n >= 4:
        kinds.append("alternate")
    if n >= 7:
        kinds.append("stopgo")
    if n >= 9:
        kinds.append("sine")
    kind = rng.choice(kinds)
    if kind == "alternate":
        return {"type": "alternate", "speed": round(base * 0.9), "period": round(rng.uniform(2.0, 3.4), 1)}
    if kind == "stopgo":
        return {"type": "stopgo", "speed": min(215, round(base * 1.05)),
                "go": round(rng.uniform(1.0, 1.6), 1), "stop": round(rng.uniform(0.5, 0.9), 1)}
    if kind == "sine":
        return {"type": "sine", "base": sign * round(base * 0.4), "amp": round(base * 0.6),
                "period": round(rng.uniform(3.0, 5.0), 1)}
    return {"type": "constant", "speed": sign * base}


def _boss_level(n, rng):
    idx = n // 5
    design, name = BOSS_DESIGNS[(idx - 1) % len(BOSS_DESIGNS)]
    if idx > len(BOSS_DESIGNS):
        name = "MEGA " + name
    hp = min(24, 8 + 2 * idx)
    boost = min(idx * 3, 24)
    phases = []
    avoid = [90]
    for i, at in enumerate((1.0, 0.66, 0.33)):
        pre = scatter(rng, 2 + i + (1 if idx > 4 else 0), avoid, 26)
        rot = _rotation(12 + i * 6, rng, hard=(i == 2), boost=boost)
        if i == 0:
            rot = {"type": "constant", "speed": rng.choice([-1, 1]) * (95 + boost)}
        apples = scatter(rng, 1 if i else 2, pre + avoid, 30)
        phases.append({"at": at, "rotation": rot, "prestuck": pre, "apples": apples})
    return {"id": n, "type": "boss", "knives": hp, "prestuck": [], "apples": [],
            "rotation": phases[0]["rotation"], "special": None,
            "theme": (n // 5) % THEMES, "skin": 0, "reward_apples": 15 + 5 * idx,
            "boss": {"id": design, "name": name, "hp": hp, "radius": 138, "phases": phases}}


def generate_level(n):
    rng = random.Random(7919 * n + 13)
    if n % 5 == 0:
        return _boss_level(n, rng)
    hard = n % 5 == 4 and n >= 9
    special = None
    ltype = "hard" if hard else "normal"
    knives = max(5, min(11, 5 + n // 5 + rng.randint(0, 2)))
    pre_n = 0 if n < 3 else min(1 + (n - 3) // 5 + (1 if hard else 0), 5)
    apples_n = 0 if n < 2 else rng.randint(0, 2 if n < 6 else 3)
    if n % 10 == 3 and n >= 13:
        need = 2 if n < 40 else 3
        special = {"type": "collect_apples", "count": need}
        apples_n, ltype = need + 1, "special"
    elif n % 10 == 8:
        special = {"type": "time_limit", "seconds": round(7 + knives * 1.9)}
        ltype = "special"
    prestuck = scatter(rng, pre_n, [90], 24)
    apples = scatter(rng, apples_n, prestuck + [90], 26)
    return {"id": n, "type": ltype, "knives": knives, "prestuck": prestuck, "apples": apples,
            "rotation": _rotation(n, rng, hard), "special": special,
            "theme": ((n - 1) // 5) % THEMES, "skin": ((n - 1) // 5) % 4,
            "reward_apples": 5 + n // 2}
