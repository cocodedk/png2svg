"""Turn pixels into one coverage grid per flat colour."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from itertools import combinations

from png2svg.constants import BLEND_SLACK, MISS_DECIMALS, OPAQUE, WHITE
from png2svg.model import RGBA

Vector = tuple[float, float, float, float]
Grid = list[list[float]]

_EMPTY: Vector = (0.0, 0.0, 0.0, 0.0)


def _vector(color: RGBA) -> Vector:
    """Return the colour with alpha multiplied in, so transparent is the origin."""
    red, green, blue, alpha = color
    weight = alpha / OPAQUE
    return (red * weight, green * weight, blue * weight, alpha)


def _inks(values: tuple[RGBA, ...], width: int, grounds: list[Vector]) -> list[RGBA]:
    """Return colours that fill an area, or else the most common visible one."""
    visible = Counter(color for color in values if _vector(color) not in grounds)
    last_row = len(values) - width
    solid = [
        color
        for index, color in enumerate(values)
        if width <= index < last_row
        and 0 < index % width < width - 1
        and color
        == values[index - 1]
        == values[index + 1]
        == values[index - width]
        == values[index + width]
    ]
    inks = list(dict.fromkeys(color for color in solid if color in visible))
    return inks or [color for color, _ in visible.most_common(1)]


def _mix(vector: Vector, palette: list[Vector]) -> tuple[tuple[int, float], ...]:
    """Return the two palette entries the colour lies between, with their shares.

    A colour that is no blend of two entries gets no share of any. Of pairs
    that fit equally well, the two that lie closest together win.
    """
    best = (float("inf"), 0.0, 0, 0, 0.0)
    for (first, start), (second, end) in combinations(enumerate(palette), 2):
        span = [b - a for a, b in zip(start, end, strict=True)]
        offset = [v - a for a, v in zip(start, vector, strict=True)]
        share = sum(o * s for o, s in zip(offset, span, strict=True))
        length = sum(s * s for s in span)
        share = min(1.0, max(0.0, share / length))
        miss = sum((o - share * s) ** 2 for o, s in zip(offset, span, strict=True))
        best = min(best, (round(miss, MISS_DECIMALS), length, first, second, share))
    miss, _, first, second, share = best
    if miss > BLEND_SLACK**2:
        return ()
    return ((first, 1.0 - share), (second, share))


def ink_coverage(
    pixels: Iterable[RGBA],
    width: int,
    height: int,
    *,
    white_ground: bool = False,
) -> list[tuple[RGBA, Grid]]:
    """Return each flat colour with how much of every pixel it covers, 0 to 1.

    Transparent pixels are empty ground, and white ones too with `white_ground`.
    A pixel between two flat colours, as on an anti-aliased edge, is shared.
    A colour that fills no area and is no such blend is left out.
    """
    values = tuple(pixels)
    if width <= 0 or height <= 0 or len(values) != width * height:
        msg = "pixel count does not match image dimensions"
        raise ValueError(msg)

    grounds = [_EMPTY, _vector(WHITE)] if white_ground else [_EMPTY]
    inks = _inks(values, width, grounds)
    palette = grounds + [_vector(ink) for ink in inks]
    mixes = {color: _mix(_vector(color), palette) for color in set(values)}
    grids: list[Grid] = [[[0.0] * width for _ in range(height)] for _ in inks]
    for index, color in enumerate(values):
        for entry, share in mixes[color]:
            if entry >= len(grounds):
                grids[entry - len(grounds)][index // width][index % width] = share
    return list(zip(inks, grids, strict=True))
