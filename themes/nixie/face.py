# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Nixie face, under CC BY-SA 4.0 (themes/LICENSE).
"""The face built into the firmware, like a real Nixie tube: the digit is a glowing orange wire, the other nine
cathodes stand dark behind it, and the anode mesh is in front. The digits are Exo 2 (The Exo 2 Project Authors, SIL
Open Font License, Exo2-OFL.txt). tools/make_faces.py calls face()."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

WIDTH, HEIGHT = 135, 240
FOLDER = Path(__file__).parent
GLASS = (8, 5, 4)
DARK_CATHODE = (46, 30, 22)
MESH = (30, 22, 18)
HALO, GLOW, WIRE = (180, 60, 10), (255, 110, 30), (255, 205, 150)


def face():
    scale = 2  # drawn at twice the size and scaled down, for a smooth glow
    size = (WIDTH * scale, HEIGHT * scale)
    centre = (WIDTH / 2 * scale, HEIGHT / 2 * scale)
    font = ImageFont.truetype(str(FOLDER / "Exo2-ExtraLight.woff"), 190 * scale)
    digits = []
    for digit in range(10):
        image = Image.new("RGB", size, GLASS)
        draw = ImageDraw.Draw(image)
        for other in "1234567890":  # the cathodes that are off, stacked behind
            if other != str(digit):
                draw.text(centre, other, fill=DARK_CATHODE, font=font, anchor="mm")
        wire = Image.new("L", size)
        ImageDraw.Draw(wire).text(centre, str(digit), fill=255, font=font, anchor="mm")
        for blur, color in ((22 * scale // 2, HALO), (8 * scale // 2, GLOW)):
            image.paste(color, (0, 0), wire.filter(ImageFilter.GaussianBlur(blur)))
        image.paste(WIRE, (0, 0), wire)
        draw = ImageDraw.Draw(image)
        step = 7 * scale  # the anode mesh, in front of everything
        for x in range(0, size[0], step):
            draw.line((x, 0, x, size[1]), fill=MESH, width=1)
        for y in range(0, size[1], step):
            draw.line((0, y, size[0], y), fill=MESH, width=1)
        digits.append(image.resize((WIDTH, HEIGHT), Image.LANCZOS))
    return digits
