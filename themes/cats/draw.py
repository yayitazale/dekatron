# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Cats theme, under CC BY-SA 4.0 (themes/LICENSE).
"""Cats: six cats of our own, one for each tube. tools/build_themes.py calls animations() for the theme and face()
for its clock face, which uses Fredoka (The Fredoka Project Authors, SIL Open Font License, Fredoka-OFL.txt).

The cats are flat shapes with sharp edges, which keep the colors few and the theme small.
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FPS = 15
WIDTH, HEIGHT = 135, 240  # one tube
PITCH = WIDTH + 112
STRIP = 5 * PITCH + WIDTH  # 1370
FOLDER = Path(__file__).parent

NIGHT = (24, 22, 36)
CREAM, COCOA = (245, 225, 190), (90, 60, 50)
PINK, NOSE = (240, 150, 170), (240, 130, 150)
YARN, YARN_LIGHT = (220, 60, 90), (250, 120, 150)
# Six coats, main and shade: ginger, grey, charcoal (a black cat would vanish on the night), cream, white, brown.
FURS = [((240, 150, 60), (200, 110, 40)), ((150, 155, 170), (110, 115, 130)), ((66, 63, 80), (44, 42, 56)),
        ((245, 225, 190), (215, 190, 150)), ((240, 240, 245), (200, 200, 215)), ((150, 100, 70), (110, 70, 50))]
EYES = [(140, 220, 90), (250, 200, 60), (140, 220, 90), (110, 190, 250), (110, 190, 250), (250, 200, 60)]


def centre(tube):
    return tube * PITCH + WIDTH / 2


def spring(t):
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    return 1 - math.exp(-6 * t) * math.cos(9 * t)


def head(draw, cx, cy, r, coat, eyes, blink=False, look=0.0, twitch=0.0):
    """A cat's head with ears, eyes that can blink or look aside, a nose and whiskers."""
    main, shade = coat
    for side in (-1, 1):
        lift = twitch if side == 1 else 0
        draw.polygon([(cx + side * r * 0.92, cy - r * 0.2), (cx + side * r * 0.78, cy - r * (1.25 + lift)), (cx + side * r * 0.18, cy - r * 0.75)], fill=main)
        draw.polygon([(cx + side * r * 0.72, cy - r * 0.42), (cx + side * r * 0.69, cy - r * (1.0 + lift)), (cx + side * r * 0.36, cy - r * 0.7)], fill=PINK)
    draw.ellipse((cx - r, cy - r * 0.85, cx + r, cy + r * 0.85), fill=main)
    draw.ellipse((cx - r * 0.45, cy + r * 0.1, cx + r * 0.45, cy + r * 0.62), fill=shade)  # the muzzle
    width = max(2, round(r * 0.07))
    for side in (-1, 1):
        ex = cx + side * r * 0.4
        if blink:
            draw.line((ex - r * 0.16, cy - r * 0.05, ex, cy + r * 0.03, ex + r * 0.16, cy - r * 0.05), fill=(20, 18, 24), width=width)
        else:
            draw.ellipse((ex - r * 0.17, cy - r * 0.24, ex + r * 0.17, cy + r * 0.12), fill=eyes)
            px = ex + look * r * 0.08
            draw.ellipse((px - r * 0.05, cy - r * 0.21, px + r * 0.05, cy + r * 0.09), fill=(15, 15, 15))
    draw.polygon([(cx - r * 0.1, cy + r * 0.16), (cx + r * 0.1, cy + r * 0.16), (cx, cy + r * 0.28)], fill=NOSE)
    whisker = (230, 230, 235) if sum(main) < 300 else (70, 60, 60)
    for side in (-1, 1):
        for k in (-1, 1):
            draw.line((cx + side * r * 0.3, cy + r * 0.3, cx + side * r * 1.05, cy + r * (0.24 + k * 0.12)), fill=whisker, width=max(1, round(r * 0.03)))


def body(draw, cx, top, r, coat, tail=0.0):
    """A sitting body under a head of radius r, with a tail that swings."""
    main, shade = coat
    draw.ellipse((cx - r * 0.85, top, cx + r * 0.85, top + r * 1.5), fill=main)
    draw.ellipse((cx - r * 0.4, top + r * 0.3, cx + r * 0.4, top + r * 1.3), fill=shade)
    tx = cx + r * 0.8 + math.sin(tail) * r * 0.3
    draw.line((cx + r * 0.6, top + r * 1.3, cx + r * 1.0, top + r * 1.1, tx, top + r * 0.4), fill=main, width=max(3, round(r * 0.18)), joint="curve")


def paw(draw, cx, cy, s, color):
    draw.ellipse((cx - s, cy - s * 0.6, cx + s, cy + s * 0.9), fill=color)
    for dx, dy in ((-1.1, -1.1), (-0.4, -1.6), (0.4, -1.6), (1.1, -1.1)):
        draw.ellipse((cx + dx * s - s * 0.35, cy + dy * s - s * 0.4, cx + dx * s + s * 0.35, cy + dy * s + s * 0.4), fill=color)


