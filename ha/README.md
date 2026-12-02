# Home Assistant

A clock with the `full` profile speaks the native API of ESPHome, so Home Assistant finds it by itself. This folder has a package for what the integration does not give: a notice when there is a new release.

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

The digits and the animations come with the theme, which is uploaded from the page of the clock.

## The screensaver

The Screensaver switch plays the screensaver of the theme over the time, until it is turned off, a button of the clock is pressed or a countdown starts. Its state follows the clock, so an automation sees when someone turned it off by hand. For example, on at night and when nobody is home:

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

## The package

[`dekatron.yaml`](dekatron.yaml) is a [package](https://www.home-assistant.io/docs/configuration/packages/) with:

- `sensor.dekatron_latest_release`, the latest release, read from the site of the project every two hours;
- `binary_sensor.dekatron_update_available`, on when that release is newer than the Dekatron Version of the clock;
- an automation that shows a notification in Home Assistant when it turns on.

The steps to install it are at the top of the file: put it in `/config/packages/`, set the entity of the Dekatron Version of your clock, and restart Home Assistant.

The update itself is done from the page of the clock (**Settings > Update**), which downloads the firmware, checks it and sends it to the clock. The clock never goes to the internet: an update entity inside the firmware would need TLS on the ESP32, which does not have the memory to spare.

## MQTT

The `full` profile does not include MQTT. A clock built with `firmware/packages/mqtt.yaml` takes a theme to download on `elekstube/elekstube/store/download`, as `{"url": "http://host/name.theme.bin"}`, and publishes its state on `elekstube/elekstube/text_sensor/animation_state/state`.
