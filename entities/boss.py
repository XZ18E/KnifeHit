"""Босс: большая мишень со здоровьем и несколькими фазами боя."""
import config as C
from entities.target import Target


class Boss(Target):
    kind = "boss"

    def __init__(self, cfg, skin=0):
        self.design = cfg.get("id", "pizza")
        self.name = cfg.get("name", self.design.upper())
        self.max_hp = max(1, int(cfg.get("hp", 10)))
        self.hp = self.max_hp
        self.phases = sorted(cfg.get("phases") or [{"at": 1.0}], key=lambda p: -float(p.get("at", 1.0)))
        self.phase_index = 0
        self.hit_flash = 0.0
        phase0 = self.phases[0]
        super().__init__(float(cfg.get("radius", C.BOSS_RADIUS)), skin, phase0.get("rotation"))

    @property
    def hp_frac(self):
        return self.hp / self.max_hp

    def damage(self, n=1):
        """Наносит урон; возвращает индекс новой фазы, если она наступила."""
        self.hp = max(0, self.hp - n)
        self.hit_flash = 1.0
        if self.hp <= 0:
            return None
        new = self.phase_index
        for i, ph in enumerate(self.phases):
            if self.hp_frac <= float(ph.get("at", 1.0)) + 1e-6:
                new = i
        if new != self.phase_index:
            self.phase_index = new
            return new
        return None

    def update_visual(self, dt):
        super().update_visual(dt)
        self.hit_flash = max(0.0, self.hit_flash - dt * 4.0)
