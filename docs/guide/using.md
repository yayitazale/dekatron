# Using the clock

## The page of the clock

Open the address of the clock in a browser, on a phone or a computer on the same network. The page lives in the clock itself and has three tabs.

- **Clock:** the theme, its digits and its screensaver, displays (on and brightness), lights (color, brightness, effect), the display (12 or 24 hours, digit change, night mode) and a countdown.
- **Files:** upload a theme or a firmware, see the theme of the clock, and keep a copy of it.
- **Settings:** timezone, password, and the firmware with its updates.

The details are in [The page of the clock](/web).

## Uploading files

The page takes any `.bin` file for the clock and says **what it is, who made it and under which license before it changes anything**. A theme replaces the one the clock has, digits and animations together; a firmware updates the clock and needs a password. Before a theme goes in, the page offers to download the current one, and uploading that file brings it back.

The site cannot send anything to the clock: this site is served over HTTPS and the clock speaks plain HTTP, and a browser does not allow that. So the way is always **make or download the file here, then upload it on the page of the clock**.

## Wi-Fi

A clock without Wi-Fi shows a code on its screens. Scan it with your phone, choose your network, and the clock joins it. If it loses the network it keeps the time from its own clock.

## Lights

The lights under the tubes follow the theme: in its **Theme** effect each one takes the main color of the digit on its tube, as bright as the screens. They can be changed by hand (color, brightness, other effects, off), and a new theme or the end of the screensaver brings the Theme effect back. The screensaver plays with them off; the startup and the end of a countdown have lights of their own.

## Buttons

Any short press while the screensaver is on only turns it off.

| Button | What it does |
| --- | --- |
| **Left**, **right** | Lower and raise the brightness, the night one at night |
| **Mode** | Starts a countdown, shown on the six tubes; its last ten seconds move to the two in the middle |
| **Power** | Turns the screensaver on and off. With the screens off, turns them on |
| **Power**, held for a second | Turns the screens off and on |
| **Mode**, held for 10 seconds | Forgets the Wi-Fi |

## Home Assistant

The `full` profile has the native API of ESPHome, so the clock can be adopted in the ESPHome dashboard and shows up in Home Assistant, with its lights, brightness and night mode. See [Home Assistant](/guide/home-assistant).
