# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the themes of the gallery: a .theme.bin and a preview for each, and the index the site reads.

Usage: python tools/build_themes.py [--themes themes] [--out docs/public/themes] [ID ...]

Each folder themes/ID/ has a theme.json. Either {"builder": "make_scenes"}, for the theme that is drawn by
code, or a theme made from pictures:

  {"name": "Surf", "author": "Someone", "license": "CC-BY-SA-4.0", "description": "Waves", "fps": 15,
   "lights": true, "sources": {"boot": "boot.gif", "connecting": "...", "online": "...", "countdown_end": "..."}}

where the sources are files or folders inside themes/ID/, or a theme drawn by a script of its own:

  {"name": "Neon Drive", "author": "...", "license": "CC-BY-SA-4.0", "description": "...", "fps": 15,
   "builder": "draw.py", "face": {"name": "Neon Drive"}}

where themes/ID/draw.py has animations(), which gives {role: [frames of 1370 x 240]}, and face(), which gives the
ten digits of 135 x 240 of the clock face that goes with the theme. A face can also come from a folder of
pictures, "face": {"name": "...", "images": "digits/"} with 0.png to 9.png, or from a script of its own,
"face": {"name": "...", "builder": "face.py"}. A folder with a face and no theme is a face of its own in the
gallery: {"author": "...", "license": "...", "face": {"name": "Nixie", "builder": "face.py"}}.

Every theme and face is checked with tools/check_bin.py --gallery, and the build fails if one does not pass.
The result goes to --out: ID.theme.bin, ID.gif (a preview of the six tubes), ID.face.bin and ID.face.png when the
style has a face, and index.json, which the gallery of the site reads. The release publishes them.
"""

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

from PIL import Image

import check_bin
from convert import encode_jpeg, fit_image, load_face
from make_clips import THEME_ROLES, build_library
from make_theme import build_theme_library

ROOT = Path(__file__).parent.parent
PREVIEW_SIZE = (685, 120)  # half of the strip that crosses the six tubes
PREVIEW_FRAMES = 60  # at most, taken evenly from the whole startup animation


def preview(canvases, fps, path):
    step = max(1, len(canvases) // PREVIEW_FRAMES)
    frames = [canvas.resize(PREVIEW_SIZE, Image.LANCZOS).quantize(colors=64, method=Image.MEDIANCUT) for canvas in canvases[::step]]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=1000 * step // fps, loop=0, optimize=True)


def build_one(folder, out, report):
    config = json.loads((folder / "theme.json").read_text(encoding="utf-8"))
    if "builder" not in config and "sources" not in config and "face" in config:
        # A face of its own, with no theme: it goes to the faces of the gallery.
        face = build_face(folder, config, out, report)
        return "face", {"id": folder.name, "author": config.get("author", ""), "license": config.get("license", ""),
                        "description": config["face"].get("description", ""), **face}
    if config.get("builder") == "make_scenes":
        import make_scenes
        library, made = make_scenes.build_space(report)
        fps = 15
        canvases = made[0][2]
    elif str(config.get("builder", "")).endswith(".py"):
        module = load_builder(folder, config["builder"])
        info = {key: config[key] for key in ("author", "license", "description") if config.get(key)}
        fps = config.get("fps", 15)
        drawn = module.animations()
        missing = [role for role in THEME_ROLES if role not in drawn]
        if missing:
            raise ValueError(f"{folder.name}: {config['builder']} draws no {', '.join(missing)}")
        library, made = build_theme_library(config["name"], info, {}, fps, config.get("lights", True), report,
                                            kept={role: (fps, drawn[role]) for role in THEME_ROLES})
        canvases = made[0][1]
    elif "sources" in config:
        missing = [role for role in THEME_ROLES if role not in config["sources"]]
        if missing:
            raise ValueError(f"{folder.name}: no source for {', '.join(missing)}")
        info = {key: config[key] for key in ("author", "license", "description") if config.get(key)}
        fps = config.get("fps", 15)
        paths = {role: folder / config["sources"][role] for role in THEME_ROLES}
        library, made = build_theme_library(config["name"], info, paths, fps, config.get("lights", True), report)
        canvases = made[0][1]
    else:
        raise ValueError(f"{folder.name}: theme.json needs a builder or sources")

    result = check_bin.check(library, gallery=True)
    if not result.ok:
        raise ValueError(f"{folder.name} does not pass the checker:\n" + "\n".join(f"  {rule}: {message}" for rule, message in result.problems))
    (out / f"{folder.name}.theme.bin").write_bytes(library)
    preview(canvases, fps, out / f"{folder.name}.gif")
    entry = {
        "id": folder.name, "name": result.name, "author": result.info.get("author", ""), "license": result.info.get("license", ""),
        "description": result.info.get("description", ""), "file": f"{folder.name}.theme.bin", "preview": f"{folder.name}.gif",
        "bytes": len(library), "sha256": hashlib.sha256(library).hexdigest(),
    }
    if "face" in config:
        entry["face"] = build_face(folder, config, out, report)
    return "theme", entry


def load_builder(folder, name):
    path = folder / name
    if path.parent != folder or not path.is_file():
        raise ValueError(f"{folder.name}: there is no {name} in the folder of the theme")
    spec = importlib.util.spec_from_file_location(f"dekatron_theme_{folder.name.replace('-', '_')}_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_face(folder, config, out, report):
    """The clock face of a folder: drawn by a script of its own ("builder" in the face), by the builder of the
    theme, or from a folder of pictures."""
    face = config["face"]
    info = {key: config[key] for key in ("author", "license") if config.get(key)}
    info.update({key: face[key] for key in ("author", "license", "description") if face.get(key)})
    if "images" in face:
        jpegs = load_face(folder / face["images"])
    else:
        digits = load_builder(folder, face.get("builder") or config["builder"]).face()
        if len(digits) != 10:
            raise ValueError(f"{folder.name}: face() gives {len(digits)} pictures and a face has ten")
        jpegs = [encode_jpeg(fit_image(digit)) for digit in digits]
    library = build_library([], [(face["name"], jpegs, info)])
    result = check_bin.check(library, gallery=True)
    if not result.ok:
        problems = "\n".join(f"  {rule}: {message}" for rule, message in result.problems)
        raise ValueError(f"{folder.name}: its face does not pass the checker:\n{problems}")
    (out / f"{folder.name}.face.bin").write_bytes(library)
    face_preview(jpegs, out / f"{folder.name}.face.png")
    report(f"face {face['name']}: {len(library)} bytes")
    return {"name": face["name"], "file": f"{folder.name}.face.bin", "preview": f"{folder.name}.face.png",
            "bytes": len(library), "sha256": hashlib.sha256(library).hexdigest()}


def face_preview(jpegs, path, time="103542"):
    """Six tubes showing a time, at the same scale as the preview of the theme."""
    import io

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

    folders = sorted(path.parent for path in args.themes.glob("*/theme.json"))
    if args.ids:
        folders = [folder for folder in folders if folder.name in args.ids]
    if not folders:
        sys.exit("No themes found")
    args.out.mkdir(parents=True, exist_ok=True)
    index = {"themes": [], "faces": []}
    try:
        for folder in folders:
            print(f"== {folder.name}")
            kind, entry = build_one(folder, args.out, print)
            index[kind + "s"].append(entry)
    except (ValueError, OSError) as error:
        sys.exit(str(error))
    (args.out / "index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    print(f"{len(index['themes'])} themes and {len(index['faces'])} faces in {args.out}")


if __name__ == "__main__":
    main()
