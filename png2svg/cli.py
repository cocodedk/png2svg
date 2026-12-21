"""Command-line interface for png2svg."""

from __future__ import annotations

import argparse
import math
import sys
from collections.abc import Sequence
from pathlib import Path

from png2svg.constants import DEFAULT_TOLERANCE
from png2svg.converter import ConversionError, convert_png, outline_png

_JSON = "json"


def _positive_float(value: str) -> float:
    try:
        number = float(value)
    except ValueError as error:
        msg = "must be a number"
        raise argparse.ArgumentTypeError(msg) from error
    if not math.isfinite(number) or number <= 0:
        msg = "must be positive"
        raise argparse.ArgumentTypeError(msg)
    return number


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="png2svg",
        description="Convert PNG pixels into vector-only SVG paths.",
    )
    parser.add_argument("input", type=Path, help="source PNG file")
    parser.add_argument(
        "-o",
        "--output",
        type=str,
        help="output path; use - for stdout (default: INPUT.svg or INPUT.json)",
    )
    parser.add_argument(
        "--scale",
        type=_positive_float,
        default=1.0,
        help="multiply rendered width and height (default: 1)",
    )
    parser.add_argument(
        "--width",
        type=_positive_float,
        help="rendered width; preserves aspect ratio if height is omitted",
    )
    parser.add_argument(
        "--height",
        type=_positive_float,
        help="rendered height; preserves aspect ratio if width is omitted",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="make a lossy, compact web SVG (128px, 16 colors)",
    )
    parser.add_argument(
        "--outline",
        choices=("svg", _JSON),
        help="trace smooth outlines round each flat colour instead of pixel "
        "rows; write them as SVG curves or as JSON point lists",
    )
    parser.add_argument(
        "--tolerance",
        type=_positive_float,
        help="with --outline: how far, in pixels of the PNG, an outline may "
        f"move from the traced edge (default: {DEFAULT_TOLERANCE})",
    )
    parser.add_argument(
        "--white-ground",
        action="store_true",
        help="with --outline: leave white empty, the same as transparency",
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="overwrite an existing output file",
    )
    return parser


def _target(source: Path, output: str | None, suffix: str) -> Path | None:
    if output == "-":
        return None
    if output is None:
        return source.with_suffix(suffix)
    return Path(output)


def _conflict(options: argparse.Namespace) -> str | None:
    sized = options.width is not None or options.height is not None
    if options.scale != 1.0 and sized:
        return "cannot combine --scale with --width or --height"
    if options.outline is None:
        if options.tolerance is not None or options.white_ground:
            return "--tolerance and --white-ground only work with --outline"
        return None
    if options.web:
        return "cannot combine --outline with --web"
    if options.outline == _JSON and (options.scale != 1.0 or sized):
        return "--outline json takes no --scale, --width or --height"
    return None


def _convert(options: argparse.Namespace) -> str:
    if options.outline is None:
        return convert_png(
            options.input,
            scale=options.scale,
            output_width=options.width,
            output_height=options.height,
            web=options.web,
        )
    return outline_png(
        options.input,
        as_json=options.outline == _JSON,
        tolerance=options.tolerance or DEFAULT_TOLERANCE,
        white_ground=options.white_ground,
        scale=options.scale,
        output_width=options.width,
        output_height=options.height,
    )


def _error(message: str) -> int:
    print(f"png2svg: error: {message}", file=sys.stderr)
    return 1


def main(arguments: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process status."""
    options = _parser().parse_args(arguments)
    conflict = _conflict(options)
    if conflict is not None:
        return _error(conflict)

    suffix = ".json" if options.outline == _JSON else ".svg"
    target = _target(options.input, options.output, suffix)

    if target is not None:
        if target.resolve() == options.input.resolve():
            return _error("input and output refer to the same file")
        if target.exists() and not options.force:
            return _error(f"output '{target}' already exists; use --force")

    try:
        converted = _convert(options)
        if target is None:
            sys.stdout.write(converted)
        else:
            target.write_text(converted, encoding="utf-8", newline="\n")
    except ConversionError as error:
        return _error(str(error))
    except OSError as error:
        return _error(f"cannot write output: {error}")
    return 0


def entrypoint() -> None:
    """Run the installed console script."""
    raise SystemExit(main())
