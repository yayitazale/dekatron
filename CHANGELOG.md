# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project uses [Semantic Versioning](https://semver.org/): the number in
`VERSION` is also the one the firmware reports.

Generated automatically from commit messages. The 1.0.0 entry is the only
one written by hand: it summarises everything before the first release.

## [1.0.1] - 2026-12-23

### Fixed

- **site**: Add the base to the links to the creator ([ce351af5](https://github.com/yayitazale/dekatron/commit/ce351af539e7499b2297e077d6f6c5769c35c294))

## [1.0.0] - 2026-12-02

The first release of Dekatron, an open firmware for the EleksTube IPS Gen2 clock, built on ESPHome.

### Added

- **The clock**: the time on the six tubes, in 12 or 24 hours, with or without a leading zero and with an optional fade between digits; a night mode with its own hours and brightness; the time kept in the clock's own RTC when there is no network; Wi-Fi set up by scanning a code on the tubes.
- **Themes**: one file holds the whole look of the clock, its digits and three animations that cross the six tubes with lights that follow the picture: the startup, a screensaver and the end of a countdown. Six themes in the gallery: Cats, Material, Neon Drive, Off Road, Retrogamer and Space, the default one. Without a theme the clock shows its built-in Nixie digits.
- **Screensaver**: the animation of the theme over the time, looping without a jump, with the lights off. The Power button, the page of the clock and Home Assistant turn it on; any button or a countdown turns it off.
- **Lights**: each tube's light takes the main color of its digit, as bright as the screens. They can be changed by hand, and a new theme or the end of the screensaver brings them back.
- **Buttons**: left and right change the brightness, Mode starts a countdown shown on all six tubes, Power turns the screensaver on and off, and held for a second the screens; holding Mode for ten seconds forgets the settings.
- **The page of the clock** (profile `full`): its controls, the theme with its digits, uploads of a theme or a firmware checked before anything changes, a password, and a notice with a button when a new release is out.
- **HTTP API** for anything that wants to control the clock, described in `docs/api.md`.
- **Home Assistant**: the clock is found by itself through the native API of ESPHome, with its controls, readings and diagnostics, and actions to start and stop a countdown and to install a theme from an address. A package adds a notice of new releases. The ESPHome dashboard can adopt the clock to build it with changes of your own.
- **Installation**: an AI assistant installs it by following `AGENTS.md` with `tools/install.py`, which reads and checks a backup of the original firmware before it writes anything and can restore it; or the installer of the website, in a browser over USB.
- **The website**: the guide, the gallery of themes, a creator that makes a theme in the browser from a font and your own animations, prompts to make one with an AI, and the reference of the format and the API.
- **Tools** to make, check and take apart themes from the command line: `make_theme.py`, `make_face.py`, `extract_theme.py` and `check_bin.py`.

The code is under the GNU GPL v3 or later and the themes under CC BY-SA 4.0.
