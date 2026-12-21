from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from PIL import Image

RGBA = tuple[int, int, int, int]


def save_png(path: Path, size: tuple[int, int], pixels: list[RGBA]) -> None:
    image = Image.new("RGBA", size)
    image.putdata(pixels)
    image.save(path, format="PNG")


def block_pixels(size: int, ink: RGBA, ground: RGBA) -> list[RGBA]:
    """Return a square image: ground all round an inked block one pixel in."""
    inner = range(1, size - 1)
    return [
        ink if x in inner and y in inner else ground
        for y in range(size)
        for x in range(size)
    ]


def ring_pixels(  # noqa: PLR0913
    size: int,
    centre: complex,
    outer: float,
    inner: float,
    *,
    ink: int,
    samples: int = 8,
) -> list[RGBA]:
    """Return an anti-aliased grey ring on opaque white."""
    pixels = []
    for y in range(size):
        for x in range(size):
            inked = 0
            for row in range(samples):
                for column in range(samples):
                    spot = complex(
                        x + (column + 0.5) / samples, y + (row + 0.5) / samples
                    )
                    inked += inner <= abs(spot - centre) < outer
            share = inked / samples**2
            grey = round(255 * (1 - share) + ink * share)
            pixels.append((grey, grey, grey, 255))
    return pixels


def sample(start: complex, segments: Iterable[tuple[complex, ...]]) -> list[complex]:
    """Return points along fitted line and cubic segments."""
    points = []
    for segment in segments:
        handles = (
            (start, *segment) if len(segment) == 3 else (start, start, *segment * 2)
        )
        for step in range(1, 9):
            t = step / 8
            r = 1 - t
            points.append(
                handles[0] * r**3
                + handles[1] * 3 * r * r * t
                + handles[2] * 3 * r * t * t
                + handles[3] * t**3
            )
        start = segment[-1]
    return points
