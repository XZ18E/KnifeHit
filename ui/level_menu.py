"""Выбор уровня: прокручиваемая сетка, состояния: пройден / текущий / закрыт / босс."""
import math
import pygame
from game.game_state import Screen, ScreenId
from game.input_manager import DOWN, UP, MOVE, WHEEL
from systems import graphics as gfx
from ui.text import draw_text
from ui.widgets import Button, ScrollArea, draw_apple_counter

from ui.render import draw_edge_fades

COLS, TILE, GAP = 5, 86, 10
X0 = (540 - (COLS * TILE + (COLS - 1) * GAP)) // 2
TOP = 110


class LevelMenu(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.back = Button(app, (16, 16, 66, 62), "", lambda: app.goto(ScreenId.MENU), "gray", "back")
        self.t = 0.0
        self.scroll = ScrollArea((0, TOP, 540, 960 - TOP), 100)
        self.count = 60
        self.is_boss = {}

    def bg_theme(self):
        return self.app.theme_for(5)

    def on_enter(self, **kw):
        cur = self.app.progress.current_level
        self.count = max(self.app.levels.count, cur + 4)
        self.count += (-self.count) % COLS
        # тип уровня считаем один раз (раньше level_manager.get вызывался для каждой плитки каждый кадр)
        self.is_boss = {n: self.app.levels.get(n)["type"] == "boss" for n in range(1, self.count + 1)}
        rows = self.count // COLS
        self.scroll.content_h = rows * (TILE + GAP) + 30
        row = (cur - 1) // COLS
        self.scroll.offset = max(0.0, min(self.scroll.max_offset, row * (TILE + GAP) - 220))
        self.scroll.vel = 0

    def _tile_rect(self, n):
        r, c = divmod(n - 1, COLS)
        return pygame.Rect(X0 + c * (TILE + GAP), 14 + r * (TILE + GAP), TILE, TILE)

    def handle_event(self, ev):
        if self.back.handle(ev):
            return
        if ev.kind == "action" and ev.action == "back":
            self.app.goto(ScreenId.MENU)
        elif ev.kind == DOWN:
            self.scroll.down(ev.pos)
        elif ev.kind == MOVE:
            self.scroll.move(ev.pos)
            self.back.handle(ev)
        elif ev.kind == WHEEL:
            self.scroll.wheel(ev.value)
        elif ev.kind == UP:
            click = self.scroll.up(ev.pos)
            if click:
                cx, cy = self.scroll.to_content(click)
                for n in range(1, self.count + 1):
                    if self._tile_rect(n).collidepoint(cx, cy):
                        if self.app.progress.is_level_unlocked(n):
                            self.app.audio.play("click")
                            self.app.start_level(n)
                        else:
                            self.app.audio.play("clash", 0.4)
                        break

    def update(self, dt):
        self.t += dt
        self.back.update(dt)
        self.scroll.update(dt)

    def draw(self, surf):
        p = self.app.progress
        surf.set_clip(self.scroll.rect)
        off = int(self.scroll.offset)
        for n in range(1, self.count + 1):
            r = self._tile_rect(n).move(0, TOP - off)
            if r.bottom < TOP or r.top > 960:
                continue
            boss = self.is_boss.get(n, False)
            done, cur, locked = p.is_completed(n), n == p.current_level, not p.is_level_unlocked(n)
            if locked:
                top, bot, edge = (84, 88, 118), (56, 60, 88), (30, 32, 52)
            elif boss:
                top, bot, edge = (255, 120, 108), (190, 40, 52), (96, 18, 30)
            elif done:
                top, bot, edge = (120, 226, 100), (44, 150, 66), (18, 74, 34)
            elif cur:
                top, bot, edge = (255, 200, 70), (240, 120, 24), (130, 60, 10)
            else:
                top, bot, edge = (110, 186, 255), (52, 108, 226), (24, 48, 120)
            rr = r
            if cur:
                s = 1.0 + 0.05 * math.sin(self.t * 5)
                rr = r.inflate(int(TILE * (s - 1)), int(TILE * (s - 1)))
            pygame.draw.rect(surf, edge, rr.move(0, 5), border_radius=18)
            pygame.draw.rect(surf, bot, rr, border_radius=18)
            pygame.draw.rect(surf, top, (rr.x, rr.y, rr.w, rr.h * 0.62), border_top_left_radius=18, border_top_right_radius=18)
            pygame.draw.rect(surf, edge, rr, 3, border_radius=18)
            if locked:
                surf.blit(gfx.draw_icon("lock", 40), gfx.draw_icon("lock", 40).get_rect(center=rr.center))
            elif boss:
                surf.blit(gfx.draw_icon("skull", 46), gfx.draw_icon("skull", 46).get_rect(center=(rr.centerx, rr.centery - 6)))
                draw_text(surf, str(n), 22, (rr.centerx, rr.bottom - 14))
            else:
                draw_text(surf, str(n), 34, (rr.centerx, rr.centery - (6 if done else 0)))
                if done:
                    ic = gfx.draw_icon("check", 28, (255, 255, 255))
                    surf.blit(ic, ic.get_rect(center=(rr.centerx, rr.bottom - 18)))
        surf.set_clip(None)
        # шапка
        draw_edge_fades(surf, (30, 30, 60), TOP - 6)
        draw_text(surf, "LEVELS", 50, (270, 48), color=(255, 235, 170))
        done = len(p.d["completed_levels"])
        draw_text(surf, f"Cleared {done} / {self.app.levels.count}", 22, (270, 88), color=(220, 215, 255))
        self.back.draw(surf)
