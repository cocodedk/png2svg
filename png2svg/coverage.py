"""Turn pixels into one coverage grid per flat colour."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from itertools import combinations

from png2svg.constants import (
    BLEND_SLACK,
    MISS_DECIMALS,
    NEAR_PIXELS,
    OPAQUE,
    WHITE,
)
from png2svg.model import RGBA

Vector = tuple[float, float, float, float]
Grid = list[list[float]]
Mix = tuple[tuple[int, float], ...]

_EMPTY: Vector = (0.0, 0.0, 0.0, 0.0)
_NONE = -1
_ALONE: frozenset[int] = frozenset()


def _vector(color: RGBA) -> Vector:
    """Return the colour with alpha multiplied in, so transparent is the origin."""
    red, green, blue, alpha = color
    weight = alpha / OPAQUE
    return (red * weight, green * weight, blue * weight, alpha)


def _flat(values: tuple[RGBA, ...], width: int) -> list[int]:
    """Return where a pixel has its own colour on all four sides."""
    last_row = len(values) - width
    return [
        index
        for index, color in enumerate(values)
        if width <= index < last_row
        and 0 < index % width < width - 1
        and color
        == values[index - 1]
        == values[index + 1]
        == values[index - width]
        == values[index + width]
    ]


def _inks(
    values: tuple[RGBA, ...], flat: list[int], grounds: list[Vector]
) -> list[RGBA]:
    """Return colours that fill an area, or else the most common visible one."""
    visible = Counter(color for color in values if _vector(color) not in grounds)
    filling = dict.fromkeys(values[index] for index in flat)
    inks = [color for color in filling if color in visible]
    return inks or [color for color, _ in visible.most_common(1)]


def _near(index: int, width: int, entry_at: list[int]) -> frozenset[int]:
    """Return the palette entries with a flat pixel close to this one."""
    row, column = divmod(index, width)
    reach = range(-NEAR_PIXELS, NEAR_PIXELS + 1)
    return frozenset(
        entry_at[(row + down) * width + column + right]
        for down in reach
        for right in reach
        if 0 <= row + down < len(entry_at) // width and 0 <= column + right < width
    ) - {_NONE}


def _mix(vector: Vector, palette: Iterable[tuple[int, Vector]]) -> Mix:
    """Return the two palette entries the colour lies between, with their shares.

    A colour that is no blend of two entries gets no share of any. Of pairs
    that fit equally well, the two that lie closest together win.
    """
    best = (float("inf"), 0.0, 0, 0, 0.0)
    for (first, start), (second, end) in combinations(palette, 2):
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
    It is matched against the flat colours close to it, so that a grey between
    white and black is not taken for their edge, and against all of them when
    fewer than two are close or none fits.
    A colour that fills no area and is no such blend is left out.
    """
    values = tuple(pixels)
    if width <= 0 or height <= 0 or len(values) != width * height:
        msg = "pixel count does not match image dimensions"
        raise ValueError(msg)

    grounds = [_EMPTY, _vector(WHITE)] if white_ground else [_EMPTY]
    flat = _flat(values, width)
    inks = _inks(values, flat, grounds)
    palette = grounds + [_vector(ink) for ink in inks]
    entry_at = [_NONE] * len(values)
    entry_of: dict[RGBA, int] = {}
    for index in flat:
        color = values[index]
        if color not in entry_of:
            entry_of[color] = palette.index(_vector(color))
        entry_at[index] = entry_of[color]
    mixes: dict[tuple[RGBA, frozenset[int]], Mix] = {}
    grids: list[Grid] = [[[0.0] * width for _ in range(height)] for _ in inks]
    for index, color in enumerate(values):
        near = _near(index, width, entry_at) if entry_at[index] == _NONE else _ALONE
        if (color, near) not in mixes:
            close = [(entry, palette[entry]) for entry in sorted(near)]
            mixes[color, near] = _mix(_vector(color), close) or _mix(
                _vector(color), enumerate(palette)
            )
        for entry, share in mixes[color, near]:
            if entry >= len(grounds):
                grids[entry - len(grounds)][index // width][index % width] = share
    return list(zip(inks, grids, strict=True))
