// Copyright (c) 2026 Joseba Egia and Dekatron contributors
// SPDX-License-Identifier: GPL-3.0-or-later
// checkBin of the page says the same as tools/check_bin.py about the same files.
const test = require("node:test");
const assert = require("node:assert");
const { execFileSync } = require("node:child_process");
const path = require("node:path");

const store = require("../web/store.js");

const root = path.join(__dirname, "..");
const python = process.env.PYTHON || "python";
const cases = JSON.parse(execFileSync(python, ["-I", path.join("tests", "check_cases.py")], { cwd: root, maxBuffer: 1 << 28 }).toString());

for (const [name, expected] of Object.entries(cases)) {
  test(`checkBin agrees with Python about ${name}`, () => {
    const report = store.checkBin(Buffer.from(expected.hex, "hex"), { gallery: expected.gallery });
    assert.deepStrictEqual(
      { type: report.type, problems: report.problems.map((p) => p.rule), warnings: report.warnings.map((w) => w.rule) },
      { type: expected.type, problems: expected.problems, warnings: expected.warnings },
    );
    assert.strictEqual(report.ok, expected.problems.length === 0);
  });
}

test("kindOf tells a theme and a firmware, and refuses anything else", () => {
  const kind = (name) => store.kindOf(Buffer.from(cases[name].hex, "hex"));
  assert.deepStrictEqual(["good-theme", "firmware"].map(kind), ["theme", "firmware"]);
  assert.throws(() => kind("not-a-store"));
});

test("buildTheme writes the same bytes as build_theme in Python", () => {
  const original = Buffer.from(cases["built-theme"].hex, "hex");
  const { entries } = store.parse(original);
  const theme = entries.find((entry) => entry.kind === store.KIND_THEME);
  const face = entries.find((entry) => entry.kind === store.KIND_FACE);
  const clips = Object.fromEntries(entries.filter((entry) => entry.kind === store.KIND_CLIP).map((entry) => [entry.name, entry]));
  const rebuilt = store.buildTheme(theme.name, store.themeInfo(theme), face.images, clips);
  assert.strictEqual(Buffer.compare(original, Buffer.from(rebuilt)), 0);
  assert.throws(() => store.buildTheme("T", {}, face.images, { boot: clips.boot }), /no screensaver, countdown_end/);
  assert.throws(() => store.buildTheme("T", {}, face.images, { ...clips, other: clips.boot }), /not part of a theme: other/);
});
