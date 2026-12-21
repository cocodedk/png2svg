"""Named values shared across the package."""

from __future__ import annotations

OPAQUE = 255
WHITE = (255, 255, 255, 255)

# A colour further than this (in 0-255 levels) from every blend of two flat
# colours belongs to none of them and is left out.
BLEND_SLACK = 32.0
# Two blends whose misses agree to this many decimals fit equally well.
MISS_DECIMALS = 6
# An edge pixel is matched against the flat colours within this many pixels.
NEAR_PIXELS = 2
# Coverage at which a pixel counts as inside an outline.
ISO_LEVEL = 0.5
# Largest distance, in source pixels, between a fitted outline and the traced edge.
DEFAULT_TOLERANCE = 0.1
# A turn sharper than this stays a corner instead of being smoothed.
CORNER_ANGLE_DEGREES = 40.0
# Rounds of re-timing the points before a curve that misses is split.
REPARAM_ROUNDS = 4
# A curve that misses by more than this many tolerances is split at once.
REPARAM_LIMIT = 4.0
# Points closer than this are one point.
MIN_POINT_SPACING = 1e-9
# Decimals kept in outline coordinates.
COORD_DECIMALS = 2
