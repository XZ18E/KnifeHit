"""Интеграционный тест: запускает приложение целиком без окна/звука и проходит по экранам."""
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import config as C                                              # noqa: E402
from game.input_manager import InputEvent, DOWN, UP, ACTION      # noqa: E402
from tests.bot import safe_to_throw                              # noqa: E402


class SmokeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls._orig = C.get_save_dir
        C.get_save_dir = lambda: Path(cls.tmp.name)
        from game.game_manager import GameManager
        cls.app = GameManager()

    @classmethod
    def tearDownClass(cls):
        C.get_save_dir = cls._orig
        import pygame
        pygame.quit()
        cls.tmp.cleanup()

    def run_frames(self, n):
        for _ in range(n):
            self.app.update(1 / 60)
            self.app.draw()

    def go(self, name, **kw):
        self.app.goto(name, fade=False, **kw)
        self.run_frames(10)

    def click(self, x, y):
        for k in (DOWN, UP):
            self.app.handle_event(InputEvent(k, (x, y)))
            self.app.update(1 / 60)

    def test_01_all_screens_render(self):
        for name in ("menu", "levels", "collection", "settings"):
            self.go(name)
            self.assertEqual(self.app.current_name, name)

    def test_02_buttons_work(self):
        self.go("menu")
        self.click(270, 700)                      # PLAY
        self.app.update(0.5); self.run_frames(30)
        self.assertEqual(self.app.current_name, "game")
        self.go("menu")
        self.click(150, 804)                      # KNIVES
        self.run_frames(30)
        self.assertEqual(self.app.current_name, "collection")
        self.go("menu")
        self.click(390, 804)                      # LEVELS
        self.run_frames(30)
        self.assertEqual(self.app.current_name, "levels")
        self.go("menu")
        self.click(200, 884)                      # SETTINGS
        self.run_frames(30)
        self.assertEqual(self.app.current_name, "settings")

    def test_03_toggles_change_settings(self):
        self.go("settings")
        s = self.app.save.data["settings"]
        before = s["music"]
        self.click(400, 165)
        self.assertNotEqual(before, s["music"])
        self.click(400, 165)
        self.assertEqual(before, s["music"])

    def test_04_play_and_throw_and_pause(self):
        self.go("game", level=1)
        g = self.app.current
        self.app.handle_event(InputEvent(ACTION, action="throw"))
        self.run_frames(30)
        self.assertEqual(g.session.hits, 1)
        self.app.handle_event(InputEvent(ACTION, action="pause"))
        self.assertTrue(g.paused)
        self.app.handle_event(InputEvent(ACTION, action="pause"))
        self.assertFalse(g.paused)

    def test_05_win_progress_saved_and_unlocks_knife(self):
        self.go("game", level=5)
        g = self.app.current
        self.run_frames(150)                       # интро босса
        for _ in range(60 * 90):
            s = g.session
            if s.state == "playing" and s.flying is None and s.knives_left > 0 and safe_to_throw(s):
                s.throw()
            self.app.update(1 / 60)
            if g.overlay is not None and type(g.overlay).__name__ == "WinOverlay":
                break
        self.assertEqual(type(g.overlay).__name__, "WinOverlay")
        d = self.app.save.data
        self.assertIn(5, d["completed_levels"])
        self.assertGreaterEqual(d["current_level"], 6)
        self.assertIn("bowie", d["unlocked_knives"])
        self.app.draw()
        reloaded = type(self.app.save)(self.app.save.path)
        reloaded.load()
        self.assertIn("bowie", reloaded.data["unlocked_knives"])    # реально записано на диск

    def test_06_lose_overlay(self):
        import math
        self.go("game", level=4)
        g = self.app.current
        s = g.session
        s.target.add_knife(math.radians(90) - s.target.rotation, "x", True)
        s.throw()
        self.run_frames(150)
        self.assertEqual(type(g.overlay).__name__, "LoseOverlay")

    def test_07_collection_buy_and_equip(self):
        self.app.progress.add_apples(500)
        self.go("collection")
        c = self.app.current
        c.sel = "paring"
        c.update(0.01)
        c._action()
        self.assertTrue(self.app.progress.is_unlocked("paring"))
        c._action()
        self.assertEqual(self.app.progress.selected(), "paring")

    def test_08_resize_scaling_input(self):
        d = self.app.display
        d.present()
        x, y = d.to_virtual((d.off[0] + d.scale * 270, d.off[1] + d.scale * 480))
        self.assertAlmostEqual(x, 270, delta=1.5)
        self.assertAlmostEqual(y, 480, delta=1.5)


if __name__ == "__main__":
    unittest.main()
