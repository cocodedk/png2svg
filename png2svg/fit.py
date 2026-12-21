"""Fit a traced loop with a polygon and with lines and cubic Bézier curves."""

from __future__ import annotations

import cmath
import math
from collections.abc import Sequence
from itertools import pairwise

from png2svg.constants import (
    CORNER_ANGLE_DEGREES,
    MIN_POINT_SPACING,
    REPARAM_LIMIT,
    REPARAM_ROUNDS,
)

# One point is a line to it; three are a cubic's two handles and its end.
Segment = tuple[complex, ...]
Cubic = tuple[complex, complex, complex, complex]


def _dot(a: complex, b: complex) -> float:
    return a.real * b.real + a.imag * b.imag


def _unit(vector: complex) -> complex:
    return vector / abs(vector) if vector else vector


def _distance(point: complex, start: complex, end: complex) -> float:
    span = end - start
    if not span:
        return abs(point - start)
    along = min(1.0, max(0.0, _dot(point - start, span) / _dot(span, span)))
    return abs(point - start - along * span)


def simplify(points: Sequence[complex], tolerance: float) -> list[int]:
    """Return the indices of a closed polygon within `tolerance` of the loop."""
    count = len(points)
    far = max(range(count), key=lambda index: abs(points[index] - points[0]))
    kept = {0, far}
    spans = [(0, far), (far, count)]
    while spans:
        first, last = spans.pop()
        if last - first < 2:
            continue
        start, end = points[first], points[last % count]
        worst = max(
            range(first + 1, last),
            key=lambda index: _distance(points[index], start, end),
        )
        if _distance(points[worst], start, end) > tolerance:
            kept.add(worst)
            spans += [(first, worst), (worst, last)]
    return sorted(kept)


def _is_corner(polygon: Sequence[complex], position: int) -> bool:
    arriving = polygon[position] - polygon[position - 1]
    leaving = polygon[(position + 1) % len(polygon)] - polygon[position]
    turn = abs(cmath.phase(leaving / arriving))
    return turn > math.radians(CORNER_ANGLE_DEGREES)


def _point(curve: Cubic, time: float) -> complex:
    rest = 1.0 - time
    return (
        curve[0] * rest**3
        + curve[1] * (3 * rest * rest * time)
        + curve[2] * (3 * rest * time * time)
        + curve[3] * time**3
    )


def _cubic(
    run: Sequence[complex], times: Sequence[float], leave: complex, arrive: complex
) -> Cubic:
    """Return the least-squares cubic through `run` with the given end directions."""
    first, last = run[0], run[-1]
    c00 = c01 = c11 = x0 = x1 = 0.0
    for point, time in zip(run, times, strict=True):
        rest = 1.0 - time
        a0 = leave * (3 * rest * rest * time)
        a1 = arrive * (3 * rest * time * time)
        ends = first * (rest * rest * (rest + 3 * time))
        ends += last * (time * time * (time + 3 * rest))
        c00 += _dot(a0, a0)
        c01 += _dot(a0, a1)
        c11 += _dot(a1, a1)
        x0 += _dot(a0, point - ends)
        x1 += _dot(a1, point - ends)
    chord = abs(last - first)
    reach0 = reach1 = chord / 3
    det = c00 * c11 - c01 * c01
    if abs(det) > MIN_POINT_SPACING:
        solved0 = (x0 * c11 - x1 * c01) / det
        solved1 = (c00 * x1 - c01 * x0) / det
        if min(solved0, solved1) > MIN_POINT_SPACING * chord:
            reach0, reach1 = solved0, solved1
    return (first, first + leave * reach0, last + arrive * reach1, last)


def _retime(curve: Cubic, point: complex, time: float) -> float:
    """Move `time` towards the spot on the curve nearest `point` (one Newton step)."""
    p0, p1, p2, p3 = curve
    rest = 1.0 - time
    miss = _point(curve, time) - point
    speed = 3 * ((p1 - p0) * rest * rest + 2 * (p2 - p1) * rest * time)
    speed += 3 * (p3 - p2) * time * time
    bend = 6 * ((p2 - 2 * p1 + p0) * rest + (p3 - 2 * p2 + p1) * time)
    slope = _dot(speed, speed) + _dot(miss, bend)
    if not slope:
        return time
    return min(1.0, max(0.0, time - _dot(miss, speed) / slope))


def _miss(
    curve: Cubic, run: Sequence[complex], times: Sequence[float], index: int
) -> float:
    """Return how far the curve is from the run at a point and halfway before it."""
    halfway = _point(curve, (times[index - 1] + times[index]) / 2)
    return max(
        abs(_point(curve, times[index]) - run[index]),
        _distance(halfway, run[index - 1], run[index]),
    )


def _fit(
    run: Sequence[complex], leave: complex, arrive: complex, tolerance: float
) -> list[Segment]:
    """Fit an open run of points; `leave` and `arrive` point into the run."""
    first, last = run[0], run[-1]
    if max(_distance(point, first, last) for point in run) <= tolerance:
        return [(last,)]
    lengths = [0.0]
    for before, after in pairwise(run):
        lengths.append(lengths[-1] + abs(after - before))
    times = [length / lengths[-1] for length in lengths]
    later = range(1, len(run))
    for _ in range(REPARAM_ROUNDS + 1):
        curve = _cubic(run, times, leave, arrive)
        misses = [_miss(curve, run, times, index) for index in later]
        if max(misses) <= tolerance:
            return [curve[1:]]
        if max(misses) > tolerance * REPARAM_LIMIT:
            break
        times = [_retime(curve, p, t) for p, t in zip(run, times, strict=True)]
    split = min(1 + misses.index(max(misses)), len(run) - 2)
    through = _unit(run[split - 1] - run[split + 1])
    return _fit(run[: split + 1], leave, through, tolerance) + _fit(
        run[split:], -through, arrive, tolerance
    )


def fit_loop(
    points: Sequence[complex], tolerance: float
) -> tuple[list[complex], complex, list[Segment]]:
    """Return the loop as a polygon, and as a start point with fitted segments.

    Both stay within `tolerance` of the loop's points. Sharp turns stay corners.
    """
    kept = simplify(points, tolerance)
    polygon = [points[index] for index in kept]
    corners = [
        index for position, index in enumerate(kept) if _is_corner(polygon, position)
    ]
    count = len(points)
    splits = corners or [0]
    segments: list[Segment] = []
    for position, first in enumerate(splits):
        span = (splits[(position + 1) % len(splits)] - first) % count or count
        run = [points[(first + step) % count] for step in range(span + 1)]
        if corners:
            leave, arrive = _unit(run[1] - run[0]), _unit(run[-2] - run[-1])
        else:
            leave = _unit(points[1] - points[-1])
            arrive = -leave
        segments += _fit(run, leave, arrive, tolerance)
    return polygon, points[splits[0]], segments
