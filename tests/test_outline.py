from __future__ import annotations

import math
import unittest

from png2svg.contour import signed_area
from png2svg.outline import _owner, trace_outlines
from tests.helpers import block_pixels, ring_pixels, sample

CENTRE = complex(20.3, 19.6)
OUTER = 15.0
INNER = 7.0
HALF_A_PIXEL = 0.5


class TraceOutlinesTests(unittest.TestCase):
    def test_an_anti_aliased_ring_is_one_shape_with_one_hole(self) -> None:
        pixels = ring_pixels(40, CENTRE, OUTER, INNER, ink=20)

        (layer,) = trace_outlines(pixels, 40, 40, white_ground=True)
        (shape,) = layer.shapes
        (hole,) = shape.holes

        self.assertEqual(layer.color, (20, 20, 20, 255))
        self.assertGreater(signed_area(shape.outer.polygon), 0)
        self.assertLess(signed_area(hole.polygon), 0)
        for contour, radius in ((shape.outer, OUTER), (hole, INNER)):
            points = [*contour.polygon, *sample(contour.start, contour.segments)]
            worst = max(abs(abs(point - CENTRE) - radius) for point in points)
            self.assertLess(worst, HALF_A_PIXEL / 2)
            self.assertLessEqual(len(contour.segments), 12)

    def test_a_grey_between_white_and_black_is_not_taken_for_their_edge(self) -> None:
        black = ring_pixels(24, 12 + 12j, 8.0, 0.0, ink=0)
        grey = ring_pixels(24, 12 + 12j, 8.0, 0.0, ink=128)

        for left, right in ((black, grey), (grey, black)):
            rows = zip(*[iter(left)] * 24, *[iter(right)] * 24, strict=True)
            pixels = [pixel for row in rows for pixel in row]
            layers = trace_outlines(pixels, 48, 24, white_ground=True)

            self.assertEqual(len(layers), 2)
            for layer in layers:
                (shape,) = layer.shapes
                area = signed_area(shape.outer.polygon)
                self.assertAlmostEqual((area / math.pi) ** 0.5, 8.0, delta=0.1)

    def test_hard_pixel_corners_stay_within_half_a_pixel(self) -> None:
        (layer,) = trace_outlines(block_pixels(5, (0, 0, 0, 255), (0, 0, 0, 0)), 5, 5)
        (shape,) = layer.shapes

        corners = [complex(x, y) for x in (1, 4) for y in (1, 4)]
        outline = sample(shape.outer.start, shape.outer.segments)
        for corner in corners:
            nearest = min(abs(point - corner) for point in outline)
            self.assertLess(nearest, HALF_A_PIXEL)
        self.assertEqual(shape.holes, ())

    def test_a_speck_thinner_than_the_tolerance_is_dropped(self) -> None:
        pixels = block_pixels(7, (0, 0, 0, 255), (0, 0, 0, 0))
        pixels[0] = (0, 0, 0, 140)

        (layer,) = trace_outlines(pixels, 7, 7)

        self.assertEqual(len(layer.shapes), 1)

    def test_a_hole_outside_every_outer_loop_has_no_owner(self) -> None:
        square = [0j, 1 + 0j, 1 + 1j, 1j]

        self.assertIsNone(_owner([5 + 5j], [square]))
        self.assertEqual(_owner([0.5 + 0.5j], [square]), 0)

    def test_rejects_a_tolerance_that_is_not_positive(self) -> None:
        for tolerance in (0, float("nan")):
            with self.assertRaisesRegex(ValueError, "tolerance"):
                trace_outlines([(0, 0, 0, 255)], 1, 1, tolerance=tolerance)


if __name__ == "__main__":
    unittest.main()
