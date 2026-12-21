from __future__ import annotations

import json
import unittest

from png2svg.model import Contour, OutlineLayer, Shape
from png2svg.outline_render import render_outline_json, render_outline_svg

TRIANGLE = Contour(
    polygon=(0j, 4 + 0j, 4j),
    start=0j,
    segments=((4 + 0j,), (4 + 2j, 2 + 4j, 4j), (0j,)),
)
NOTCH = Contour(polygon=(1 + 1j, 1 + 2j, 2 + 1j), start=1 + 1j, segments=((1 + 2j,),))
LAYERS = [OutlineLayer((255, 0, 0, 128), (Shape(TRIANGLE, (NOTCH,)),))]


class RenderOutlineTests(unittest.TestCase):
    def test_svg_draws_lines_and_curves_in_one_smooth_path(self) -> None:
        result = render_outline_svg(8, 6, LAYERS, scale=2)

        self.assertIn('width="16" height="12" viewBox="0 0 8 6">', result)
        self.assertIn(
            '<path fill="#ff0000" fill-opacity="0.502" '
            'd="M0 0L4 0C4 2 2 4 0 4L0 0ZM1 1L1 2Z"/>',
            result,
        )
        self.assertNotIn("crispEdges", result)

    def test_json_lists_each_shape_with_its_holes(self) -> None:
        result = json.loads(render_outline_json(8, 6, LAYERS))

        self.assertEqual(
            result,
            {
                "width": 8,
                "height": 6,
                "layers": [
                    {
                        "color": "#ff0000",
                        "opacity": 0.502,
                        "shapes": [
                            {
                                "outer": [[0, 0], [4, 0], [0, 4]],
                                "holes": [[[1, 1], [1, 2], [2, 1]]],
                            }
                        ],
                    }
                ],
            },
        )


if __name__ == "__main__":
    unittest.main()
