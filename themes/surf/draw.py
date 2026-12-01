# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Surf theme, under CC BY-SA 4.0 (themes/LICENSE).
"""Surf: the sea in a few lines, deep blue with a sunset orange. tools/build_themes.py calls animations() for the
theme and face() for its clock face, which uses Righteous (Astigmatic, SIL Open Font License, Righteous-OFL.txt).

Lines rather than filled shapes, and swells that come back exactly every second or two, keep the theme small.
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

DEEP = (8, 30, 48)
OCEAN, SWELL = (20, 110, 140), (40, 150, 170)
FOAM, SAND, SUN = (230, 245, 245), (240, 215, 170), (255, 150, 90)
HORIZON = 150


def centre(tube):
    return tube * PITCH + WIDTH / 2


def sea():
    return Image.new("RGB", (STRIP, HEIGHT), DEEP)


def wavy(draw, y, amplitude, length, phase, color, width=3, left=0, right=STRIP):
    draw.line([(x, y + math.sin(x / length + phase) * amplitude) for x in range(left, right + 6, 6)], fill=color, width=width)


def boot():
    """The sun goes down in the third tube while the sea moves in all six."""
    total = 8 * FPS
    frames = []
    for n in range(total):
        t = n / total
        image = sea()
        draw = ImageDraw.Draw(image)
        cx = centre(2)
        sink = -40 + 100 * min(1.0, t / 0.85)  # from above the horizon to below it
        r = 50
        draw.ellipse((cx - r, HORIZON - 50 + sink - r, cx + r, HORIZON - 50 + sink + r), fill=SUN)
        draw.rectangle((0, HORIZON, STRIP, HEIGHT), fill=DEEP)  # the sea hides what has set
        draw.line((0, HORIZON, STRIP, HORIZON), fill=SAND, width=2)
        phase = 2 * math.pi * (n % 30) / 30  # the swell comes back every two seconds
        for k in range(4):
            wavy(draw, 172 + k * 18, 4, 30, phase + k, OCEAN)
        frames.append(image)
    return frames


def connecting():
    """Three lines of swell roll across the six tubes; the loop comes back exactly."""
    total = 6 * FPS
    frames = []
    for n in range(total):
        phase = 2 * math.pi * n / total
        image = sea()
        draw = ImageDraw.Draw(image)
        for k, color in enumerate((OCEAN, SWELL, FOAM)):
            wavy(draw, 110 + k * 32, 22, 60, k * 1.3 - phase * (k + 1), color, width=4)
        frames.append(image)
    return frames


def surfer(draw, x, y, lean=0.0):
    """A surfer in a few strokes, standing on a board, facing right."""
    draw.line((x - 42, y + 2, x + 42, y - 6), fill=SAND, width=7)
    hip = (x + 1 + lean * 6, y - 26)
    head = (x + 5 + lean * 10, y - 65)
    draw.ellipse((head[0] - 9, head[1] - 9, head[0] + 9, head[1] + 9), fill=FOAM)
    draw.line((head[0] - 1, head[1] + 9, hip[0], hip[1]), fill=FOAM, width=8)
    draw.line((hip[0], hip[1], x - 16, y - 4), fill=FOAM, width=7)
    draw.line((hip[0], hip[1], x + 18, y - 8), fill=FOAM, width=7)
    shoulder = (head[0] - 2, head[1] + 17)
    draw.line((shoulder[0], shoulder[1], shoulder[0] - 30, shoulder[1] + 6 - lean * 6), fill=FOAM, width=5)
    draw.line((shoulder[0], shoulder[1], shoulder[0] + 28, shoulder[1] - 8 + lean * 6), fill=FOAM, width=5)


def online():
    """A wave rises and runs across the tubes with a surfer on its crest, then the sea settles."""
    total = 4 * FPS
    frames = []
    for n in range(total):
        t = n / total
        image = sea()
        draw = ImageDraw.Draw(image)
        crest = -80 + (STRIP + 160) * t
        height = 70 * math.sin(math.pi * min(1.0, t * 1.1))

        def level(x):
            return 200 - height * math.exp(-((x - crest) / 160) ** 2)

        points = [(x, level(x)) for x in range(0, STRIP + 6, 6)]
        draw.line(points, fill=FOAM, width=4)
        draw.line([(x, y + 16) for x, y in points], fill=SWELL, width=3)
        draw.line([(x, y + 30) for x, y in points], fill=OCEAN, width=3)
        if 0 < crest < STRIP:
            surfer(draw, crest + 20, level(crest + 20) - 2, lean=math.sin(n / 4))
        frames.append(image)
    return frames


def countdown_end():
    """The sea swells up in the middle of the clock, its lip curls over and it breaks into foam that flies over
    the tubes, then the water goes back down."""
    total = 6 * FPS
    rng = random.Random(4)
    spray = [(rng.uniform(-1, 1), rng.uniform(0.5, 1.2), rng.randrange(3, 6)) for _ in range(40)]
    mid = centre(2) - 30  # the crest, inside the third tube so that the lip curls where it can be seen
    frames = []
    for n in range(total):
        t = n / total
        image = sea()
        draw = ImageDraw.Draw(image)
        rise = math.sin(math.pi * min(1.0, t / 0.8)) if t < 0.8 else 0.0
        phase = 2 * math.pi * (n % 15) / 15

        def level(x):
            return 212 - 120 * rise * math.exp(-((x - mid) / 330) ** 2) + math.sin(x / 28 + phase) * 3

        surface = [(x, level(x)) for x in range(0, STRIP + 6, 6)]
        draw.polygon(surface + [(STRIP, HEIGHT), (0, HEIGHT)], fill=OCEAN)
        draw.line(surface, fill=FOAM, width=3)
        if 0.25 < t < 0.75:  # the lip curls forward over the crest, to the right
            u = (t - 0.25) / 0.5
            crest = (mid, level(mid))
            reach = 160 * min(1.0, u * 1.6)
            lip = []
            for k in range(14):
                a = math.pi * k / 13 * min(1.0, u * 1.6)
                lip.append((crest[0] + math.sin(a) * reach * 0.55, crest[1] - math.sin(a) * 60 + (1 - math.cos(a)) * 40))
            draw.line([crest] + lip, fill=FOAM, width=10, joint="curve")
            if u > 0.5:  # where it lands, the foam flies
                v = (u - 0.5) / 0.5
                for dx, speed, size in spray:
                    x = crest[0] + 100 + (dx + 1) * v * 420
                    y = level(x) - math.sin(math.pi * min(1.0, v * 1.3)) * 70 * speed
                    draw.ellipse((x - size, y - size, x + size, y + size), fill=FOAM)
        frames.append(image)
    return frames


def animations():
    """{role: frames of the whole strip}, at FPS."""
    return {"boot": boot(), "connecting": connecting(), "online": online(), "countdown_end": countdown_end()}


def face():
    """The ten digits: Righteous in sunset orange over a line of swell, on the deep blue."""
    scale = 2  # drawn at twice the size and scaled down, for smooth digits
    font = ImageFont.truetype(str(FOLDER / "Righteous-Regular.woff"), 132 * scale)
    digits = []
    for digit in range(10):
        image = Image.new("RGB", (WIDTH * scale, HEIGHT * scale), DEEP)
        draw = ImageDraw.Draw(image)
        draw.text((WIDTH / 2 * scale, (HEIGHT / 2 - 8) * scale), str(digit), fill=SUN, font=font, anchor="mm")
        draw.line([(x, (HEIGHT / 2 + 78) * scale + math.sin(x / (11 * scale)) * 5 * scale) for x in range(0, WIDTH * scale + 4, 4)],
                  fill=OCEAN, width=5 * scale)
        digits.append(image.resize((WIDTH, HEIGHT), Image.LANCZOS))
    return digits
