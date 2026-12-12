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

    def test_00_loading_screen_leads_to_menu(self):
        self.assertEqual(self.app.current_name, "loading")
        for _ in range(60 * 12):
            self.app.update(1 / 60); self.app.draw()
            if self.app.current_name == "menu":
                break
        self.assertEqual(self.app.current_name, "menu")

    def test_01_all_screens_render(self):
        for name in ("menu", "levels", "collection", "settings", "style"):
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
        self.click(390, 884)                      # SETTINGS
        self.run_frames(30)
        self.assertEqual(self.app.current_name, "settings")
        self.go("menu")
        self.click(150, 884)                      # STYLE
        self.run_frames(30)
        self.assertEqual(self.app.current_name, "style")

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

    def test_09_tall_phone_screen_has_no_bars_and_input_maps(self):
        """Телефон 20:9 (1080x2400): логическая высота растёт, фон на весь экран, касания попадают в кнопки."""
        import pygame
        pygame.display.set_mode((1080, 2400), pygame.RESIZABLE)
        self.go("menu")
        d = self.app.display
        d.present()
        self.assertGreater(d.virtual_h, 960)
        self.assertEqual(d.virtual.get_size(), (540, d.virtual_h))
        self.assertGreater(d.margin, 0)
        self.assertEqual(d.off, (0, 0))                       # нет чёрных полей
        x, y = d.to_virtual((540, 1200))                      # центр экрана = центр дизайн-области
        self.assertAlmostEqual(x, 270, delta=1.5)
        self.assertAlmostEqual(y, 480, delta=1.5)
        # верхний левый пиксель фона не чёрный (поля залиты артом)
        self.assertGreater(sum(d.virtual.get_at((5, 5))[:3]), 40)
        self.click(270, 700)                                  # PLAY по координатам дизайн-области
        self.run_frames(30)
        self.assertEqual(self.app.current_name, "game")
        pygame.display.set_mode((540, 960), pygame.RESIZABLE)
        self.run_frames(3)
        self.assertEqual(d.virtual_h, 960)

    def test_10_style_choices_are_saved_and_applied(self):
        self.go("style")
        sc = self.app.current
        s = self.app.save.data["settings"]
        # плитка темы №3 (Ember = индекс 2) -> i=3
        r = sc._theme_rect(3)
        self.click(r.centerx, r.centery)
        self.assertEqual(s["theme"], 2)
        self.assertEqual(self.app.theme_for(0), 2)
        r = sc._log_rect(2)
        self.click(r.centerx, r.centery)
        self.assertEqual(s["log_skin"], 1)
        self.go("game", level=1)
        self.assertEqual(self.app.current.session.target.skin, 1)
        s["theme"], s["log_skin"] = -1, -1

    def test_11_asset_cache_roundtrip(self):
        import pygame
        from systems import asset_cache
        key = ("test", 1, "x")
        surf = pygame.Surface((8, 8), pygame.SRCALPHA)
        surf.fill((10, 200, 30, 255))
        asset_cache.store(key, surf)
        got = asset_cache.load(key)
        self.assertIsNotNone(got)
        self.assertEqual(tuple(got.get_at((3, 3)))[:3], (10, 200, 30))


if __name__ == "__main__":
    unittest.main()
