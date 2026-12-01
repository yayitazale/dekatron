# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Cats theme, under CC BY-SA 4.0 (themes/LICENSE).
"""Cats: a cat of our own in a few quiet strokes, cream on the night with amber eyes. tools/build_themes.py calls
animations() for the theme and face() for its clock face, which uses Fredoka (The Fredoka Project Authors, SIL Open
Font License, Fredoka-OFL.txt).

Two tones and sharp edges: little changes from one frame to the next, so the theme is small.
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
AMBER = (255, 190, 70)
PINK = (240, 150, 170)


def centre(tube):
    return tube * PITCH + WIDTH / 2


def night():
    return Image.new("RGB", (STRIP, HEIGHT), NIGHT)


def eye(draw, cx, cy, open_=1.0, look=0.0):
    """An amber eye with a slit pupil; open_ from 0 (shut, a line) to 1."""
    if open_ <= 0.15:
        draw.line((cx - 13, cy, cx + 13, cy), fill=AMBER, width=3)
        return
    h = 11 * open_
    draw.ellipse((cx - 13, cy - h, cx + 13, cy + h), fill=AMBER)
    px = cx + look * 5
    draw.ellipse((px - 2, cy - h * 0.9, px + 2, cy + h * 0.9), fill=NIGHT)


def walking_cat(draw, x, base, step, scale=1.0):
    """The side silhouette of a cat walking to the right, x at its chest and base under its paws; step moves its legs
    and tail."""
    s = scale
    width = max(4, round(9 * s))
    swing = math.sin(step) * 10 * s
    for leg, sign in ((x - 40 * s, 1), (x - 28 * s, -1), (x + 6 * s, -1), (x + 18 * s, 1)):  # legs, behind the body
        draw.line((leg, base - 34 * s, leg + sign * swing, base - 3 * s), fill=CREAM, width=width)
        draw.ellipse((leg + sign * swing - width * 0.6, base - 5 * s, leg + sign * swing + width * 0.9, base + 1 * s), fill=CREAM)
    draw.ellipse((x - 52 * s, base - 62 * s, x + 28 * s, base - 26 * s), fill=CREAM)  # body
    draw.ellipse((x + 4 * s, base - 70 * s, x + 30 * s, base - 40 * s), fill=CREAM)  # chest and neck
    hx, hy = x + 32 * s, base - 72 * s
    draw.ellipse((hx - 19 * s, hy - 16 * s, hx + 19 * s, hy + 16 * s), fill=CREAM)  # head
    draw.polygon([(hx - 16 * s, hy - 6 * s), (hx - 12 * s, hy - 31 * s), (hx - 1 * s, hy - 13 * s)], fill=CREAM)
    draw.polygon([(hx + 3 * s, hy - 13 * s), (hx + 14 * s, hy - 30 * s), (hx + 17 * s, hy - 5 * s)], fill=CREAM)
    draw.ellipse((hx + 6 * s, hy - 4 * s, hx + 12 * s, hy + 2 * s), fill=NIGHT)  # the eye, a hole in the cream
    sway = math.sin(step / 2) * 8 * s
    tail = [(x - 50 * s, base - 50 * s), (x - 68 * s, base - 58 * s), (x - 76 * s, base - 78 * s),
            (x - 70 * s + sway, base - 96 * s), (x - 58 * s + sway * 1.4, base - 102 * s)]
    draw.line(tail, fill=CREAM, width=width, joint="curve")
    draw.ellipse((tail[-1][0] - width / 2, tail[-1][1] - width / 2, tail[-1][0] + width / 2, tail[-1][1] + width / 2), fill=CREAM)


def boot():
    """In the dark, a pair of eyes opens in each tube one after another, looks around and blinks."""
    total = 8 * FPS
    frames = []
    for n in range(total):
        t = n / total
        image = night()
        draw = ImageDraw.Draw(image)
        for tube in range(6):
            local = (t - 0.1 * tube) / 0.18
            if local <= 0:
                continue
            open_ = min(1.0, local)
            if t > 0.75 and (n + tube * 5) % 24 < 3:  # a slow blink now and then
                open_ = 0.0
            look = math.sin(t * 5 + tube * 1.7) if t > 0.6 else 0.0
            cx, cy = centre(tube), 110 + (tube % 3 - 1) * 14
            eye(draw, cx - 24, cy, open_, look)
            eye(draw, cx + 24, cy, open_, look)
        frames.append(image)
    return frames


def connecting():
    """A cat walks across the six tubes, once a loop, along a thin line of floor."""
    total = 6 * FPS
    base = 205
    frames = []
    for n in range(total):
        t = n / total
        image = night()
        draw = ImageDraw.Draw(image)
        draw.line((0, base + 2, STRIP, base + 2), fill=(60, 56, 78), width=2)
        walking_cat(draw, -110 + (STRIP + 220) * t, base, n * 0.8, 1.25)
        frames.append(image)
    return frames


def online():
    """Ears rise at the bottom of every tube at once, and amber eyes open under them."""
    total = 3 * FPS
    frames = []
    for n in range(total):
        t = n / total
        rise = min(1.0, t / 0.4) ** 0.5
        image = night()
        draw = ImageDraw.Draw(image)
        for tube in range(6):
            cx, top = centre(tube), HEIGHT - 70 * rise
            draw.ellipse((cx - 50, top, cx + 50, top + 120), fill=CREAM)
            draw.polygon([(cx - 46, top + 30), (cx - 40, top - 22), (cx - 12, top + 6)], fill=CREAM)
            draw.polygon([(cx + 46, top + 30), (cx + 40, top - 22), (cx + 12, top + 6)], fill=CREAM)
            draw.polygon([(cx - 39, top + 18), (cx - 36, top - 8), (cx - 20, top + 6)], fill=PINK)
            draw.polygon([(cx + 39, top + 18), (cx + 36, top - 8), (cx + 20, top + 6)], fill=PINK)
            if t > 0.5:
                open_ = min(1.0, (t - 0.5) / 0.2)
                for side in (-1, 1):
                    ex, ey = cx + side * 20, top + 38
                    if open_ <= 0.15:
                        draw.line((ex - 9, ey, ex + 9, ey), fill=COCOA, width=3)
                    else:
                        draw.ellipse((ex - 9, ey - 8 * open_, ex + 9, ey + 8 * open_), fill=COCOA)
        frames.append(image)
    return frames


def countdown_end():
    """A cat leaps from one end of the clock to the other in a high arc, and lands."""
    total = 6 * FPS
    base = 228
    frames = []
    for n in range(total):
        t = n / total
        image = night()
        draw = ImageDraw.Draw(image)
        if t < 0.15:  # crouched on the left, ready
            walking_cat(draw, 80, base + 6 * min(1, t / 0.1), 0, 1.1)
        elif t < 0.75:  # the leap
            u = (t - 0.15) / 0.6
            x = 80 + (STRIP - 170) * u
            y = base - math.sin(math.pi * u) * 80
            walking_cat(draw, x, y, 0.9, 1.1)
            for k in range(1, 4):  # a short trail of dots behind it
                pu = max(0.0, u - 0.04 * k)
                px = 80 + (STRIP - 170) * pu - 60
                py = base - math.sin(math.pi * pu) * 80 - 50
                draw.ellipse((px - 3, py - 3, px + 3, py + 3), fill=AMBER)
        else:  # landed on the right, with a small bounce, and its tail up
            u = (t - 0.75) / 0.25
            walking_cat(draw, STRIP - 90, base - abs(math.sin(u * math.pi * 2)) * 8 * (1 - u), u * 3, 1.1)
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
