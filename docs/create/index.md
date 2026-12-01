# The creator

The [creator](/creator/index.html){target="_self"} is a page that runs in your browser and **sends nothing anywhere**. It makes a theme, the file that the clock takes in **Files**.

A theme is a whole: the **digits** that the tubes show and **three animations**, when the clock starts, the **screensaver**, and the end of a countdown. The creator puts them in one `name.theme.bin`.

## The digits

Ten pictures, one per digit, fitted to the 135 × 240 tubes. Either:

- **From a font:** pick one of sixteen free fonts from [Fontsource](https://fontsource.org) (OFL or Apache licenses) or use a font file of your own, then choose the size, the color of the digits, their glow and the background. A preview shows the digits and the six tubes. The font loads from the internet into your browser, never into the clock.
- **From ten images:** choose or drop ten images named 0 to 9, such as `0.png` or `digit-7.jpg`. Each is fitted to the tube on black.

## The animations

Give it, for each of the three, an animated GIF, WebP or PNG, a video, or a numbered series of images. It fits each picture to the strip that crosses the six tubes (1370 × 240 pixels), chooses one palette of 255 colors for the three, stores only what changes between frames, and can give each tube's light the color of its picture.

- **The screensaver** plays over and over for as long as it is on, maybe all night, from the page of the clock or from Home Assistant. Make it loop without a jump.
- **Preview and lights:** press it to see the animations on the six tubes, with the six lights under them and a strip that shows the lights over time. The lights follow the picture, as strong and as quick as you set, either from the whole picture or only from what moves over the first one. Or start from dark and use only your own **flashes**.
- **Flashes:** move the slider to a moment, choose a tube (or all), a color, how long it lasts, how strong it is and how softly it rises and falls, and add it. It is added to the lights of the picture, or replaces them. What you see is what goes into the file.
- Few colors and small movements make small files. The whole theme, digits and animations, must fit in the 1152 KB that the clock keeps for it.
- The tubes are 135 pixels wide and start 247 pixels apart, tube 5 on the left, and the 112 pixels between them are never shown.
- Give it your name and a license. The [gallery](/themes) takes `CC-BY-SA-4.0`.

## Other ways

- [From the command line](/making-bins), with `tools/make_theme.py`.
- [With an AI assistant](/create/ai), with a prompt ready to paste.
