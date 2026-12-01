# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the themes of the gallery: a .theme.bin and previews for each, and the index the site reads.

Usage: python tools/build_themes.py [--themes themes] [--out docs/public/themes] [ID ...]

Each folder themes/ID/ has a theme.json. A theme is a face and the animations boot, screensaver and
countdown_end, and the theme.json says where each comes from. The animations are drawn by code
({"builder": "make_scenes"}, for Space), made from pictures:

  {"name": "Surf", "author": "Someone", "license": "CC-BY-SA-4.0", "description": "Waves", "fps": 15,
   "lights": true, "sources": {"boot": "boot.gif", "screensaver": "...", "countdown_end": "..."},
   "face": {"images": "digits/"}}

or drawn by a script of the theme:

  {"name": "Neon Drive", "author": "...", "license": "CC-BY-SA-4.0", "description": "...", "fps": 15,
   "builder": "draw.py", "face": {"description": "..."}}

where themes/ID/draw.py has animations(), which gives {role: [frames of 1370 x 240]} at the fps of the theme, or
{role: (fps, [frames])} for an animation with a speed of its own, and face(), which gives the
ten digits of 135 x 240 of the face of the theme. The face comes from that builder, from a folder of pictures
("images": "digits/" with 0.png to 9.png) or from a script of its own ("builder": "face.py").

Every theme is checked with tools/check_bin.py --gallery, and the build fails if one does not pass. The result
goes to --out: ID.theme.bin, ID.gif (the screensaver on the six tubes), ID.face.png (the face showing a time)
and index.json, which the gallery of the site reads. The release publishes them.
"""

import argparse
import hashlib
import importlib.util
import io
import json
import sys
from pathlib import Path

from PIL import Image

import check_bin
from convert import load_face
from make_clips import THEME_ROLES
from make_theme import build_theme_library, face_jpegs

ROOT = Path(__file__).parent.parent
PREVIEW_SIZE = (685, 120)  # half of the strip that crosses the six tubes
PREVIEW_FRAMES = 60  # at most, taken evenly from the whole animation
PREVIEW_ROLE = "screensaver"  # what the gallery shows of each theme


def preview(canvases, fps, path):
    step = max(1, len(canvases) // PREVIEW_FRAMES)
    frames = [canvas.resize(PREVIEW_SIZE, Image.LANCZOS).quantize(colors=64, method=Image.MEDIANCUT) for canvas in canvases[::step]]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=1000 * step // fps, loop=0, optimize=True)


def build_one(folder, out, report):
    config = json.loads((folder / "theme.json").read_text(encoding="utf-8"))
    if "face" not in config:
        raise ValueError(f"{folder.name}: theme.json has no face, and a theme needs one")
    face = build_face(folder, config)
    if config.get("builder") == "make_scenes":
        import make_scenes
        library, made = make_scenes.build_space(face, report)
        fps = 15
    elif str(config.get("builder", "")).endswith(".py"):
        module = load_builder(folder, config["builder"])
        info = {key: config[key] for key in ("author", "license", "description") if config.get(key)}
        fps = config.get("fps", 15)
        drawn = module.animations()
        missing = [role for role in THEME_ROLES if role not in drawn]
        if missing:
            raise ValueError(f"{folder.name}: {config['builder']} draws no {', '.join(missing)}")
        library, made = build_theme_library(config["name"], info, face, {}, fps, config.get("lights", True), report,
                                            kept={role: drawn[role] if isinstance(drawn[role], tuple) else (fps, drawn[role])
                                                  for role in THEME_ROLES})
        speeds = {role: drawn[role][0] if isinstance(drawn[role], tuple) else fps for role in THEME_ROLES}
        made = [(role, speeds[role], canvases) for role, canvases in made]
    elif "sources" in config:
        missing = [role for role in THEME_ROLES if role not in config["sources"]]
        if missing:
            raise ValueError(f"{folder.name}: no source for {', '.join(missing)}")
        info = {key: config[key] for key in ("author", "license", "description") if config.get(key)}
        fps = config.get("fps", 15)
        paths = {role: folder / config["sources"][role] for role in THEME_ROLES}
        library, made = build_theme_library(config["name"], info, face, paths, fps, config.get("lights", True), report)
        made = [(role, fps, canvases) for role, canvases in made]
    else:
        raise ValueError(f"{folder.name}: theme.json needs a builder or sources")

    result = check_bin.check(library, gallery=True)
    if not result.ok:
        raise ValueError(f"{folder.name} does not pass the checker:\n" + "\n".join(f"  {rule}: {message}" for rule, message in result.problems))
    (out / f"{folder.name}.theme.bin").write_bytes(library)
    shown = next(item for item in made if item[0] == PREVIEW_ROLE)
    preview(shown[2], shown[1], out / f"{folder.name}.gif")
    face_preview(face, out / f"{folder.name}.face.png")
    return {
        "id": folder.name, "name": result.name, "author": result.info.get("author", ""), "license": result.info.get("license", ""),
        "description": result.info.get("description", ""), "file": f"{folder.name}.theme.bin", "preview": f"{folder.name}.gif",
        "face_preview": f"{folder.name}.face.png", "bytes": len(library), "sha256": hashlib.sha256(library).hexdigest(),
    }


def load_builder(folder, name):
    path = folder / name
    if path.parent != folder or not path.is_file():
        raise ValueError(f"{folder.name}: there is no {name} in the folder of the theme")
    spec = importlib.util.spec_from_file_location(f"dekatron_theme_{folder.name.replace('-', '_')}_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_face(folder, config):
    """The ten digits of the face of a theme, as JPEGs: drawn by a script of its own ("builder" in the face), by
    the builder of the theme, or from a folder of pictures."""
    face = config["face"]
    if "images" in face:
        return load_face(folder / face["images"])
    builder = face.get("builder") or config.get("builder")
    if not str(builder or "").endswith(".py"):
        raise ValueError(f"{folder.name}: the face needs images or a builder script")
    return face_jpegs(load_builder(folder, builder).face())


def face_preview(jpegs, path, time="103542"):
    """Six tubes showing a time, at the same scale as the preview of the animation."""
    tiles = [Image.open(io.BytesIO(jpegs[int(digit)])).convert("RGB") for digit in time]
    width, height, gap = tiles[0].width, tiles[0].height, 112
    strip = Image.new("RGB", (6 * width + 5 * gap, height))
    for index, tile in enumerate(tiles):
        strip.paste(tile, (index * (width + gap), 0))
    strip.resize(PREVIEW_SIZE, Image.LANCZOS).save(path, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("ids", nargs="*", help="only these themes")
    parser.add_argument("--themes", type=Path, default=ROOT / "themes")
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "public" / "themes")
    args = parser.parse_args()

    # A folder with "gallery": false is not a theme, such as the face built into the firmware (tools/make_faces.py).
    folders = sorted(path.parent for path in args.themes.glob("*/theme.json")
                     if json.loads(path.read_text(encoding="utf-8")).get("gallery", True))
    if args.ids:
        folders = [folder for folder in folders if folder.name in args.ids]
    if not folders:
        sys.exit("No themes found")
    args.out.mkdir(parents=True, exist_ok=True)
    index = {"themes": []}
    try:
        for folder in folders:
            print(f"== {folder.name}")
            index["themes"].append(build_one(folder, args.out, print))
    except (ValueError, OSError) as error:
        sys.exit(str(error))
    (args.out / "index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    print(f"{len(index['themes'])} themes in {args.out}")


if __name__ == "__main__":
    main()
