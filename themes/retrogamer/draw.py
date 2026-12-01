# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Retrogamer theme, under CC BY-SA 4.0 (themes/LICENSE).
"""Retrogamer: a pixel space shooter of our own across the six tubes. tools/build_themes.py calls animations() for
the theme and face() for its clock face, which uses Pixelify Sans (The Pixelify Sans Project Authors, SIL Open
Font License, PixelifySans-OFL.txt).

Everything is drawn on a small canvas, a fifth of the size, and blown up without smoothing: the pixels stay sharp
and the clock stores them as long runs of one color.
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FPS = 15
WIDTH, HEIGHT = 135, 240  # one tube
PITCH = WIDTH + 112
STRIP = 5 * PITCH + WIDTH  # 1370
P = 6  # one pixel of the art is 6 x 6 on the tubes
SW, SH = math.ceil(STRIP / P), HEIGHT // P  # 229 x 40
FOLDER = Path(__file__).parent

SPACE = (4, 4, 16)
GOLD, RED = (255, 214, 0), (210, 40, 40)
SHIP = ["...WW.........",
        "..WCCW........",
        ".WWCCWWW......",
        "WWWWWWWWWWW...",
        "RWBBWWWWWWWWWO",
        "RWBBWWWWWWWWWO",
        "WWWWWWWWWWW...",
        ".WWCCWWW......",
        "..WCCW........",
        "...WW........."]
SHIP_COLORS = {"W": (220, 225, 240), "C": (60, 200, 255), "B": (40, 110, 220), "R": (255, 120, 40), "O": (255, 80, 160)}
FLAME = [(255, 220, 60), (255, 140, 40)]
BURST = [(255, 255, 200), (255, 220, 60), (255, 140, 40), (230, 60, 40)]
ROCK, ROCK_LIGHT, ROCK_DARK = (130, 100, 80), (170, 140, 110), (90, 66, 52)


def tube_x(tube):
    """The centre of a tube, in pixels of the art."""
    return (tube * PITCH + WIDTH / 2) / P


def blow_up(small):
    return small.resize((SW * P, SH * P), Image.NEAREST).crop((0, 0, STRIP, HEIGHT))


def stars(seed=3, count=70):
    rng = random.Random(seed)
    return [(rng.uniform(0, SW), rng.randrange(SH), rng.choice(((70, 70, 120), (150, 150, 210), (230, 230, 255))), rng.choice((1, 2)))
            for _ in range(count)]


STARS = stars()


def sky(shift=0.0):
    """Space with two layers of stars; shift moves them to the left, the far ones at half the speed."""
    image = Image.new("RGB", (SW, SH), SPACE)
    for x, y, color, layer in STARS:
        image.putpixel((int((x - shift * layer / 2) % SW), y), color)
    return image


def ship(draw, x, y, frame):
    x, y = round(x), round(y)
    for j, row in enumerate(SHIP):
        for i, key in enumerate(row):
            if key in SHIP_COLORS:
                draw.point((x + i, y + j), fill=SHIP_COLORS[key])
    flame = 2 + frame % 2  # the flame flickers
    for k in range(flame):
        draw.point((x - 1 - k, y + 4), fill=FLAME[k % 2])
        draw.point((x - 1 - k, y + 5), fill=FLAME[(k + 1) % 2])


def asteroid(draw, cx, cy, radius, turn=0.0):
    cx, cy = round(cx), round(cy)
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=ROCK)
    for k in range(3):  # craters that turn with the rock
        a = turn + k * 2.1
        px, py = cx + math.cos(a) * radius * 0.45, cy + math.sin(a) * radius * 0.45
        size = max(1, radius // 3)
        draw.rectangle((round(px), round(py), round(px) + size - 1, round(py) + size - 1), fill=ROCK_DARK)
    draw.point((cx - radius // 2, cy - radius // 2), fill=ROCK_LIGHT)


def explosion(draw, cx, cy, age, size=8, sparks=14, seed=0):
    """A burst of pixels that flies out and fades through yellow, orange and red."""
    rng = random.Random(seed)
    for k in range(sparks):
        a = 2 * math.pi * k / sparks + rng.uniform(-0.2, 0.2)
        reach = size * min(1, age / 8) * rng.uniform(0.6, 1)
        color = BURST[min(len(BURST) - 1, int(age / 3))]
        draw.point((round(cx + math.cos(a) * reach), round(cy + math.sin(a) * reach)), fill=color)
    if age < 3:
        draw.rectangle((round(cx) - 1, round(cy) - 1, round(cx) + 1, round(cy) + 1), fill=BURST[0])


def boot():
    """The ship crosses the six tubes from left to right and shoots the asteroid that waits in each next tube."""
    total = 8 * FPS
    leg = total / 6  # frames in each tube
    frames = []
    for n in range(total):
        image = sky()
        draw = ImageDraw.Draw(image)
        tube = min(5, int(n / leg))
        u = n / leg - tube
        sx = tube_x(tube) - 7 + (tube_x(min(5, tube + 1)) - tube_x(tube)) * max(0, (u - 0.6) / 0.4) ** 2 if tube < 5 else tube_x(5) - 7 + max(0, n - total + 14) * 3
        sy = SH / 2 - 5 + math.sin(n / 5) * 2
        for target in range(1, 6):
            rx, ry, radius = tube_x(target), SH / 2 + (3 if target % 2 else -3), 6 - target % 2
            hit = (target - 1) * leg + leg * 0.45  # the frame the shot gets there
            if n < hit:
                asteroid(draw, rx, ry, radius, n / 10)
            elif n - hit < 14:
                explosion(draw, rx, ry, n - hit, size=radius * 3, sparks=18, seed=target)
            shot_from = hit - 5
            if shot_from <= n < hit:
                x = sx + 14 + (rx - radius - sx - 14) * (n - shot_from) / 5
                draw.line((round(x), round(sy + 4), round(x) + 3, round(sy + 4)), fill=(255, 255, 120))
                draw.line((round(x), round(sy + 5), round(x) + 3, round(sy + 5)), fill=(255, 255, 120))
        ship(draw, sx, sy, n)
        frames.append(blow_up(image))
    return frames


def connecting():
    """The ship flies across the tubes over stars that scroll by, once a loop."""
    total = 6 * FPS
    frames = []
    for n in range(total):
        t = n / total
        image = sky(shift=SW * t * 2)  # the near stars go round twice and the far ones once, so the loop is seamless
        draw = ImageDraw.Draw(image)
        ship(draw, -16 + (SW + 32) * t, SH / 2 - 5 + math.sin(2 * math.pi * t * 3) * 4, n)
        frames.append(blow_up(image))
    return frames


def online():
    """The ship dashes across all six tubes with a trail of colors, and the tubes sparkle."""
    total = 3 * FPS
    trail = [(255, 80, 160), (255, 214, 0), (60, 200, 255)]
    frames = []
    rng = random.Random(9)
    sparkles = [(rng.uniform(0, SW), rng.randrange(4, SH - 4), rng.randrange(10, total)) for _ in range(24)]
    for n in range(total):
        image = sky()
        draw = ImageDraw.Draw(image)
        sx = -16 + (SW + 32) * min(1, n / 22) ** 1.5
        sy = SH / 2 - 5
        for k, color in enumerate(trail):
            draw.line((0, round(sy + 3 + k), round(sx) - 2, round(sy + 3 + k)), fill=color)
        for x, y, start in sparkles:
            age = n - start
            if 0 <= age < 8:
                reach = 1 if age < 4 else 2
                color = GOLD if age < 5 else (255, 255, 255)
                for dx, dy in ((0, 0), (reach, 0), (-reach, 0), (0, reach), (0, -reach)):
                    draw.point((round(x) + dx, y + dy), fill=color)
        if sx < SW + 16:
            ship(draw, sx, sy, n)
        frames.append(blow_up(image))
    return frames


def countdown_end():
    """A giant asteroid drifts into the middle, blows up with a ring and a rain of pixels over the six tubes."""
    total = 6 * FPS
    middle = SW / 2
    rng = random.Random(21)
    debris = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.7, 1.6), rng.choice(BURST[1:] + [ROCK, ROCK_LIGHT])) for _ in range(70)]
    frames = []
    boom = 30
    for n in range(total):
        image = sky()
        draw = ImageDraw.Draw(image)
        if n < boom:
            shake = (n % 2) if n > boom - 8 else 0
            asteroid(draw, middle - 30 + n + shake, SH / 2, 13, n / 8)
        else:
            age = n - boom
            ring = age * 3.5
            if ring < SW:
                draw.ellipse((middle - ring, SH / 2 - ring * 0.35, middle + ring, SH / 2 + ring * 0.35), outline=BURST[min(3, age // 4)])
            for a, speed, color in debris:
                x = middle + math.cos(a) * speed * age * 3.2
                y = SH / 2 + math.sin(a) * speed * age * 1.2 + 0.04 * age * age
                if 0 <= x < SW and 0 <= y < SH:
                    draw.point((round(x), round(y)), fill=color)
            if age < 5:
                draw.ellipse((middle - 6 - age, SH / 2 - 6 - age, middle + 6 + age, SH / 2 + 6 + age), fill=BURST[min(3, age)])
        frames.append(blow_up(image))
    return frames


def animations():
    """{role: frames of the whole strip}, at FPS."""
    return {"boot": boot(), "connecting": connecting(), "online": online(), "countdown_end": countdown_end()}


def face():
    """The ten digits: Pixelify Sans Bold in gold with a red shadow, in big sharp pixels on dark."""
    size = 4  # pixels of the font to pixels of the tube
    font = ImageFont.truetype(str(FOLDER / "PixelifySans-Bold.woff"), 46)
    digits = []
    for digit in range(10):
        small = Image.new("RGB", (math.ceil(WIDTH / size), HEIGHT // size), (14, 10, 30))
        draw = ImageDraw.Draw(small)
        draw.fontmode = "1"  # no smoothing: pure pixels of gold and red
        cx, cy = small.width / 2, small.height / 2
        draw.text((cx + 1, cy + 1), str(digit), fill=RED, font=font, anchor="mm")
        draw.text((cx, cy), str(digit), fill=GOLD, font=font, anchor="mm")
        digits.append(small.resize((small.width * size, small.height * size), Image.NEAREST).crop((0, 0, WIDTH, HEIGHT)))
    return digits
