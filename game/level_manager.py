"""Загрузка и валидация уровней из data/levels.json (+ запасной генератор)."""
import copy
import json
import logging
import config as C
from game.level_generator import generate_level, THEMES

log = logging.getLogger("knifehit.levels")


def _num_list(v):
    out = []
    for x in v or []:
        try:
            out.append(float(x))
        except (TypeError, ValueError):
            pass
    return out


def normalize(raw, n):
    """Приводит запись уровня к полному виду; бросает ValueError при ошибке."""
    if not isinstance(raw, dict):
        raise ValueError("level must be object")
    typ = raw.get("type", "normal")
    if typ not in ("normal", "hard", "special", "boss"):
        raise ValueError(f"bad type {typ}")
    lv = {
        "id": n, "type": typ,
        "knives": max(1, int(raw.get("knives", 6))),
        "prestuck": _num_list(raw.get("prestuck")),
        "apples": _num_list(raw.get("apples")),
        "rotation": dict(raw.get("rotation") or {"type": "constant", "speed": 90}),
        "special": raw.get("special"),
        "theme": int(raw.get("theme", 0)) % THEMES,
        "skin": int(raw.get("skin", 0)),
        "reward_apples": max(0, int(raw.get("reward_apples", 5))),
    }
    if typ == "boss":
        b = raw.get("boss")
        if not isinstance(b, dict) or not b.get("phases"):
            raise ValueError("boss section missing")
        b = copy.deepcopy(b)
        b["hp"] = max(1, int(b.get("hp", 10)))
        for ph in b["phases"]:
            ph["at"] = float(ph.get("at", 1.0))
            ph["prestuck"] = _num_list(ph.get("prestuck"))
            ph["apples"] = _num_list(ph.get("apples"))
            ph["rotation"] = dict(ph.get("rotation") or lv["rotation"])
        lv["boss"] = b
        lv["knives"] = b["hp"]
    return lv


class LevelManager:
    def __init__(self, path=None):
        self.levels = {}
        path = path or (C.DATA_DIR / "levels.json")
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for i, raw in enumerate(data.get("levels", []), start=1):
                try:
                    self.levels[int(raw.get("id", i))] = normalize(raw, int(raw.get("id", i)))
                except (ValueError, TypeError, KeyError) as e:
                    log.warning("Уровень %s повреждён (%s) — будет сгенерирован", i, e)
        except (OSError, ValueError) as e:
            log.warning("levels.json недоступен (%s) — используется генератор", e)

    @property
    def count(self):
        return max(self.levels) if self.levels else 60

    def get(self, n):
        n = max(1, int(n))
        lv = self.levels.get(n)
        if lv is None:
            lv = normalize(generate_level(n), n)
        return copy.deepcopy(lv)

    def is_boss(self, n):
        return self.get(n)["type"] == "boss"
