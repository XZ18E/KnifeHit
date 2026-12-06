import math
import random
import unittest
from game.level_manager import LevelManager
from game.level_session import LevelSession
from tests.bot import play


def simple_level(**kw):
    lv = {"id": 1, "type": "normal", "knives": 3, "prestuck": [], "apples": [],
          "rotation": {"type": "constant", "speed": 0}, "special": None, "theme": 0,
          "skin": 0, "reward_apples": 5}
    lv.update(kw)
    return lv


def run(s, seconds):
    for _ in range(int(seconds * 60)):
        s.update(1 / 60)
        s.pop_events()


class SessionTests(unittest.TestCase):
    def test_knife_sticks_and_wins(self):
        s = LevelSession(simple_level(knives=2, rotation={"type": "constant", "speed": 20}), "classic")
        s.throw(); run(s, 0.4)
        self.assertEqual(s.hits, 1)
        self.assertEqual(len(s.target.knives), 1)
        s.throw(); run(s, 0.4)
        # второй нож встал в то же место относительно экрана — но бревно повернулось, зазор есть
        run(s, 4)
        self.assertEqual(s.result, "win")

    def test_target_hidden_after_win_but_not_after_lose(self):
        s = LevelSession(simple_level(knives=1, rotation={"type": "constant", "speed": 20}), "classic")
        self.assertFalse(s.target_broken)
        s.throw(); run(s, 3)
        self.assertEqual(s.result, "win")
        self.assertTrue(s.target_broken)          # бревно не должно рисоваться под осколками
        self.assertEqual(len(s.target.knives), 0)
        l = LevelSession(simple_level(prestuck=[90]), "classic")
        l.throw(); run(l, 2)
        self.assertEqual(l.result, "lose")
        self.assertFalse(l.target_broken)         # при поражении бревно остаётся

    def test_clash_with_prestuck_at_bottom(self):
        s = LevelSession(simple_level(prestuck=[90]), "classic")
        s.throw(); run(s, 0.3)
        self.assertEqual(s.state if s.result is None else s.result, "lost_anim" if s.result is None else "lose")
        run(s, 1.5)
        self.assertEqual(s.result, "lose")

    def test_no_clash_far_from_bottom(self):
        s = LevelSession(simple_level(prestuck=[270], knives=1), "classic")
        s.throw(); run(s, 4)
        self.assertEqual(s.result, "win")

    def test_apple_collected_and_removed(self):
        s = LevelSession(simple_level(apples=[90], knives=1), "classic")
        s.throw(); run(s, 0.3)
        self.assertEqual(s.apples_collected, 1)
        self.assertFalse(s.target.apples[0].alive)

    def test_queued_throw(self):
        s = LevelSession(simple_level(knives=3, rotation={"type": "constant", "speed": 15}), "classic")
        s.throw(); s.update(0.01); s.throw()   # второй бросок во время полёта — буферизуется
        run(s, 0.6)
        self.assertEqual(s.throws, 2)

    def test_collect_apples_special_fails_without_apples(self):
        lv = simple_level(knives=1, apples=[200], special={"type": "collect_apples", "count": 1})
        s = LevelSession(lv, "classic")
        s.throw(); run(s, 3)
        self.assertEqual(s.result, "lose")
        self.assertIn("apples", s.lose_reason.lower())

    def test_time_limit(self):
        lv = simple_level(knives=5, special={"type": "time_limit", "seconds": 1})
        s = LevelSession(lv, "classic")
        s.throw(); run(s, 2.5)
        self.assertEqual(s.result, "lose")


class AllLevelsTests(unittest.TestCase):
    def test_bot_can_beat_every_level(self):
        m = LevelManager()
        fails = []
        for n in range(1, m.count + 6):
            lv = m.get(n)
            s = play(lv, seed=n)
            if s.result != "win":
                fails.append((n, lv["type"], s.result, s.lose_reason, s.hits, s.total))
        self.assertEqual(fails, [], f"Не пройдены: {fails}")

    def test_level_data_sane(self):
        m = LevelManager()
        for n in range(1, m.count + 1):
            lv = m.get(n)
            self.assertGreaterEqual(lv["knives"], 1)
            if lv["type"] == "boss":
                self.assertEqual(lv["boss"]["hp"], lv["knives"])
                self.assertTrue(lv["boss"]["phases"])
            if lv["special"] and lv["special"]["type"] == "collect_apples":
                self.assertGreater(len(lv["apples"]), lv["special"]["count"] - 1)


if __name__ == "__main__":
    unittest.main()
