# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Cats theme, under CC BY-SA 4.0 (themes/LICENSE).
"""Cats: a cat of our own in a few quiet strokes, cream on the night with amber eyes. tools/build_themes.py calls
animations() for the theme and face() for its clock face, which uses Fredoka (The Fredoka Project Authors, SIL Open
Font License, Fredoka-OFL.txt).

Two tones and sharp edges: little changes from one frame to the next, so the theme is small. The cat that licks
its paw while the clock connects is the one that stretches and walks off when it joins: online goes on from
where connecting leaves it.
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
SEAT = 2  # the tube where the cat sits and licks its paw
FLOOR = 214  # the line under its paws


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


def rounded_line(draw, points, width):
    draw.line(points, fill=CREAM, width=width, joint="curve")
    for x, y in (points[0], points[-1]):
        draw.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), fill=CREAM)


def head(draw, hx, hy, s, eye_open=True):
    """A head in profile facing right, with its ears; the eye is a hole in the cream, or a line when shut."""
    draw.ellipse((hx - 19 * s, hy - 16 * s, hx + 19 * s, hy + 16 * s), fill=CREAM)
    draw.polygon([(hx - 16 * s, hy - 6 * s), (hx - 12 * s, hy - 31 * s), (hx - 1 * s, hy - 13 * s)], fill=CREAM)
    draw.polygon([(hx + 3 * s, hy - 13 * s), (hx + 14 * s, hy - 30 * s), (hx + 17 * s, hy - 5 * s)], fill=CREAM)
    if eye_open:
        draw.ellipse((hx + 6 * s, hy - 4 * s, hx + 12 * s, hy + 2 * s), fill=NIGHT)
    else:
        draw.line((hx + 5 * s, hy, hx + 13 * s, hy - 1 * s), fill=NIGHT, width=max(2, round(2 * s)))


def standing_cat(draw, x, base, step=0.0, scale=1.0, stretch=0.0, walking=True):
    """A cat on its four legs facing right, x at its chest and base under its paws. step moves the legs and tail;
    stretch (0 to 1) brings the chest down and the front legs forward, the way cats stretch."""
    s = scale
    width = max(4, round(9 * s))
    swing = math.sin(step) * 10 * s if walking else 0.0
    drop = stretch * 24 * s  # how far the chest comes down
    reach = stretch * 26 * s  # how far the front paws go forward
    hip = (x - 36 * s, base - 46 * s)
    shoulder = (x + 10 * s, base - 46 * s + drop)
    for leg, sign in ((x - 40 * s, 1), (x - 28 * s, -1)):  # back legs
        rounded_line(draw, [(leg, base - 34 * s), (leg + sign * swing, base - 3 * s)], width)
    for leg, sign in ((x + 6 * s, -1), (x + 18 * s, 1)):  # front legs
        rounded_line(draw, [(leg, base - 34 * s + drop), (leg + sign * swing + reach, base - 3 * s)], width)
    rounded_line(draw, [hip, shoulder], round(40 * s))  # the body, tilted when it stretches
    draw.ellipse((x + 4 * s, base - 70 * s + drop, x + 30 * s, base - 40 * s + drop), fill=CREAM)  # chest and neck
    head(draw, x + 32 * s + reach * 0.6, base - 72 * s + drop * 1.2, s, eye_open=stretch < 0.6)
    sway = math.sin(step / 2) * 8 * s
    rise = stretch * 10 * s  # the tail goes up as the back end does
    rounded_line(draw, [(x - 50 * s, base - 50 * s), (x - 68 * s, base - 58 * s - rise), (x - 76 * s, base - 78 * s - rise),
                        (x - 70 * s + sway, base - 96 * s - rise), (x - 58 * s + sway * 1.4, base - 102 * s - rise)], width)


def sitting_cat(draw, x, base, lick=0.0, scale=1.0):
    """A cat sitting facing right, its tail around its paws, a front paw raised to its mouth. lick (0 to 1) brings
    the head down onto the paw, with the tongue out and the eye shut."""
    s = scale
    width = max(4, round(9 * s))
    rounded_line(draw, [(x - 30 * s, base - 6 * s), (x + 6 * s, base - 2 * s), (x + 30 * s, base - 6 * s)], width)  # the tail, around
    draw.ellipse((x - 38 * s, base - 52 * s, x + 14 * s, base), fill=CREAM)  # haunch
    draw.ellipse((x - 26 * s, base - 86 * s, x + 20 * s, base - 22 * s), fill=CREAM)  # body
    draw.ellipse((x - 4 * s, base - 96 * s, x + 24 * s, base - 50 * s), fill=CREAM)  # chest
    rounded_line(draw, [(x + 14 * s, base - 40 * s), (x + 16 * s, base - 3 * s)], width)  # the leg it stands on
    paw = (x + 30 * s, base - 82 * s + lick * 4 * s)
    rounded_line(draw, [(x + 12 * s, base - 52 * s), (x + 30 * s, base - 64 * s), paw], width)  # the raised one
    draw.ellipse((paw[0] - 7 * s, paw[1] - 6 * s, paw[0] + 7 * s, paw[1] + 6 * s), fill=CREAM)
    hx, hy = x + 16 * s + lick * 6 * s, base - 106 * s + lick * 14 * s
    head(draw, hx, hy, s, eye_open=lick < 0.4)
    if lick > 0.6:  # the tongue, on the paw
        draw.ellipse((hx + 14 * s, hy + 9 * s, hx + 22 * s, hy + 15 * s), fill=PINK)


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


def lick_at(phase):
    """How far down the head is, along a loop of licks: down onto the paw and back up, twice, then a pause."""
    u = phase % 1
    if u < 0.75:
        return 0.5 - 0.5 * math.cos(2 * math.pi * u / 0.375)
    return 0.0


def connecting():
    """The cat sits in the third tube and licks its paw, over and over."""
    total = 6 * FPS
    frames = []
    for n in range(total):
        image = night()
        draw = ImageDraw.Draw(image)
        sitting_cat(draw, centre(SEAT) - 6, FLOOR, lick_at(n / (2 * FPS)), 1.0)
        frames.append(image)
    return frames


def online():
    """It goes on from connecting: the cat stops licking, gets up, stretches and walks off to the right."""
    total = 5 * FPS
    x0 = centre(SEAT) - 6
    frames = []
    for n in range(total):
        image = night()
        draw = ImageDraw.Draw(image)
        if n < 6:  # the last lick ends, the head comes up
            sitting_cat(draw, x0, FLOOR, max(0.0, 0.6 - n * 0.12))
        elif n < 34:  # it stands and stretches, down and up again
            u = (n - 6) / 28
            standing_cat(draw, x0, FLOOR, scale=1.0, stretch=math.sin(math.pi * u) ** 1.5, walking=False)
        else:  # and walks away, faster and faster
            u = (n - 34) / (total - 34)
            standing_cat(draw, x0 + (STRIP - x0 + 120) * u ** 1.3, FLOOR, step=(n - 34) * 0.9, scale=1.0)
        frames.append(image)
    return frames


YARNS = [(CREAM, (210, 186, 150)), (AMBER, (205, 140, 40)), (PINK, (200, 110, 130)), ((170, 160, 210), (125, 115, 170))]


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
