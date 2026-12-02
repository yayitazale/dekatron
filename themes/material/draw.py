# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Material theme, under CC BY-SA 4.0 (themes/LICENSE).
"""Material: soft shapes that morph and bounce, in pastel tones on a dark surface, in the expressive way of recent
Material design. tools/build_themes.py calls animations() for the theme and face() for its clock face, which uses
Poppins ExtraBold (The Poppins Project Authors, SIL Open Font License, Poppins-OFL.txt).

The shapes of the animations have sharp edges, which keep the colors flat and the theme small. Where the six tubes
show the same thing, the clock stores it once.
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FPS = 15
SAVER_FPS = 10  # smooth enough for a slow turn, and the file still fits
WIDTH, HEIGHT = 135, 240  # one tube
PITCH = WIDTH + 112
STRIP = 5 * PITCH + WIDTH  # 1370
FOLDER = Path(__file__).parent

SURFACE = (20, 18, 24)
PRIMARY = (208, 188, 255)
PRIMARY_CONTAINER = (79, 55, 139)
SUCCESS, ON_SUCCESS = (196, 238, 208), (0, 57, 30)
# Pastel containers and the dark tone of each, for the tubes and for the ten digits of the face.
CONTAINERS = [(234, 221, 255), (255, 216, 228), (204, 232, 228), (255, 221, 179), (208, 228, 255), (221, 233, 196),
              (255, 218, 210), (200, 236, 250), (240, 225, 200), (228, 222, 246)]
ON = [(33, 0, 93), (49, 17, 29), (0, 32, 29), (41, 24, 0), (0, 29, 54), (21, 30, 4),
      (59, 9, 0), (0, 31, 41), (37, 26, 4), (30, 25, 50)]
# Soft polygons as (lobes, depth): a cookie, a pentagon, a pill, a sun, a clover, a flower.
SHAPES = [(9, 0.09), (5, 0.16), (2, 0.18), (12, 0.05), (4, 0.2), (6, 0.12)]


def centre(tube):
    return tube * PITCH + WIDTH / 2


def outline(cx, cy, radius, lobes, depth, turn=0.0, points=120):
    """A circle with soft lobes, as the expressive shapes of Material are drawn."""
    path = []
    for i in range(points):
        a = 2 * math.pi * i / points
        r = radius * (1 + depth * math.cos(lobes * (a - turn)))
        path.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return path


def spring(t):
    """0 to 1 with an overshoot and a bounce back, like a spring that settles."""
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    return 1 - math.exp(-6 * t) * math.cos(9 * t)


def pill(draw, tube, color, scale=1.0):
    """The container of the face on a tube, grown from its middle."""
    cx, cy = centre(tube), HEIGHT / 2
    half_w, half_h = 59 * scale, 100 * scale
    if half_w < 1:
        return
    draw.rounded_rectangle((cx - half_w, cy - half_h, cx + half_w, cy + half_h), min(half_w, 59 * scale), fill=color)


def boot():
    """A shape of its own pops onto each tube with a bounce and turns, then gives way to the containers of the face."""
    frames = []
    total = 7 * FPS
    for n in range(total):
        t = n / total
        image = Image.new("RGB", (STRIP, HEIGHT), SURFACE)
        draw = ImageDraw.Draw(image)
        for tube in range(6):
            lobes, depth = SHAPES[tube]
            appear = spring((t - 0.05 * tube) / 0.3)
            leave = min(1, max(0, (t - 0.55) / 0.1))
            size = 52 * appear * (1 - leave)
            if size > 1:
                draw.polygon(outline(centre(tube), HEIGHT / 2, size, lobes, depth, turn=t * 3), fill=CONTAINERS[tube])
            grow = spring((t - 0.62 - 0.03 * tube) / 0.3)
            if grow > 0:
                pill(draw, tube, CONTAINERS[tube], grow)
        frames.append(image)
    return frames


def screensaver():
    """A big shape on each tube turns, a turn in 9 seconds. One tube after another, each becomes the next shape while the color of
    the tube beside it spreads from its middle, like a ripple. After six changes the colors are back where they
    started, and the shapes with them."""
    seconds, changes, lag = 18, 6, 0.05  # lag: how much later each tube changes, in changes
    turns = 2  # whole turns of the shapes in a loop, so that it closes
    move = 0.4  # the part of a change that moves; the rest of it the shape only turns
    total = seconds * SAVER_FPS
    frames = []
    for n in range(total):
        image = Image.new("RGB", (STRIP, HEIGHT), SURFACE)
        draw = ImageDraw.Draw(image)
        for tube in range(6):
            place = (n / total * changes - lag * tube) % changes
            step = int(place)
            u = min(1.0, (place - step) / move)
            u = u * u * (3 - 2 * u)
            # Lobes cannot be half, so the shape goes round and then into the next one.
            lobes, depth = SHAPES[(tube + step) % 6] if u < 0.5 else SHAPES[(tube + step + 1) % 6]
            depth *= abs(1 - 2 * u)
            old, new = CONTAINERS[(tube + 6 - step) % 6], CONTAINERS[(tube + 5 - step) % 6]
            cx, cy = centre(tube), HEIGHT / 2
            path = outline(cx, cy, 54, lobes, depth, turn=2 * math.pi * turns * n / total)
            draw.polygon(path, fill=old)
            if u > 0:
                # The ripple of the new color, never past the edge of the shape.
                reach = 70 * u
                ripple = []
                for x, y in path:
                    r = math.hypot(x - cx, y - cy)
                    k = min(1.0, reach / r)
                    ripple.append((cx + (x - cx) * k, cy + (y - cy) * k))
                draw.polygon(ripple, fill=new)
        frames.append(image)
    return SAVER_FPS, frames


def countdown_end():
    """Soft shapes burst out of the middle of each tube, fall and turn."""
    rng = random.Random(16)
    total = 6 * FPS
    pieces = []
    for burst in range(3):
        for tube in range(6):
            for _ in range(3):
                angle = rng.uniform(-math.pi * 0.95, -math.pi * 0.05)
                speed = rng.uniform(150, 230)
                pieces.append({"tube": tube, "start": burst * 1.6 + rng.uniform(0, 0.3), "vx": math.cos(angle) * speed * 0.45,
                               "vy": math.sin(angle) * speed, "shape": rng.choice(SHAPES), "size": rng.uniform(12, 19),
                               "spin": rng.uniform(-3, 3), "color": rng.choice(CONTAINERS[:6] + [PRIMARY])})
    frames = []
    for n in range(total):
        seconds = n / FPS
        image = Image.new("RGB", (STRIP, HEIGHT), SURFACE)
        draw = ImageDraw.Draw(image)
        for piece in pieces:
            age = seconds - piece["start"]
            if age < 0:
                continue
            x = centre(piece["tube"]) + piece["vx"] * age
            y = HEIGHT / 2 + 20 + piece["vy"] * age + 70 * age * age
            if y - piece["size"] > HEIGHT:
                continue
            left = piece["tube"] * PITCH
            x = min(max(x, left + piece["size"]), left + WIDTH - piece["size"])  # each piece stays in its tube
            lobes, depth = piece["shape"]
            size = piece["size"] * spring(age / 0.4)
            draw.polygon(outline(x, y, size, lobes, depth, turn=piece["spin"] * age), fill=piece["color"])
        frames.append(image)
    return frames


def animations():
    """{role: frames of the whole strip}, at FPS."""
    return {"boot": boot(), "screensaver": screensaver(), "countdown_end": countdown_end()}


def face():
    """The ten digits: Poppins ExtraBold in the dark tone of a pastel pill, a color for each digit."""
    scale = 2  # drawn at twice the size and scaled down, for smooth digits
    font = ImageFont.truetype(str(FOLDER / "Poppins-ExtraBold.woff"), 150 * scale)
    digits = []
    for digit in range(10):
        image = Image.new("RGB", (WIDTH * scale, HEIGHT * scale), SURFACE)
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((8 * scale, 20 * scale, (WIDTH - 8) * scale, (HEIGHT - 20) * scale), 59 * scale, fill=CONTAINERS[digit])
        draw.text((WIDTH / 2 * scale, HEIGHT / 2 * scale + 5 * scale), str(digit), fill=ON[digit], font=font, anchor="mm")
        digits.append(image.resize((WIDTH, HEIGHT), Image.LANCZOS))
    return digits
