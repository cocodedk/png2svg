from __future__ import annotations

import unittest

from png2svg.contour import signed_area, trace_loops


class TraceLoopsTests(unittest.TestCase):
    def test_one_pixel_is_one_outer_loop_round_its_centre(self) -> None:
        (loop,) = trace_loops([[1.0]])

        self.assertEqual(set(loop), {0.5j, 0.5, 1 + 0.5j, 0.5 + 1j})
        self.assertAlmostEqual(signed_area(loop), 0.5)

    def test_a_hole_runs_the_other_way(self) -> None:
        ring = [[1.0, 1.0, 1.0], [1.0, 0.0, 1.0], [1.0, 1.0, 1.0]]

        areas = sorted(signed_area(loop) for loop in trace_loops(ring))

        self.assertEqual(len(areas), 2)
        self.assertLess(areas[0], 0)
        self.assertGreater(areas[1], 8)

    def test_a_partly_covered_pixel_moves_the_edge_by_its_coverage(self) -> None:
        (loop,) = trace_loops([[1.0, 0.25], [1.0, 0.25]])

        self.assertAlmostEqual(max(point.real for point in loop), 1.25)

    def test_diagonal_pixels_join_only_when_the_cell_is_mostly_covered(self) -> None:
        self.assertEqual(len(trace_loops([[1.0, 0.0], [0.0, 1.0]])), 1)
        self.assertEqual(len(trace_loops([[1.0, 0.0], [0.0, 0.6]])), 2)

    def test_a_speck_at_exactly_half_coverage_has_no_loop(self) -> None:
        self.assertEqual(trace_loops([[0.5]]), [])


if __name__ == "__main__":
    unittest.main()
