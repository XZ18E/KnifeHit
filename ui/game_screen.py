"""Игровой экран: мир (бревно, ножи, яблоки, частицы), HUD, босс-интро, оверлеи."""
import math
import random
import pygame
from pygame.math import Vector2

import config as C
from game.game_state import Screen, ScreenId
from game.input_manager import DOWN
from game.level_session import LevelSession, OBSTACLE_DESIGN
from game.utils import ease_out_cubic, ease_out_back, lerp
from entities.particle import Shard
from systems import graphics as gfx
from ui import render
from ui.pause_menu import PauseMenu
from ui.result_screens import WinOverlay, LoseOverlay
from ui.text import draw_text
from ui.widgets import Button, draw_apple_counter

INTRO_TIME = 2.2


def build_shards(target, n):
    """Режет спрайт мишени на n клиньев-осколков."""
    spr = render.target_sprite(target)
    base = pygame.transform.rotozoom(spr, -math.degrees(target.rotation), 1.0)
    w, h = base.get_size()
    c = (w / 2, h / 2)
    R = max(w, h)
    out = []
    off = random.uniform(0, 6.28)
    for i in range(n):
        a0 = off + i / n * 6.2832
        a1 = off + (i + 1) / n * 6.2832
        am = (a0 + a1) / 2
        pts = [c] + [(c[0] + math.cos(a0 + (a1 - a0) * k / 6) * R, c[1] + math.sin(a0 + (a1 - a0) * k / 6) * R) for k in range(7)]
        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(mask, (255, 255, 255, 255), pts)
        piece = base.copy()
        piece.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        rect = piece.get_bounding_rect()
        if rect.w < 2 or rect.h < 2:
            continue
        piece = piece.subsurface(rect).copy()
        pos = Vector2(target.center) + Vector2(rect.centerx - c[0], rect.centery - c[1])
        d = Vector2(math.cos(am), math.sin(am))
        vel = d * random.uniform(240, 520) + Vector2(0, -420)
        out.append(Shard(piece, pos, vel, 0.0, random.uniform(-280, 280), 1.7, 2100))
    return out


class GameScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.level_no = 1
        self.cfg = None
        self.session = None
        self.overlay = None
        self.paused = False
        self.pause_btn = Button(app, (14, 14, 62, 58), "", self.pause, "dark", "pause", sound="click")
        self.bump = 0.0
        self.t = 0.0
        self._dim = {}
        self.hp_shown = 1.0

    def bg_theme(self):
        return self.app.theme_for(self.cfg["theme"] if self.cfg else 0)

    # ----------------------------------------------------------- жизненный цикл
    def on_enter(self, level=1, **kw):
        self.level_no = max(1, int(level))
        self.cfg = self.app.levels.get(self.level_no)
        self.restart()

    def on_exit(self):
        self.app.audio.pause_music(False)
        self.app.save.save()

    def restart(self):
        self.app.audio.pause_music(False)
        lvl = dict(self.cfg)
        lvl["skin"] = self.app.log_skin_for(lvl.get("skin", 0))
        self.session = LevelSession(lvl, self.app.progress.selected())
        self.overlay = None
        self.paused = False
        self.is_boss = self.session.is_boss
        self.intro = 0.0 if self.is_boss else INTRO_TIME
        self.hp_shown = 1.0
        self.t = 0.0
        self.ready_sprite_cache = {}
        if self.is_boss:
            self.app.audio.play("boss_intro")

    def next_level(self):
        self.app.start_level(self.level_no + 1)

    def pause(self):
        if self.overlay is None and self.session.state in ("playing", "phase") and self.intro >= INTRO_TIME:
            self.paused = True
            self.overlay = PauseMenu(self.app, self)
            self.app.audio.pause_music(False)

    def resume(self):
        self.paused = False
        self.overlay = None

    # --------------------------------------------------------------- события
    def handle_event(self, ev):
        if self.overlay is not None:
            self.overlay.handle_event(ev)
            return
        if ev.kind == "action":
            if ev.action == "throw":
                self._throw()
            elif ev.action in ("back", "pause"):
                self.pause()
            elif ev.action == "focus_lost":
                self.pause()
            return
        if self.pause_btn.handle(ev):
            return
        if ev.kind == DOWN:
            self._throw()

    def _throw(self):
        if self.intro >= INTRO_TIME:
            self.session.throw()

    # -------------------------------------------------------------- обновление
    def update(self, dt):
        self.t += dt
        self.bump = max(0.0, self.bump - dt * 3)
        self.pause_btn.update(dt)
        if self.overlay is not None and self.paused:
            self.overlay.update(dt)
            return
        if self.intro < INTRO_TIME:
            self.intro += dt
            if self.is_boss:                            # во время интро бревно медленно крутится
                self.session.target.step_rotation(dt)
                self.session.target.update_visual(dt)
            return
        s = self.session
        s.update(dt)
        self._process_events()
        if self.is_boss:
            self.hp_shown = lerp(self.hp_shown, s.target.hp_frac, min(1.0, dt * 8))
        if self.overlay is not None:
            self.overlay.update(dt)
        elif s.result == "win":
            self.overlay = WinOverlay(self.app, self)
        elif s.result == "lose":
            self.overlay = LoseOverlay(self.app, self)

    def _process_events(self):
        s, a = self.session, self.app
        for ev in s.pop_events():
            k = ev[0]
            if k == "throw":
                a.audio.play("throw")
            elif k == "hit":
                a.audio.play("hit")
            elif k == "boss_hit":
                pass
            elif k == "apple":
                a.audio.play("apple")
                a.progress.add_apples(1)
                self.bump = 1.0
                (x, y), ang = ev[1], ev[2]
                for side in (-1, 1):
                    spr = gfx.make_apple_half(side)
                    s.particles.shard(Shard(spr, (x + side * 8, y), (side * random.uniform(120, 260), -random.uniform(250, 420)),
                                            0.0, side * random.uniform(200, 420), 1.0, 1800))
            elif k == "clash":
                a.audio.play("clash")
            elif k == "lose":
                if ev[1] != "Knives collided!":
                    a.audio.play("lose")
            elif k == "phase":
                a.audio.play("phase")
            elif k == "win_break":
                a.audio.play("boss_defeat" if ev[1] else "whoosh")
                for sh in build_shards(s.target, 10 if ev[1] else 8):
                    s.particles.shard(sh)

    # ---------------------------------------------------------------- отрисовка
    def _sprite(self, kid):
        return gfx.knife_sprite(self.app.design(kid))

    def _dim_sprite(self, kid):
        sp = self._dim.get(kid)
        if sp is None:
            sp = gfx.knife_scaled(self.app.design(kid), 54).copy()
            sp.fill((60, 60, 80, 255), special_flags=pygame.BLEND_RGBA_MIN)
            sp.set_alpha(120)
            self._dim[kid] = sp
        return sp

    def draw(self, surf):
        s = self.session
        t = s.target
        cam = (s.cam.x, s.cam.y)
        c = t.center
        if not s.target_broken:
            sh = gfx.target_shadow(t.radius)
            surf.blit(sh, sh.get_rect(center=(c.x + 8 + cam[0], c.y + 16 + cam[1])))
        # воткнутые ножи (под бревном — вшитая часть скрыта диском)
        for sk in t.knives:
            tip, d = t.knife_pose(sk)
            render.draw_knife(surf, self._sprite(sk.design), (tip.x + cam[0], tip.y + cam[1]), d.x, d.y,
                              sk.wobble, sk.flash)
        # летящий / готовый нож
        if s.flying is not None:
            self._draw_trail(surf, s.flying, cam)
            render.draw_knife(surf, self._sprite(s.flying.design), (s.flying.tip.x + cam[0], s.flying.tip.y + cam[1]), 0, 1)
        for fk in s.falling:
            render.draw_sprite_at(surf, self._sprite(fk.design), (fk.pos.x + cam[0], fk.pos.y + cam[1]), fk.angle)
        if not s.target_broken:
            render.draw_target(surf, t, cam)
        for sk in t.knives:                              # следы входа ножей
            tip, d = t.knife_pose(sk)
            p = t.center + d * (t.radius - 2)
            n = Vector2(-d.y, d.x)
            a, b = p - n * 9 + Vector2(cam), p + n * 9 + Vector2(cam)
            pygame.draw.line(surf, (50, 26, 16), a, b, 4)
            pygame.draw.line(surf, (110, 70, 44), a + d * 1.5, b + d * 1.5, 1)
        for ap in t.apples:
            if ap.alive:
                render.draw_apple(surf, ap, t, cam)
        if s.knives_left > 0 and self.intro >= INTRO_TIME and s.state in ("playing", "phase"):
            k = ease_out_cubic(s.ready_t) if s.flying is None or True else 1.0
            y = C.KNIFE_READY_TIP_Y + (1 - k) * 90
            render.draw_knife(surf, self._sprite(s.knife_id), (C.TARGET_CENTER[0], y), 0, 1, scale=0.85 + 0.15 * k)
        s.particles.draw(surf, cam[0], cam[1])
        self._draw_hud(surf)
        if s.flash > 0.01:
            render.tint(surf, (255, 255, 255), 150 * min(1, s.flash))
        if s.red_flash > 0.01:
            render.tint(surf, (255, 30, 40), 110 * min(1, s.red_flash))
        if self.is_boss and self.intro < INTRO_TIME:
            self._draw_boss_intro(surf)
        if self.overlay is not None:
            self.overlay.draw(surf)

    def _draw_trail(self, surf, k, cam):
        d = self.app.design(k.design)
        col = d.get("trail")
        if not col:
            return
        from systems.knife_art import col as parse
        c = parse(col)
        for i in range(1, 6):
            y = k.tip.y + i * 24 + 60
            r = max(2, 9 - i)
            pygame.draw.circle(surf, tuple(int(v * (1 - i * 0.15)) for v in c), (int(k.tip.x + cam[0]), int(y + cam[1])), r)

    # ----------------------------------------------------------------- HUD
    def _draw_hud(self, surf):
        s = self.session
        if self.is_boss:
            b = s.target
            draw_text(surf, f"BOSS  {b.name}", 28, (236, 36), color=(255, 120, 100), outline=(60, 10, 20), ow=3)
            r = pygame.Rect(80, 74, 380, 22)
            pygame.draw.rect(surf, (16, 8, 32), r.inflate(8, 8), border_radius=16)
            pygame.draw.rect(surf, (70, 30, 50), r, border_radius=12)
            w = int(r.w * max(0.0, self.hp_shown))
            if w > 4:
                pygame.draw.rect(surf, (230, 50, 60), (r.x, r.y, w, r.h), border_radius=12)
                pygame.draw.rect(surf, (255, 130, 120), (r.x + 4, r.y + 3, max(0, w - 8), 6), border_radius=3)
            for at in [ph["at"] for ph in b.phases[1:]]:
                x = r.x + int(r.w * at)
                pygame.draw.line(surf, (255, 255, 255), (x, r.y - 2), (x, r.bottom + 2), 3)
            draw_text(surf, f"PHASE {b.phase_index + 1}/{len(b.phases)}", 18, (r.centerx, r.bottom + 14), color=(255, 220, 200), ow=1)
        else:
            tag = {"hard": "HARD ", "special": "SPECIAL "}.get(self.cfg["type"], "")
            draw_text(surf, f"{tag}STAGE {self.level_no}", 36, (270, 36), color=(255, 240, 200))
            self._draw_chapter_dots(surf, 76)
        draw_apple_counter(self.app, surf, 528, 38, self.app.progress.apples, self.bump)
        self.pause_btn.draw(surf)
        sp = self.session.special
        if sp and not self.is_boss:
            if sp["type"] == "collect_apples":
                need = int(sp["count"])
                col = (150, 255, 150) if s.apples_collected >= need else (255, 235, 150)
                draw_text(surf, f"Collect apples: {s.apples_collected}/{need}", 24, (270, 106), color=col)
            elif sp["type"] == "time_limit":
                left = max(0.0, float(sp["seconds"]) - s.play_time)
                col = (255, 110, 100) if left < 5 else (255, 235, 150)
                draw_text(surf, f"Time: {left:0.1f}s", 26, (270, 106), color=col)
        # оставшиеся ножи
        total, left = s.total, s.knives_left
        per_row = 12
        base = self.app.design(s.knife_id)
        lit = gfx.knife_scaled(base, 54)
        for i in range(total):
            r, c = divmod(i, per_row)
            x = 24 + c * 20
            y = 940 - r * 60
            spr = lit if i >= total - left else self._dim_sprite(s.knife_id)
            surf.blit(spr, spr.get_rect(midbottom=(x, y)))
        draw_text(surf, f"{left}", 44, (510, 920), "midright", color=(255, 255, 255))
        if self.level_no == 1 and s.throws == 0 and self.intro >= INTRO_TIME:
            draw_text(surf, "TAP / SPACE  to throw", 28, (270, 660 + math.sin(self.t * 5) * 6), color=(255, 245, 200))

    def _draw_chapter_dots(self, surf, y):
        n = self.level_no
        start = ((n - 1) // 5) * 5 + 1
        for i in range(5):
            lv = start + i
            x = 270 + (i - 2) * 38
            is_boss = lv % 5 == 0
            if lv < n:
                pygame.draw.circle(surf, (255, 190, 60), (x, y), 9)
            elif lv == n:
                pygame.draw.circle(surf, (255, 255, 255), (x, y), 11)
                pygame.draw.circle(surf, (255, 190, 60), (x, y), 7)
            else:
                pygame.draw.circle(surf, (60, 56, 100), (x, y), 9)
            if is_boss:
                ic = gfx.draw_icon("skull", 22, (255, 120, 110) if lv >= n else (255, 190, 60))
                surf.blit(ic, ic.get_rect(center=(x, y)))

    def _band(self, alpha):
        b = getattr(self, '_band_surf', None)
        if b is None:
            b = self._band_surf = pygame.Surface((540, 190))
            b.fill((150, 10, 30))
        b.set_alpha(alpha)
        return b

    def _draw_boss_intro(self, surf):
        t = self.intro / INTRO_TIME
        a = min(1.0, t * 5) * min(1.0, (1 - t) * 5)
        band = self._band(int(210 * a))
        surf.blit(band, (0, 385))
        pygame.draw.rect(surf, (255, 90, 80), (0, 385, 540, 5))
        pygame.draw.rect(surf, (255, 90, 80), (0, 570, 540, 5))
        slide = (1 - ease_out_cubic(min(1.0, t * 3))) * 540
        shake = math.sin(self.t * 60) * 2 * (1 - t)
        draw_text(surf, "BOSS FIGHT", 74, (270 - slide + shake, 440), color=(255, 240, 220), outline=(70, 0, 10), ow=6)
        draw_text(surf, self.session.target.name, 44, (270 + slide, 520), color=(255, 205, 90), outline=(70, 0, 10), ow=4)
