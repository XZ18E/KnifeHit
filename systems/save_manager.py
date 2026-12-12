"""Сохранения в JSON: атомарная запись, защита от повреждённых файлов."""
import copy
import json
import logging
import os
import time
from pathlib import Path
import config as C

log = logging.getLogger("knifehit.save")

DEFAULT_SAVE = {
    "version": C.SAVE_VERSION,
    "current_level": 1,
    "completed_levels": [],
    "apples": 0,
    "unlocked_knives": ["classic"],
    "selected_knife": "classic",
    "settings": {"music": True, "sfx": True, "music_volume": 0.5, "sfx_volume": 0.8, "fullscreen": False,
                 "theme": -1, "log_skin": -1},
    "stats": {"games": 0, "wins": 0, "losses": 0, "throws": 0, "hits": 0, "apples_collected": 0,
              "bosses_defeated": 0, "best_level": 0, "play_time": 0.0},
}


def _int(v, default=0, lo=0, hi=10 ** 9):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


def _float(v, default=0.0, lo=0.0, hi=1.0):
    try:
        return max(lo, min(hi, float(v)))
    except (TypeError, ValueError):
        return default


def _bool(v, default):
    return v if isinstance(v, bool) else default


def sanitize(raw):
    """Превращает произвольные данные в корректную структуру сохранения."""
    d = copy.deepcopy(DEFAULT_SAVE)
    if not isinstance(raw, dict):
        return d
    d["current_level"] = _int(raw.get("current_level"), 1, 1, 100000)
    comp = raw.get("completed_levels")
    if isinstance(comp, list):
        d["completed_levels"] = sorted({_int(x, 0, 1, 100000) for x in comp if isinstance(x, (int, float))} - {0})
    d["apples"] = _int(raw.get("apples"), 0)
    unl = raw.get("unlocked_knives")
    if isinstance(unl, list):
        ids = [x for x in unl if isinstance(x, str)]
        d["unlocked_knives"] = list(dict.fromkeys(["classic"] + ids))
    sel = raw.get("selected_knife")
    d["selected_knife"] = sel if isinstance(sel, str) and sel in d["unlocked_knives"] else "classic"
    st = raw.get("settings")
    if isinstance(st, dict):
        s = d["settings"]
        s["music"] = _bool(st.get("music"), s["music"])
        s["sfx"] = _bool(st.get("sfx"), s["sfx"])
        s["fullscreen"] = _bool(st.get("fullscreen"), s["fullscreen"])
        s["theme"] = _int(st.get("theme"), -1, -1, 5)
        s["log_skin"] = _int(st.get("log_skin"), -1, -1, 3)
        s["music_volume"] = _float(st.get("music_volume"), s["music_volume"])
        s["sfx_volume"] = _float(st.get("sfx_volume"), s["sfx_volume"])
    stats = raw.get("stats")
    if isinstance(stats, dict):
        for k, v in d["stats"].items():
            d["stats"][k] = _float(stats.get(k), v, 0.0, 1e12) if k == "play_time" else _int(stats.get(k), v)
    return d


class SaveManager:
    def __init__(self, path=None):
        self.path = Path(path) if path else C.get_save_dir() / "save.json"
        self.data = copy.deepcopy(DEFAULT_SAVE)
        self.dirty = False
        self.recovered_from_corruption = False
        self._last_autosave = time.time()

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            self.data = sanitize(raw)
        except FileNotFoundError:
            self.data = copy.deepcopy(DEFAULT_SAVE)
        except (json.JSONDecodeError, UnicodeDecodeError, OSError, ValueError) as e:
            log.warning("Сохранение повреждено (%s) — начинаем заново", e)
            self.recovered_from_corruption = True
            try:
                bad = self.path.with_name(f"save.corrupt.{int(time.time())}.json")
                os.replace(self.path, bad)
            except OSError:
                pass
            self.data = copy.deepcopy(DEFAULT_SAVE)
        return self.data

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)          # атомарная замена
            self.dirty = False
            return True
        except OSError as e:
            log.error("Не удалось сохранить: %s", e)
            return False

    def mark(self):
        self.dirty = True

    def autosave(self, now=None):
        now = now or time.time()
        if self.dirty and now - self._last_autosave > 8:
            self._last_autosave = now
            self.save()

    def reset(self):
        self.data = copy.deepcopy(DEFAULT_SAVE)
        self.save()
