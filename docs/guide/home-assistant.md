# Home Assistant

With the `full` profile the clock speaks the native API of ESPHome, so Home Assistant finds it by itself: **Settings > Devices & services** shows it as discovered, and adding it brings its controls (screensaver, displays, brightness, night mode, countdown), its readings and its diagnostics, including the version of Dekatron it runs.

## Adopt it in the ESPHome dashboard (optional)

The ESPHome dashboard (the ESPHome Device Builder app) also finds the clock and offers to **Adopt** it. That writes a small configuration that builds the same `full` firmware from this project on GitHub, so you can add your own changes on top and update the clock from the dashboard. You do not need it to use the clock from Home Assistant.

## The screensaver

The **Screensaver** switch plays the screensaver of the theme over the time until it is turned off, a button of the clock is pressed or a countdown starts. The **Power** button turns it on too. Turn it on from an automation, at night or when nobody is home; [ha/README.md](https://github.com/yayitazale/dekatron/blob/main/ha/README.md) has both examples.

## Actions

The clock also gives Home Assistant actions for automations and scripts: **start a countdown**, **stop it**, and **install a theme** from an `http://` address, such as a file in `/config/www/` of Home Assistant, to change the look of the clock for a season or a party. The list and an example are in [ha/README.md](https://github.com/yayitazale/dekatron/blob/main/ha/README.md).

## Update notices

A [package for Home Assistant](https://github.com/yayitazale/dekatron/blob/main/ha/dekatron.yaml) adds what the integration does not give: a sensor with the latest release of Dekatron, read from this site every two hours, and a notification when it is newer than the firmware of the clock.

The update itself is done from the page of the clock, in **Settings**. The clock never goes to the internet.

How to install the package is in [ha/README.md](https://github.com/yayitazale/dekatron/blob/main/ha/README.md).
