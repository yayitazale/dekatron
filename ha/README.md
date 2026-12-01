# Home Assistant

A clock with the `full` profile speaks the native API of ESPHome, so Home Assistant finds it by itself. This folder has a package for what the integration does not give: playing effects and clips from automations, and a notice when there is a new release.

## Adding the clock

1. Install Dekatron with the `full` profile and put the clock on your Wi-Fi.
2. In Home Assistant, **Settings > Devices & services** shows the clock as discovered. Add it. It asks for the key of the API only if you built the firmware with one.
3. The device brings its controls, settings and readings, in the table below.

If you use the **ESPHome dashboard** (the ESPHome Device Builder app), it also finds the clock and offers to **Adopt** it. Adopting writes a small configuration that builds `firmware/dekatron.yaml` from this repository, the same `full` profile, so you can build and update the clock from the dashboard with your own changes on top. You do not need to adopt it to use it from Home Assistant.

## Entities

| Kind | Entities |
|---|---|
| Controls | Displays, 24-Hour Format, Leading Zero, Night Mode, Display Brightness, Night Brightness, Night Start, Night End, Clock Face, Digit Transition, Display Mode |
| Animations | Animation (select), Animation Duration, Countdown Minutes, Play Animation, Stop Animation |
| Readings | Animation State, Store, Frames Per Second, buttons on the clock (Left, Mode, Right, Power) |
| Diagnostics | Dekatron Version, Free RAM, Largest RAM Block, Wi-Fi Signal, Uptime, RTC Time at Boot |

The Clock Face selector lists the faces of the store, but Home Assistant reads its options only when it connects: reload the integration after adding a face.

## The package

[`dekatron.yaml`](dekatron.yaml) is a [package](https://www.home-assistant.io/docs/configuration/packages/) with:

- `rest_command.dekatron_play` and `rest_command.dekatron_stop`, which call the HTTP API of the clock;
- `sensor.dekatron_latest_release`, the latest release, read from the site of the project every two hours;
- `binary_sensor.dekatron_update_available`, on when that release is newer than the Dekatron Version of the clock;
- an automation that shows a notification in Home Assistant when it turns on.

The steps to install it are at the top of the file: put it in `/config/packages/`, set the address of your clock and the entity of its Dekatron Version, and restart Home Assistant.

The update itself is done from the page of the clock (**Settings > Update**), which downloads the firmware, checks it and sends it to the clock. The clock never goes to the internet: an update entity inside the firmware would need TLS on the ESP32, which does not have the memory to spare.

### Playing animations

```yaml
- action: rest_command.dekatron_play
  data:
    data:
      type: effect
      name: matrix
      duration: 10
      color: "#00ff46"
```

The inner `data` is the request, as JSON:

```json
{"type": "effect", "name": "matrix", "duration": 10, "color": "#00ff46", "tubes": "all", "priority": 2}
```

Only `name` is required.

- `name`: `matrix`, `glitch`, `sweep`, `pulse` or `countdown`.
- `duration`: seconds, from 1 to 3600. Defaults to 10.
- `color`: `#rrggbb`. Defaults to the color of the effect. `countdown` draws with the clock face and ignores it on the tubes.
- `tubes`: `all`, or tube numbers from 1 (seconds units, rightmost) to 6, such as `12`. The other tubes keep the time.
- `priority`: 1 (most urgent) to 9. Defaults to 2. A request replaces a running animation of equal or lower urgency and is rejected otherwise.

The four animations of the theme are clips, with `"type": "clip"`:

```json
{"type": "clip", "name": "countdown_end", "loop": 2}
```

- `name`: required: `boot`, `connecting`, `online` or `countdown_end`.
- `loop`: how many times to play it. Without it, the clip repeats for `duration` seconds.
- `color`: optional. Only colors the LEDs, which are otherwise left alone.

`rest_command.dekatron_stop` stops the animation and goes back to the time.

## MQTT

The `full` profile does not include MQTT. A clock built with `firmware/packages/mqtt.yaml` also takes the same requests on `elekstube/elekstube/animation/play` and `.../stop`, and publishes the state on `elekstube/elekstube/text_sensor/animation_state/state`.
