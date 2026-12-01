# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Neon Drive theme, under CC BY-SA 4.0 (themes/LICENSE).
"""Neon Drive: a coast road at sunset in the neon of the eighties. tools/build_themes.py calls animations() for
the theme and face() for its clock face, which uses Monoton (Vernon Adams, SIL Open Font License, Monoton-OFL.txt).

Everything is drawn here, flat and with few colors, because the clock stores only what changes between frames:
a still sky and sun cost nothing, and the moving lines of the road are thin.
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS = 15
WIDTH, HEIGHT = 135, 240  # one tube
PITCH = WIDTH + 112  # a tube every 247 pixels
STRIP = 5 * PITCH + WIDTH  # 1370
HORIZON = 150
FOLDER = Path(__file__).parent

NIGHT = (18, 6, 44)
DUSK = (120, 24, 104)
GLOW = (255, 92, 150)
SUN_TOP = (255, 214, 90)
SUN_LOW = (255, 92, 120)
GRID = (255, 60, 200)
GROUND = (28, 6, 58)
PALM = (12, 0, 26)
CYAN = (40, 230, 255)
PINK = (255, 60, 180)
WHITE = (245, 240, 255)


def lerp(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def sky(brightness=1.0):
    """The gradient of the sky in eight bands, so that it is a handful of colors."""
    image = Image.new("RGB", (STRIP, HEIGHT), GROUND)
    draw = ImageDraw.Draw(image)
    bands = 8
    for band in range(bands):
        t = band / (bands - 1)
        color = lerp(NIGHT, DUSK, min(1, t * 1.4)) if t < 0.7 else lerp(DUSK, GLOW, (t - 0.7) / 0.3)
        color = lerp((0, 0, 0), color, brightness)
        top = round(band * HORIZON / bands)
        draw.rectangle((0, top, STRIP, round((band + 1) * HORIZON / bands)), fill=color)
    return image


def sun(draw, cx, rise, radius=92):
    """A sun with stripes cut into its lower half, its centre `rise` pixels above the horizon."""
    cy = HORIZON - rise
    steps = 6
    for step in range(steps):
        t = step / (steps - 1)
        top = cy - radius + 2 * radius * step / steps
        bottom = cy - radius + 2 * radius * (step + 1) / steps
        clip_top, clip_bottom = max(top, cy - radius), min(bottom, HORIZON)
        if clip_bottom <= clip_top:
            continue
        for y in range(round(clip_top), round(clip_bottom)):
            half = math.sqrt(max(0, radius ** 2 - (y - cy) ** 2))
            draw.line((cx - half, y, cx + half, y), fill=lerp(SUN_TOP, SUN_LOW, t))
    # The stripes, wider towards the horizon, cut out of the disc.
    for k, y in enumerate(range(round(cy + 8), HORIZON, 13)):
        for row in range(y, min(HORIZON, y + 2 + k)):
            half = math.sqrt(max(0, radius ** 2 - (row - cy) ** 2))
            if half:
                draw.line((cx - half, row, cx + half, row), fill=lerp(DUSK, GLOW, 0.4))


def road(draw, offset, lit=1.0, color=None):
    """The neon grid of the ground: lines to the vanishing point, and cross lines that come closer with offset."""
    color = color or lerp(GROUND, GRID, lit)
    draw.rectangle((0, HORIZON, STRIP, HEIGHT), fill=GROUND)
    vanish = STRIP * 0.55
    for x in range(-2400, STRIP + 2400, 120):
        draw.line((vanish, HORIZON, x, HEIGHT), fill=color, width=1)
    depth = HEIGHT - HORIZON
    for k in range(8):
        z = (k + offset % 1.0) / 8  # 0 far, 1 near
        y = HORIZON + depth * z ** 1.8
        if y > HORIZON + 5:
            draw.line((0, y, STRIP, y), fill=color, width=1 if z < 0.6 else 2)
    draw.line((0, HORIZON, STRIP, HORIZON), fill=lerp(GROUND, GLOW, lit), width=2)


def palm(draw, x, height, sway=0.0):
    """A leaning trunk and fronds that arch up and droop at their tips."""
    top = (x + 16 + sway * 5, HORIZON - height)
    draw.line((x, HORIZON, x + 7, HORIZON - height * 0.5, top[0], top[1]), fill=PALM, width=8, joint="curve")
    for side, reach, lift in ((-1, 62, 10), (-1, 46, 18), (-1, 30, 22), (1, 30, 22), (1, 46, 18), (1, 62, 10)):
        points = []
        for step in range(9):
            u = step / 8
            dx = side * reach * u + sway * 4 * u
            dy = -lift * math.sin(u * math.pi * 0.8) + 34 * u ** 2.2  # up, then down at the tip
            points.append((top[0] + dx, top[1] + dy))
        draw.line(points, fill=PALM, width=7 - round(abs(reach) / 25), joint="curve")
    draw.ellipse((top[0] - 6, top[1] - 4, top[0] + 6, top[1] + 8), fill=PALM)


PALMS = ((40, 128), (285, 100), (560, 70), (1050, 118), (1300, 96))


def car(draw, x, y=HORIZON + 69):
    """An open-top sports car seen from the side, facing right, with a driver in shades: nothing modelled on a real
    one. y is the line under its body; the wheels sit on it."""
    draw.polygon([(x, y - 16), (x + 4, y - 32), (x + 150, y - 36), (x + 226, y - 26), (x + 230, y - 14), (x + 226, y - 8),
                  (x + 4, y - 8)], fill=WHITE)
    draw.line((x + 150, y - 36, x + 128, y - 56), fill=CYAN, width=5)  # the windscreen
    draw.ellipse((x + 96, y - 62, x + 116, y - 42), fill=(40, 20, 50))  # the driver
    draw.line((x + 100, y - 54, x + 118, y - 54), fill=(10, 10, 10), width=4)  # and the shades
    draw.line((x + 6, y - 20, x + 224, y - 22), fill=PINK, width=3)
    draw.rectangle((x, y - 30, x + 6, y - 24), fill=(255, 40, 60))  # tail light
    draw.line((x + 216, y - 27, x + 230, y - 25), fill=(255, 240, 200), width=3)  # headlight
    for wheel in (x + 46, x + 184):
        draw.ellipse((wheel - 19, y - 27, wheel + 19, y + 11), fill=GROUND)  # the arch
        draw.ellipse((wheel - 16, y - 24, wheel + 16, y + 8), fill=(8, 4, 16))
        draw.ellipse((wheel - 7, y - 15, wheel + 7, y - 1), fill=(150, 150, 170))


def scene(rise=60, offset=0.0, palms=True, car_x=None, lit=1.0, brightness=1.0, sway=0.0):
    image = sky(brightness)
    draw = ImageDraw.Draw(image)
    if rise > -92:
        sun(draw, STRIP * 0.55, rise)
    road(draw, offset, lit)
    if palms:
        for x, height in PALMS:
            palm(draw, x, height, sway)
    if car_x is not None:
        car(draw, car_x)
    return image


def boot():
    frames = []
    total = 10 * FPS
    for n in range(total):
        t = n / total
        rise = -92 + 152 * min(1, t / 0.6)  # the sun comes up in the first six seconds
        lit = min(1, max(0, (t - 0.25) / 0.25))  # then the grid lights up
        offset = max(0, t - 0.45) * 12
        # The light comes in a few steps, because a sky that changes in every frame would fill the theme.
        brightness = min(4, 1 + int(t * 8)) / 4
        lit = round(lit * 4) / 4
        frames.append(scene(rise=rise, offset=offset, palms=t > 0.5, lit=lit, brightness=brightness))
    return frames


def connecting():
    frames = []
    total = 6 * FPS
    for n in range(total):
        t = n / total
        car_x = -230 + (STRIP + 260) * t  # crosses the six tubes once per loop
        # The grid goes round in exactly 15 frames, so the same pieces come back and are stored once.
        frames.append(scene(offset=(n % 15) / 15, car_x=car_x))
    return frames


def online():
    frames = []
    total = 4 * FPS
    for n in range(total):
        t = n / total
        car_x = 560 + (STRIP + 200) * t ** 2.2  # off it goes, faster and faster
        # The grid flashes white for a moment, then the car is off.
        image = scene(offset=(n % 15) / 15, car_x=car_x, lit=1.0)
        if n < 6 and n % 2 == 0:
            road(ImageDraw.Draw(image), (n % 15) / 15, lit=1.0, color=WHITE)
        frames.append(image)
    return frames


def countdown_end():
    rng = random.Random(1986)
    total = 6 * FPS
    bursts = []
    for k in range(10):
        tube = (k * 5) % 6
        bursts.append({"start": rng.randint(0, total - 30), "x": tube * PITCH + rng.randint(30, 105), "y": rng.randint(35, 100),
                       "color": (PINK, CYAN, SUN_TOP)[k % 3], "sparks": [(2 * math.pi * i / 16 + rng.uniform(-0.1, 0.1), rng.uniform(0.75, 1)) for i in range(16)]})
    night = sky(0.55)
    ImageDraw.Draw(night).rectangle((0, HORIZON, STRIP, HEIGHT), fill=(8, 2, 22))
    for _ in range(60):
        x, y = rng.randrange(STRIP), rng.randrange(HORIZON - 20)
        night.putpixel((x, y), (200, 190, 230))
    frames = []
    for n in range(total):
        image = night.copy()
        draw = ImageDraw.Draw(image)
        for burst in bursts:
            age = n - burst["start"]
            if not 0 <= age < 30:
                continue
            spread = 62 * (1 - (1 - age / 30) ** 2)
            fade = 1 - max(0, age - 10) / 20
            color = lerp((8, 2, 22), burst["color"], fade)
            if age < 4:  # the flash where it bursts
                draw.ellipse((burst["x"] - 9, burst["y"] - 9, burst["x"] + 9, burst["y"] + 9), fill=WHITE)
            for angle, speed in burst["sparks"]:
                sx = burst["x"] + math.cos(angle) * spread * speed
                sy = burst["y"] + math.sin(angle) * spread * speed + age * 0.5
                tail = 0.75
                tx = burst["x"] + math.cos(angle) * spread * speed * tail
                ty = burst["y"] + math.sin(angle) * spread * speed * tail + age * 0.5
                draw.line((tx, ty, sx, sy), fill=color, width=2)
                draw.ellipse((sx - 3, sy - 3, sx + 3, sy + 3), fill=color)
                reflection = HORIZON + (HORIZON - sy) * 0.25 + 6
                if reflection < HEIGHT:
                    draw.line((sx - 4, reflection, sx + 4, reflection), fill=lerp((8, 2, 22), color, 0.5))
        frames.append(image)
    return frames


def animations():
    """{role: frames of the whole strip}, at FPS."""
    return {"boot": boot(), "connecting": connecting(), "online": online(), "countdown_end": countdown_end()}


def face_background():
    image = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)
    for y in range(HEIGHT):
        t = y / HEIGHT
        color = lerp(NIGHT, DUSK, t / 0.6) if t < 0.6 else lerp(DUSK, (255, 150, 60), (t - 0.6) / 0.4)
        draw.line((0, y, WIDTH, y), fill=color)
    for y in range(176, HEIGHT, 10):
        draw.line((0, y, WIDTH, y), fill=(255, 80, 200))
    for x in range(-200, 340, 22):
        draw.line((WIDTH / 2, 176, x, HEIGHT), fill=(255, 80, 200))
    return image


def face():
    """The ten digits: Monoton in neon cyan over the sunset and its grid."""
    font = ImageFont.truetype(str(FOLDER / "Monoton-Regular.woff"), 132)
    background = face_background()
    digits = []
    for digit in range(10):
        image = background.copy()
        mask = Image.new("L", (WIDTH, HEIGHT))
        ImageDraw.Draw(mask).text((WIDTH / 2, HEIGHT / 2 - 12), str(digit), fill=255, font=font, anchor="mm")
        image.paste(Image.new("RGB", image.size, CYAN), (0, 0), mask.filter(ImageFilter.GaussianBlur(7)))
        image.paste(Image.new("RGB", image.size, (190, 248, 255)), (0, 0), mask)
        digits.append(image)
    return digits
