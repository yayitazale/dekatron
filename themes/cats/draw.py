# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Cats theme, under CC BY-SA 4.0 (themes/LICENSE).
"""Cats: a cat of our own in a few quiet strokes, cream on the night with amber eyes. tools/build_themes.py calls
animations() for the theme and face() for its clock face, which uses Fredoka (The Fredoka Project Authors, SIL Open
Font License, Fredoka-OFL.txt).

Two tones and sharp edges: little changes from one frame to the next, so the theme is small. The screensaver is the
pair of eyes of the startup, looking around in the dark.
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

NIGHT = (24, 22, 36)
CREAM, COCOA = (245, 225, 190), (90, 60, 50)
AMBER = (255, 190, 70)
PINK = (240, 150, 170)


def centre(tube):
    return tube * PITCH + WIDTH / 2


def night():
    return Image.new("RGB", (STRIP, HEIGHT), NIGHT)


def spring(t):
    """0 to 1 with an overshoot and a bounce back, like a spring that settles."""
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    return 1 - math.exp(-6 * t) * math.cos(9 * t)


def eye(draw, cx, cy, size=13, open_=1.0, look=0.0):
    """An amber eye with a slit pupil; open_ from 0 (shut, a line) to 1."""
    if open_ <= 0.15:
        draw.line((cx - size, cy, cx + size, cy), fill=AMBER, width=max(3, size // 5))
        return
    h = size * 0.85 * open_
    draw.ellipse((cx - size, cy - h, cx + size, cy + h), fill=AMBER)
    px = cx + look * size * 0.4
    draw.ellipse((px - size * 0.16, cy - h * 0.9, px + size * 0.16, cy + h * 0.9), fill=NIGHT)


def boot():
    """In the dark, a big cat opens its eyes, one in each of the two middle tubes, looks around and blinks."""
    total = 8 * FPS
    frames = []
    for n in range(total):
        t = n / total
        image = night()
        draw = ImageDraw.Draw(image)
        local = (t - 0.15) / 0.25
        if local > 0:
            open_ = min(1.0, local) ** 0.7
            if t > 0.55 and n % 30 < 3:  # a slow blink now and then
                open_ = 0.0
            look = math.sin((t - 0.5) * 6) if t > 0.5 else 0.0
            for tube in (2, 3):
                eye(draw, centre(tube), 112, 46, open_, look)
        frames.append(image)
    return frames


# Where the eyes look along the screensaver: (moment of the loop, from -1 left to 1 right), eased between them.
GAZE = [(0.0, 0.0), (0.08, 0.0), (0.16, -0.9), (0.3, -0.9), (0.4, 0.9), (0.52, 0.9), (0.6, 0.0), (0.72, 0.0),
        (0.78, 0.5), (0.88, 0.5), (0.94, 0.0), (1.0, 0.0)]
QUICK_BLINKS = (0.22, 0.47, 0.69)  # moments of a quick blink, of three frames
SLOW_BLINK = (0.8, 0.92)  # the slow blink of a calm cat: the eyes close, stay shut a moment and open


def gaze_at(t):
    for (t0, a), (t1, b) in zip(GAZE, GAZE[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
            return a + (b - a) * (0.5 - 0.5 * math.cos(math.pi * u))
    return 0.0


def screensaver():
    """The eyes of the startup in the dark, open the whole time: they look from side to side, blink now and then,
    and once a loop close slowly and open again, the way a calm cat does. It loops seamlessly."""
    total = 20 * FPS
    frames = []
    for n in range(total):
        t = n / total
        open_ = 1.0
        if any(0 <= n - round(blink * total) < 3 for blink in QUICK_BLINKS):
            open_ = 0.0
        start, end = SLOW_BLINK
        if start <= t <= end:
            u = (t - start) / (end - start)  # closes over the first third, stays shut, opens over the last third
            open_ = min(1.0, max(0.0, abs(3 * u - 1.5) - 0.5))
        image = night()
        draw = ImageDraw.Draw(image)
        for tube in (2, 3):
            eye(draw, centre(tube), 112, 46, open_, gaze_at(t))
        frames.append(image)
    return frames


def yarn(draw, cx, cy, r, colors, turn):
    """A ball of yarn: a disc with the bands of its thread, and a loose end."""
    main, band = colors
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=main)
    for k in range(3):
        a = turn + k * 1.05
        off = (k - 1) * r * 0.42
        x0, y0 = cx + math.cos(a + 1.57) * off, cy + math.sin(a + 1.57) * off
        span = math.sqrt(max(0.0, r * r - off * off)) * 0.92
        draw.line((x0 - math.cos(a) * span, y0 - math.sin(a) * span, x0 + math.cos(a) * span, y0 + math.sin(a) * span),
                  fill=band, width=max(2, round(r * 0.12)))
    draw.line((cx + r * 0.7, cy + r * 0.7, cx + r * 1.2, cy + r * 1.05, cx + r * 1.5, cy + r * 0.95), fill=main, width=max(2, round(r * 0.1)), joint="curve")


YARNS = [(CREAM, (210, 186, 150)), (AMBER, (205, 140, 40)), (PINK, (200, 110, 130)), ((170, 160, 210), (125, 115, 170))]


def countdown_end():
    """Balls of yarn pop up all over the six tubes with a bounce, stay a moment, and fall away one after another,
    turning as they go."""
    rng = random.Random(11)
    total = 6 * FPS
    balls = []
    for k in range(32):
        tube = k % 6 if k < 24 else rng.randrange(6)
        r = rng.choice((14, 18, 22, 28, 34))
        balls.append({"x": centre(tube) + rng.uniform(-(WIDTH / 2 - r - 8), WIDTH / 2 - r - 8), "y": rng.uniform(r + 10, HEIGHT - r - 40),
                      "r": r, "start": round(k * 1.7) + rng.randrange(3), "hold": rng.randrange(10, 18),
                      "colors": rng.choice(YARNS), "turn": rng.uniform(0, math.pi), "spin": rng.choice((-1, 1)) * rng.uniform(0.08, 0.16)})
    frames = []
    for n in range(total):
        image = night()
        draw = ImageDraw.Draw(image)
        for ball in balls:
            age = n - ball["start"]
            if age < 0:
                continue
            size = ball["r"] * spring(age / 12)
            fall = max(0, age - 12 - ball["hold"])  # frames since it let go
            y = ball["y"] + 0.9 * fall * fall
            if size > 2 and y - size < HEIGHT:
                yarn(draw, ball["x"], y, size, ball["colors"], ball["turn"] + ball["spin"] * fall)
        frames.append(image)
    return frames


def animations():
    """{role: frames of the whole strip}, at FPS."""
    return {"boot": boot(), "screensaver": screensaver(), "countdown_end": countdown_end()}


def face():
    """The ten digits: Fredoka in cocoa on a cream card with cat ears."""
    scale = 2  # drawn at twice the size and scaled down, for smooth digits
    font = ImageFont.truetype(str(FOLDER / "Fredoka-SemiBold.woff"), 145 * scale)
    digits = []
    for digit in range(10):
        image = Image.new("RGB", (WIDTH * scale, HEIGHT * scale), NIGHT)
        draw = ImageDraw.Draw(image)
        s = scale
        draw.polygon([(20 * s, 62 * s), (30 * s, 20 * s), (56 * s, 46 * s)], fill=CREAM)
        draw.polygon([(115 * s, 62 * s), (105 * s, 20 * s), (79 * s, 46 * s)], fill=CREAM)
        draw.polygon([(26 * s, 54 * s), (32 * s, 30 * s), (47 * s, 46 * s)], fill=PINK)
        draw.polygon([(109 * s, 54 * s), (103 * s, 30 * s), (88 * s, 46 * s)], fill=PINK)
        draw.rounded_rectangle((15 * s, 40 * s, (WIDTH - 15) * s, (HEIGHT - 20) * s), 30 * s, fill=CREAM)
        draw.text((WIDTH / 2 * s, (HEIGHT / 2 + 15) * s), str(digit), fill=COCOA, font=font, anchor="mm")
        digits.append(image.resize((WIDTH, HEIGHT), Image.LANCZOS))
    return digits
