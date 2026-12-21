"""Render traced outlines as SVG paths and as JSON point lists."""

from __future__ import annotations

import json
from collections.abc import Iterable

from png2svg.constants import COORD_DECIMALS, OPAQUE
from png2svg.model import Contour, OutlineLayer
from png2svg.svg import _fill, _open_tag, _paint

_COMMANDS = {1: "L", 3: "C"}


def _coordinate(value: float) -> str:
    return f"{value:.{COORD_DECIMALS}f}".rstrip("0").rstrip(".")


def _pair(point: complex) -> str:
    return f"{_coordinate(point.real)} {_coordinate(point.imag)}"


def _path(contour: Contour) -> str:
    steps = [f"M{_pair(contour.start)}"]
    steps += [
        _COMMANDS[len(segment)] + " ".join(_pair(point) for point in segment)
        for segment in contour.segments
    ]
    return "".join(steps) + "Z"


def render_outline_svg(  # noqa: PLR0913, PLR0917
    width: int,
    height: int,
    layers: Iterable[OutlineLayer],
    scale: float = 1.0,
    output_width: float | None = None,
    output_height: float | None = None,
) -> str:
    """Render each layer as one path of closed lines and Bézier curves."""
    lines = [_open_tag(width, height, scale, output_width, output_height)]
    for layer in layers:
        contours = [
            contour for shape in layer.shapes for contour in (shape.outer, *shape.holes)
        ]
        path_data = "".join(_path(contour) for contour in contours)
        lines.append(f'  <path {_paint(layer.color)} d="{path_data}"/>')
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _points(contour: Contour) -> list[list[float]]:
    return [
        [round(point.real, COORD_DECIMALS), round(point.imag, COORD_DECIMALS)]
        for point in contour.polygon
    ]


def render_outline_json(width: int, height: int, layers: Iterable[OutlineLayer]) -> str:
    """Render each layer's shapes as closed point lists, in source pixels, y down.

    A shape is one `outer` point list and its `holes`; the last point joins the
    first. Curves are flattened to within the tolerance the outlines were traced at.
    """
    document = {
        "width": width,
        "height": height,
        "layers": [
            {
                "color": _fill(layer.color),
                "opacity": round(layer.color[3] / OPAQUE, 3),
                "shapes": [
                    {
                        "outer": _points(shape.outer),
                        "holes": [_points(hole) for hole in shape.holes],
                    }
                    for shape in layer.shapes
                ],
            }
            for layer in layers
        ],
    }
    return json.dumps(document, separators=(",", ":")) + "\n"
