"""Trace the closed loops around the covered areas of a grid."""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from png2svg.constants import ISO_LEVEL, MIN_POINT_SPACING

Cell = tuple[int, int]
Edge = tuple[Cell, Cell]

# The grid gets one empty cell all round, and a pixel's value sits at its centre.
_PAD_TO_CENTRE = complex(0.5, 0.5)


def signed_area(points: Sequence[complex]) -> float:
    """Return the loop's area: positive for an outer loop, negative for a hole."""
    following = [*points[1:], points[0]]
    return (
        sum((a.conjugate() * b).imag for a, b in zip(points, following, strict=True))
        / 2
    )


def _link_cell(
    field: Sequence[Sequence[float]],
    x: int,
    y: int,
    points: dict[Edge, complex],
    links: dict[Edge, Edge],
) -> None:
    """Join the points where the edge of the covered area crosses one cell."""
    corners = ((x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1))
    values = [field[row][column] for column, row in corners]
    inside = [value >= ISO_LEVEL for value in values]
    if all(inside) or not any(inside):
        return
    crossings: list[tuple[bool, Edge]] = []
    for here in range(4):
        there = (here + 1) % 4
        if inside[here] == inside[there]:
            continue
        edge = (min(corners[here], corners[there]), max(corners[here], corners[there]))
        ink, bare = (here, there) if inside[here] else (there, here)
        # The inked length between the two pixel centres, as a box filter leaves it.
        reach = values[ink] + values[bare] - ISO_LEVEL
        start, end = complex(*corners[ink]), complex(*corners[bare])
        points[edge] = start + reach * (end - start) - _PAD_TO_CENTRE
        crossings.append((inside[here], edge))
    # Four crossings: the cell's mean decides whether its two inked corners join.
    step = 1 if sum(values) / 4 >= ISO_LEVEL else -1
    for position, (leaves_ink, edge) in enumerate(crossings):
        if leaves_ink:
            links[edge] = crossings[(position + step) % len(crossings)][1]


def _follow(
    points: dict[Edge, complex], links: dict[Edge, Edge]
) -> Iterator[list[complex]]:
    while links:
        start = edge = next(iter(links))
        loop: list[complex] = []
        while True:
            point = points[edge]
            if not loop or abs(point - loop[-1]) > MIN_POINT_SPACING:
                loop.append(point)
            edge = links.pop(edge)
            if edge == start:
                break
        if abs(loop[0] - loop[-1]) <= MIN_POINT_SPACING:
            loop.pop()
        yield loop


def trace_loops(grid: Sequence[Sequence[float]]) -> list[list[complex]]:
    """Return the closed loops where coverage crosses half, in pixel units.

    Outer loops and holes run in opposite directions; `signed_area` tells which.
    """
    width = len(grid[0])
    blank = [0.0] * (width + 2)
    field = [blank, *([0.0, *row, 0.0] for row in grid), blank]
    points: dict[Edge, complex] = {}
    links: dict[Edge, Edge] = {}
    for y in range(len(field) - 1):
        for x in range(width + 1):
            _link_cell(field, x, y, points, links)
    return [loop for loop in _follow(points, links) if len(loop) > 2]
