#!/usr/bin/env python3
"""Regression controls for intersections invisible to the former vertex-distance gate."""
import unittest

from shapely.geometry import Point, Polygon, box

from check_variant_silk import keepouts, plotted_widths


class SilkGeometryTests(unittest.TestCase):
    def test_intersection_when_vertices_remain_clear(self):
        outer = box(-10, -10, 10, 10)
        opening = Point(0, 0).buffer(0.5)
        clear = Point(-8, -8).buffer(0.5)
        for ink in (box(-3.3, -3.3, 3.3, 3.3), box(-3.3, -0.035, 3.3, 0.035)):
            self.assertTrue(all(Point(x, y).distance(opening) > 0.29 for x, y in ink.exterior.coords))
            for name in ("pads", "mask openings", "non-tented drills", "functional silk", "routed windows"):
                with self.subTest(ink=ink.wkt, keepout=name):
                    board = Polygon(outer.exterior, [opening.exterior]) if name == "routed windows" else outer
                    distances, bad = keepouts(
                        ink, board, opening if name == "mask openings" else clear,
                        opening if name == "pads" else clear, opening if name == "non-tented drills" else clear,
                        opening if name == "functional silk" else clear)
                    self.assertEqual(distances[name], 0)
                    self.assertTrue(any(message.startswith(name) for message in bad), bad)

    def test_containment_rejects_art_beyond_the_outer_profile(self):
        obstacle = Point(0, 0).buffer(0.5)
        distances, bad = keepouts(box(3, -1, 4, 1), box(-2, -2, 2, 2),
                                  obstacle, obstacle, obstacle, obstacle)
        self.assertIn("ink outside board or in routed window", bad)
        self.assertEqual(distances["outer edge"], 0)

    def test_local_width_rejects_sliver_attached_to_large_area(self):
        board = box(-5, -5, 50, 50)
        broad = box(0, 0, 20, 20)
        ink = broad.union(box(20, 10, 21, 10.1))
        clean = plotted_widths(broad, board)
        self.assertEqual(clean["ink"]["extended_subminimum"], 0)
        self.assertEqual(plotted_widths(ink, board)["ink"]["extended_subminimum"], 1)


if __name__ == "__main__":
    unittest.main()
