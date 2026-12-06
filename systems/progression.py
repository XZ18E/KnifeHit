"""Каталог ножей, прогресс, награды и экономика (яблоки)."""
import json
import logging
import random
from dataclasses import dataclass, field
import config as C

log = logging.getLogger("knifehit.progress")

RARITIES = ["common", "uncommon", "rare", "epic", "legendary"]
RARITY_COLORS = {"common": (190, 200, 215), "uncommon": (90, 220, 120), "rare": (80, 160, 255),
                 "epic": (190, 110, 255), "legendary": (255, 190, 50)}
RARITY_WEIGHTS = {"common": 50, "uncommon": 30, "rare": 14, "epic": 5, "legendary": 1}

FALLBACK_KNIFE = {"id": "classic", "name": "Classic Steel", "rarity": "common", "shape": "classic",
                  "blade": ["#e8edf2", "#9aa6b5"], "handle": ["#6b3f26", "#40240f"], "wrap": None,
                  "guard": {"type": "bar", "color": "#c9a24a"}, "pommel": {"type": "ball", "color": "#c9a24a"},
                  "gem": None, "glow": None, "trail": None, "rainbow": False, "unlock": {"type": "default"}}


class KnifeCatalog:
    def __init__(self, path=None):
        self.knives = []
        try:
            with open(path or (C.DATA_DIR / "knives.json"), "r", encoding="utf-8") as f:
                for k in json.load(f).get("knives", []):
                    if isinstance(k, dict) and k.get("id") and k.get("rarity") in RARITIES:
                        merged = dict(FALLBACK_KNIFE)
                        merged.update(k)
                        self.knives.append(merged)
        except (OSError, ValueError) as e:
            log.warning("knives.json недоступен: %s", e)
        if not self.knives:
            self.knives = [dict(FALLBACK_KNIFE)]
        self.by_id = {k["id"]: k for k in self.knives}

    def get(self, kid):
        return self.by_id.get(kid) or self.by_id.get("classic") or self.knives[0]

    def price(self, kid):
        u = self.get(kid)["unlock"]
        return int(u.get("cost", 0)) if u.get("type") == "apples" else None

    def unlock_text(self, kid):
        u = self.get(kid)["unlock"]
        t = u.get("type")
        if t == "apples":
            return f"{u.get('cost', 0)} apples"
        if t == "boss":
            return f"Defeat boss (stage {u.get('level')})"
        if t == "stage":
            return f"Clear stage {u.get('level')}"
        return "Random unlock"


@dataclass
class Reward:
    first_time: bool = False
    bonus_apples: int = 0
    boss_apples: int = 0
    new_knives: list = field(default_factory=list)


class Progression:
    def __init__(self, save, levels, catalog):
        self.save = save
        self.levels = levels
        self.catalog = catalog

    @property
    def d(self):
        return self.save.data

    # ------------------------- яблоки -------------------------
    @property
    def apples(self):
        return self.d["apples"]

    def add_apples(self, n):
        self.d["apples"] = max(0, self.d["apples"] + int(n))
        self.d["stats"]["apples_collected"] += max(0, int(n))
        self.save.mark()

    def spend(self, n):
        if self.d["apples"] < n:
            return False
        self.d["apples"] -= n
        self.save.mark()
        return True

    # ------------------------- уровни -------------------------
    @property
    def current_level(self):
        return self.d["current_level"]

    def is_completed(self, n):
        return n in self.d["completed_levels"]

    def is_level_unlocked(self, n):
        return n <= self.d["current_level"]

    def complete_level(self, n, level_cfg, session_summary):
        """Фиксирует победу: награды, открытие уровней и ножей."""
        r = Reward()
        st = self.d["stats"]
        st["wins"] += 1
        st["bosses_defeated"] += 1 if level_cfg["type"] == "boss" else 0
        st["best_level"] = max(st["best_level"], n)
        r.first_time = n not in self.d["completed_levels"]
        if r.first_time:
            self.d["completed_levels"].append(n)
            self.d["completed_levels"].sort()
            r.bonus_apples = int(level_cfg.get("reward_apples", 5))
            self.add_apples(r.bonus_apples)
            for k in self.catalog.knives:
                u = k["unlock"]
                if u.get("level") == n and u.get("type") in ("boss", "stage") and \
                        k["id"] not in self.d["unlocked_knives"]:
                    self.d["unlocked_knives"].append(k["id"])
                    r.new_knives.append(k["id"])
        if n >= self.d["current_level"]:
            self.d["current_level"] = n + 1
        self.save.mark()
        self.save.save()
        return r

    def record_session(self, summary, won):
        st = self.d["stats"]
        st["games"] += 1
        st["losses"] += 0 if won else 1
        st["throws"] += summary["throws"]
        st["hits"] += summary["hits"]
        st["play_time"] += summary["time"]
        self.save.mark()

    # ------------------------- ножи -------------------------
    def is_unlocked(self, kid):
        return kid in self.d["unlocked_knives"]

    def selected(self):
        return self.d["selected_knife"]

    def select(self, kid):
        if self.is_unlocked(kid):
            self.d["selected_knife"] = kid
            self.save.mark()
            self.save.save()
            return True
        return False

    def buy(self, kid):
        price = self.catalog.price(kid)
        if price is None or self.is_unlocked(kid) or not self.spend(price):
            return False
        self.d["unlocked_knives"].append(kid)
        self.save.save()
        return True

    def random_pool(self):
        return [k for k in self.catalog.knives
                if not self.is_unlocked(k["id"]) and k["unlock"].get("type") in ("apples", "random")]

    def unlock_random(self, rng=None):
        """Платная случайная разблокировка. Возвращает id ножа или None."""
        pool = self.random_pool()
        if not pool or self.d["apples"] < C.RANDOM_KNIFE_COST:
            return None
        rng = rng or random
        weights = [RARITY_WEIGHTS[k["rarity"]] for k in pool]
        pick = rng.choices(pool, weights)[0]["id"]
        self.spend(C.RANDOM_KNIFE_COST)
        self.d["unlocked_knives"].append(pick)
        self.save.save()
        return pick
