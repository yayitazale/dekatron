# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Retrogamer theme, under CC BY-SA 4.0 (themes/LICENSE).
"""Retrogamer: a pixel arcade of our own across the six tubes, on a screen that glitches. tools/build_themes.py
calls animations() for the theme and face() for its clock face, which uses Pixelify Sans (The Pixelify Sans Project
Authors, SIL Open Font License, PixelifySans-OFL.txt).

Everything is drawn on a small canvas, a sixth of the size, and blown up without smoothing: the pixels stay sharp
and the clock stores them as long runs of one color. The screensaver is the glitch that the firmware used to draw
by itself: bands of broken signal in cyan and pink, now in the big pixels of the theme. The startup and the end of
a countdown tear into the same glitch, and the digits are split into cyan and pink like a screen out of tune.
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
CYAN, PINK = (60, 200, 255), (255, 80, 160)  # the two colors of the glitch
GLITCH_FPS = 12
GLITCH_BAND = 2  # rows of the art in one band of the glitch
GLITCH_HOLD = 3  # frames that a band keeps its look, each band from its own frame, so only a third changes at once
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


def mix_hash(value):
    """The hash the firmware used for its glitch: a few rounds of xor and multiply on 32 bits."""
    value &= 0xFFFFFFFF
    value ^= value >> 16
    value = (value * 0x7FEB352D) & 0xFFFFFFFF
    value ^= value >> 15
    value = (value * 0x846CA68B) & 0xFFFFFFFF
    return value ^ (value >> 16)


def tube_columns(tube):
    """The columns of the art that a tube shows."""
    left = tube * PITCH / P
    return range(math.floor(left), math.ceil(left + WIDTH / P))


def glitch(image, frame, loop, density=1.0, seed=0, cover=True):
    """Bands of broken signal on every tube: blocks of cyan or pink at an offset, or a dark band, as the firmware
    drew them. Each band changes every GLITCH_HOLD frames, and the bands take turns, so it never stops moving and
    comes back after `loop` frames. With cover False the gaps of the blocks show the picture under them, and
    density leaves that share of the bands alone."""
    slots = max(1, loop // GLITCH_HOLD)
    pixels = image.load()
    for tube in range(6):
        columns = tube_columns(tube)
        for band in range(SH // GLITCH_BAND):
            phase = mix_hash(band * 977 + tube * 131 + seed) % GLITCH_HOLD
            slot = ((frame + phase) // GLITCH_HOLD) % slots
            value = mix_hash(band * 131 + slot * 8191 + tube + seed * 65537)
            if (value >> 24) / 256 >= density:
                continue
            bright = CYAN if value & 8 else PINK
            dark = tuple(channel // 8 for channel in bright)
            offset = (value >> 8) % 23
            block = 2 + (value >> 16) % 6
            blank = value & 3 == 0
            for y in range(band * GLITCH_BAND, min(SH, (band + 1) * GLITCH_BAND)):
                for x in columns:
                    if x >= SW:
                        continue
                    if blank:
                        pixels[x, y] = dark
                    elif ((x + offset) // block) & 1:
                        pixels[x, y] = bright
                    elif cover:
                        pixels[x, y] = SPACE


def tear(frames, first, count, rising=True, seed=0):
    """Glitch over some frames of art, growing from nothing (rising) or fading away."""
    for k in range(count):
        n = first + k
        share = (k + 1) / count if rising else 1 - k / count
        glitch(frames[n], n, 10 ** 6, density=share, seed=seed, cover=share > 0.7)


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
        frames.append(image)
    tear(frames, 0, 6, rising=False, seed=1)  # the screen comes on through the glitch
    tear(frames, total - 9, 9, rising=True, seed=2)  # and breaks into it before the time shows
    return [blow_up(image) for image in frames]


def screensaver():
    """The glitch, over and over: every tube a column of broken bands in cyan and pink. It loops seamlessly."""
    total = 4 * GLITCH_FPS - 4 * GLITCH_FPS % GLITCH_HOLD
    frames = []
    for n in range(total):
        image = Image.new("RGB", (SW, SH), SPACE)
        glitch(image, n, total)
        frames.append(blow_up(image))
    return GLITCH_FPS, frames


FLOOR = 34  # the row of the art where the floor starts
BRICK, BRICK_DARK = (46, 30, 70), (28, 18, 46)
WOOD, WOOD_DARK = (150, 86, 34), (92, 50, 20)
COIN_LIGHT, COIN_EDGE = (255, 244, 150), (196, 132, 0)
CHEST_TUBE = 2
# A pixel font of 3 x 5 for the score: x, 1 and 0.
GLYPHS = {"x": ["...", "X.X", ".X.", "X.X", "..."], "1": [".X.", "XX.", ".X.", ".X.", "XXX"],
          "0": ["XXX", "X.X", "X.X", "X.X", "XXX"]}


def floor(draw):
    """A floor of bricks along the bottom of the six tubes."""
    draw.rectangle((0, FLOOR, SW, SH), fill=BRICK_DARK)
    for row, y in enumerate(range(FLOOR, SH, 3)):
        draw.line((0, y, SW, y), fill=BRICK)
        for x in range(row % 2 * 4, SW, 8):
            draw.point((x, y + 1), fill=BRICK)


def coin(draw, cx, cy, turn):
    """A coin of 5 x 5 that spins: seen whole, edge on, and between."""
    width = (5, 3, 1, 3)[turn % 4]
    x0, y0 = round(cx - width / 2), round(cy - 2.5)
    if width == 1:
        draw.line((x0, y0, x0, y0 + 4), fill=COIN_EDGE)
        return
    draw.rectangle((x0, y0 + 1, x0 + width - 1, y0 + 3), fill=GOLD)
    draw.line((x0 + 1, y0, x0 + width - 2, y0), fill=GOLD)
    draw.line((x0 + 1, y0 + 4, x0 + width - 2, y0 + 4), fill=COIN_EDGE)
    if width == 5:
        draw.line((x0 + 1, y0 + 1, x0 + 1, y0 + 2), fill=COIN_LIGHT)


def chest(draw, cx, shake, open_):
    """A wooden chest with bands of gold on the floor, its lid up when open_."""
    x0 = round(cx - 7 + shake)
    y0 = FLOOR - 9
    draw.rectangle((x0, y0, x0 + 14, FLOOR - 1), fill=WOOD)
    draw.rectangle((x0, y0, x0 + 14, y0), fill=WOOD_DARK)
    for band in (x0 + 2, x0 + 12):
        draw.line((band, y0, band, FLOOR - 1), fill=GOLD)
    if open_:
        draw.rectangle((x0, y0 - 7, x0 + 14, y0 - 2), fill=WOOD_DARK)  # the lid, thrown back
        draw.line((x0, y0 - 2, x0 + 14, y0 - 2), fill=GOLD)
        draw.rectangle((x0 + 1, y0 - 1, x0 + 13, y0), fill=COIN_LIGHT)  # the gold inside
    else:
        draw.rectangle((x0, y0 - 4, x0 + 14, y0 - 1), fill=WOOD)  # the lid, shut
        draw.line((x0, y0 - 1, x0 + 14, y0 - 1), fill=GOLD)
        draw.rectangle((x0 + 6, y0 - 2, x0 + 8, y0 + 1), fill=GOLD)  # the lock


def score(draw, cx, top, text="x100"):
    """The score in the pixel font, gold with a red shadow like the digits of the face."""
    width = len(text) * 4 - 1
    for dx, color in ((1, RED), (0, GOLD)):
        for k, char in enumerate(text):
            for row, line in enumerate(GLYPHS[char]):
                for col, mark in enumerate(line):
                    if mark == "X":
                        draw.point((round(cx - width / 2) + k * 4 + col + dx, top + row + dx), fill=color)


def countdown_end():
    """A chest on the floor of the third tube shakes, bursts open with a flash, and coins fly out over the six
    tubes, spinning; they bounce on the floor and blink out, while the score goes up. Then the screen breaks into
    the glitch of the theme, and the time comes back."""
    total = 6 * FPS
    opens = 14  # the frame the lid flies up
    cx = tube_x(CHEST_TUBE)
    rng = random.Random(11)
    coins = []
    for k in range(44):  # each one: when it comes out, how fast across and up, and how it spins
        # Fast enough across to reach every tube: the third one is 82 pixels of the art from the first and 124 from
        # the last, and a coin is about 20 frames in the air before it bounces.
        coins.append({"born": opens + 1 + int(k * 0.9), "vx": rng.uniform(1.0, 6.2) * rng.choice((-1, 1)),
                      "vy": rng.uniform(-3.4, -2.2), "turn": rng.randrange(4)})
    frames = []
    for n in range(total):
        image = Image.new("RGB", (SW, SH), SPACE)
        draw = ImageDraw.Draw(image)
        floor(draw)
        if opens <= n <= opens + 4:  # rays of light as it opens
            reach = 4 + (n - opens) * 3
            for k in range(8):
                a = math.pi + math.pi * k / 7  # a fan over the chest
                draw.line((cx + math.cos(a) * 4, FLOOR - 13 + math.sin(a) * 3,
                           cx + math.cos(a) * reach * 1.6, FLOOR - 13 + math.sin(a) * reach), fill=COIN_LIGHT)
        shake = ((n % 2) * 2 - 1) if 4 <= n < opens else 0
        chest(draw, cx, shake, n >= opens)
        for c in coins:
            age = n - c["born"]
            if age < 0:
                continue
            # Out of the chest, up and across, down with gravity; one bounce on the floor, then it blinks out.
            x, y, vy, landed = cx, FLOOR - 12, c["vy"], None
            for step in range(age):
                x += c["vx"]
                y += vy
                vy += 0.32
                if y > FLOOR - 3:
                    y = FLOOR - 3
                    vy = -vy * 0.42
                    landed = step if landed is None else landed
            if landed is not None and age - landed > 10:
                continue
            if landed is not None and age - landed > 5 and n % 2:
                continue  # blinking out
            if 0 <= x < SW:
                coin(draw, x, y, c["turn"] + n // 2)
        if n > opens + 4:  # the score floats up at the top of the tube and blinks before it goes
            rise = min(1.0, (n - opens - 4) / 16)
            if n < opens + 50 and not (n > opens + 40 and n % 2):
                score(draw, cx, round(12 - rise * 9))
        frames.append(image)
    tear(frames, total - 10, 10, rising=True, seed=4)  # and the screen breaks before the time comes back
    return [blow_up(image) for image in frames]


def animations():
    """{role: frames of the whole strip, at FPS, or (fps, frames)}."""
    return {"boot": boot(), "screensaver": screensaver(), "countdown_end": countdown_end()}


def face():
    """The ten digits: Pixelify Sans Bold in gold, split into cyan and pink like a screen out of tune, with one thin
    slice of each digit pushed aside by the glitch, in big sharp pixels on dark."""
    size = 4  # pixels of the font to pixels of the tube
    font = ImageFont.truetype(str(FOLDER / "PixelifySans-Bold.woff"), 46)
    digits = []
    for digit in range(10):
        small = Image.new("RGB", (math.ceil(WIDTH / size), HEIGHT // size), (14, 10, 30))
        draw = ImageDraw.Draw(small)
        draw.fontmode = "1"  # no smoothing: pure pixels
        cx, cy = small.width / 2, small.height / 2
        draw.text((cx - 1, cy), str(digit), fill=CYAN, font=font, anchor="mm")
        draw.text((cx + 1, cy), str(digit), fill=PINK, font=font, anchor="mm")
        draw.text((cx, cy), str(digit), fill=GOLD, font=font, anchor="mm")
        # One row of the digit slides a pixel sideways, away from the middle, where it would change its shape.
        value = mix_hash(digit * 31 + 5)
        top = (16 + value % 6) if value & 2 else (40 + value % 6)
        band = small.crop((0, top, small.width, top + 1))
        small.paste((14, 10, 30), (0, top, small.width, top + 1))
        small.paste(band, (1 if value & 1 else -1, top))
        digits.append(small.resize((small.width * size, small.height * size), Image.NEAREST).crop((0, 0, WIDTH, HEIGHT)))
    return digits
