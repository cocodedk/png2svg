"""Shared immutable types for traced images."""

from __future__ import annotations

from dataclasses import dataclass

RGBA = tuple[int, int, int, int]


@dataclass(frozen=True, slots=True)
class Run:
    """A horizontal run of pixels."""

    x: int
    y: int
    length: int


@dataclass(frozen=True, slots=True)
class Layer:
    """All visible runs sharing one RGBA color."""

    color: RGBA
    runs: tuple[Run, ...]


@dataclass(frozen=True, slots=True)
class Contour:
    """A closed outline: a polygon, and a start point with fitted segments.

    A segment of one point is a line to it; one of three points is a cubic
    Bézier curve's two handles and its end. Points are complex: x + y·j.
    """

    polygon: tuple[complex, ...]
    start: complex
    segments: tuple[tuple[complex, ...], ...]


@dataclass(frozen=True, slots=True)
class Shape:
    """One outer contour and the holes cut out of it."""

    outer: Contour
    holes: tuple[Contour, ...]


@dataclass(frozen=True, slots=True)
class OutlineLayer:
    """All shapes sharing one RGBA color."""

    color: RGBA
    shapes: tuple[Shape, ...]
