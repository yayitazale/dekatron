# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import check_bin  # noqa: E402
import extract_theme  # noqa: E402
import make_clips  # noqa: E402
import make_theme  # noqa: E402


def moving_square(count, size=(274, 48), color=(255, 140, 0)):
    frames = []
    for index in range(count):
        frame = Image.new("RGB", size)
        x = index * (size[0] - 20) // count
        ImageDraw.Draw(frame).rectangle((x, 10, x + 20, 30), fill=color)
        frames.append(frame)
    return frames


def save_gif(path, frames):
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=67, loop=0)


def save_digits(folder):
    """A face: ten pictures named 0.png to 9.png, each a gray of its own."""
    folder.mkdir()
    for digit in range(10):
        Image.new("RGB", (135, 240), (20 * digit, 20 * digit, 20 * digit)).save(folder / f"{digit}.png")
    return folder


def digits():
    """A face as the clock stores it."""
    return make_theme.face_jpegs([Image.new("RGB", (135, 240), (20 * d, 20 * d, 20 * d)) for d in range(10)])


class MakeThemeTest(unittest.TestCase):
    def run_tool(self, folder, *extra):
        output = folder / "test.theme.bin"
        args = [sys.executable, str(ROOT / "tools" / "make_theme.py"), str(output), "--name", "Squares", "--author", "Tester",
                "--license", "CC-BY-SA-4.0", *extra]
        result = subprocess.run(args, capture_output=True, text=True, cwd=ROOT)
        return result, output

    def test_a_theme_from_gifs_and_a_folder_passes_the_checker(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            roles = {}
            for number, role in enumerate(make_clips.THEME_ROLES[:2]):
                save_gif(folder / f"{role}.gif", moving_square(6, color=(255, 40 * number, 0)))
                roles[role] = folder / f"{role}.gif"
            numbered = folder / "end"
            numbered.mkdir()
            for index, frame in enumerate(moving_square(5, color=(0, 200, 255)), 1):
                frame.save(numbered / f"{index:04d}.png")
            face = save_digits(folder / "face")
            result, output = self.run_tool(folder, "--face", str(face), "--boot", str(roles["boot"]),
                                           "--screensaver", str(roles["screensaver"]), "--countdown_end", str(numbered), "--gallery")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = check_bin.check(output.read_bytes(), gallery=True)
            self.assertTrue(report.ok, report.problems)
            self.assertEqual((report.type, report.name), ("theme", "Squares"))
            self.assertEqual(report.info["author"], "Tester")

    def test_a_missing_animation_is_reported(self):
        with tempfile.TemporaryDirectory() as name:
            result, _ = self.run_tool(Path(name), "--boot", "x.gif")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("--face or --font", result.stderr)
            self.assertIn("--screensaver", result.stderr)


def colored_strip(count, color):
    """Frames of the full strip with one tube lit in a color, so that what comes back can be compared."""
    frames = []
    for index in range(count):
        frame = Image.new("RGB", (make_clips.CANVAS_WIDTH, make_clips.HEIGHT))
        left = (index % make_clips.TUBE_COUNT) * make_clips.TUBE_PITCH
        ImageDraw.Draw(frame).rectangle((left + 20, 60, left + 100, 180), fill=color)
        frames.append(frame)
    return frames


class ExtractThemeTest(unittest.TestCase):
    def make(self, folder, colors=((255, 0, 0), (0, 255, 0), (255, 255, 0))):
        paths = {}
        for role, color in zip(make_clips.THEME_ROLES, colors):
            save_gif(folder / f"{role}.gif", colored_strip(6, color))
            paths[role] = folder / f"{role}.gif"
        info = {"author": "Tester", "license": "CC-BY-SA-4.0", "description": "Lit tubes"}
        library, _ = make_theme.build_theme_library("Lit", info, digits(), paths, report=lambda _: None)
        return library

    def test_a_theme_comes_out_as_it_went_in(self):
        with tempfile.TemporaryDirectory() as name:
            library = self.make(Path(name))
        title, info, face, clips = extract_theme.read_theme(library)
        self.assertEqual((title, info["author"], info["description"]), ("Lit", "Tester", "Lit tubes"))
        self.assertEqual(face, digits())
        fps, canvases = clips["screensaver"]
        self.assertEqual(fps, 15)
        self.assertGreaterEqual(len(canvases), 5)  # sampling the GIF at 15 fps may round one away
        self.assertEqual(canvases[0].size, (make_clips.CANVAS_WIDTH, make_clips.HEIGHT))
        # Each frame shows the lit tube of its picture, and the tubes keep what the scene drew on them before.
        first = canvases[0]
        self.assertEqual(first.getpixel((60, 120)), (0, 255, 0))
        self.assertEqual(first.getpixel((5, 120)), (0, 0, 0))
        self.assertEqual(first.getpixel((make_clips.TUBE_PITCH + 60, 120)), (0, 0, 0))
        last = canvases[-1]
        lit = [tube for tube in range(make_clips.TUBE_COUNT) if last.getpixel((tube * make_clips.TUBE_PITCH + 60, 120)) == (0, 255, 0)]
        self.assertEqual(len(lit), 1)

    def test_base_changes_one_animation_and_keeps_the_rest(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            base = folder / "base.theme.bin"
            base.write_bytes(self.make(folder))
            save_gif(folder / "new.gif", colored_strip(4, (255, 0, 255)))
            output = folder / "changed.theme.bin"
            result = subprocess.run([sys.executable, str(ROOT / "tools" / "make_theme.py"), str(output), "--base", str(base),
                                     "--screensaver", str(folder / "new.gif"), "--gallery"], capture_output=True, text=True, cwd=ROOT)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("(kept)", result.stdout)
            title, info, face, clips = extract_theme.read_theme(output.read_bytes())
        self.assertEqual((title, info["license"], face), ("Lit", "CC-BY-SA-4.0", digits()))
        self.assertEqual(len(clips["screensaver"][1]), 4)
        self.assertEqual(clips["screensaver"][1][0].getpixel((60, 120)), (255, 0, 255))
        self.assertEqual(clips["boot"][1][0].getpixel((60, 120)), (255, 0, 0))

    def test_a_file_that_is_not_a_theme_is_refused(self):
        with self.assertRaises(ValueError):
            extract_theme.read_theme(b"not a theme")


if __name__ == "__main__":
    unittest.main()
