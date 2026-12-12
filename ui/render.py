"""Общие функции отрисовки игрового мира (используются игрой и меню)."""
import math
import pygame
from systems import graphics as gfx
from entities.knife import sprite_rotation, SPRITE_CENTER_FROM_TIP
from game.utils import ease_out_back


_overlays = {}
_headers = {}


def draw_edge_fades(surf, rgb, top_h, bottom_h=46):
    """Градиенты под шапкой и над нижним краем на ВЕСЬ экран (включая поля), чтобы списки
    уходили под них плавно, без жёсткой кромки на границе безопасной области."""
    target = surf.get_parent() or surf
    oy = surf.get_offset()[1] if surf.get_parent() else 0
    top = header_fade(target.get_width(), oy + top_h, rgb)
    target.blit(top, (0, 0))
    bh = bottom_h + (target.get_height() - oy - surf.get_height())
    bot = _headers.get(("bot", target.get_width(), bh, rgb))
    if bot is None:
        bot = pygame.Surface((target.get_width(), bh), pygame.SRCALPHA)
        for y in range(bh):
            pygame.draw.line(bot, (*rgb, int(235 * (y / bh) ** 0.8)), (0, y), (target.get_width(), y))
        _headers[("bot", target.get_width(), bh, rgb)] = bot
    target.blit(bot, (0, target.get_height() - bh))


def header_fade(w, h, rgb):
    """Полупрозрачный градиент под шапкой (строится один раз)."""
    key = (w, h, rgb)
    img = _headers.get(key)
    if img is None:
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            pygame.draw.line(img, (*rgb, int(235 * (1 - y / h) ** 0.6)), (0, y), (w, y))
        _headers[key] = img
    return img



def tint(surf, rgb, alpha):
    """Затемнение/вспышка на ВЕСЬ экран (включая поля вокруг дизайн-области).
    Один кешированный Surface на цвет — без выделения памяти каждый кадр."""
    if alpha <= 0:
        return
    target = surf.get_parent() or surf
    key = (target.get_size(), tuple(rgb))
    ov = _overlays.get(key)
    if ov is None:
        ov = pygame.Surface(target.get_size())
        ov.fill(rgb)
        _overlays[key] = ov
    ov.set_alpha(min(255, int(alpha)))
    target.blit(ov, (0, 0))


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
