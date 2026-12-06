"""Вся логика одного уровня (без отрисовки): броски, столкновения, яблоки,
фазы боссов, победа/поражение. Наружу сообщает о происходящем через события
(pop_events), по которым экран проигрывает звуки и эффекты."""
import math
import random
from pygame.math import Vector2

import config as C
from game import collision
from entities.target import Target
from entities.boss import Boss
from entities.apple import Apple
from entities.knife import Knife, FallingKnife, sprite_rotation, SPRITE_CENTER_FROM_TIP
from entities.particle import ParticleSystem

OBSTACLE_DESIGN = "_obstacle"
READY_ANIM = 0.16


class LevelSession:
    def __init__(self, level, knife_id, rng=None):
        self.level = level
        self.knife_id = knife_id
        self.rng = rng or random.Random()
        self.is_boss = level["type"] == "boss"
        self.particles = ParticleSystem()
        self.falling = []                 # падающие ножи
        self.flying = None
        self.events = []
        self.queued_throw = False

        self.state = "playing"            # playing | phase | won_hold | won_anim | lost_anim | done
        self.result = None                # None | "win" | "lose"
        self.lose_reason = ""
        self._timer = 0.0
        self.time = 0.0
        self.play_time = 0.0
        self.timer_started = False
        self.ready_t = 1.0
        self.shake = 0.0
        self.cam = Vector2()
        self.flash = 0.0                  # белая вспышка
        self.red_flash = 0.0

        self.target_broken = False        # после победы мишень разбита и не рисуется
        self.throws = 0
        self.hits = 0
        self.apples_collected = 0
        self.special = level.get("special")

        if self.is_boss:
            self.target = Boss(level["boss"], level.get("skin", 0))
            self.total = self.target.max_hp
            ph = self.target.phases[0]
            self._populate(ph.get("rotation"), ph.get("prestuck", []), ph.get("apples", []))
        else:
            self.target = Target(C.TARGET_RADIUS, level.get("skin", 0), level["rotation"])
            self.total = int(level["knives"])
            self._populate(level["rotation"], level.get("prestuck", []), level.get("apples", []))
        self.knives_left = self.total

    # ------------------------------------------------------------------ setup
    def _populate(self, rotation, prestuck, apples):
        t = self.target
        t.set_rotation(rotation)
        for a in prestuck:
            t.add_knife(math.radians(a), OBSTACLE_DESIGN, obstacle=True, wobble=0.0)
        for a in apples:
            t.apples.append(Apple(math.radians(a)))

    # ------------------------------------------------------------------ input
    def throw(self):
        if self.state != "playing":
            return False
        if self.flying is not None:
            self.queued_throw = self.knives_left > 0
            return False
        if self.knives_left <= 0:
            return False
        self.knives_left -= 1
        self.throws += 1
        self.timer_started = True
        self.ready_t = 0.0
        self.flying = Knife(self.knife_id, Vector2(C.TARGET_CENTER[0], C.KNIFE_READY_TIP_Y))
        self.events.append(("throw",))
        return True

    def pop_events(self):
        ev, self.events = self.events, []
        return ev

    # ----------------------------------------------------------------- update
    def update(self, dt):
        dt = min(dt, 0.05)
        self.time += dt
        self.ready_t = min(1.0, self.ready_t + dt / READY_ANIM)
        if self.state == "playing" and self.timer_started:
            self.play_time += dt

        steps = max(1, math.ceil(dt / C.FIXED_STEP))
        h = dt / steps
        for _ in range(steps):
            self._step(h)

        self.target.update_visual(dt)
        for fk in self.falling:
            fk.update(dt)
        self.falling = [f for f in self.falling if f.life > 0 and f.pos.y < 1300]
        self.particles.update(dt)

        # тряска/вспышки
        if self.shake > 0.2:
            self.cam = Vector2(self.rng.uniform(-1, 1), self.rng.uniform(-1, 1)) * self.shake
            self.shake *= math.exp(-dt * 9.0)
        else:
            self.shake = 0.0
            self.cam = Vector2()
        self.flash = max(0.0, self.flash - dt * 2.2)
        self.red_flash = max(0.0, self.red_flash - dt * 1.6)

        self._update_state(dt)

    def _update_state(self, dt):
        if self.state == "playing":
            if (self.special and self.special.get("type") == "time_limit" and self.timer_started
                    and self.play_time > float(self.special.get("seconds", 30))):
                self._lose("Time's up!")
        elif self.state == "phase":
            self._timer -= dt
            if self._timer <= 0:
                self._apply_phase()
        elif self.state == "won_hold":
            self._timer -= dt
            if self._timer <= 0:
                self._break_target()
        elif self.state == "won_anim":
            self._timer -= dt
            if self._timer <= 0:
                self.state, self.result = "done", "win"
        elif self.state == "lost_anim":
            self._timer -= dt
            if self._timer <= 0:
                self.state, self.result = "done", "lose"

    def _step(self, h):
        t = self.target
        if self.state in ("playing", "phase"):
            t.step_rotation(h)
        elif self.state == "lost_anim":
            t.rot.omega *= max(0.0, 1.0 - 3.0 * h)
            t.rotation += math.radians(t.rot.omega) * h
        k = self.flying
        if k is None or self.state != "playing":
            return
        k.tip.y -= C.KNIFE_SPEED * h
        stop_y = t.center.y + t.radius - C.STICK_DEPTH
        reached = k.tip.y <= stop_y
        if reached:
            k.tip.y = stop_y
        polys = collision.knife_polygons(k.tip.x, k.tip.y, 0.0, 1.0)
        # яблоки
        for ap in t.apples:
            if not ap.alive:
                continue
            pos, d = ap.world_pos(t)
            for p in polys:
                if collision.circle_poly_overlap(pos.x, pos.y, C.APPLE_RADIUS, p):
                    self._hit_apple(ap, pos, d)
                    break
        # столкновение с воткнутыми ножами
        for sk in t.knives:
            tip, d = t.knife_pose(sk)
            other = collision.knife_polygons(tip.x, tip.y, d.x, d.y, start=C.STICK_DEPTH)
            if collision.polys_collide(polys, other):
                self._clash(sk, k)
                return
        if reached:
            self._stick()

    # ---------------------------------------------------------------- события
    def _hit_apple(self, ap, pos, d):
        ap.alive = False
        self.apples_collected += 1
        self.particles.juice(pos.x, pos.y)
        self.particles.text("+1", (pos.x, pos.y - 20), (255, 225, 90), 36)
        self.events.append(("apple", (pos.x, pos.y), math.degrees(math.atan2(d.y, d.x))))

    def _clash(self, sk, k):
        self.flying = None
        self.queued_throw = False
        sk.flash = 1.0
        center = k.tip + Vector2(0, SPRITE_CENTER_FROM_TIP)
        vx = self.rng.choice([-1, 1]) * self.rng.uniform(140, 320)
        self.falling.append(FallingKnife(k.design, center, (vx, 350), 0.0,
                                         self.rng.choice([-1, 1]) * self.rng.uniform(500, 900)))
        contact = (k.tip.x, k.tip.y + 40)
        self.particles.sparks(contact[0], contact[1], 26)
        self.particles.ring(contact[0], contact[1], (255, 220, 160), 70)
        self.events.append(("clash", contact))
        self.shake = 18.0
        self.red_flash = 0.6
        self._lose("Knives collided!")

    def _stick(self):
        k, t = self.flying, self.target
        self.flying = None
        rel = k.tip - t.center
        ang = math.atan2(rel.y, rel.x) - t.rotation
        t.add_knife(ang, k.design)
        t.recoil()
        self.hits += 1
        d = Vector2(math.cos(math.atan2(rel.y, rel.x)), math.sin(math.atan2(rel.y, rel.x)))
        surf = t.center + d * t.radius
        self.particles.wood(surf.x, surf.y, d.x, d.y, 14,
                            self._chip_colors())
        self.shake = max(self.shake, 5.0)
        self.events.append(("hit", (surf.x, surf.y)))

        new_phase = None
        if self.is_boss:
            new_phase = t.damage(1)
            self.events.append(("boss_hit", t.hp, t.max_hp))
            if t.hp <= 0:
                self._win()
                return
        elif self.hits >= self.total:
            if self.special and self.special.get("type") == "collect_apples" \
                    and self.apples_collected < int(self.special.get("count", 1)):
                self._lose("Not enough apples!")
            else:
                self._win()
            return
        if new_phase is not None:
            self._start_phase(new_phase)
        elif self.queued_throw:
            self.queued_throw = False
            self.throw()

    def _chip_colors(self):
        if self.is_boss:
            return {"pizza": [(240, 190, 90), (220, 70, 50), (255, 220, 120)],
                    "cheese": [(255, 215, 90), (230, 170, 40)],
                    "gear": [(190, 200, 215), (120, 130, 150), (255, 190, 80)],
                    "donut": [(245, 140, 185), (225, 165, 100), (255, 230, 120)],
                    "melon": [(240, 70, 80), (90, 190, 90), (250, 250, 220)],
                    "cookie": [(215, 165, 100), (110, 70, 45)]}.get(self.target.design)
        return None

    # --------------------------------------------------------- фазы боссов
    def _fling_knives(self, power=1.0):
        t = self.target
        for sk in t.knives:
            tip, d = t.knife_pose(sk)
            center = tip + d * SPRITE_CENTER_FROM_TIP
            vel = d * self.rng.uniform(300, 650) * power + Vector2(0, -300)
            self.falling.append(FallingKnife(sk.design, center, vel, sprite_rotation(d.x, d.y),
                                             self.rng.choice([-1, 1]) * self.rng.uniform(300, 800)))
        t.knives.clear()

    def _start_phase(self, idx):
        self.state = "phase"
        self._timer = 1.0
        self.queued_throw = False
        self._fling_knives()
        for ap in self.target.apples:
            if ap.alive:
                pos, _ = ap.world_pos(self.target)
                self.particles.juice(pos.x, pos.y, n=8)
        self.target.apples.clear()
        c = self.target.center
        self.particles.ring(c.x, c.y, (255, 240, 200), self.target.radius * 1.4)
        self.particles.sparks(c.x, c.y, 30)
        self.shake = 20.0
        self.flash = 0.7
        self.events.append(("phase", idx))
        self.particles.text(f"PHASE {idx + 1}", (c.x, c.y - self.target.radius - 24), (255, 120, 90), 46, 1.2)

    def _apply_phase(self):
        ph = self.target.phases[self.target.phase_index]
        self._populate(ph.get("rotation"), ph.get("prestuck", []), ph.get("apples", []))
        self.state = "playing"
        self.events.append(("phase_ready", self.target.phase_index))
        if self.queued_throw:
            self.queued_throw = False

    # ------------------------------------------------------- победа/поражение
    def _win(self):
        self.state = "won_hold"
        self._timer = 0.3
        self.queued_throw = False
        self.events.append(("win_hold",))

    def _break_target(self):
        t = self.target
        self.target_broken = True
        self._fling_knives(1.2)
        self.state = "won_anim"
        self._timer = 1.7 if self.is_boss else 1.35
        c = t.center
        self.particles.confetti(c.x, c.y, 70 if self.is_boss else 45)
        self.particles.wood(c.x, c.y, 0, -1, 30, self._chip_colors())
        self.particles.ring(c.x, c.y, (255, 255, 255), t.radius * 1.6)
        for ap in t.apples:
            if ap.alive:
                pos, _ = ap.world_pos(t)
                self.particles.juice(pos.x, pos.y, n=8)
        t.apples.clear()
        self.shake = 22.0 if self.is_boss else 14.0
        self.flash = 0.8
        self.events.append(("win_break", self.is_boss))

    def _lose(self, reason):
        if self.state in ("lost_anim", "done"):
            return
        self.state = "lost_anim"
        self._timer = 1.0
        self.lose_reason = reason
        self.queued_throw = False
        self.events.append(("lose", reason))

    # ----------------------------------------------------------------- прочее
    def summary(self):
        return {"hits": self.hits, "throws": self.throws, "apples": self.apples_collected,
                "time": self.play_time, "total": self.total}

    @property
    def finished(self):
        return self.state == "done"
