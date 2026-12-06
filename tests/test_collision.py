import unittest
import config as C
from game import collision as col


class CollisionTests(unittest.TestCase):
    def test_sat_basic(self):
        a = col.rect_points(0, 0, 1, 0, 10, 4)
        self.assertTrue(col.sat_overlap(a, col.rect_points(8, 0, 1, 0, 10, 4)))
        self.assertFalse(col.sat_overlap(a, col.rect_points(12, 0, 1, 0, 10, 4)))
        # повёрнутый на 45° прямоугольник рядом — не пересекается, хотя AABB пересеклись бы
        r = 2 ** -0.5
        b = col.rect_points(9, 9, r, r, 10, 2)
        self.assertFalse(col.sat_overlap(a, b))

    def test_circle_poly(self):
        p = col.rect_points(0, 0, 1, 0, 10, 4)
        self.assertTrue(col.circle_poly_overlap(0, 0, 1, p))      # центр внутри
        self.assertTrue(col.circle_poly_overlap(8, 0, 4, p))      # касание ребра
        self.assertFalse(col.circle_poly_overlap(12, 0, 4, p))

    def test_knives_side_by_side(self):
        # два вертикальных ножа: рядом (зазор 5px) — нет, вплотную (5px перекрытие) — да
        a = col.knife_polygons(100, 400, 0, 1)
        far = col.knife_polygons(100 + C.HANDLE_HIT_W + 5, 400, 0, 1)
        near = col.knife_polygons(100 + C.HANDLE_HIT_W - 5, 400, 0, 1)
        self.assertFalse(col.polys_collide(a, far))
        self.assertTrue(col.polys_collide(a, near))

    def test_start_clips_embedded_part(self):
        full = col.knife_polygons(0, 0, 0, 1)
        clipped = col.knife_polygons(0, 0, 0, 1, start=C.STICK_DEPTH)
        self.assertEqual(len(full), 2)
        self.assertEqual(len(clipped), 2)
        ys = [y for p in clipped for _, y in p]
        self.assertAlmostEqual(min(ys), C.STICK_DEPTH, places=3)


if __name__ == "__main__":
    unittest.main()
