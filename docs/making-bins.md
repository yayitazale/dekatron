# Making themes

This page is for people and for AI assistants that make files for the clock without opening the creator on the site. The result is a `.theme.bin` that the page of the clock takes in Files. It is all done with the tools of this repository, and the checker tells what to fix. For the bytes themselves see [format.md](format.md).

You need Python 3.12 or later with Pillow (`pip install pillow`), and `ffmpeg` on the PATH only if you start from a video.

## Rules in short

- **A theme is a whole:** the digits the tubes show (its face) and three animations, **`boot`**, **`screensaver`** and **`countdown_end`**, in one file of at most **1152 KB**.
- **Face:** ten pictures, one per digit, of **135 × 240** pixels, baseline JPEG. From a font (`--font`) or from your own pictures (`--face`).
- **Animation:** one strip across the six tubes, **1370 × 240** pixels. The tubes show 135 pixels each and start every 247 pixels, with tube 5 on the left; the 112 pixels between tubes are not shown, so keep important things inside the tubes or let them cross the gaps fast. Black is the color of the tubes at rest.
- **Screensaver:** it plays over and over for as long as it is on, maybe all night, so make it loop without a jump: the frame after the last one is the first one again.
- **Speed:** 15 frames per second is what the clock draws without dropping frames. Keep the animations short (a few seconds to 15), with few colors and few things that change at once, because only the changes are stored. A black or still background is cheap.
- **Colors:** the animations of a theme share one palette of 255 colors, so use one style for all of them and for the digits.
- **Lights:** each of the six LEDs takes the color of the picture over its tube, frame by frame. With `--no-lights` they stay off.
- **Information:** every theme carries `--name` (up to 15 bytes), `--author` and `--license`. The gallery of the project takes **`CC-BY-SA-4.0`**. Draw your own pictures: do not use characters, logos or brands you do not own, and check that the license of a font lets you share a theme made with it.

## A theme from a font and animations

Get three animated GIFs, WebP or PNG, videos, or folders of numbered pictures (`0001.png`, `0002.png`…), one for each moment, and a font for the digits:

```bash
python tools/make_theme.py surf.theme.bin --name Surf --author "Your name" --license CC-BY-SA-4.0 \
    --description "Waves and a board" \
    --font MyFont.ttf --color "#ff8a2a" \
    --boot boot.gif --screensaver waves.gif --countdown_end finale.gif --gallery
```

With `--font` the digits are drawn in a color with a glow on a background (`--background`, `--size`, `--glow 0` for none). To look at them first, `python tools/make_face.py digits/ --font MyFont.ttf --color "#ff8a2a"` writes them as `0.png` to `9.png`. To use your own pictures instead, give `--face digits/`, a folder with `0.png` to `9.png`; each is fitted to the tube on black.

Pictures of animations of another size are scaled to fill the strip and cropped, so make them 1370 × 240 for what you see to be what you get. The tool prints the size of each animation and of the digits, and then the problems and warnings of the checker. If it says the theme is too big, use fewer frames, a lower `--fps` or flatter colors.

## Changing part of a theme

To take any theme file apart, into GIFs of the whole strip and the ten digits, which `make_theme.py` takes back:

```bash
python tools/extract_theme.py surf.theme.bin surf/
```

To change only part of it, start from the theme with `--base` and give only what is new. The rest, the digits, and the name, author, license and description, are kept; anything given here wins:

```bash
python tools/make_theme.py surf2.theme.bin --base surf.theme.bin --screensaver new-waves.mp4 --gallery
python tools/make_theme.py surf3.theme.bin --base surf.theme.bin --font Other.ttf --gallery
```

The animations share one palette, so the kept ones are drawn again with the colors of the new one: keep the same style.

## Checking and fixing

```bash
python tools/check_bin.py surf.theme.bin --gallery
```

Each problem is `rule: what is wrong and how to fix it`. An assistant should run this after every change and stop when there is none. The usual ones:

| Rule | Fix |
|---|---|
| `theme-missing-clip`, `theme-extra-clip` | Give the theme exactly `boot`, `screensaver` and `countdown_end` |
| `theme-face`, `face-images` | Give it one face of ten digits, with `--font` or `--face` |
| `store-size` | Fewer frames, lower `--fps` or fewer colors and moving things |
| `jpeg-not-baseline`, `jpeg-size`, `jpeg-invalid` | Make the pictures 135 × 240 baseline JPEG again |
| `scene-invalid` | Make the animation again with the tool: do not edit scenes by hand |
| `gallery-license`, `gallery-author` | Set `--license CC-BY-SA-4.0` and `--author` |
| `bad-crc`, `size-mismatch` | The file is damaged or cut: copy or build it again |
| `version` | The file was made for an older Dekatron: make it again with these tools |

## Prompts for an AI assistant

[Create with an AI](/create/ai) has prompts to paste for a new theme, one changed animation, other digits or a video of your own, with an assistant that has a terminal or with a chat that has none.

## Putting it on the clock

Open the page of the clock, go to **Files** and upload the `.theme.bin`. The page says what the file is and who made it before it changes anything, and the theme replaces the one the clock had: its digits and its animations. Download the current one first if you want to keep it.
