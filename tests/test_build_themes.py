# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools"))

import check_bin  # noqa: E402
from make_clips import THEME_ROLES  # noqa: E402
from test_make_theme import moving_square, save_digits, save_gif  # noqa: E402


def make_theme_folder(themes, name, license="CC-BY-SA-4.0", roles=THEME_ROLES, face=True):
    folder = themes / name
    folder.mkdir(parents=True)
    sources = {}
    for number, role in enumerate(roles):
        save_gif(folder / f"{role}.gif", moving_square(6, color=(255, 30 * number, 40)))
        sources[role] = f"{role}.gif"
    config = {"name": name.title(), "author": "Tester", "license": license, "description": "Squares", "sources": sources}
    if face:
        save_digits(folder / "digits")
        config["face"] = {"images": "digits"}
    (folder / "theme.json").write_text(json.dumps(config), encoding="utf-8")


def run(themes, out, *ids):
    args = [sys.executable, str(ROOT / "tools" / "build_themes.py"), "--themes", str(themes), "--out", str(out), *ids]
    return subprocess.run(args, capture_output=True, text=True, cwd=ROOT)


class BuildThemesTest(unittest.TestCase):
    def test_a_theme_from_pictures_gets_its_file_preview_and_index_entry(self):
        with tempfile.TemporaryDirectory() as name:
            themes, out = Path(name) / "themes", Path(name) / "out"
            make_theme_folder(themes, "surf")
            result = run(themes, out)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            entry = json.loads((out / "index.json").read_text(encoding="utf-8"))["themes"][0]
            self.assertEqual((entry["id"], entry["name"], entry["author"], entry["license"]), ("surf", "Surf", "Tester", "CC-BY-SA-4.0"))
            data = (out / entry["file"]).read_bytes()
            self.assertEqual(entry["bytes"], len(data))
            self.assertTrue(check_bin.check(data, gallery=True).ok)
            self.assertTrue((out / entry["preview"]).read_bytes().startswith(b"GIF8"))
            self.assertEqual((out / entry["face_preview"]).read_bytes()[1:4], b"PNG")

    def test_a_theme_without_a_face_stops_the_build(self):
        with tempfile.TemporaryDirectory() as name:
            themes = Path(name) / "themes"
            make_theme_folder(themes, "bare", face=False)
            result = run(themes, Path(name) / "out")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("no face", result.stderr)

    def test_a_folder_out_of_the_gallery_is_left_out(self):
        with tempfile.TemporaryDirectory() as name:
            themes, out = Path(name) / "themes", Path(name) / "out"
            make_theme_folder(themes, "surf")
            hidden = themes / "builtin"
            hidden.mkdir()
            (hidden / "theme.json").write_text(json.dumps({"gallery": False, "face": {"builder": "face.py"}}), encoding="utf-8")
            result = run(themes, out)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            ids = [entry["id"] for entry in json.loads((out / "index.json").read_text(encoding="utf-8"))["themes"]]
            self.assertEqual(ids, ["surf"])

    def test_a_theme_that_the_gallery_would_not_take_stops_the_build(self):
        with tempfile.TemporaryDirectory() as name:
            themes = Path(name) / "themes"
            make_theme_folder(themes, "closed", license="All rights reserved")
            result = run(themes, Path(name) / "out")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("gallery-license", result.stderr)

    def test_a_theme_without_an_animation_stops_the_build(self):
        with tempfile.TemporaryDirectory() as name:
            themes = Path(name) / "themes"
            make_theme_folder(themes, "short", roles=THEME_ROLES[:2])
            result = run(themes, Path(name) / "out")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("countdown_end", result.stderr)

    def test_the_space_theme_is_listed(self):
        config = json.loads((ROOT / "themes" / "space" / "theme.json").read_text(encoding="utf-8"))
        self.assertEqual(config["builder"], "make_scenes")


DRAW = """
from PIL import Image, ImageDraw

def animations():
    def frames(color):
        out = []
        for n in range(5):
            image = Image.new("RGB", (1370, 240))
            ImageDraw.Draw(image).rectangle((n * 247 + 20, 60, n * 247 + 110, 180), fill=color)
            out.append(image)
        return out
    return {"boot": frames((255, 0, 0)), "screensaver": (10, frames((0, 255, 0))), "countdown_end": frames((255, 255, 0))}

def face():
    digits = []
    for digit in range(10):
        image = Image.new("RGB", (135, 240))
        ImageDraw.Draw(image).text((60, 110), str(digit), fill=(0, 255, 255))
        digits.append(image)
    return digits
"""


class DrawnStyleTest(unittest.TestCase):
    def test_a_style_drawn_by_its_script_is_one_theme_with_its_face(self):
        with tempfile.TemporaryDirectory() as name:
            themes, out = Path(name) / "themes", Path(name) / "out"
            folder = themes / "lit"
            folder.mkdir(parents=True)
            (folder / "draw.py").write_text(DRAW, encoding="utf-8")
            (folder / "theme.json").write_text(json.dumps({"name": "Lit", "author": "Tester", "license": "CC-BY-SA-4.0",
                                                           "builder": "draw.py", "face": {}}), encoding="utf-8")
            result = run(themes, out)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("screensaver: 5 frames at 10 fps", result.stdout)
            entry = json.loads((out / "index.json").read_text(encoding="utf-8"))["themes"][0]
            report = check_bin.check((out / entry["file"]).read_bytes(), gallery=True)
            self.assertTrue(report.ok, report.problems)
            self.assertEqual((report.type, report.name, report.info["license"]), ("theme", "Lit", "CC-BY-SA-4.0"))
            self.assertEqual((out / entry["face_preview"]).read_bytes()[1:4], b"PNG")

    def test_a_builder_outside_the_folder_is_refused(self):
        with tempfile.TemporaryDirectory() as name:
            themes = Path(name) / "themes"
            folder = themes / "away"
            folder.mkdir(parents=True)
            (folder / "theme.json").write_text(json.dumps({"name": "Away", "author": "T", "license": "CC-BY-SA-4.0",
                                                           "builder": "../draw.py", "face": {}}), encoding="utf-8")
            result = run(themes, Path(name) / "out")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("no ../draw.py", result.stderr)


if __name__ == "__main__":
    unittest.main()
