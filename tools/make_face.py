# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the ten digits of a face from a font, to look at them or to give them to make_theme.py.

Usage:
  python tools/make_face.py digits/ --font MyFont.ttf --color "#00ff66"

A face is the ten digits that a theme shows on the tubes: pictures of 135 x 240 pixels, one per digit. This
draws them from a TrueType or OpenType font file, in a color with a glow, on a background, and writes
FOLDER/0.png to 9.png. make_theme.py takes the same options with --font, or the folder with --face. The font
must allow what you do with the theme: the gallery of the project takes CC-BY-SA-4.0. See docs/making-bins.md.
"""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont

from convert import DIGITS, HEIGHT, WIDTH

DEFAULT_COLOR = "#ff6e14"
DEFAULT_BACKGROUND = "#000000"
DEFAULT_SIZE = 200
DEFAULT_GLOW = 1.0


def render_digit(digit, font, glow, background, glow_amount):
    core = tuple(round(channel + (255 - channel) * 0.6) for channel in glow)
    mask = Image.new("L", (WIDTH, HEIGHT))
    ImageDraw.Draw(mask).text((WIDTH / 2, HEIGHT / 2), str(digit), fill=255, font=font, anchor="mm")
    image = Image.new("RGB", (WIDTH, HEIGHT), background)
    if glow_amount:
        image.paste(Image.new("RGB", image.size, glow), mask=mask.filter(ImageFilter.GaussianBlur(9)).point(lambda v: v * glow_amount))
        image.paste(Image.new("RGB", image.size, glow), mask=mask.filter(ImageFilter.GaussianBlur(3)).point(lambda v: v * glow_amount))
    image.paste(Image.new("RGB", image.size, core), mask=mask)
    return image


def font_digits(font_path, color=DEFAULT_COLOR, background=DEFAULT_BACKGROUND, size=DEFAULT_SIZE, glow=DEFAULT_GLOW):
    """The ten digits drawn from a font file, as pictures of one tube."""
    font = ImageFont.truetype(str(font_path), size)
    glow_color = ImageColor.getrgb(color)
    background_color = ImageColor.getrgb(background)
    return [render_digit(digit, font, glow_color, background_color, glow) for digit in range(DIGITS)]


def add_font_options(parser, prefix=""):
    """The options that draw a face from a font, shared with make_theme.py."""
    parser.add_argument(f"--{prefix}color", default=DEFAULT_COLOR, help=f"color of the digits with --font (default {DEFAULT_COLOR})")
    parser.add_argument(f"--{prefix}background", default=DEFAULT_BACKGROUND, help="background with --font (default black)")
    parser.add_argument(f"--{prefix}size", type=int, default=DEFAULT_SIZE, help=f"size of the digits in pixels with --font (default {DEFAULT_SIZE})")
    parser.add_argument(f"--{prefix}glow", type=float, default=DEFAULT_GLOW, help="strength of the glow with --font, 0 for none (default 1)")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--font", type=Path, required=True, help="a .ttf, .otf or .woff file")
    add_font_options(parser)
    args = parser.parse_args()
    try:
        digits = font_digits(args.font, args.color, args.background, args.size, args.glow)
        args.folder.mkdir(parents=True, exist_ok=True)
        for digit, image in enumerate(digits):
            image.save(args.folder / f"{digit}.png")
    except (ValueError, OSError) as error:
        sys.exit(str(error))
    print(f"{args.folder}: 0.png to 9.png")


if __name__ == "__main__":
    main()
