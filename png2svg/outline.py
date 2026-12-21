"""Trace a raster into smooth closed outlines, grouped by colour."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from png2svg.constants import DEFAULT_TOLERANCE
from png2svg.contour import signed_area, trace_loops
from png2svg.coverage import ink_coverage
from png2svg.fit import fit_loop
from png2svg.model import RGBA, Contour, OutlineLayer, Shape

_MIN_POLYGON = 3


def _contains(loop: Sequence[complex], point: complex) -> bool:
    inside = False
    for a, b in zip(loop, [*loop[1:], loop[0]], strict=True):
        if (a.imag > point.imag) != (b.imag > point.imag):
            crossing = a.real + (point.imag - a.imag) * (b - a).real / (b - a).imag
            inside ^= point.real < crossing
    return inside


def _owner(hole: Sequence[complex], outers: Sequence[Sequence[complex]]) -> int | None:
    """Return the index of the smallest outer loop around the hole."""
    around = [index for index, outer in enumerate(outers) if _contains(outer, hole[0])]
    return min(around, key=lambda index: signed_area(outers[index]), default=None)


def _contour(loop: Sequence[complex], tolerance: float) -> Contour | None:
    polygon, start, segments = fit_loop(loop, tolerance)
    if len(polygon) < _MIN_POLYGON:
        return None
    return Contour(tuple(polygon), start, tuple(segments))


def _shapes(loops: Sequence[Sequence[complex]], tolerance: float) -> tuple[Shape, ...]:
    outers = [loop for loop in loops if signed_area(loop) > 0]
    holes: list[list[Contour]] = [[] for _ in outers]
    for loop in loops:
        if signed_area(loop) < 0:
            owner = _owner(loop, outers)
            hole = _contour(loop, tolerance)
            if owner is not None and hole is not None:
                holes[owner].append(hole)
    shapes = []
    for outer, cut in zip(outers, holes, strict=True):
        contour = _contour(outer, tolerance)
        if contour is not None:
            shapes.append(Shape(contour, tuple(cut)))
    return tuple(shapes)


def trace_outlines(
    pixels: Iterable[RGBA],
    width: int,
    height: int,
    *,
    tolerance: float = DEFAULT_TOLERANCE,
    white_ground: bool = False,
) -> list[OutlineLayer]:
    """Return one layer of closed shapes per flat colour.

    Anti-aliased edges are placed from their coverage. Every outline stays
    within `tolerance` source pixels of the traced edge.
    """
    if not tolerance > 0:  # also refuses NaN
        msg = "tolerance must be positive"
        raise ValueError(msg)
    coverage = ink_coverage(pixels, width, height, white_ground=white_ground)
    return [
        OutlineLayer(color, _shapes(trace_loops(grid), tolerance))
        for color, grid in coverage
    ]
