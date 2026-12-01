# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import make_face  # noqa: E402
from convert import HEIGHT, WIDTH  # noqa: E402


def font_file():
    """Any TrueType font on this machine; the tests are skipped without one."""
    for candidate in ("C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                      "/System/Library/Fonts/Supplemental/Arial.ttf"):
        if Path(candidate).is_file():
            return candidate
    return None


@unittest.skipUnless(font_file(), "no font file found")
class MakeFaceTest(unittest.TestCase):
    def test_the_ten_digits_of_a_font_fill_a_tube(self):
        digits = make_face.font_digits(font_file(), color="#00ff66")
        self.assertEqual(len(digits), 10)
        self.assertTrue(all(digit.size == (WIDTH, HEIGHT) for digit in digits))
        # The middle of an 8 is lit, in a green that the glow lightens.
        red, green, blue = digits[8].getpixel((WIDTH // 2, HEIGHT // 2 - 40))
        self.assertGreater(green, red)

    def test_the_tool_writes_a_folder_that_make_theme_takes(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name) / "digits"
            result = subprocess.run([sys.executable, str(ROOT / "tools" / "make_face.py"), str(folder), "--font", font_file()],
                                    capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for digit in range(10):
                with Image.open(folder / f"{digit}.png") as image:
                    self.assertEqual(image.size, (WIDTH, HEIGHT))


if __name__ == "__main__":
    unittest.main()
