from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from png2svg.cli import main
from tests.helpers import block_pixels, save_png


class OutlineCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary_directory.name)
        self.source = self.directory / "icon.png"
        save_png(self.source, (1, 1), [(12, 34, 56, 255)])

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def run_cli(self, *arguments: str) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = main(list(arguments))
        return status, stdout.getvalue(), stderr.getvalue()

    def save_block(self) -> None:
        ink, ground = (0, 0, 0, 255), (255, 255, 255, 255)
        save_png(self.source, (5, 5), block_pixels(5, ink, ground))

    def test_outline_svg_traces_curves_and_treats_white_as_empty(self) -> None:
        self.save_block()

        status, stdout, _ = self.run_cli(
            str(self.source), "--outline", "svg", "--white-ground", "-o", "-"
        )

        self.assertEqual(status, 0)
        self.assertEqual(stdout.count("<path "), 1)
        self.assertIn('fill="#000000" d="M', stdout)

    def test_outline_json_writes_point_lists_beside_the_input(self) -> None:
        self.save_block()

        status, _, _ = self.run_cli(
            str(self.source), "--outline", "json", "--tolerance", "0.5"
        )

        target = self.source.with_suffix(".json")
        layers = json.loads(target.read_text(encoding="utf-8"))["layers"]
        self.assertEqual(status, 0)
        self.assertEqual([layer["color"] for layer in layers], ["#000000"])
        self.assertEqual(len(layers[0]["shapes"][0]["outer"]), 4)

    def test_outline_reports_an_image_with_nothing_to_trace(self) -> None:
        save_png(self.source, (1, 1), [(0, 0, 0, 0)])

        status, _, stderr = self.run_cli(str(self.source), "--outline", "svg")

        self.assertEqual(status, 1)
        self.assertIn("nothing visible to trace", stderr)

    def test_rejects_outline_options_that_do_not_fit_together(self) -> None:
        cases = {
            ("--tolerance", "0.2"): "only work with --outline",
            ("--white-ground",): "only work with --outline",
            ("--outline", "svg", "--web"): "with --web",
            ("--outline", "json", "--scale", "2"): "takes no --scale",
            ("--outline", "json", "--width", "9"): "takes no --scale",
        }
        for arguments, message in cases.items():
            with self.subTest(arguments=arguments):
                status, _, stderr = self.run_cli(str(self.source), *arguments)

                self.assertEqual(status, 1)
                self.assertIn(message, stderr)

    def test_reports_an_output_that_cannot_be_written(self) -> None:
        status, _, stderr = self.run_cli(
            str(self.source), "--force", "-o", str(self.directory)
        )

        self.assertEqual(status, 1)
        self.assertIn("cannot write output", stderr)


if __name__ == "__main__":
    unittest.main()
