# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# The pictures this file draws are part of the Space theme, under CC BY-SA 4.0 (themes/LICENSE).
"""The clock face of the Space theme: Orbitron (The Orbitron Project Authors, SIL Open Font License,
Orbitron-OFL.txt) in white among the stars. tools/build_themes.py calls face()."""

import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 135, 240
SPACE = (4, 6, 18)
WHITE = (235, 238, 245)
FOLDER = Path(__file__).parent


def face():
    scale = 2  # drawn at twice the size and scaled down, for smooth digits
    font = ImageFont.truetype(str(FOLDER / "Orbitron-SemiBold.woff"), 110 * scale)
    digits = []
    for digit in range(10):
        image = Image.new("RGB", (WIDTH * scale, HEIGHT * scale), SPACE)
        draw = ImageDraw.Draw(image)
        rng = random.Random(digit)  # each digit has its own sky
        for _ in range(28):
            x, y, r = rng.randrange(WIDTH * scale), rng.randrange(HEIGHT * scale), rng.choice((1, 1, 2))
            draw.ellipse((x - r, y - r, x + r, y + r), fill=rng.choice(((110, 110, 150), (215, 215, 250))))
        draw.text((WIDTH / 2 * scale, HEIGHT / 2 * scale), str(digit), fill=WHITE, font=font, anchor="mm")
        digits.append(image.resize((WIDTH, HEIGHT), Image.LANCZOS))
    return digits
