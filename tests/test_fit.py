from __future__ import annotations

import cmath
import math
import unittest

from png2svg.fit import _fit, _retime, fit_loop, simplify
from tests.helpers import sample

TOLERANCE = 0.05


class FitLoopTests(unittest.TestCase):
    def test_a_square_becomes_four_corners_joined_by_lines(self) -> None:
        side = [complex(step / 4, 0) for step in range(40)]
        square = [
            point * 1j**turn + 10 * sum(1j**k for k in range(turn))
            for turn in range(4)
            for point in side
        ]

        polygon, start, segments = fit_loop(square, TOLERANCE)

        self.assertEqual(
            sorted(polygon, key=cmath.phase),
            sorted([0j, 10 + 0j, 10 + 10j, 10j], key=cmath.phase),
        )
        self.assertEqual(start, 0j)
        self.assertEqual([len(segment) for segment in segments], [1, 1, 1, 1])

    def test_a_circle_becomes_a_few_curves_within_tolerance(self) -> None:
        circle = [cmath.rect(20, math.tau * step / 200) for step in range(200)]

        polygon, start, segments = fit_loop(circle, TOLERANCE)

        self.assertEqual({len(segment) for segment in segments}, {3})
        self.assertLessEqual(len(segments), 8)
        self.assertEqual(segments[-1][-1], start)
        for point in [*polygon, *sample(start, segments)]:
            self.assertLess(abs(abs(point) - 20), TOLERANCE * 1.5)

    def test_a_looser_tolerance_keeps_fewer_points(self) -> None:
        circle = [cmath.rect(20, math.tau * step / 200) for step in range(200)]

        self.assertLess(len(simplify(circle, 0.5)), len(simplify(circle, 0.05)))

    def test_three_nearly_straight_points_get_no_curve_that_bulges(self) -> None:
        run = [70.5 + 40.733j, 70.796 + 41.5j, 71.123 + 42.5j]

        segments = _fit(run, 0.308 + 0.951j, -0.307 - 0.952j, 0.02)

        reach = abs(run[-1] - run[0])
        for point in sample(run[0], segments):
            self.assertLessEqual(abs(point - run[0]), reach)

    def test_a_curve_shrunk_to_a_point_leaves_the_timing_alone(self) -> None:
        self.assertEqual(_retime((0j, 0j, 0j, 0j), 1 + 1j, 0.3), 0.3)


if __name__ == "__main__":
    unittest.main()
