# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Take a theme file apart, into pictures that tools/make_theme.py takes back.

Usage: python tools/extract_theme.py surf.theme.bin FOLDER

Writes FOLDER/boot.gif, screensaver.gif and countdown_end.gif, each a strip of 1370 x 240 pixels across the
six tubes (the gaps between tubes are black), the digits of its face as FOLDER/face/0.jpg to 9.jpg, and
FOLDER/theme.json with the name, author, license and description of the theme. To change part of a theme you
have only as a .bin, use make_theme.py --base, which does this for you.
"""

import argparse
import io
import json
import struct
import sys
from pathlib import Path

from PIL import Image

import check_bin
from make_clips import CANVAS_WIDTH, HEIGHT, KIND_CLIP, KIND_FACE, KIND_THEME, THEME_ROLES, TUBE_COUNT, TUBE_PITCH, WIDTH

PATCH = struct.Struct("<BBBBBxH")  # tube, x, y, width, height, blob


def unrle(data):
    """The opposite of make_scenes.rle: a token below 128 repeats the next byte token + 1 times, any other is
    followed by token - 127 bytes as they are."""
    output = bytearray()
    position = 0
    while position < len(data):
        token = data[position]
        if token < 128:
            output += bytes((data[position + 1],)) * (token + 1)
            position += 2
        else:
            count = token - 127
            output += data[position + 1:position + 1 + count]
            position += 1 + count
    return bytes(output)


def palette_rgb(palette):
    colors = []
    for (value,) in struct.iter_unpack("<H", palette):
        r, g, b = value >> 11, (value >> 5) & 0x3F, value & 0x1F
        colors += [(r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)]
    return colors


def scene_canvases(entry):
    """The frames of a scene as strips across the tubes, as the clock draws them from black tubes."""
    images = entry["images"]
    colors = palette_rgb(images[0])
    blobs = [unrle(blob) for blob in images[1 + entry["frames"]:1 + entry["frames"] + entry["blobs"]]]
    shown = [bytearray(WIDTH * HEIGHT) for _ in range(TUBE_COUNT)]
    canvases = []
    for frame in range(entry["frames"]):
        record = images[1 + frame]
        count = struct.unpack_from("<H", record)[0]
        for n in range(count):
            tube, x, y, width, height, blob = PATCH.unpack_from(record, 2 + n * PATCH.size)
            pixels = blobs[blob]
            target = shown[TUBE_COUNT - 1 - tube]  # tube 5 is the leftmost image
            for row in range(height):
                start = (y + row) * WIDTH + x
                target[start:start + width] = pixels[row * width:(row + 1) * width]
        canvas = Image.new("P", (CANVAS_WIDTH, HEIGHT))
        canvas.putpalette(colors)
        for index in range(TUBE_COUNT):
            tube_image = Image.frombytes("P", (WIDTH, HEIGHT), bytes(shown[index]))
            canvas.paste(tube_image, (index * TUBE_PITCH, 0))
        canvases.append(canvas.convert("RGB"))
    # A scene that loops ends with its first frame again, which is not part of the animation.
    return canvases[:-1] if entry["flags"] & 2 else canvases


def jpeg_canvases(entry):
    """A clip of JPEG pictures: one for every tube, or one for each tube."""
    per_frame = entry["per_frame"]
    canvases = []
    for frame in range(entry["frames"]):
        canvas = Image.new("RGB", (CANVAS_WIDTH, HEIGHT))
        pictures = entry["images"][frame * per_frame:(frame + 1) * per_frame]
        for index in range(TUBE_COUNT):
            picture = pictures[0] if per_frame == 1 else pictures[TUBE_COUNT - 1 - index]
            canvas.paste(Image.open(io.BytesIO(picture)).convert("RGB"), (index * TUBE_PITCH, 0))
        canvases.append(canvas)
    return canvases


def read_theme(data):
    """(name, info, [10 JPEG digits], {role: (fps, [canvases])}) of a theme file, or ValueError with what is wrong."""
    report = check_bin.Report()
    entries = check_bin.parse_store(data, report)
    if entries is None:
        raise ValueError("; ".join(message for _, message in report.problems))
    themes = [entry for entry in entries if entry["kind"] == KIND_THEME]
    if not themes:
        raise ValueError("This file has no theme in it")
    name = themes[0]["name"]
    try:
        info = json.loads(themes[0]["images"][0])
    except ValueError:
        info = {}
    clips = {}
    for entry in entries:
        if entry["kind"] == KIND_CLIP and entry["name"] in THEME_ROLES:
            canvases = scene_canvases(entry) if entry["per_frame"] == 0 else jpeg_canvases(entry)
            clips[entry["name"]] = (entry["fps"], canvases)
    missing = [role for role in THEME_ROLES if role not in clips]
    if missing:
        raise ValueError(f"The theme has no {', '.join(missing)}")
    faces = [entry for entry in entries if entry["kind"] == KIND_FACE and entry["per_frame"] == 10]
    if not faces:
        raise ValueError("The theme has no face")
    return name, info, list(faces[0]["images"]), clips


def save_gif(path, canvases, fps):
    canvases[0].save(path, save_all=True, append_images=canvases[1:], duration=round(1000 / fps), loop=0, optimize=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("theme", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    try:
        name, info, face, clips = read_theme(args.theme.read_bytes())
    except (ValueError, OSError) as error:
        sys.exit(str(error))
    (args.folder / "face").mkdir(parents=True, exist_ok=True)
    for digit, jpeg in enumerate(face):
        (args.folder / "face" / f"{digit}.jpg").write_bytes(jpeg)
    for role, (fps, canvases) in clips.items():
        save_gif(args.folder / f"{role}.gif", canvases, fps)
        print(f"{role}: {len(canvases)} frames at {fps} fps")
    (args.folder / "theme.json").write_text(json.dumps({"name": name, **info}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{name} in {args.folder}")


if __name__ == "__main__":
    main()
