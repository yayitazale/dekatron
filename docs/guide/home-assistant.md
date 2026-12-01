# Home Assistant

With the `full` profile the clock speaks the native API of ESPHome, so Home Assistant finds it by itself: **Settings > Devices & services** shows it as discovered, and adding it brings its controls (displays, brightness, night mode, clock face, animations), its readings and its diagnostics, including the version of Dekatron it runs.

## Adopt it in the ESPHome dashboard (optional)

The ESPHome dashboard (the ESPHome Device Builder app) also finds the clock and offers to **Adopt** it. That writes a small configuration that builds the same `full` firmware from this project on GitHub, so you can add your own changes on top and update the clock from the dashboard. You do not need it to use the clock from Home Assistant.

## Effects, clips and update notices

A [package for Home Assistant](https://github.com/yayitazale/dekatron/blob/main/ha/dekatron.yaml) adds what the integration does not give:

- actions that play an effect (`matrix`, `glitch`, `sweep`, `pulse`, `countdown`) or one of the animations of the theme, and stop it, from any automation;
- a sensor with the latest release of Dekatron, read from this site every two hours, and a notification when it is newer than the firmware of the clock.

The update itself is done from the page of the clock, in **Settings**. The clock never goes to the internet.

How to install the package and the format of the requests are in [ha/README.md](https://github.com/yayitazale/dekatron/blob/main/ha/README.md).
