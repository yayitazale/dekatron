# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import contextlib
import importlib.util
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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


class PublishTest(unittest.TestCase):
    def test_the_command_that_publishes_pushes_the_tag_too(self):
        # --follow-tags leaves out the tags that are not annotated, and the tag is what publishes.
        identity = {f"GIT_{who}_{what}": value for who in ("AUTHOR", "COMMITTER")
                    for what, value in (("NAME", "Test"), ("EMAIL", "test@example.com"))}
        isolated = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, identity | isolated):
            remote, work = Path(folder, "remote.git"), Path(folder, "work")

            def git(*args, cwd=work):
                return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout

            git("init", "--bare", "-b", "main", str(remote), cwd=folder)
            git("init", "-b", "main", str(work), cwd=folder)
            core = work / "firmware" / "packages" / "core.yaml"
            core.parent.mkdir(parents=True)
            core.write_text('esphome:\n  project:\n    name: a.b\n    version: "0.0.0"\n', encoding="utf-8")
            (work / "VERSION").write_text("0.0.0\n", encoding="utf-8")
            (work / "CHANGELOG.md").write_text("# Changelog\n\n## [Unreleased]\n\nFirst.\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-m", "chore: start")
            git("remote", "add", "origin", str(remote))
            git("push", "origin", "main")

            with mock.patch.multiple(release, ROOT=work, CORE=core), mock.patch("sys.argv", ["release.py", "1.0.0"]), \
                    mock.patch("builtins.input", return_value="y"), contextlib.redirect_stdout(io.StringIO()):
                release.main()
            git("push", "origin", "main", "--follow-tags")

            self.assertEqual(git("tag", "--list", cwd=remote).split(), ["v1.0.0"])
            self.assertEqual(git("rev-parse", "v1.0.0^{commit}", cwd=remote), git("rev-parse", "main", cwd=remote))


if __name__ == "__main__":
    unittest.main()
