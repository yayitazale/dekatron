# HTTP API

The clock serves a small API on port 80, from the web server that ESPHome already runs. It needs the `web` package, which `firmware/full.yaml` includes.

Everything lives under `/api/` and answers JSON, except the download of the store.

## Password and safety

By default there is no password. Setting one with `POST /api/password` makes every call but `GET /api/info` ask for it, as HTTP basic authentication. The user name is ignored.

Calls that change something are `POST`s, and they must also carry the header `X-Dekatron` with any value. A web page of another site cannot add that header to a request it makes to the clock without a permission that this API never gives, so it cannot make your browser change the clock behind your back.

The clock speaks plain HTTP, so on a network you do not trust a password can be seen. Keep it on your home network.

## Calls

| Call | Purpose |
|---|---|
| `GET /` | The [web page](web.md) of the clock. Public |
| `GET /api/info` | Who this is. Public: `product`, `api`, `name`, `auth` |
| `GET /api/state` | State, settings, the name of its theme, memory and store status, and `version`, the release of Dekatron it runs (from `VERSION`) |
| `GET /api/store` | The theme as it is in flash, a file of up to 1152 KB |
| `POST /api/store` | Replaces the theme with the body, a `.theme.bin`, as `application/octet-stream` |
| `POST /api/countdown` | `{"seconds": 300}` starts a countdown of 1 to 3600 seconds |
| `POST /api/stop` | Stops what is playing, such as a countdown |
| `POST /api/settings` | Changes settings, see below |
| `POST /api/controls` | Changes what the clock shows, see below |
| `POST /api/firmware` | Replaces the firmware with the body (`firmware.ota.bin`), as `application/octet-stream`. Needs a password, answers `{"ok":true,"restart":true}` and restarts about a second and a half later |
| `POST /api/password` | `{"password": "..."}` sets it, and an empty one removes it |

Errors answer `{"error": "..."}` with a status of 400 (a missing header or empty request), 401 (password), 404, 409 (another store is being written) or 422 (the content is not valid).

## Settings

`POST /api/settings` takes any of these in a JSON object. The answer says what the clock understood.

- `timezone`: a POSIX timezone such as `CET-1CEST,M3.5.0,M10.5.0/3`. The clock has no table of named zones, so a client translates `Europe/Madrid` into its POSIX form first.
- `boot_animation`: `false` skips the animation of the theme that plays when the clock starts.

Settings are kept across restarts.

## Controls

`GET /api/state` has a `controls` object, and `POST /api/controls` changes any part of it with the same shape. What the profile does not have is left out. A call that changes nothing valid answers 422 and changes nothing.

```json
{"displays": true, "screensaver": false, "brightness": 100,
 "night": {"on": false, "start": 23, "end": 7, "brightness": 20},
 "hour24": true, "leading_zero": true, "transition": "Off",
 "leds": {"on": false, "color": "#ff0000", "brightness": 50, "effect": "None", "effects": ["None", "Pulse", "Rainbow"]}}
```

- `screensaver`: plays the screensaver of the theme over the time until it is turned off, a button is pressed or a countdown starts. It stays `false` on a clock with no theme.
- `brightness`: 10 to 100. `night.brightness`: 0 to 100. `night.start` and `night.end`: hours, 0 to 23.
- `transition`: `Off` or `Fade`.
- `leds.color`: `#rrggbb`. `leds.brightness`: 1 to 100. `leds.effect`: one of `leds.effects`. `Theme` gives each light the main color of the digit on its tube, and is what a new theme and the end of the screensaver come back to.
- Turning the lights off (`"leds": {"on": false}`) does only that, and the rest of the same call is ignored.

## Firmware

`POST /api/firmware` is refused with 422 while the clock has no password, because a program must never be open to the whole network. The clock checks the image as it takes it, and a file that is not a firmware for it changes nothing. After a restart that does not come up the clock goes back to the previous firmware. `build` in `/api/state` tells which one is running.

## Replacing the theme

The store of the clock holds one **theme**: its name and data, its face (the ten digits) and the animations `boot`, `screensaver` and `countdown_end`. A theme file, made by `tools/make_theme.py`, `tools/build_themes.py` or the creator, replaces it whole. See [format.md](format.md).

```bash
curl -X POST http://elekstube.local/api/store -H "X-Dekatron: 1" \
     -H "Content-Type: application/octet-stream" --data-binary @space.theme.bin
```

What to expect:

- **It takes about 9 s** for a theme of 840 KB, of which the flash is busy for 4.5 s. The tubes keep drawing, at about a sixth of their speed, and recover when it ends.
- **A file that is not a theme of this version** is refused before anything is erased, and the current theme stays.
- **A file that is damaged further in**, which only its checksum reveals at the end, is refused too, but by then the old store is gone. Check the file before sending it.
- **A connection that breaks halfway** leaves the store empty, and the tubes show the digits built into the firmware, Nixie. The clock gives up on it after 10 s, and a new upload then works.