def boot():
    """Six cats peek up from the bottom of the tubes one after another, look around and blink."""
    total = 8 * FPS
    heights = [150, 120, 160, 110, 140, 125]  # how far up each one comes
    frames = []
    for n in range(total):
        t = n / total
        image = Image.new("RGB", (STRIP, HEIGHT), NIGHT)
        draw = ImageDraw.Draw(image)
        for tube in range(6):
            rise = spring((t - 0.08 * tube) / 0.25)
            if rise <= 0:
                continue
            cy = HEIGHT + 60 - heights[tube] * rise
            blink = (n + tube * 7) % 40 < 3 and t > 0.5
            look = math.sin(t * 6 + tube) if t > 0.55 else 0
            twitch = 0.12 if (n + tube * 11) % 33 < 2 else 0
            head(draw, centre(tube), cy, 50, FURS[tube], EYES[tube], blink, look, twitch)
        frames.append(image)
    return frames


def connecting():
    """A ball of yarn rolls across the tubes leaving its thread, and the ginger cat runs after it. One pass a loop."""
    total = 6 * FPS
    span = STRIP + 260
    floor = HEIGHT - 40
    frames = []
    for n in range(total):
        t = n / total
        image = Image.new("RGB", (STRIP, HEIGHT), NIGHT)
        draw = ImageDraw.Draw(image)
        ball = -40 + span * t
        draw.line((-10, floor + 12, ball, floor + 12), fill=YARN, width=3)
        draw.ellipse((ball - 26, floor - 14, ball + 26, floor + 38), fill=YARN)
        turn = ball / 26
        for k in range(3):
            a = turn + k * 2.1
            draw.line((ball + math.cos(a) * 22, floor + 12 + math.sin(a) * 22, ball - math.cos(a) * 22, floor + 12 - math.sin(a) * 22), fill=YARN_LIGHT, width=3)
        cat = ball - 190
        hop = abs(math.sin(n * 0.7)) * 14
        body(draw, cat, floor - 40 - hop, 40, FURS[0], tail=n * 0.6)
        head(draw, cat + 12, floor - 52 - hop, 36, FURS[0], EYES[0], look=1.0)
        frames.append(image)
    return frames


def online():
    """Paw prints walk across the six tubes, and a heart pops up over each tube in turn."""
    total = 3 * FPS
    steps = [(centre(tube) + side * 22, 190 - 60 * k - side * 10, tube * 6 + k * 2) for tube in range(6) for k, side in enumerate((-1, 1))]
    frames = []
    for n in range(total):
        image = Image.new("RGB", (STRIP, HEIGHT), NIGHT)
        draw = ImageDraw.Draw(image)
        for x, y, start in steps:
            if n >= start:
                paw(draw, x, y, 12, CREAM)
        for tube in range(6):
            age = n - (tube * 6 + 8)
            if age >= 0:
                size = 18 * spring(age / 10)
                cx, cy = centre(tube), 40
                draw.ellipse((cx - size, cy - size * 0.6, cx, cy + size * 0.4), fill=YARN_LIGHT)
                draw.ellipse((cx, cy - size * 0.6, cx + size, cy + size * 0.4), fill=YARN_LIGHT)
                draw.polygon([(cx - size * 0.95, cy), (cx + size * 0.95, cy), (cx, cy + size)], fill=YARN_LIGHT)
        frames.append(image)
    return frames


def countdown_end():
    """The six cats jump up with joy, one after another, with little sparks around them."""
    total = 6 * FPS
    frames = []
    for n in range(total):
        image = Image.new("RGB", (STRIP, HEIGHT), NIGHT)
        draw = ImageDraw.Draw(image)
        for tube in range(6):
            # Each cat jumps every 15 frames, which divides the length of the clip: its poses come back exactly, and
            # the clock stores each one once.
            period = 15
            phase = ((n + tube * 5) % period) / period
            jump = math.sin(math.pi * phase) * 70
            base = HEIGHT - 95
            cx = centre(tube)
            body(draw, cx, base - jump + 30, 38, FURS[tube], tail=2 * math.pi * phase)
            head(draw, cx, base - jump, 40, FURS[tube], EYES[tube], blink=phase > 0.4 and phase < 0.6)
            if 0.35 < phase < 0.7:
                for k in range(6):
                    a = k * math.pi / 3 + tube
                    sx, sy = cx + math.cos(a) * 58, base - jump - 10 + math.sin(a) * 48
                    draw.line((sx - 4, sy, sx + 4, sy), fill=(255, 220, 90), width=3)
                    draw.line((sx, sy - 4, sx, sy + 4), fill=(255, 220, 90), width=3)
        frames.append(image)
    return frames


def animations():
    """{role: frames of the whole strip}, at FPS."""
    return {"boot": boot(), "connecting": connecting(), "online": online(), "countdown_end": countdown_end()}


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
