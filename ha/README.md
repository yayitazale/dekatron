# Home Assistant

A clock with the `full` profile speaks the native API of ESPHome, so Home Assistant finds it by itself, with its entities and a few actions of its own. This folder has a package for the one thing the integration does not give: a notice when there is a new release. Dekatron talks to Home Assistant only this way; anything else can use the [HTTP API](../docs/api.md).

## Adding the clock

1. Install Dekatron with the `full` profile and put the clock on your Wi-Fi.
2. In Home Assistant, **Settings > Devices & services** shows the clock as discovered. Add it. It asks for the key of the API only if you built the firmware with one.
3. The device brings its controls, settings and readings, in the table below.

If you use the **ESPHome dashboard** (the ESPHome Device Builder app), it also finds the clock and offers to **Adopt** it. Adopting writes a small configuration that builds `firmware/dekatron.yaml` from this repository, the same `full` profile, so you can build and update the clock from the dashboard with your own changes on top. You do not need to adopt it to use it from Home Assistant.

## Entities

| Kind | Entities |
|---|---|
| Controls | Screensaver, Displays, 24-Hour Format, Leading Zero, Night Mode, Display Brightness, Night Brightness, Night Start, Night End, Digit Transition, Display Mode, Countdown Minutes |
| Readings | Animation State, Store, Frames Per Second, buttons on the clock (Left, Mode, Right, Power) |
| Diagnostics | Dekatron Version, Free RAM, Largest RAM Block, Wi-Fi Signal, Uptime, RTC Time at Boot |

The digits and the animations come with the theme, which is uploaded from the page of the clock. The lights under the tubes (the Tube Backlight light) follow the theme: in its **Theme** effect each one takes the main color of the digit on its tube, as bright as the screens. They can be changed by hand (color, brightness, other effects, off), and a new theme or the end of the screensaver brings the Theme effect back. The screensaver plays with them off; the startup and the end of a countdown have lights of their own.

## The screensaver

The Screensaver switch plays the screensaver of the theme over the time, until it is turned off, a button of the clock is pressed or a countdown starts. The **Power** button turns it on too. Its state follows the clock, so an automation sees when someone turned it off by hand. For example, on at night and when nobody is home:

```yaml
automation:
  - alias: Clock screensaver at night
    triggers:
      - trigger: time
        at: "23:30:00"
        id: "on"
      - trigger: time
        at: "07:30:00"
        id: "off"
    actions:
      - action: "switch.turn_{{ trigger.id }}"
        target:
          entity_id: switch.elekstube_ips_screensaver
  - alias: Clock screensaver when nobody is home
    triggers:
      - trigger: state
        entity_id: zone.home
        to: "0"
        id: "on"
      - trigger: state
        entity_id: zone.home
        from: "0"
        id: "off"
    actions:
      - action: "switch.turn_{{ trigger.id }}"
        target:
          entity_id: switch.elekstube_ips_screensaver
```

Use the entity of your clock in place of `switch.elekstube_ips_screensaver`.

## Actions

The clock gives Home Assistant three actions, named after the clock: with a clock called `elekstube-e05b74` they are `esphome.elekstube_e05b74_start_countdown` and so on (**Developer tools > Actions** lists them).

| Action | Data | What it does |
|---|---|---|
| `start_countdown` | `minutes`: 1 to 60 | Starts a countdown, as the Mode button does, and turns the screensaver off |
| `stop_countdown` | | Stops the countdown, if one is running |
| `install_theme` | `url`: an `http://` address | Downloads a `.theme.bin` and puts it in place of the theme of the clock |

The clock has no TLS, so `install_theme` takes only plain `http://` addresses that it can reach. The easiest is Home Assistant itself: put the file in `/config/www/` and give `http://homeassistant.local:8123/local/xmas.theme.bin`. For example, a theme for December and the usual one back in January:

```yaml
automation:
  - alias: Clock theme for December
    triggers:
      - trigger: template
        value_template: "{{ now().month == 12 }}"
        id: xmas
      - trigger: template
        value_template: "{{ now().month == 1 }}"
        id: space
    actions:
      - action: esphome.elekstube_e05b74_install_theme
        data:
          url: "http://homeassistant.local:8123/local/{{ trigger.id }}.theme.bin"
```

The Store sensor of the clock says how the download goes, and the digits change as soon as it ends.

## The package

[`dekatron.yaml`](dekatron.yaml) is a [package](https://www.home-assistant.io/docs/configuration/packages/) with:

- `sensor.dekatron_latest_release`, the latest release, read from the site of the project every two hours;
- `binary_sensor.dekatron_update_available`, on when that release is newer than the Dekatron Version of the clock;
- an automation that shows a notification in Home Assistant when it turns on.

The steps to install it are at the top of the file: put it in `/config/packages/`, set the entity of the Dekatron Version of your clock, and restart Home Assistant.

The update itself is done from the page of the clock (**Settings > Update**), which downloads the firmware, checks it and sends it to the clock. The clock never goes to the internet: an update entity inside the firmware would need TLS on the ESP32, which does not have the memory to spare.
