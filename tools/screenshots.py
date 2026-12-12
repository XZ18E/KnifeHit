"""Рендер скриншотов всех экранов без окна (для проверки): python tools/screenshots.py [папка]"""
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pygame                                                    # noqa: E402
from game.input_manager import InputEvent, DOWN, UP, MOVE        # noqa: E402
import config as C                                               # noqa: E402

out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/shots")
out.mkdir(parents=True, exist_ok=True)
tmp = tempfile.mkdtemp()
C.get_save_dir = lambda: Path(tmp)
from game.game_manager import GameManager                        # noqa: E402

app = GameManager()
if os.environ.get("PHONE"):                       # PHONE=1080x2400 — имитация телефона
    w, h = map(int, os.environ["PHONE"].split("x"))
    pygame.display.set_mode((w, h), pygame.RESIZABLE)
    app.display.begin_frame()


def run(frames, dt=1 / 60):
    for _ in range(frames):
        app.update(dt)
        app.draw()


def shot(name):
    pygame.image.save(app.display.virtual, str(out / f"{name}.png"))


def click(x, y):
    for kind in (DOWN, UP):
        app.handle_event(InputEvent(kind, (x, y)))
        app.update(1 / 60)


def goto(name, **kw):
    app.goto(name, fade=False, **kw)
    run(20)


run(25); shot("00_loading")
run(200); shot("01_menu")
goto("levels"); shot("02_levels")
app.progress.add_apples(400)
goto("collection"); shot("03_collection")
goto("settings"); shot("04_settings")
goto("style"); shot("04b_style")
d = app.save.data
d["current_level"] = 8
goto("game", level=3)
run(20)
for i in range(3):
    app.current.session.throw(); run(25)
shot("05_game")
goto("game", level=5)
run(60); shot("06_boss_intro")
run(120)
for i in range(5):
    app.current.session.throw(); run(14)
shot("07_boss")
# --- пауза
goto("game", level=4); run(30)
click(40, 40); run(15); shot("08_pause")
click(270, 365); run(10)                      # RESUME
# --- поражение
import math
app.current.session.target.add_knife(math.radians(90 - math.degrees(app.current.session.target.rotation)), "x", True)
app.current.session.throw(); run(120); shot("09_lose")
# --- победа босса
sys.path.insert(0, str(ROOT))
from tests.bot import safe_to_throw
goto("game", level=5); run(150)
g = app.current
pre = False
for _ in range(60 * 60):
    s = g.session
    if s.state == "playing" and s.flying is None and s.knives_left > 0 and safe_to_throw(s):
        s.throw()
    app.update(1 / 60)
    if g.overlay is not None and type(g.overlay).__name__ == "WinOverlay":
        break
    if s.state == "won_anim" and not pre:
        pre = True
        run(8); shot("10_boss_break")
run(120); shot("11_win")
print("screens ok", type(g.overlay).__name__)
