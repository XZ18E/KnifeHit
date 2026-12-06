"""Точная геометрия столкновений: SAT для повёрнутых прямоугольников,
окружность-многоугольник. Нож = два прямоугольника (лезвие + рукоять)."""
import math
import config as C


def rect_points(cx, cy, ax, ay, length, width):
    """Углы прямоугольника с центром (cx,cy), осью (ax,ay) (единичной)."""
    hl, hw = length * 0.5, width * 0.5
    px, py = -ay, ax
    return [
        (cx - ax * hl - px * hw, cy - ay * hl - py * hw),
        (cx + ax * hl - px * hw, cy + ay * hl - py * hw),
        (cx + ax * hl + px * hw, cy + ay * hl + py * hw),
        (cx - ax * hl + px * hw, cy - ay * hl + py * hw),
    ]


def _project(poly, nx, ny):
    d0 = poly[0][0] * nx + poly[0][1] * ny
    lo = hi = d0
    for x, y in poly[1:]:
        d = x * nx + y * ny
        if d < lo:
            lo = d
        elif d > hi:
            hi = d
    return lo, hi


def sat_overlap(a, b):
    """Теорема о разделяющей оси для двух выпуклых многоугольников."""
    for poly in (a, b):
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % n]
            nx, ny = y1 - y2, x2 - x1
            ln = math.hypot(nx, ny)
            if ln == 0:
                continue
            nx /= ln
            ny /= ln
            alo, ahi = _project(a, nx, ny)
            blo, bhi = _project(b, nx, ny)
            if ahi < blo or bhi < alo:
                return False
    return True


def circle_poly_overlap(cx, cy, r, poly):
    """Пересечение круга и выпуклого многоугольника."""
    n = len(poly)
    r2 = r * r
    pos = neg = False
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        den = dx * dx + dy * dy or 1.0
        t = max(0.0, min(1.0, ((cx - x1) * dx + (cy - y1) * dy) / den))
        px, py = x1 + dx * t, y1 + dy * t
        if (cx - px) ** 2 + (cy - py) ** 2 <= r2:
            return True
        cross = dx * (cy - y1) - dy * (cx - x1)
        if cross > 0:
            pos = True
        else:
            neg = True
    return not (pos and neg)       # центр внутри многоугольника


def knife_polygons(tip_x, tip_y, bx, by, start=0.0):
    """Полигоны ножа. (bx,by) — единичный вектор от острия к рукояти.
    start — расстояние от острия, с которого учитывается геометрия
    (для воткнутых ножей часть внутри бревна не сталкивается)."""
    polys = []
    s0 = max(0.0, start)
    # лезвие
    if C.BLADE_LEN - s0 > 0.5:
        mid = (s0 + C.BLADE_LEN) * 0.5
        polys.append(rect_points(tip_x + bx * mid, tip_y + by * mid, bx, by,
                                 C.BLADE_LEN - s0, C.BLADE_HIT_W))
    # гарда + рукоять + навершие
    h0 = max(s0, C.BLADE_LEN)
    if C.KNIFE_LEN - h0 > 0.5:
        mid = (h0 + C.KNIFE_LEN) * 0.5
        polys.append(rect_points(tip_x + bx * mid, tip_y + by * mid, bx, by,
                                 C.KNIFE_LEN - h0, C.HANDLE_HIT_W))
    return polys


def polys_collide(pa, pb):
    for a in pa:
        for b in pb:
            if sat_overlap(a, b):
                return True
    return False
