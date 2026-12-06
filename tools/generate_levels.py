"""Пересоздаёт data/levels.json: python tools/generate_levels.py [число_уровней]"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from game.level_generator import generate_level  # noqa: E402

n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
out = {"version": 1, "levels": [generate_level(i) for i in range(1, n + 1)]}
(ROOT / "data").mkdir(exist_ok=True)
with open(ROOT / "data" / "levels.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(f"levels.json: {n} уровней")
