"""Общие функции отрисовки игрового мира (используются игрой и меню)."""
import math
import pygame
from systems import graphics as gfx
from entities.knife import sprite_rotation, SPRITE_CENTER_FROM_TIP
from game.utils import ease_out_back


def draw_knife(surf, sprite, tip, bx, by, wobble=0.0, flash=0.0, scale=1.0):
    """Нож с остриём в точке tip; (bx,by) — направление к рукояти. Качание — вокруг острия."""
    if wobble:
        w = math.radians(wobble)
        cw, sw = math.cos(w), math.sin(w)
        bx, by = bx * cw - by * sw, bx * sw + by * cw
    img = pygame.transform.rotozoom(sprite, sprite_rotation(bx, by), scale)
    if flash > 0:
        img = img.copy()
        img.fill((int(255 * flash), int(60 * flash), int(60 * flash), 0), special_flags=pygame.BLEND_RGB_ADD)
    k = SPRITE_CENTER_FROM_TIP * scale
    surf.blit(img, img.get_rect(center=(tip[0] + bx * k, tip[1] + by * k)))


def draw_sprite_at(surf, sprite, center, angle=0.0, scale=1.0):
    img = pygame.transform.rotozoom(sprite, angle, scale) if (angle or scale != 1.0) else sprite
    surf.blit(img, img.get_rect(center=(int(center[0]), int(center[1]))))


def target_sprite(target):
    if target.kind == "boss":
        return gfx.make_boss(target.design, target.radius)
    return gfx.make_log(target.radius, target.skin)


def draw_target(surf, target, cam=(0, 0)):
    spr = target_sprite(target)
    c = target.center
    cx, cy = c.x + cam[0], c.y + cam[1]
    img = pygame.transform.rotozoom(spr, -math.degrees(target.rotation), 1.0)
    surf.blit(img, img.get_rect(center=(cx, cy)))
    shade = gfx.circle_shading(target.radius)
    surf.blit(shade, shade.get_rect(center=(cx, cy)))
    fl = max(target.flash * 0.35, getattr(target, "hit_flash", 0.0) * 0.45)
    if fl > 0.02:
        ov = pygame.Surface(shade.get_size(), pygame.SRCALPHA)
        pygame.draw.circle(ov, (255, 255, 255, int(255 * fl)), (ov.get_width() // 2, ov.get_height() // 2), int(target.radius))
        surf.blit(ov, ov.get_rect(center=(cx, cy)))


def draw_apple(surf, apple, target, cam=(0, 0), bob=True):
    pos, d = apple.world_pos(target)
    ang = math.degrees(math.atan2(d.y, d.x))
    sc = max(0.01, ease_out_back(apple.pop)) * (1.0 + (0.04 * math.sin(apple.phase) if bob else 0))
    spr = gfx.make_apple(44)
    img = pygame.transform.rotozoom(spr, -90 - ang, sc)
    surf.blit(img, img.get_rect(center=(pos.x + cam[0], pos.y + cam[1])))
