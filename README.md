# Dekatron

[![Release](https://img.shields.io/github/v/release/yayitazale/dekatron)](https://github.com/yayitazale/dekatron/releases/latest)
[![CI](https://github.com/yayitazale/dekatron/actions/workflows/ci.yml/badge.svg)](https://github.com/yayitazale/dekatron/actions/workflows/ci.yml)
[![License: GPL v3](https://img.shields.io/badge/code-GPL--3.0--or--later-blue)](LICENSE)
[![Themes: CC BY-SA 4.0](https://img.shields.io/badge/themes-CC%20BY--SA%204.0-lightgrey)](themes/LICENSE)

Open firmware for the **EleksTube IPS Gen2** clock, the one with six small IPS screens. It is built on [ESPHome](https://esphome.io), installed by pasting one prompt into an AI assistant, and it always keeps a way back to the original firmware.

![The screensaver of the Space theme on the six tubes](https://yayitazale.github.io/dekatron/themes/space.gif)

**Website: <https://yayitazale.github.io/dekatron/>**, with the install guide, the gallery of themes and the creator.

Dekatron is compatible with the EleksTube IPS clocks and has no affiliation with EleksTube.

## What it does

- **Themes.** One file holds the whole look of the clock: its digits, in a font that goes with it, and three animations that cross the six tubes with lights that follow the picture: the startup, a screensaver and the end of a countdown. Six come in the [gallery](https://yayitazale.github.io/dekatron/themes): Cats, Material, Neon Drive, Off Road, Retrogamer and Space.
- **A screensaver** from the theme, that loops over the time with the lights off. The Power button turns it on, and so can Home Assistant at night or when nobody is home.
- **Lights** under each tube in the main color of its digit, as bright as the screens.
- **A page in the clock** (profile `full`): brightness, night mode, 12 or 24 hours, the lights, a countdown, uploading a theme or a firmware, a password, and a notice when a new release is out, with a button to update.
- **Home Assistant**, found by itself through the native API of ESPHome, with the controls, readings and actions to start a countdown or install a theme. An [HTTP API](docs/api.md) for anything else.
- **Make your own themes** in the browser with the [creator](https://yayitazale.github.io/dekatron/create/), from the [command line](docs/making-bins.md), or by asking an [AI](https://yayitazale.github.io/dekatron/create/ai).

## Install

You need the clock, its USB data cable and a computer.

1. **With an AI assistant** that can use your terminal, such as Claude Code: paste the prompt in [PROMPT.md](PROMPT.md). The assistant follows [AGENTS.md](AGENTS.md) and runs only `tools/install.py`.
2. **From the browser**, in Chrome or Edge: the [installer of the website](https://yayitazale.github.io/dekatron/guide/browser).
3. **With ESPHome**, if you build firmware yourself: see [CONTRIBUTING.md](CONTRIBUTING.md).

Both installers **read the whole flash twice and keep a copy before they write anything**. The original firmware is tied to the MAC address of each clock and cannot be downloaded anywhere, so that copy is the only way back:

```bash
python tools/install.py restore --backup <the copy>
```

[Is it safe?](https://yayitazale.github.io/dekatron/guide/safety) explains what else protects the clock.

## Using it

| Button | What it does |
|---|---|
| Left, right | Lower and raise the brightness |
| Mode | Starts a countdown |
| Power | Turns the screensaver on and off; held for a second, the screens |
| Mode, held for 10 seconds | Forgets the settings |

The rest is on the page of the clock, at its address on your network. Updates come from the same page, in Settings. See [Using the clock](https://yayitazale.github.io/dekatron/guide/using) and [Home Assistant](https://yayitazale.github.io/dekatron/guide/home-assistant).

## Does it work on my clock?

| Clock | Status |
|---|---|
| **EleksTube IPS Gen2** (also sold as G2.1): six 135 × 240 IPS screens, ESP32-PICO-D4 with 4 MB of flash | Supported |
| Other clocks with the same parts on other pins | Not tried: copy [`firmware/boards/elekstube-ips-gen2.yaml`](firmware/boards/elekstube-ips-gen2.yaml), change the pins and send a pull request |
| The first EleksTube (tubes or OLED), the Gen1 IPS without Wi-Fi | Not supported |

## What is here

| Folder | What it holds |
|---|---|
| `components/` | The ESPHome components: the tubes (`elekstube_ips`) and the HTTP API (`dekatron_api`) |
| `firmware/` | The profiles (`clock.yaml`, `full.yaml`), their packages and the board file with the pins |
| `themes/` | The themes of the gallery, drawn by code, with their fonts |
| `web/` | The page that the clock serves |
| `site/` | The sources of the theme creator |
| `docs/` | The website (VitePress) and the reference: [API](docs/api.md), [file format](docs/format.md), [the page](docs/web.md) |
| `tools/` | The installer and the tools that build, check and take apart themes |
| `ha/` | A package for Home Assistant |
| `scripts/` | The release script |
| `tests/` | Tests of the tools, the page and the format |

## Development

```bash
python -m unittest discover -s tests      # the tools (needs Pillow)
node --test "tests/*.test.js"              # the page and the creator against the tools
esphome run firmware/my-clock.yaml         # a clock with its credentials built in (see secrets.example.yaml)
```

[CONTRIBUTING.md](CONTRIBUTING.md) has the conventions, how themes are added to the gallery and how a release is cut. Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## License

The code is under the [GNU GPL v3 or later](LICENSE), the themes under [CC BY-SA 4.0](themes/LICENSE), and third-party parts are listed in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
