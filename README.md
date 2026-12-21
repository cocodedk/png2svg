# png2svg

## Website

- [English](https://png2svg.cocode.dk/)
- [فارسی (Persian)](https://png2svg.cocode.dk/fa/)


`png2svg` converts every visible PNG pixel into SVG path geometry. It groups
adjacent pixels by RGBA color and splits oversized paths for viewer
compatibility, so the result contains no embedded raster image or base64 data.

This is lossless pixel tracing, which is especially useful for icons, sprites,
and pixel art. It deliberately preserves hard pixel edges.

For a logo, a wordmark or an icon with a few flat colours, `--outline` traces
smooth outlines made of straight lines and Bézier curves instead; see
[Smooth outlines](#smooth-outlines). Photographs and gradients are not turned
into smooth curves.

## Install

Python 3.10 or newer is required. Install the latest release:

```console
python -m pip install https://github.com/cocodedk/png2svg/releases/latest/download/png2svg-cli.tar.gz
```

From a clone of this repository, `python -m pip install .` installs the
development source, which reports version 0.1.0 whatever the latest release is.

For an isolated development environment:

```console
uv sync
```

## Use

Write beside the source as `icon.svg`:

```console
png2svg icon.png
```

Choose a destination and rendered scale:

```console
png2svg icon.png --output artwork.svg --scale 4
```

Set one dimension while preserving the source aspect ratio:

    png2svg icon.png --width 800
    png2svg icon.png --height 600

Set both dimensions for an exact output size:

    png2svg icon.png --width 800 --height 600

For a compact website asset, use the lossy web preset:

    png2svg large-logo.png --web --output logo.svg
    png2svg large-logo.png --web --width 256 --output logo.svg

Web mode traces at no more than 128 pixels on the longest side and reduces the
image to 16 RGB colors and four alpha levels. It remains vector-only and works
with `--width` or `--height`. Omit `--web` when exact pixel fidelity matters
more than file size.

Stream SVG to another command:

```console
png2svg icon.png --output -
```

Existing files are protected by default. Pass `--force` to replace an existing
SVG. The input PNG itself is never overwritten, even with `--force`.

## Smooth outlines

By default, `png2svg` draws one small rectangle for every row of pixels. For a
logo, a wordmark or an icon with a few flat colours, you can ask for smooth
outlines instead: closed shapes made of straight lines and Bézier curves, which
stay sharp at any size and make a much smaller file.

```console
png2svg logo.png --outline svg
```

This writes `logo.svg`. Soft (anti-aliased) edges are followed more finely than
one pixel, and letters such as "o" keep their holes.

If the logo sits on a solid white background, add `--white-ground` so that white
is left empty, the same as transparency:

```console
png2svg logo.png --outline svg --white-ground
```

To build the shapes in your own code, ask for JSON. This writes `logo.json`:

```console
png2svg logo.png --outline json --white-ground
```

```json
{"width": 719, "height": 117, "layers": [
  {"color": "#1a2b3c", "opacity": 1.0, "shapes": [
    {"outer": [[12.5, 8.0], [40.25, 8.0], [26.4, 52.75]],
     "holes": [[[22.0, 20.0], [26.0, 30.5], [30.0, 20.0]]]}
  ]}
]}
```

Each shape is one `outer` list of points and the `holes` cut out of it. Points
are `[x, y]` in pixels of the PNG, with `y` pointing down, and the last point
joins the first. In three.js, for example, each `outer` list becomes a
`THREE.Shape` and each hole a `THREE.Path`, with no SVG parser needed. JSON is
always in pixels of the PNG, so it does not take `--scale`, `--width` or
`--height`.

`--tolerance` sets how far, in pixels of the PNG, an outline may move away from
the traced edge. The default is `0.1`, which keeps the outline within half a
pixel of the edge in the image. Coordinates are written to a hundredth of a
pixel, so a value below `0.01` does not make the outline more exact. A larger
value gives a smaller file:

```console
png2svg logo.png --outline svg --tolerance 0.3
```

What to expect:

- In one test, a 719 × 117 wordmark with soft edges became a 7.8 KB SVG file
  and an 11.8 KB JSON file.
- A colour is traced when it fills an area, or when it is a mix of two such
  colours, as on a soft edge. A colour that appears only in hairlines one or
  two pixels wide is left out.
- Photos and gradients are not suited to outlines; use the default mode for them.
- `--outline` cannot be combined with `--web`.

## Develop

```console
python -m unittest discover -v
lintp . --strict --codes
```
