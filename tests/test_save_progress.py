import json
import os
import random
import tempfile
import unittest
from pathlib import Path
from systems.save_manager import SaveManager, DEFAULT_SAVE, sanitize
from systems.progression import Progression, KnifeCatalog
from game.level_manager import LevelManager


class SaveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "save.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_file_gives_defaults(self):
        sm = SaveManager(self.path); sm.load()
        self.assertEqual(sm.data["current_level"], 1)
        self.assertEqual(sm.data["unlocked_knives"], ["classic"])

    def test_roundtrip(self):
        sm = SaveManager(self.path); sm.load()
        sm.data["apples"] = 77; sm.data["settings"]["music"] = False
        self.assertTrue(sm.save())
        sm2 = SaveManager(self.path); sm2.load()
        self.assertEqual(sm2.data["apples"], 77)
        self.assertFalse(sm2.data["settings"]["music"])

    def test_corrupt_file_is_recovered(self):
        self.path.write_text("{ это не json", encoding="utf-8")
        sm = SaveManager(self.path); sm.load()
        self.assertTrue(sm.recovered_from_corruption)
        self.assertEqual(sm.data["apples"], 0)
        self.assertTrue(any(p.name.startswith("save.corrupt") for p in Path(self.tmp.name).iterdir()))

    def test_garbage_values_sanitized(self):
        d = sanitize({"apples": "много", "current_level": -5, "unlocked_knives": "x",
                      "selected_knife": "nope", "settings": {"music_volume": 9, "sfx": "yes"}})
        self.assertEqual(d["apples"], 0)
        self.assertEqual(d["current_level"], 1)
        self.assertEqual(d["selected_knife"], "classic")
        self.assertEqual(d["settings"]["music_volume"], 1.0)
        self.assertTrue(d["settings"]["sfx"])


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.sm = SaveManager(Path(self.tmp.name) / "s.json"); self.sm.load()
        self.levels = LevelManager(); self.cat = KnifeCatalog()
        self.p = Progression(self.sm, self.levels, self.cat)

    def tearDown(self):
        self.tmp.cleanup()

    def test_catalog_has_20_plus_unique_knives_all_rarities(self):
        self.assertGreaterEqual(len(self.cat.knives), 20)
        self.assertEqual({k["rarity"] for k in self.cat.knives},
                         {"common", "uncommon", "rare", "epic", "legendary"})
        self.assertEqual(len({k["id"] for k in self.cat.knives}), len(self.cat.knives))

    def test_buy_and_select(self):
        self.assertFalse(self.p.buy("paring"))            # нет яблок
        self.p.add_apples(100)
        self.assertTrue(self.p.buy("paring"))
        self.assertEqual(self.p.apples, 80)
        self.assertTrue(self.p.select("paring"))
        self.assertFalse(self.p.select("katana"))

    def test_boss_reward_knife_and_level_unlock(self):
        for n in range(1, 6):
            lv = self.levels.get(n)
            r = self.p.complete_level(n, lv, {"throws": 1, "hits": 1, "time": 1})
        self.assertIn("bowie", self.sm.data["unlocked_knives"])
        self.assertEqual(self.p.current_level, 6)
        self.assertTrue(self.p.is_completed(5))
        # повторное прохождение не даёт повторной награды
        before = self.p.apples
        self.p.complete_level(5, self.levels.get(5), {"throws": 1, "hits": 1, "time": 1})
        self.assertEqual(self.p.apples, before)

    def test_random_unlock(self):
        self.assertIsNone(self.p.unlock_random(random.Random(1)))   # нет денег
        self.p.add_apples(500)
        k = self.p.unlock_random(random.Random(1))
        self.assertIn(k, self.sm.data["unlocked_knives"])
        self.assertEqual(self.p.apples, 450)


if __name__ == "__main__":
    unittest.main()
