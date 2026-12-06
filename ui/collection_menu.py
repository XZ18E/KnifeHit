"""Коллекция ножей: просмотр, выбор активного, покупка и случайная разблокировка."""
import math
import pygame
import config as C
from game.game_state import Screen, ScreenId
from game.input_manager import DOWN, UP, MOVE, WHEEL
from systems import graphics as gfx
from systems.progression import RARITY_COLORS
from ui.text import draw_text
from ui.widgets import Button, ScrollArea, draw_apple_counter

COLS, CARD_W, CARD_H, GAP = 3, 152, 196, 14
X0 = (540 - (COLS * CARD_W + (COLS - 1) * GAP)) // 2
GRID_TOP = 486


class CollectionMenu(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.back = Button(app, (16, 16, 66, 62), "", lambda: app.goto(ScreenId.MENU), "gray", "back")
        self.action = Button(app, (300, 322, 200, 60), "EQUIP", self._action, "green", None, 28)
        self.random_btn = Button(app, (110, 412, 320, 62), f"RANDOM  {C.RANDOM_KNIFE_COST}", self._random, "primary", "dice", 28)
        self.scroll = ScrollArea((0, GRID_TOP, 540, 960 - GRID_TOP), 100)
        self.sel = "classic"
        self.t = 0.0
        self.toast = None
        self.bump = 0.0
        self._sil = {}

    def on_enter(self, **kw):
        self.sel = self.app.progress.selected()
        n = len(self.app.catalog.knives)
        rows = (n + COLS - 1) // COLS
        self.scroll.content_h = rows * (CARD_H + GAP) + 24
        self.scroll.offset = 0
        self.toast = None

    # ------------------------------------------------------------
    def _action(self):
        p = self.app.progress
        if p.is_unlocked(self.sel):
            if p.select(self.sel):
                self.app.audio.play("unlock", 0.6)
        else:
            price = self.app.catalog.price(self.sel)
            if price is not None and p.buy(self.sel):
                self._unlocked(self.sel)
            elif price is not None:
                self.app.audio.play("clash", 0.5)
                self.toast = ("Not enough apples!", 1.4, (255, 120, 110))

    def _random(self):
        p = self.app.progress
        if p.apples < C.RANDOM_KNIFE_COST:
            self.app.audio.play("clash", 0.5)
            self.toast = ("Not enough apples!", 1.4, (255, 120, 110))
            return
        k = p.unlock_random()
        if k is None:
            self.toast = ("Nothing left to unlock randomly", 1.6, (255, 220, 120))
        else:
            self.sel = k
            self._unlocked(k)

    def _unlocked(self, kid):
        self.app.audio.play("unlock")
        self.toast = (f"UNLOCKED: {self.app.catalog.get(kid)['name']}!", 2.0, (255, 235, 140))
        self.bump = 1.0

    def _card_rect(self, i):
        r, c = divmod(i, COLS)
        return pygame.Rect(X0 + c * (CARD_W + GAP), 12 + r * (CARD_H + GAP), CARD_W, CARD_H)

    def handle_event(self, ev):
        for b in (self.back, self.action, self.random_btn):
            if b.handle(ev):
                return
        if ev.kind == "action" and ev.action == "back":
            self.app.goto(ScreenId.MENU)
        elif ev.kind == DOWN:
            self.scroll.down(ev.pos)
        elif ev.kind == MOVE:
            self.scroll.move(ev.pos)
        elif ev.kind == WHEEL:
            self.scroll.wheel(ev.value)
        elif ev.kind == UP:
            click = self.scroll.up(ev.pos)
            if click:
                cx, cy = self.scroll.to_content(click)
                for i, k in enumerate(self.app.catalog.knives):
                    if self._card_rect(i).collidepoint(cx, cy):
                        self.sel = k["id"]
                        self.app.audio.play("click")
                        break

    def update(self, dt):
        self.t += dt
        self.bump = max(0.0, self.bump - dt * 2)
        for b in (self.back, self.action, self.random_btn):
            b.update(dt)
        self.scroll.update(dt)
        if self.toast:
            self.toast = (self.toast[0], self.toast[1] - dt, self.toast[2])
            if self.toast[1] <= 0:
                self.toast = None
        p, cat = self.app.progress, self.app.catalog
        unlocked = p.is_unlocked(self.sel)
        if unlocked:
            equipped = p.selected() == self.sel
            self.action.text = "EQUIPPED" if equipped else "EQUIP"
            self.action.style = "gray" if equipped else "green"
            self.action.enabled = not equipped
        else:
            price = cat.price(self.sel)
            if price is None:
                self.action.text, self.action.style, self.action.enabled = "LOCKED", "gray", False
            else:
                self.action.text, self.action.style, self.action.enabled = f"BUY {price}", "primary", True
        self.random_btn.enabled = bool(p.random_pool())

    def _silhouette(self, design):
        s = self._sil.get(design["id"])
        if s is None:
            spr = gfx.knife_scaled(design, 128)
            s = spr.copy()
            s.fill((46, 42, 84, 255), special_flags=pygame.BLEND_RGBA_MIN)
            s.fill((50, 46, 90, 0), special_flags=pygame.BLEND_RGB_ADD)
            self._sil[design["id"]] = s
        return s

    # ------------------------------------------------------------
    def draw(self, surf):
        surf.blit(gfx.make_background(1), (0, 0))
        p, cat = self.app.progress, self.app.catalog
        d = cat.get(self.sel)
        rc = RARITY_COLORS[d["rarity"]]
        unlocked = p.is_unlocked(self.sel)
        # --- превью
        surf.blit(gfx.make_panel(500, 296, (24, 20, 56, 220), (*rc, 120), 30), (20, 100))
        glow = gfx.rarity_glow(rc, 300)
        surf.blit(glow, glow.get_rect(center=(140, 250)))
        spr = gfx.knife_sprite(d)
        ang = math.sin(self.t * 1.6) * 10
        img = pygame.transform.rotozoom(spr, ang + 20, 1.55)
        if not unlocked:
            img = pygame.transform.rotozoom(self._silhouette(d), ang + 20, 1.2)
        surf.blit(img, img.get_rect(center=(140, 250)))
        draw_text(surf, d["name"], 32, (400, 150), color=(255, 245, 220))
        draw_text(surf, d["rarity"].upper(), 28, (400, 192), color=rc)
        if unlocked:
            draw_text(surf, "Unlocked", 22, (400, 238), color=(150, 240, 150))
        else:
            draw_text(surf, "Locked", 22, (400, 232), color=(255, 160, 150))
            draw_text(surf, cat.unlock_text(self.sel), 20, (400, 262), color=(230, 225, 255))
        self.action.draw(surf)
        self.random_btn.draw(surf)
        # --- сетка
        surf.set_clip(self.scroll.rect)
        off = int(self.scroll.offset)
        for i, k in enumerate(cat.knives):
            r = self._card_rect(i).move(0, GRID_TOP - off)
            if r.bottom < GRID_TOP or r.top > 960:
                continue
            kc = RARITY_COLORS[k["rarity"]]
            un = p.is_unlocked(k["id"])
            sel = k["id"] == self.sel
            pygame.draw.rect(surf, (20, 16, 44), r.move(0, 4), border_radius=20)
            pygame.draw.rect(surf, (58, 52, 108) if un else (36, 32, 70), r, border_radius=20)
            if sel:
                pygame.draw.rect(surf, (255, 255, 255), r.inflate(6, 6), 4, border_radius=23)
            pygame.draw.rect(surf, kc, (r.x, r.bottom - 12, r.w, 12), border_bottom_left_radius=20, border_bottom_right_radius=20)
            pygame.draw.rect(surf, kc, r, 3, border_radius=20)
            if un:
                g = gfx.rarity_glow(kc, 150)
                surf.blit(g, g.get_rect(center=(r.centerx, r.y + 96)))
                ic = gfx.knife_scaled(k, 128)
            else:
                ic = self._silhouette(k)
            surf.blit(ic, ic.get_rect(center=(r.centerx, r.y + 96)))
            if p.selected() == k["id"]:
                chk = gfx.draw_icon("check", 30, (120, 255, 140))
                surf.blit(chk, (r.x + 8, r.y + 6))
            if not un:
                surf.blit(gfx.draw_icon("lock", 34), (r.right - 40, r.y + 6))
                pr = cat.price(k["id"])
                if pr is not None:
                    surf.blit(gfx.make_apple(26), (r.centerx - 38, r.y + 166))
                    draw_text(surf, str(pr), 24, (r.centerx - 8, r.y + 178), "midleft")
            else:
                draw_text(surf, k["name"], 17, (r.centerx, r.y + 178), color=(240, 236, 255), ow=1)
        surf.set_clip(None)
        head = pygame.Surface((540, 96), pygame.SRCALPHA)
        for y in range(96):
            pygame.draw.line(head, (24, 40, 70, int(240 * (1 - y / 96) ** 0.7)), (0, y), (540, y))
        surf.blit(head, (0, 0))
        draw_text(surf, "KNIVES", 50, (270, 44), color=(255, 235, 170))
        draw_text(surf, f"{len(p.d['unlocked_knives'])} / {len(cat.knives)}", 22, (270, 82), color=(220, 215, 255))
        draw_apple_counter(self.app, surf, 528, 44, p.apples, self.bump)
        self.back.draw(surf)
        if self.toast:
            txt, life, col = self.toast
            a = min(1.0, life * 3)
            r = draw_text(surf, txt, 30, (270, 430 - (1 - a) * 10), color=col, alpha=int(255 * a))
