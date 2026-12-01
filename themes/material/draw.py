# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Material theme, under CC BY-SA 4.0 (themes/LICENSE).
"""Material: flat shapes in solid colors on a dark surface. tools/build_themes.py calls animations() for the theme
and face() for its clock face, which uses Poppins ExtraBold (The Poppins Project Authors, SIL Open Font License,
Poppins-OFL.txt).

The shapes have sharp edges, which keep the colors flat and the theme small, and the background stays still, so
the clock stores only the shapes that move. The face is drawn at twice the size and scaled down, for smooth digits.
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FPS = 15
WIDTH, HEIGHT = 135, 240  # one tube
PITCH = WIDTH + 112
STRIP = 5 * PITCH + WIDTH  # 1370
SS = 1  # sharp edges: flat colors in long runs are what the clock stores cheaply
FOLDER = Path(__file__).parent

SURFACE = (18, 18, 22)
WHITE = (250, 250, 250)
# Six colors for the tubes, and four more so that each of the ten digits of the face has its own.
TUBES = [(63, 81, 181), (233, 30, 99), (0, 150, 136), (255, 160, 0), (103, 58, 183), (124, 179, 66)]
DIGITS = [(233, 30, 99), (63, 81, 181), (124, 179, 66), (0, 150, 136), (103, 58, 183), (255, 160, 0),
          (255, 87, 34), (0, 172, 193), (96, 125, 139), (244, 67, 54)]


def centre(tube):
    return tube * PITCH + WIDTH / 2


def canvas(color=SURFACE):
    return Image.new("RGB", (STRIP * SS, HEIGHT * SS), color)


def finish(image):
    return image.resize((STRIP, HEIGHT), Image.LANCZOS)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def card(draw, tube, color, lift=0.0, scale=1.0):
    """The card of a tube, as on the face: a rounded rectangle that can rise into place and grow."""
    cx = centre(tube) * SS
    half_w, half_h = 56 * scale * SS, 96 * scale * SS
    cy = (HEIGHT / 2 + lift) * SS
    draw.rounded_rectangle((cx - half_w, cy - half_h, cx + half_w, cy + half_h), 16 * SS * scale, fill=color)


def boot():
    """Rings of color open from the centre one after another, then a card rises on each tube."""
    frames = []
    total = 8 * FPS
    middle = STRIP / 2 * SS
    for n in range(total):
        t = n / total
        image = canvas()
        draw = ImageDraw.Draw(image)
        for k, color in enumerate(TUBES):
            start = 0.06 * k
            grow = ease((t - start) / 0.4)
            if grow > 0:
                radius = grow * 760 * SS
                draw.ellipse((middle - radius, HEIGHT * SS / 2 - radius, middle + radius, HEIGHT * SS / 2 + radius), fill=color)
        if t > 0.55:  # the last ring makes way for the surface and the cards
            fade = ease((t - 0.55) / 0.1)
            if fade >= 1:
                image = canvas()
                draw = ImageDraw.Draw(image)
            for tube, color in enumerate(TUBES):
                rise = ease((t - 0.62 - 0.03 * tube) / 0.15)
                if rise > 0 and fade >= 1:
                    card(draw, tube, color, lift=(1 - rise) * 160)
        frames.append(finish(image))
    return frames


def connecting():
    """A progress ring on each tube that grows, shrinks and turns, as Material does while it waits."""
    frames = []
    total = 4 * FPS  # one turn of the loop
    for n in range(total):
        t = n / total
        image = canvas()
        draw = ImageDraw.Draw(image)
        for tube, color in enumerate(TUBES):
            phase = (t + tube / 6) % 1
            turn = 360 * phase + 120 * math.sin(2 * math.pi * phase)
            length = 40 + 220 * (0.5 - 0.5 * math.cos(2 * math.pi * phase))
            cx, cy, r = centre(tube) * SS, HEIGHT / 2 * SS, 44 * SS
            draw.arc((cx - r, cy - r, cx + r, cy + r), turn, turn + length, fill=color, width=10 * SS)
        frames.append(finish(image))
    return frames


def online():
    """A circle opens on each tube, one after another, and a check is drawn in it."""
    frames = []
    total = 3 * FPS
    green = TUBES[5]
    for n in range(total):
        t = n / total
        image = canvas()
        draw = ImageDraw.Draw(image)
        for tube in range(6):
            local = (t - 0.06 * tube) / 0.55
            if local <= 0:
                continue
            cx, cy = centre(tube) * SS, HEIGHT / 2 * SS
            r = 52 * SS * ease(local / 0.5)
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=green)
            stroke = ease((local - 0.45) / 0.55)
            if stroke > 0:
                a, b, c = (cx - 24 * SS, cy + 2 * SS), (cx - 7 * SS, cy + 19 * SS), (cx + 26 * SS, cy - 16 * SS)
                first = min(1, stroke * 2.5)
                points = [a, (a[0] + (b[0] - a[0]) * first, a[1] + (b[1] - a[1]) * first)]
                if stroke > 0.4:
                    second = (stroke - 0.4) / 0.6
                    points.append((b[0] + (c[0] - b[0]) * second, b[1] + (c[1] - b[1]) * second))
                draw.line(points, fill=WHITE, width=11 * SS, joint="curve")
        frames.append(finish(image))
    return frames


def countdown_end():
    """Confetti of circles, squares and triangles falls and turns over the six tubes."""
    rng = random.Random(7)
    total = 6 * FPS
    pieces = []
    for _ in range(30):
        tube = rng.randrange(6)
        pieces.append({"x": tube * PITCH + rng.uniform(12, WIDTH - 12), "start": rng.uniform(-0.2, 0.75), "speed": rng.uniform(0.8, 1.3),
                       "size": rng.uniform(9, 16), "spin": rng.uniform(-1, 1), "shape": rng.randrange(3),
                       "color": rng.choice(TUBES), "drift": rng.uniform(-14, 14)})
    frames = []
    for n in range(total):
        t = n / total
        image = canvas()
        draw = ImageDraw.Draw(image)
        for piece in pieces:
            fall = (t - piece["start"]) * piece["speed"]
            if not 0 <= fall <= 1.2:
                continue
            y = -20 + fall * (HEIGHT + 40)
            x = piece["x"] + piece["drift"] * math.sin(fall * 6)
            size, angle = piece["size"] * SS, piece["spin"] * fall * 9
            px, py = x * SS, y * SS
            if piece["shape"] == 0:
                draw.ellipse((px - size / 2, py - size / 2, px + size / 2, py + size / 2), fill=piece["color"])
            else:
                corners = 4 if piece["shape"] == 1 else 3
                points = [(px + math.cos(angle + 2 * math.pi * k / corners) * size * 0.7,
                           py + math.sin(angle + 2 * math.pi * k / corners) * size * 0.7) for k in range(corners)]
                draw.polygon(points, fill=piece["color"])
        frames.append(finish(image))
    return frames


def animations():
    """{role: frames of the whole strip}, at FPS."""
    return {"boot": boot(), "connecting": connecting(), "online": online(), "countdown_end": countdown_end()}


def face():
    """The ten digits: Poppins ExtraBold in white on a card of its own color, on the dark surface."""
    SS = 2
    font = ImageFont.truetype(str(FOLDER / "Poppins-ExtraBold.woff"), 150 * SS)
    digits = []
    for digit, color in enumerate(DIGITS):
        image = Image.new("RGB", (WIDTH * SS, HEIGHT * SS), SURFACE)
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((10 * SS, 24 * SS, (WIDTH - 10) * SS, (HEIGHT - 24) * SS), 14 * SS, fill=color)
        draw.text((WIDTH / 2 * SS, HEIGHT / 2 * SS + 6 * SS), str(digit), fill=WHITE, font=font, anchor="mm")
        digits.append(image.resize((WIDTH, HEIGHT), Image.LANCZOS))
    return digits
