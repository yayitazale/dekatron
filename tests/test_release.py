# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
spec = importlib.util.spec_from_file_location("release", ROOT / "scripts" / "release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class FirstReleaseTest(unittest.TestCase):
    def test_the_hand_written_entry_becomes_the_first_release(self):
        text = "# Changelog\n\nIntro.\n\n## [Unreleased]\n\nFirst version.\n\n### Added\n\n- Everything\n"
        out = release.first_release_changelog(text, "1.0.0", "2026-12-02")
        self.assertEqual(out, "# Changelog\n\nIntro.\n\n## [1.0.0] - 2026-12-02\n\nFirst version.\n\n### Added\n\n- Everything\n")

    def test_an_empty_entry_stops_the_release(self):
        with self.assertRaises(SystemExit):
            release.first_release_changelog("# Changelog\n\n## [Unreleased]\n\n", "1.0.0", "2026-12-02")
        with self.assertRaises(SystemExit):
            release.first_release_changelog("# Changelog\n", "1.0.0", "2026-12-02")

    def test_the_project_changelog_has_its_first_entry(self):
        # Before the first release the entry is under Unreleased; after it, under the version.
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        import sys
        sys.path.insert(0, str(ROOT / "tools"))
        import build_release
        if "## [1.0.0]" not in text:
            text = release.first_release_changelog(text, "1.0.0", "2026-12-02")
        self.assertIn("The first release of Dekatron", build_release.changelog_section(text, "1.0.0"))


if __name__ == "__main__":
    unittest.main()
