"""Создаёт data/knives.json (каталог из 24 ножей). python tools/build_knives_json.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def K(id, name, rarity, shape, blade, handle, unlock, guard=("bar", "#c9a24a"), pommel=("ball", "#c9a24a"),
      wrap=None, gem=None, glow=None, trail=None, rainbow=False):
    return {"id": id, "name": name, "rarity": rarity, "shape": shape, "blade": list(blade),
            "handle": list(handle), "wrap": wrap, "guard": {"type": guard[0], "color": guard[1]},
            "pommel": {"type": pommel[0], "color": pommel[1]}, "gem": gem, "glow": glow,
            "trail": trail, "rainbow": rainbow, "unlock": unlock}


A = lambda c: {"type": "apples", "cost": c}
B = lambda n: {"type": "boss", "level": n}
S = lambda n: {"type": "stage", "level": n}

KNIVES = [
    K("classic", "Classic Steel", "common", "classic", ("#e8edf2", "#9aa6b5"), ("#6b3f26", "#40240f"), {"type": "default"}),
    K("paring", "Paring Knife", "common", "paring", ("#f4f6f8", "#aeb8c4"), ("#e0554a", "#a0302b"), A(20), ("bar", "#777"), ("none", "#000")),
    K("hunter", "Hunter's Edge", "common", "clip", ("#d9dee3", "#8b97a6"), ("#7a5a3a", "#4d3520"), A(30), ("bar", "#8a5a2b"), ("ball", "#8a5a2b"), wrap="#2f2f2f"),
    K("bread", "Bread Knife", "common", "serrated", ("#f2f4f6", "#b5bfca"), ("#f0d9a0", "#c9a95f"), S(6), ("bar", "#bbbbbb"), ("none", "#000")),
    K("utility", "Utility Blade", "common", "utility", ("#cfe3f5", "#7ea3c8"), ("#2f6fb5", "#1c4577"), A(40), ("bar", "#9fb8d6"), ("ball", "#9fb8d6")),
    K("dagger", "Iron Dagger", "uncommon", "dagger", ("#b9c2cc", "#6c7785"), ("#303642", "#161a22"), A(60), ("wings", "#7b8696"), ("ball", "#7b8696"), gem="#4cd964"),
    K("cleaver", "Butcher's Cleaver", "uncommon", "cleaver", ("#d7dce0", "#8f98a3"), ("#8b2e22", "#561b14"), A(70), ("bar", "#aab0b8"), ("ball", "#aab0b8")),
    K("kunai", "Shadow Kunai", "uncommon", "kunai", ("#6e7a8e", "#2f3744"), ("#2a2a35", "#14141b"), S(12), ("bar", "#59607a"), ("ring", "#9aa6ba"), wrap="#7a3cff"),
    K("chef", "Chef's Knife", "uncommon", "chef", ("#f2f5f8", "#b7c2cf"), ("#26262b", "#0f0f12"), A(80), ("bar", "#e0e0e0"), ("ball", "#e0e0e0")),
    K("bowie", "Frontier Bowie", "uncommon", "bowie", ("#e3d9c4", "#9c8f78"), ("#8b5a2b", "#5a3516"), B(5), ("bar", "#d1a23a"), ("ball", "#d1a23a")),
    K("scimitar", "Desert Scimitar", "rare", "scimitar", ("#fff2c9", "#d6a840"), ("#1f4e8c", "#102a4d"), A(120), ("disc", "#d6a840"), ("ball", "#d6a840"), gem="#ff4d4d"),
    K("kris", "Wave Kris", "rare", "kris", ("#c8d6ff", "#6b7fd0"), ("#4b2a7a", "#2a1546"), B(10), ("hook", "#a98bff"), ("ball", "#a98bff"), gem="#ffd23f"),
    K("tanto", "Ronin Tanto", "rare", "tanto", ("#eef2f7", "#a3afbf"), ("#1c1c22", "#0b0b0e"), A(130), ("disc", "#b8892e"), ("ball", "#b8892e"), wrap="#c42b2b"),
    K("machete", "Jungle Machete", "rare", "machete", ("#cfe8c9", "#7aa874"), ("#2c5e2e", "#173818"), S(25), ("bar", "#587a50"), ("ball", "#587a50")),
    K("rapier", "Silver Rapier", "rare", "rapier", ("#ffffff", "#b6c3d4"), ("#6a1b2d", "#3d0e19"), A(140), ("disc", "#d8dde6"), ("ball", "#d8dde6")),
    K("katana", "Dawn Katana", "epic", "katana", ("#ffffff", "#a9b9d0"), ("#14141a", "#050508"), B(15), ("disc", "#e0b848"), ("ball", "#e0b848"), wrap="#d92e4a", trail="#ffffff"),
    K("trident", "Sea Trident", "epic", "trident", ("#a8f2ff", "#2fa0c9"), ("#0e4a6b", "#062b40"), A(220), ("bar", "#2fd0d0"), ("ball", "#7afcff"), gem="#7afcff", trail="#7afcff"),
    K("sword", "Knight's Sword", "epic", "sword", ("#f0f3f8", "#8d9bb0"), ("#5a1f1f", "#2f0e0e"), B(20), ("wings", "#d8b24a"), ("gem", "#3fa7ff"), gem="#3fa7ff"),
    K("fang", "Crimson Fang", "epic", "spike", ("#ff9aa8", "#b0152e"), ("#2b0d12", "#14060a"), A(240), ("wings", "#ff5a6e"), ("spike", "#ff5a6e"), glow="#ff3355", trail="#ff3355"),
    K("glaive", "Frost Glaive", "epic", "glaive", ("#e8fbff", "#7fd0f2"), ("#2c4f7c", "#14294a"), S(40), ("bar", "#bfe9ff"), ("ball", "#bfe9ff"), glow="#7fe3ff", trail="#aef0ff"),
    K("solar", "Solar Blade", "legendary", "sword", ("#fff3a8", "#ffb020"), ("#7a2d00", "#3d1500"), B(25), ("disc", "#ffd35a"), ("gem", "#ff7a00"), gem="#ff7a00", glow="#ffc83d", trail="#ffd35a"),
    K("void", "Void Reaper", "legendary", "kris", ("#b88cff", "#4a1c9e"), ("#120a24", "#05020c"), A(400), ("hook", "#8f5bff"), ("spike", "#8f5bff"), gem="#ff4df0", glow="#9a5cff", trail="#c28bff"),
    K("dragon", "Emerald Dragon", "legendary", "scimitar", ("#9bffc8", "#10a05a"), ("#0d3b26", "#05190f"), B(30), ("wings", "#3df59a"), ("gem", "#ffea4d"), gem="#ffea4d", glow="#3dffa0", trail="#6dffb8"),
    K("celestial", "Celestial Katana", "legendary", "katana", ("#ffffff", "#ffffff"), ("#1a1a4a", "#0a0a24"), A(500), ("disc", "#ffffff"), ("gem", "#ffffff"), gem="#ffffff", glow="#ffffff", trail="#ffffff", rainbow=True),
]

out = {"version": 1, "price_note": "apples-cost берётся из unlock.cost", "knives": KNIVES}
(ROOT / "data").mkdir(exist_ok=True)
with open(ROOT / "data" / "knives.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("knives.json:", len(KNIVES), "ножей")
