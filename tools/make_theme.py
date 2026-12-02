# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Make a theme file from your own face and animations.

Usage:
  python tools/make_theme.py surf.theme.bin --name Surf --author "Your name" --license CC-BY-SA-4.0 \
      --font MyFont.ttf --color "#00ff66" \
      --boot boot.gif --screensaver waves.mp4 --countdown_end finale.gif

A theme is the whole look of the clock: a face, the ten digits it shows on the tubes, and three animations,
boot (when it starts), screensaver (played over and over while the screensaver is on, so make it loop without
a jump) and countdown_end (when a countdown ends). The face comes from a font (--font, with --color, --size,
--glow and --background) or from a folder with one picture per digit, 0.png to 9.png (--face). Each animation
can be an animated GIF, WebP or PNG, a video (needs ffmpeg on the PATH) or a folder of numbered pictures. The
picture is one strip that crosses the six tubes: 1370 x 240 pixels, tube 5 on the left, with 112 pixels
between tubes that are never shown. Other sizes are scaled to fill the strip and cropped.

The tool stores only what changes between frames, with one palette of 255 colors for the animations, and can
give each tube's light the color of its picture. It checks the result with tools/check_bin.py and prints the
problems, if any. In the page of the clock, Files takes the file in place of the theme of the clock. See
docs/making-bins.md.

To change part of a theme you have, give it with --base and only what to change:
  python tools/make_theme.py surf2.theme.bin --base surf.theme.bin --screensaver new-waves.mp4
The rest, the face, the name, the author, the license and the description come from the base; anything
given here wins.
"""

import argparse
import sys
from pathlib import Path

import check_bin
from convert import encode_jpeg, fit_image, load_face
from extract_theme import read_theme
from make_clips import CANVAS_WIDTH, HEIGHT, REGION_BYTES, THEME_ROLES, build_theme, cover, read_frames
from make_face import add_font_options, font_digits
from make_scenes import build_palette, encode_scene

MAX_FRAMES = 450  # 30 seconds at 15 fps
MAX_FPS = 20


def load_canvases(path, fps):
    frames = read_frames(path, fps)
    if len(frames) > MAX_FRAMES:
        raise ValueError(f"{path}: {len(frames)} frames; the limit is {MAX_FRAMES}. Cut it or lower --fps.")
    return [cover(frame, CANVAS_WIDTH, HEIGHT) for frame in frames]


def face_jpegs(pictures):
    """The ten digits as the clock stores them, from ten pictures of any size."""
    if len(pictures) != 10:
        raise ValueError(f"A face has ten digits, and this one has {len(pictures)}")
    return [encode_jpeg(fit_image(picture)) for picture in pictures]


def build_theme_library(name, info, face, paths, fps=15, lights=True, report=print, kept=None):
    """Makes the theme file from its face, as ten JPEGs, and one animation for each role. Gives
    (library, [(role, canvases)]).

    kept has (fps, canvases) for the roles that come from elsewhere (another theme, or a script that draws
    them) and keep their own speed."""
    kept = kept or {}
    made = [(role, *(kept[role] if role not in paths else (fps, load_canvases(paths[role], fps)))) for role in THEME_ROLES]
    entries = build_palette([canvases for _, _, canvases in made])
    clips = {}
    for role, speed, canvases in made:
        scene = encode_scene(canvases, entries, lights=lights, loop=role == "screensaver")
        size = len(scene.palette) + sum(map(len, scene.records)) + sum(map(len, scene.blobs))
        report(f"{role}: {len(canvases)} frames at {speed} fps, {size} bytes" + ("" if role in paths else " (kept)"))
        clips[role] = (speed, scene)
    report(f"face: {sum(map(len, face))} bytes")
    return build_theme(name, info, face, clips), [(role, canvases) for role, _, canvases in made]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output", type=Path)
    parser.add_argument("--base", type=Path, help="a theme file to start from: what you do not give is kept from it")
    parser.add_argument("--name", help="name of the theme, up to 15 bytes")
    parser.add_argument("--author")
    parser.add_argument("--license", help='for the gallery of the project: "CC-BY-SA-4.0"')
    parser.add_argument("--description")
    face = parser.add_mutually_exclusive_group()
    face.add_argument("--face", type=Path, metavar="FOLDER", help="the digits, as 0.png to 9.png in a folder")
    face.add_argument("--font", type=Path, help="draw the digits from a .ttf, .otf or .woff file")
    add_font_options(parser)
    for role in THEME_ROLES:
        parser.add_argument(f"--{role}", type=Path, metavar="FILE", help=f"animation for {role}")
    parser.add_argument("--fps", type=int, default=15, help=f"frames per second, 1 to {MAX_FPS} (default 15)")
    parser.add_argument("--no-lights", action="store_true", help="leave the lights of the tubes off")
    parser.add_argument("--gallery", action="store_true", help="also check what the gallery of the project asks")
    args = parser.parse_args()
    if not 1 <= args.fps <= MAX_FPS:
        parser.error(f"--fps takes 1 to {MAX_FPS}")

    paths = {role: getattr(args, role) for role in THEME_ROLES if getattr(args, role)}
    base_name, base_info, base_face, kept = "", {}, None, {}
    if args.base:
        try:
            base_name, base_info, base_face, kept = read_theme(args.base.read_bytes())
        except (ValueError, OSError) as error:
            sys.exit(f"{args.base}: {error}")
    missing = [f"--{role}" for role in THEME_ROLES if role not in paths and role not in kept]
    if not (args.face or args.font or base_face):
        missing.insert(0, "--face or --font")
    if missing:
        parser.error(f"give {', '.join(missing)}, or --base with a theme to keep them from")
    name = args.name or base_name
    info = {key: value for key, value in base_info.items() if key in ("author", "license", "description", "version")}
    for key in ("author", "license", "description"):
        if getattr(args, key) is not None:
            info[key] = getattr(args, key)
    if not info.get("description"):
        info.pop("description", None)
    lacking = [f"--{key}" for key, value in (("name", name), ("author", info.get("author")), ("license", info.get("license"))) if not value]
    if lacking:
        parser.error(f"give {', '.join(lacking)}")
    try:
        if args.face:
            face = load_face(args.face)
        elif args.font:
            face = face_jpegs(font_digits(args.font, args.color, args.background, args.size, args.glow))
        else:
            face = base_face
        library, _ = build_theme_library(name, info, face, paths, args.fps, not args.no_lights, kept=kept)
    except (ValueError, OSError) as error:
        sys.exit(str(error))

    args.output.write_bytes(library)
    print(f"{args.output}: {len(library)} of {REGION_BYTES} bytes")
    report = check_bin.check(library, args.gallery)
    for rule, message in report.problems:
        print(f"problem  {rule}: {message}")
    for rule, message in report.warnings:
        print(f"warning  {rule}: {message}")
    sys.exit(0 if report.ok else 1)


if __name__ == "__main__":
    main()
