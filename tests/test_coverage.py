from __future__ import annotations

import unittest

from png2svg.coverage import ink_coverage
from tests.helpers import block_pixels

BLACK = (0, 0, 0, 255)
WHITE = (255, 255, 255, 255)
CLEAR = (0, 0, 0, 0)


class InkCoverageTests(unittest.TestCase):
    def test_white_ground_shares_a_grey_edge_pixel_with_the_ink(self) -> None:
        pixels = block_pixels(5, BLACK, WHITE)
        pixels[0] = (191, 191, 191, 255)

        ((color, grid),) = ink_coverage(pixels, 5, 5, white_ground=True)

        self.assertEqual(color, BLACK)
        self.assertAlmostEqual(grid[0][0], 64 / 255)
        self.assertEqual((grid[2][2], grid[0][1]), (1.0, 0.0))

    def test_alpha_is_coverage_on_a_transparent_ground(self) -> None:
        pixels = block_pixels(5, BLACK, CLEAR)
        pixels[0] = (0, 0, 0, 51)

        ((_, grid),) = ink_coverage(pixels, 5, 5)

        self.assertAlmostEqual(grid[0][0], 0.2)

    def test_a_pixel_between_two_flat_colours_is_shared_by_both(self) -> None:
        red = (255, 0, 0, 255)
        row = [WHITE] * 3 + [(255, 51, 51, 255)] + [red] * 3

        inks = dict(ink_coverage(row * 3, 7, 3))

        self.assertEqual(list(inks), [WHITE, red])
        self.assertAlmostEqual(inks[red][1][3], 0.8)
        self.assertAlmostEqual(inks[WHITE][1][3], 0.2)

    def test_one_colour_at_two_alpha_levels_stays_two_colours(self) -> None:
        solid, faint = (10, 20, 30, 255), (10, 20, 30, 128)
        row = [CLEAR, *[solid] * 3, CLEAR, *[faint] * 3, CLEAR]
        pixels = [*[CLEAR] * 9, *row * 3, *[CLEAR] * 9]

        inks = dict(ink_coverage(pixels, 9, 5))

        self.assertEqual(list(inks), [solid, faint])
        self.assertEqual(inks[solid][2], [0, 1, 1, 1, 0, 0, 0, 0, 0])
        self.assertEqual(inks[faint][2], [0, 0, 0, 0, 0, 1, 1, 1, 0])

    def test_a_colour_that_fills_no_area_and_is_no_blend_is_left_out(self) -> None:
        ((color, grid),) = ink_coverage(block_pixels(5, BLACK, WHITE), 5, 5)

        self.assertEqual(color, BLACK)
        self.assertEqual((grid[0][0], grid[2][2]), (0.0, 1.0))

    def test_thin_art_falls_back_to_the_most_common_visible_colour(self) -> None:
        faint = (0, 0, 0, 128)

        ((color, grid),) = ink_coverage([BLACK, BLACK, faint, CLEAR], 2, 2)

        self.assertEqual(color, BLACK)
        self.assertAlmostEqual(grid[1][0], 128 / 255)

    def test_an_image_with_nothing_visible_has_no_colours(self) -> None:
        self.assertEqual(ink_coverage([WHITE, CLEAR], 2, 1, white_ground=True), [])

    def test_rejects_a_pixel_count_that_does_not_match_dimensions(self) -> None:
        with self.assertRaisesRegex(ValueError, "pixel count"):
            ink_coverage([BLACK], 2, 1)


if __name__ == "__main__":
    unittest.main()
