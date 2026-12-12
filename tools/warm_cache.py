"""Прогрев кеша графики: python tools/warm_cache.py
Запускает игру без окна, проходит все экраны/боссов/оверлеи и складывает готовые PNG в
assets/images/cache. С этим кешем телефон не рисует спрайты на лету — они грузятся с диска.
ЗАПУСКАТЬ после любых правок графики (и увеличить CACHE_VERSION в systems/asset_cache.py)."""
import math
import os
import shutil
import sys
import tempfile
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["KNIFEHIT_WARM"] = "1"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pygame                                                    # noqa: E402
import config as C                                               # noqa: E402
from game.input_manager import InputEvent, DOWN, UP              # noqa: E402

cache = C.IMAGE_DIR / "cache"
if cache.exists():
    shutil.rmtree(cache)
tmp = tempfile.mkdtemp()
C.get_save_dir = lambda: Path(tmp)
from game.game_manager import GameManager                        # noqa: E402
from tests.bot import safe_to_throw                              # noqa: E402

app = GameManager()


def run(n, dt=1 / 60):
    for _ in range(n):
        app.update(dt)
        app.draw()


def goto(name, **kw):
    app.goto(name, fade=False, **kw)
    run(12)


run(60 * 4)                                         # экран загрузки -> меню
d = app.save.data
d["apples"] = 999
for name in ("menu", "levels", "collection", "settings", "style"):
    goto(name)
for sk in range(-1, 4):                             # все виды бревна и фоны
    d["settings"]["log_skin"] = sk
    d["settings"]["theme"] = sk + 1 if sk >= 0 else -1
    goto("style")
d["settings"]["log_skin"] = d["settings"]["theme"] = -1
d["current_level"] = 70
for n in (1, 3, 5, 10, 15, 20, 25, 30, 35, 40):     # обычные уровни и 6 разных боссов
    goto("game", level=n)
    g = app.current
    run(150 if g.is_boss else 20)
    for _ in range(60 * 40):
        s = g.session
        if s.state == "playing" and s.flying is None and s.knives_left > 0 and safe_to_throw(s):
            s.throw()
        app.update(1 / 60)
        if g.overlay is not None:
            break
        if s.state in ("won_anim", "lost_anim"):
            app.draw()
    run(30)
goto("game", level=2)                               # пауза
app.handle_event(InputEvent("action", action="pause"))
run(20)
g = app.current
s = g.session
s.target.add_knife(math.radians(90) - s.target.rotation, "x", True)
g.resume(); s.throw(); run(150)                     # поражение
goto("settings")
app.current.confirm = True
run(5)
n = len(list(cache.glob("*.png")))
size = sum(p.stat().st_size for p in cache.glob("*.png")) / 1e6
print(f"кеш готов: {n} файлов, {size:.1f} МБ -> {cache}")
