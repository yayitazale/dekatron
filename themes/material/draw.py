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


def morph(phase):
    """The shape of the loading indicator at a phase: it goes through SHAPES[:4] and back to the first."""
    sequence = SHAPES[:4]
    index = int(phase * len(sequence)) % len(sequence)
    u = phase * len(sequence) % 1
    u = u * u * (3 - 2 * u)
    (k0, d0), (k1, d1) = sequence[index], sequence[(index + 1) % len(sequence)]
    # Lobes cannot be half, so the depth goes down to round and up again into the next shape.
    if u < 0.5:
        return k0, d0 * (1 - 2 * u)
    return k1, d1 * (2 * u - 1)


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


def connecting():
    """The loading indicator: one shape that morphs and turns in a circle, on the six tubes at once."""
    frames = []
    total = 4 * FPS  # one turn of the loop, which comes back to where it started
    for n in range(total):
        phase = n / total
        image = Image.new("RGB", (STRIP, HEIGHT), SURFACE)
        draw = ImageDraw.Draw(image)
        lobes, depth = morph(phase)
        for tube in range(6):
            cx, cy = centre(tube), HEIGHT / 2
            draw.ellipse((cx - 50, cy - 50, cx + 50, cy + 50), fill=PRIMARY_CONTAINER)
            draw.polygon(outline(cx, cy, 31, lobes, depth, turn=2 * math.pi * phase), fill=PRIMARY)
        frames.append(image)
    return frames


def online():
    """A scalloped badge pops up on every tube with a bounce, and a check is drawn in it."""
    frames = []
    total = 3 * FPS
    for n in range(total):
        t = n / total
        image = Image.new("RGB", (STRIP, HEIGHT), SURFACE)
        draw = ImageDraw.Draw(image)
        size = 48 * spring(t / 0.45)
        stroke = min(1, max(0, (t - 0.3) / 0.35))
        for tube in range(6):
            cx, cy = centre(tube), HEIGHT / 2
            if size > 1:
                draw.polygon(outline(cx, cy, size, 12, 0.06, turn=t), fill=SUCCESS)
            if stroke > 0:
                a, b, c = (cx - 23, cy + 2), (cx - 7, cy + 18), (cx + 25, cy - 17)
                first = min(1, stroke * 2.5)
                points = [a, (a[0] + (b[0] - a[0]) * first, a[1] + (b[1] - a[1]) * first)]
                if stroke > 0.4:
                    second = (stroke - 0.4) / 0.6
                    points.append((b[0] + (c[0] - b[0]) * second, b[1] + (c[1] - b[1]) * second))
                draw.line(points, fill=ON_SUCCESS, width=13, joint="curve")
        frames.append(image)
    return frames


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
    return {"boot": boot(), "connecting": connecting(), "online": online(), "countdown_end": countdown_end()}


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
