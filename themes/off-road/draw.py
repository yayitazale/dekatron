# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Off Road theme, under CC BY-SA 4.0 (themes/LICENSE).
"""Off Road: a 4x4 of our own over the hills, in sand, mud and rust on the dusk. tools/build_themes.py calls
animations() for the theme and face() for its clock face, which uses Staatliches (The Staatliches Project Authors,
SIL Open Font License, Staatliches-OFL.txt).

The 4x4 is generic, a rounded cab with a roof rack, big tyres and a spare wheel, and is not modelled on any real
one. The ground is made of waves whose lengths divide the loop, so it rolls by and comes back exactly.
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

DUSK = (30, 26, 24)
EARTH = (52, 40, 30)
SAND = (226, 196, 150)
MUD, MUD_LIGHT = (110, 78, 52), (140, 100, 66)
RUST = (205, 100, 50)
TYRE = (20, 18, 16)
DUST = (80, 66, 52)
CONTOUR = (60, 54, 46)
LOOP = 1440  # the ground repeats every this many pixels
TRUCK = 0.7  # the size of the 4x4: 100 pixels long, so it always fits in one tube of 135
# From its wheels' x to the middle of the 4x4, spare wheel included, and 4 pixels more because it reaches further
# forward than back when it tilts on a bump.
TRUCK_MIDDLE = -5.5 * TRUCK + 4


def centre(tube):
    return tube * PITCH + WIDTH / 2


def ground(x, shift=0.0):
    """The height of the ground at x, with the ground moved left by shift."""
    u = 2 * math.pi * (x + shift) / LOOP
    return 186 - 22 * math.sin(3 * u) - 9 * math.sin(10 * u + 1.0)


def slope(x, shift=0.0):
    return math.atan2(ground(x + 20, shift) - ground(x - 20, shift), 40)


def land(draw, shift=0.0):
    points = [(x, ground(x, shift)) for x in range(0, STRIP + 6, 6)]
    draw.polygon(points + [(STRIP, HEIGHT), (0, HEIGHT)], fill=EARTH)
    draw.line(points, fill=SAND, width=2)


def truck(draw, x, base, tilt=0.0, scale=TRUCK):
    """The 4x4 facing right, its wheels on base at x, turned by tilt."""
    s = scale

    def at(px, py):
        ox, oy = px * s, py * s
        return (x + ox * math.cos(tilt) - oy * math.sin(tilt), base + ox * math.sin(tilt) + oy * math.cos(tilt))

    draw.polygon([at(px, py) for px, py in ((-62, -22), (-62, -48), (-8, -50), (6, -76), (46, -76), (60, -50), (66, -44), (66, -22))], fill=SAND)
    draw.polygon([at(px, py) for px, py in ((12, -70), (42, -70), (52, -52), (6, -52))], fill=DUSK)  # the window
    draw.line([at(2, -82), at(50, -82)], fill=SAND, width=max(3, round(4 * s)))  # the roof rack
    draw.line([at(10, -82), at(10, -76)], fill=SAND, width=3)
    draw.line([at(42, -82), at(42, -76)], fill=SAND, width=3)
    spare = at(-68, -38)
    draw.ellipse((spare[0] - 9 * s, spare[1] - 12 * s, spare[0] + 9 * s, spare[1] + 12 * s), fill=TYRE)
    for wx in (-38, 42):
        c = at(wx, -16)
        draw.ellipse((c[0] - 18 * s, c[1] - 18 * s, c[0] + 18 * s, c[1] + 18 * s), fill=TYRE)
        draw.ellipse((c[0] - 7 * s, c[1] - 7 * s, c[0] + 7 * s, c[1] + 7 * s), fill=SAND)


def boot():
    """The sun comes up over the hills in the fourth tube, and the 4x4 drives in to the second."""
    total = 8 * FPS
    frames = []
    for n in range(total):
        t = n / total
        image = Image.new("RGB", (STRIP, HEIGHT), DUSK)
        draw = ImageDraw.Draw(image)
        sun = 200 - 100 * min(1.0, t / 0.6)
        cx = centre(3)
        draw.ellipse((cx - 40, sun - 40, cx + 40, sun + 40), fill=RUST)
        land(draw)
        if t > 0.35:
            u = min(1.0, (t - 0.35) / 0.5)
            x = -80 + (centre(1) - TRUCK_MIDDLE + 80) * (1 - (1 - u) ** 2)
            truck(draw, x, ground(x) + 2, slope(x))
        frames.append(image)
    return frames


def screensaver():
    """The ground rolls by under the 4x4 in the third tube; it bounces over the bumps and leaves dust behind."""
    total = 6 * FPS
    frames = []
    for n in range(total):
        shift = LOOP * n / total
        image = Image.new("RGB", (STRIP, HEIGHT), DUSK)
        draw = ImageDraw.Draw(image)
        land(draw, shift)
        x = centre(2) - TRUCK_MIDDLE
        bounce = abs(math.sin(n * 0.9)) * 4
        for k in range(5):  # the dust, puffs that drift back and fade into the dusk
            age = (n + k * 3) % 15
            px = x - 52 - age * 6
            py = ground(px, shift) - 9 - age * 1.5
            r = 4 + age * 0.6
            color = tuple(round(d + (c - d) * (1 - age / 15)) for c, d in zip(DUST, DUSK))
            draw.ellipse((px - r, py - r, px + r, py + r), fill=color)
        truck(draw, x, ground(x, shift) - bounce, slope(x, shift))
        frames.append(image)
    return frames


def slope_of(level, x):
    return math.atan2(level(x + 20) - level(x - 20), 40)


def countdown_end():
    """The 4x4 drives through a puddle in the middle and a burst of mud flies up over the tubes."""
    total = 6 * FPS
    rng = random.Random(8)
    puddle = centre(2) + 40
    blobs = [(rng.uniform(-1.2, 1.2), rng.uniform(0.6, 1.3), rng.uniform(5, 13), rng.choice((MUD, MUD_LIGHT, RUST))) for _ in range(48)]
    frames = []
    for n in range(total):
        t = n / total
        image = Image.new("RGB", (STRIP, HEIGHT), DUSK)
        draw = ImageDraw.Draw(image)
        land(draw)
        base = ground(puddle)
        draw.ellipse((puddle - 70, base - 6, puddle + 70, base + 10), fill=MUD)
        splash = (t - 0.3) / 0.6
        if 0 < splash < 1:
            for dx, speed, r, color in blobs:
                x = puddle + dx * splash * 520
                y = base - math.sin(math.pi * splash) * 105 * speed + splash * splash * 30
                draw.ellipse((x - r, y - r, x + r, y + r), fill=color)
        x = -80 + (STRIP + 200) * min(1.0, t / 0.75)
        if x < STRIP + 100:
            truck(draw, x, ground(x) + 2, slope(x))
        frames.append(image)
    return frames


def animations():
    """{role: frames of the whole strip}, at FPS."""
    return {"boot": boot(), "screensaver": screensaver(), "countdown_end": countdown_end()}


def face():
    """The ten digits: Staatliches in sand over the contour lines of a map."""
    scale = 2  # drawn at twice the size and scaled down, for smooth digits
    font = ImageFont.truetype(str(FOLDER / "Staatliches-Regular.woff"), 180 * scale)
    digits = []
    for digit in range(10):
        image = Image.new("RGB", (WIDTH * scale, HEIGHT * scale), DUSK)
        draw = ImageDraw.Draw(image)
        for k in range(9):
            draw.line([(x, (30 + k * 24 + math.sin(x / (20 * scale) + k * 0.7) * 7) * scale) for x in range(0, WIDTH * scale + 6, 6)],
                      fill=CONTOUR, width=2 * scale)
        draw.text((WIDTH / 2 * scale, HEIGHT / 2 * scale), str(digit), fill=SAND, font=font, anchor="mm")
        digits.append(image.resize((WIDTH, HEIGHT), Image.LANCZOS))
    return digits
