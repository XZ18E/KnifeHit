"""Главное меню: логотип, вращающееся бревно с демонстрационными бросками."""
import math
import random
import pygame
from pygame.math import Vector2
from game.game_state import Screen, ScreenId
from game.utils import ease_out_cubic
from entities.target import Target
from entities.apple import Apple
from entities.particle import ParticleSystem
from systems import graphics as gfx
from ui import render
from ui.text import draw_text, gradient_text
from ui.widgets import Button, draw_apple_counter
import config as C

DEMO_CENTER = (270.0, 270.0)      # координаты внутри временной поверхности 540x540
DEMO_SCALE = 0.66
DEMO_SCREEN = (270, 498)


class MainMenu(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.btn_play = Button(app, (130, 650, 280, 98), "PLAY", self._play, "primary", "play", 50)
        self.btn_play.pulse = True
        self.btn_knives = Button(app, (40, 770, 225, 68), "KNIVES", lambda: app.goto(ScreenId.COLLECTION), "blue", "knife", 28)
        self.btn_levels = Button(app, (275, 770, 225, 68), "LEVELS", lambda: app.goto(ScreenId.LEVELS), "green", "levels", 28)
        self.btn_style = Button(app, (40, 852, 225, 64), "STYLE", lambda: app.goto(ScreenId.STYLE), "primary", "star", 28)
        self.btn_settings = Button(app, (275, 852, 225, 64), "SETTINGS", lambda: app.goto(ScreenId.SETTINGS), "gray", "gear", 26)
        self.btn_exit = Button(app, (16, 16, 62, 58), "", self._exit, "red", "cross")
        self.buttons = [self.btn_play, self.btn_knives, self.btn_levels, self.btn_style, self.btn_settings, self.btn_exit]
        if C.IS_ANDROID:                       # на телефоне выходят системной кнопкой
            self.buttons.remove(self.btn_exit)
        self.rng = random.Random()
        self.t = 0.0
        self.canvas = pygame.Surface((540, 540), pygame.SRCALPHA)
        self._build_demo()

    def _build_demo(self):
        self.target = Target(C.TARGET_RADIUS, 0, {"type": "constant", "speed": 38})
        self.target.base_center = Vector2(DEMO_CENTER)
        self.design_id = self.app.progress.selected()
        for i in range(7):
            self.target.add_knife(math.radians(i * 360 / 7 + 10), self.design_id, wobble=0)
        for a in (40, 200):
            self.target.apples.append(Apple(math.radians(a)))
        self.parts = ParticleSystem()
        self.fly = None
        self.next_throw = 1.2

    def on_enter(self, **kw):
        self.app.audio.play_music()
        self.t = 0.0
        self._build_demo()

    def _play(self):
        self.app.start_level(self.app.progress.current_level)

    def _exit(self):
        self.app.input.quit_requested = True

    def handle_event(self, ev):
        for b in self.buttons:
            if b.handle(ev):
                break
        if ev.kind == "action" and ev.action in ("confirm", "throw"):
            self._play()

    def update(self, dt):
        self.t += dt
        for b in self.buttons:
            b.update(dt)
        t = self.target
        t.step_rotation(dt)
        t.update_visual(dt)
        self.parts.update(dt)
        self.next_throw -= dt
        if self.fly is None and self.next_throw <= 0:
            self.fly = 560.0
        if self.fly is not None:
            self.fly -= 3000 * dt
            stop = DEMO_CENTER[1] + C.TARGET_RADIUS - C.STICK_DEPTH
            if self.fly <= stop:
                ang = math.pi / 2 - t.rotation
                # не втыкаем в уже занятое место — просто заменяем ближайший нож
                free = all(abs(math.remainder(ang - k.local_angle, 6.283)) > 0.28 for k in t.knives)
                if free:
                    t.add_knife(ang, self.design_id)
                    t.recoil(220)
                    if len(t.knives) > 10:
                        t.knives.pop(0)
                    self.parts.wood(DEMO_CENTER[0], DEMO_CENTER[1] + C.TARGET_RADIUS, 0, 1, 10)
                self.fly = None
                self.next_throw = 1.1

    def draw(self, surf):
        k = self.app.design(self.design_id)
        spr = gfx.knife_sprite(k)
        # скрещённые ножи за логотипом
        for sgn, x in ((-1, 96), (1, 444)):
            img = pygame.transform.rotozoom(spr, sgn * 32, 1.5)
            surf.blit(img, img.get_rect(center=(x, 168)))
        cv = self.canvas
        cv.fill((0, 0, 0, 0))
        sh = gfx.target_shadow(C.TARGET_RADIUS)
        cv.blit(sh, sh.get_rect(center=(DEMO_CENTER[0] + 6, DEMO_CENTER[1] + 14)))
        t = self.target
        if self.fly is not None:
            render.draw_knife(cv, spr, (DEMO_CENTER[0], self.fly), 0, 1)
        for sk in t.knives:
            tip, d = t.knife_pose(sk)
            render.draw_knife(cv, spr, tip, d.x, d.y, sk.wobble)
        render.draw_target(cv, t)
        for ap in t.apples:
            render.draw_apple(cv, ap, t)
        self.parts.draw(cv)
        small = pygame.transform.smoothscale(cv, (int(540 * DEMO_SCALE), int(540 * DEMO_SCALE)))
        surf.blit(small, small.get_rect(center=DEMO_SCREEN))
        bob = math.sin(self.t * 2.0) * 3
        logo1 = gradient_text("KNIFE", 100, (255, 250, 220), (255, 205, 120), (70, 28, 22))
        logo2 = gradient_text("HIT", 134, (255, 190, 90), (240, 90, 30), (70, 28, 22))
        surf.blit(logo1, logo1.get_rect(center=(270, 108 + bob)))
        surf.blit(logo2, logo2.get_rect(center=(270, 216 + bob)))
        p = self.app.progress
        draw_text(surf, f"STAGE {p.current_level}", 34, (270, 296), color=(255, 255, 255))
        total = max(self.app.levels.count, p.current_level)
        w = 220
        pygame.draw.rect(surf, (20, 14, 44), (270 - w // 2 - 3, 322, w + 6, 18), border_radius=9)
        fill = int(w * min(1.0, (p.current_level - 1) / max(1, total)))
        if fill > 4:
            pygame.draw.rect(surf, (255, 190, 60), (270 - w // 2, 325, fill, 12), border_radius=6)
        draw_apple_counter(self.app, surf, 524, 36, p.apples)
        for b in self.buttons:
            b.draw(surf)
