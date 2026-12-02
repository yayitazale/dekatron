# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""The store of the clock: the file format of a theme, and how its animations are read and encoded.

A theme is the whole look of the clock: one face (ten digits) and the animations boot, screensaver
and countdown_end. The store holds that one theme and nothing else. Themes are made with
tools/make_theme.py or tools/build_themes.py; this module holds the format they share.

A clip comes from a GIF, animated WebP or video, and shows the same picture on every tube, or with
":panorama" one picture across all six, cropped to leave out the gap between screens. Panoramas play
at only 3 to 4 fps. Videos need ffmpeg on the PATH. For animations that cross the tubes, see
tools/make_scenes.py.
"""

import binascii
import json
import shutil
import struct
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageSequence

from convert import DIGITS, HEIGHT, WIDTH, encode_jpeg, fit_image

REGION_BYTES = 0x120000
FLASH_OFFSET = 0x2E0000
MAGIC = b"EKST"
VERSION = 3
NAME_BYTES = 16
KIND_CLIP = 0
KIND_FACE = 1
KIND_THEME = 2
THEME_ROLES = ("boot", "screensaver", "countdown_end")
MAX_THEME_INFO = 512
HEADER = struct.Struct("<4sIIII")  # magic, version, total size, CRC32 of the rest, entry count
# name, table offset, frames, fps, images per frame, kind, scene blobs, reserved
ENTRY = struct.Struct(f"<{NAME_BYTES}sIIHBBHH")
CLIP_ENTRY = ENTRY
IMAGE_ENTRY = struct.Struct("<II")  # offset, size

# Must match TUBE_GAP_PIXELS in animation.h.
TUBE_PITCH = WIDTH + 112
TUBE_COUNT = 6
CANVAS_WIDTH = (TUBE_COUNT - 1) * TUBE_PITCH + WIDTH


@dataclass
class Scene:
    """Encoded by tools/make_scenes.py: only what changes between frames."""

    palette: bytes
    records: list
    blobs: list
    leds: bytes = b""  # six colors of three bytes for each frame, or nothing for a scene without lights
    loops: bool = False  # the last frame is the first one again, so the clock loops from frame 1 without black


LED_BYTES = 18  # per frame: the six LEDs, one per tube, three bytes each


def read_frames(path, fps):
    """Returns (PIL images, seconds per image) resampled to `fps`."""
    path = Path(path)
    if path.is_dir():
        return read_folder(path)
    if path.suffix.lower() in (".gif", ".webp", ".png", ".apng"):
        return sample_animation(path, fps)
    return read_video(path, fps)


def read_folder(path):
    """The pictures of a folder, in the order of their names (0001.png, 0002.png...), one for each frame."""
    names = sorted(p for p in path.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".gif"))
    if not names:
        raise ValueError(f"{path}: no pictures found")
    frames = []
    for name in names:
        with Image.open(name) as image:
            frames.append(image.convert("RGB"))
    return frames


def sample_animation(path, fps):
    with Image.open(path) as image:
        sources = []
        for frame in ImageSequence.Iterator(image):
            sources.append((frame.convert("RGB"), frame.info.get("duration", 100) or 100))
    total_ms = sum(duration for _, duration in sources)
    count = max(1, round(total_ms * fps / 1000))
    frames = []
    index = 0
    end_ms = sources[0][1]
    for output in range(count):
        time_ms = output * 1000 / fps
        while time_ms >= end_ms and index < len(sources) - 1:
            index += 1
            end_ms += sources[index][1]
        frames.append(sources[index][0])
    return frames


def read_video(path, fps):
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise ValueError(f"{path}: reading video needs ffmpeg on the PATH, or convert it to GIF")
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run([ffmpeg, "-loglevel", "error", "-i", str(path), "-vf", f"fps={fps}", f"{folder}/%05d.png"],
                       check=True)
        frames = []
        for frame_path in sorted(Path(folder).glob("*.png")):
            with Image.open(frame_path) as frame:
                frames.append(frame.convert("RGB"))
    if not frames:
        raise ValueError(f"{path}: no frames found")
    return frames


def cover(image, width, height):
    scale = max(width / image.width, height / image.height)
    size = (max(width, round(image.width * scale)), max(height, round(image.height * scale)))
    resized = image.resize(size, Image.LANCZOS)
    left = (size[0] - width) // 2
    top = (size[1] - height) // 2
    return resized.crop((left, top, left + width, top + height))


def encode_common(frames, quality):
    return [[encode_jpeg(fit_image(frame), quality)] for frame in frames]


def encode_panorama(frames, quality):
    encoded = []
    for frame in frames:
        canvas = cover(frame, CANVAS_WIDTH, HEIGHT)
        # Images are stored left to right: tube 5 first.
        encoded.append([encode_jpeg(canvas.crop((index * TUBE_PITCH, 0, index * TUBE_PITCH + WIDTH, HEIGHT)), quality)
                        for index in range(TUBE_COUNT)])
    return encoded


def theme_info(info):
    """The data of a theme as it is stored: compact JSON, such as {"author": ..., "license": ...}."""
    encoded = json.dumps(info, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(encoded) > MAX_THEME_INFO:
        raise ValueError(f"The data of a theme takes {len(encoded)} bytes and the limit is {MAX_THEME_INFO}")
    return encoded


def build_theme(name, info, face, clips):
    """A whole theme, ready for the clock: its name and info (a dict with the author, the license and a
    description), its face as ten JPEG byte strings, one per digit, and its clips as {role: (fps, frames)}
    with every role of THEME_ROLES and no other."""
    missing = [role for role in THEME_ROLES if role not in clips]
    extra = sorted(set(clips) - set(THEME_ROLES))
    if missing or extra:
        raise ValueError(f"A theme has exactly the animations {', '.join(THEME_ROLES)}"
                         + (f"; missing {', '.join(missing)}" if missing else "")
                         + (f"; not part of a theme: {', '.join(extra)}" if extra else ""))
    return build_library([(role, *clips[role]) for role in THEME_ROLES], face=(name, face), theme=(name, info))


def build_library(clips, face=None, theme=None):
    """Packs a store: a theme as (name, info), a face as (name, [10 JPEG byte strings]) and clips as
    (name, fps, frames). build_theme() makes one the clock takes; this lower level also packs parts of
    one, for the tests.

    A clip is a list of frames, each a list of JPEG byte strings, or a Scene. Identical images are
    stored once.
    """
    items = []
    if theme is not None:
        items.append((KIND_THEME, theme[0], 1, [[theme_info(theme[1])]]))
    if face is not None:
        items.append((KIND_FACE, face[0], 1, [list(face[1])]))
    items += [(KIND_CLIP, name, fps, frames) for name, fps, frames in clips]
    if not items:
        raise ValueError("Expected a theme, a face or a clip")
    names = [name for kind, name, _, _ in items if kind == KIND_CLIP]
    if len(set(names)) != len(names):
        raise ValueError("Names must be unique")
    if len(items) > 255:
        raise ValueError("The store holds at most 255 entries")

    position = HEADER.size + ENTRY.size * len(items)
    tables = []
    for kind, name, fps, frames in items:
        encoded_name = name.encode("utf-8")
        if not 1 <= len(encoded_name) < NAME_BYTES:
            raise ValueError(f"Invalid name: {name!r}")
        if isinstance(frames, Scene):
            if not frames.records or not 1 <= fps <= 60 or len(frames.palette) != 512 or len(frames.blobs) > 0xFFFF:
                raise ValueError(f"{name}: invalid scene")
            if frames.leds and len(frames.leds) != len(frames.records) * LED_BYTES:
                raise ValueError(f"{name}: the lights need {LED_BYTES} bytes for each frame")
            if frames.loops and len(frames.records) < 3:
                raise ValueError(f"{name}: a scene that loops needs at least two frames and the first one again")
            tables.append(position)
            position += (1 + len(frames.records) + len(frames.blobs) + bool(frames.leds)) * IMAGE_ENTRY.size
            continue
        if not frames or not 1 <= fps <= 60:
            raise ValueError(f"{name}: invalid frames or fps")
        images_per_frame = len(frames[0])
        allowed = {KIND_FACE: (DIGITS,), KIND_THEME: (1,)}.get(kind, (1, TUBE_COUNT))
        if images_per_frame not in allowed or any(len(frame) != images_per_frame for frame in frames):
            raise ValueError(f"{name}: inconsistent images per frame")
        tables.append(position)
        position += len(frames) * images_per_frame * IMAGE_ENTRY.size

    payload = bytearray()
    offsets = {}
    entries = []
    table_bytes = bytearray()

    def add_image(image):
        if image not in offsets:
            offsets[image] = position + len(payload)
            payload.extend(image)
        table_bytes.extend(IMAGE_ENTRY.pack(offsets[image], len(image)))

    for (kind, name, fps, frames), table in zip(items, tables):
        encoded_name = name.encode("utf-8")
        if isinstance(frames, Scene):
            for image in (frames.palette, *frames.records, *frames.blobs, *([frames.leds] if frames.leds else [])):
                add_image(image)
            flags = (1 if frames.leds else 0) | (2 if frames.loops else 0)
            entries.append(ENTRY.pack(encoded_name, table, len(frames.records), fps, 0, kind, len(frames.blobs), flags))
            continue
        for frame in frames:
            for image in frame:
                add_image(image)
        entries.append(ENTRY.pack(encoded_name, table, len(frames), fps, len(frames[0]), kind, 0, 0))

    body = b"".join(entries) + bytes(table_bytes) + bytes(payload)
    total = HEADER.size + len(body)
    if total > REGION_BYTES:
        raise ValueError(f"The store takes {total} bytes but the region holds {REGION_BYTES}")
    return HEADER.pack(MAGIC, VERSION, total, binascii.crc32(body), len(items)) + body
