# Create with an AI

The tools of the repository make the same files from the command line and **check them against the rules of the clock**, so an assistant can make them for you and fix its own mistakes. The assistant needs to read [From the command line](/making-bins).

## With an assistant that has a terminal

Paste this in Claude Code or similar, in a copy of the repository, and change the idea:

```text
Read docs/making-bins.md in this repository. Make me a theme called "Surf" for the Dekatron clock: waves and a surfboard, in warm colors, with digits in the font at ./MyFont.ttf in a color that matches, and three animations (boot, screensaver, countdown_end) of 1370 x 240 pixels at 15 fps, drawn by you with Python and Pillow. The screensaver must loop without a jump. Build it with tools/make_theme.py, license CC-BY-SA-4.0, author "Me". Run tools/check_bin.py --gallery and fix every problem until there is none. Give me the path of the .bin.
```

To give a theme you have other digits:

```text
Read docs/making-bins.md in this repository. Give the Dekatron theme at ./space.theme.bin the digits of the font at ./MyFont.ttf, in a color that matches its animations: look at a few frames with tools/extract_theme.py first. Build it with tools/make_theme.py --base ./space.theme.bin --font ./MyFont.ttf. Check it with tools/check_bin.py --gallery and give me the path of the .bin.
```

To change only one animation of a theme you already have, as a `.bin` from the gallery, the page of your clock (Files, Download theme) or your own:

```text
Read docs/making-bins.md in this repository. In the Dekatron theme at ./space.theme.bin, change only the animation "screensaver" (it plays over and over while the screensaver is on): make a new one of 1370 x 240 pixels at 15 fps, about 8 seconds, that loops without a jump, in the same style as the rest of the theme. First take the theme apart with tools/extract_theme.py and look at a few frames, so that the new one matches. Build the new theme with tools/make_theme.py --base ./space.theme.bin --screensaver <your animation>, keeping the rest. Run tools/check_bin.py and fix every problem until there is none. Give me the path of the .bin.
```

To turn a GIF or a video of your own into one animation of a theme:

```text
Read docs/making-bins.md in this repository. Turn ./my-clip.mp4 into the animation "countdown_end" of the Dekatron theme at ./space.theme.bin. Cut it to its best 6 seconds, make it 1370 x 240 pixels at 15 fps so that the important part is inside the six tubes and not in the gaps between them, and use few colors. Build it with tools/make_theme.py --base ./space.theme.bin --countdown_end <the result>. Run tools/check_bin.py and fix every problem until there is none (if the theme is too big, fewer frames or flatter colors). Give me the path of the .bin.
```

A theme is its digits and three animations: `boot` (the clock starts), `screensaver` (it plays over and over while the screensaver is on, so it must loop) and `countdown_end` (a countdown has ended).

## With a chat that has no terminal

Ask for the pictures only, and make the file in the [creator](/creator/index.html){target="_self"}:

```text
I am making an animation for a clock with six small screens side by side. Make three short animated GIFs, each exactly 1370 x 240 pixels at 15 frames per second, black background, a style of waves and surfboards in warm colors: 1) the clock starting (8 s), 2) a screensaver that loops without a jump (8 s), 3) the end of a countdown (6 s). The picture crosses the six screens, which are 135 pixels wide and 112 pixels apart, so keep the action inside them. Few colors and flat shapes.
```

Then open the creator, choose a font for the digits, give it the three GIFs and download the theme. Upload it in **Files** on the page of your clock.

## Rules to tell the assistant

Every file carries a name, an author and a license, and the gallery takes `CC-BY-SA-4.0`. The assistant must draw its own pictures and not use characters, logos or brands that are not yours.
