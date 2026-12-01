# Installing Dekatron: instructions for an AI assistant

You were sent here to install Dekatron, an open firmware, on the user's EleksTube IPS Gen2 clock. Follow these steps in order. (If you are here to work on the code instead, read [CONTRIBUTING.md](CONTRIBUTING.md) and ignore this file.)

## Rules

- **Talk to the user in their language**, in short plain sentences. They may not be technical. Say what each step does before you run it.
- **Use only `tools/install.py`** for anything that touches the clock. Never run esptool, `esphome`, `erase_flash` or any other flashing command yourself, and never change the flags of `install.py` to get past an error. It refuses what is unsafe on purpose.
- **Nothing is written to the clock without a verified backup of that same clock.** `install.py flash` checks this. If the backup fails, stop and help the user fix the cause.
- **Ask before each command that writes to the clock** (`flash`, `wifi`, `restore`) and wait for a clear yes.
- **Passwords never pass through you.** The user types the Wi-Fi password and the clock password in their own terminal, never in the chat. Do not write them to any file, command line or environment variable yourself.
- **Stop when `install.py` stops.** Every failure ends with a line `ERROR: ...` that says what to do. Tell the user, help with that, and run the same command again. Do not look for a workaround.
- Work in the folder of the repository. Commands below are written for it: `python` is the Python of the virtual environment made in step 1.

## 1. The computer

1. Check that Python 3.10 or later is there (`python --version`, or `py --version` on Windows, or `python3` on macOS and Linux). If not, tell the user how to install it for their system (python.org, the Microsoft Store, Homebrew or the package manager) and wait.
2. Make a virtual environment in the repository and install what the installer needs:

   ```
   python -m venv .venv
   .venv/bin/python -m pip install -r tools/requirements-install.txt        (macOS, Linux)
   .venv\Scripts\python -m pip install -r tools/requirements-install.txt    (Windows)
   ```

   From here on, `python` means that Python of `.venv`.

## 2. The clock

1. Ask the user to plug the clock into the computer with a **USB data cable**, straight into the computer (not a hub), with its own power supply connected too if it has one.
2. Run `python tools/install.py ports`. A port marked as `can be the clock` is it.
   - None marked: ask them to try another cable (many only charge) and another USB port. If it still does not show, the computer needs the driver of the USB chip: `install.py` prints the links for CH340 and CP210x. On Linux, the user may need to be in the `dialout` group (`sudo usermod -aG dialout $USER`, then log out and in).
   - More than one: ask which one is the clock (unplug it and see which disappears), and pass `--port` from then on.
3. Run `python tools/install.py detect`. It prints the chip, the MAC, the flash and the name the clock will have on the network. If it says this is not the clock, **stop**: Dekatron is only for the IPS Gen2 (an ESP32-PICO-D4 with 4 MB). Tell the user, and do not try anything else.
   - If it cannot talk to the chip: close any other program that uses the port, unplug and plug the clock again, and retry.

## 3. The backup

Explain this to the user: the original firmware of the clock is tied to its MAC address and cannot be downloaded anywhere. The backup is the only way back, so it is made before anything else.

1. Run `python tools/install.py backup`. It reads the whole flash twice (a few minutes each), compares the two readings and keeps the copy in a folder `dekatron-backups` in the user's home, outside the repository. It prints `BACKUP: <path>`.
2. Tell the user where the file is and suggest they copy it somewhere safe too (a cloud drive, a USB stick). It has the `.bin` and a `.json` with its checksum: keep both together.
3. Do not go on until `backup` ended with `OK`.

## 4. The questions

Ask these, one at a time:

1. **The profile.**
   - `full` (recommended): the clock with its own web page, updates over the air, MQTT and Home Assistant.
   - `clock`: just the clock, with Wi-Fi only to get the time. No web page, so its timezone stays Europe/Madrid unless they build their own firmware.
2. **The theme.** Run `python tools/install.py catalog` and show the themes with their author, description and the link to their preview, which the user can open in a browser. The default one is `space`. A `.theme.bin` of their own also works (`--theme-file`, it needs `pip install pillow` to be checked first).
3. **The timezone**, as a name such as `Europe/Madrid` or `America/New_York`. Suggest the one of this computer if you can tell it.
4. **The Wi-Fi name** (2.4 GHz: the clock does not see 5 GHz networks). Only the name: the password comes later, typed by them.

If `catalog` says there is no release yet, tell the user that Dekatron has no published release yet and that this procedure cannot go on; point them to building it with ESPHome (CONTRIBUTING.md) if they are technical, and stop.

## 5. The firmware

Ask for a yes, then run:

```
python tools/install.py flash --backup <the path that backup printed> --profile <profile> [--theme <id>]
```

It downloads the latest release from the website of the project, checks its SHA-256, checks the backup against the clock, erases the flash, writes, checks what it wrote and restarts the clock. It takes a few minutes. Do not let the user unplug the clock meanwhile. If it stops halfway, run it again: the clock always takes a new write over USB.

## 6. The Wi-Fi

The user gives the Wi-Fi to the clock themselves, because the password must not pass through you. Two ways:

- **Over USB (easiest).** Ask them to run this in a terminal of their own, in the folder of the repository, and type the password when asked. Give them the exact command, with the Python of `.venv` and the Wi-Fi name filled in:

  ```
  .venv/bin/python tools/install.py wifi --ssid "<name>"        (macOS, Linux)
  .venv\Scripts\python tools/install.py wifi --ssid "<name>"    (Windows)
  ```

  In Claude Code they can type it in the chat box starting with `!`, which runs it in their terminal. It ends with `OK` and the address of the clock, or says what went wrong: a wrong password shows as `could not connect to that Wi-Fi`. Ask them to tell you the address it printed.
- **From the clock.** If USB does not work, the clock, when it has no Wi-Fi, shows a code and opens its own network `elekstube-xxxxxx`. They scan the code with their phone, choose their Wi-Fi and type the password there.

## 7. The check

1. Run `python tools/install.py verify --host <name> --timezone <zone>`, with the name that `detect` and `flash` printed (`elekstube-xxxxxx.local`) or the IP that `wifi` printed. It finds the clock on the network, checks that Dekatron answers and sets its timezone. If the name is not found, wait a minute and retry, or use the IP (the router lists it too).
2. For `full`, suggest a password for the page of the clock: it is needed for updates over the air, and stops others on the network from changing the clock. If they want one, ask them to run, in their own terminal:

   ```
   .venv/bin/python tools/install.py verify --host <name> --set-password
   ```

   (`.venv\Scripts\python` on Windows.)

## 8. The end

Tell the user, in short:

- The address of the page of the clock (`PAGE:` from `verify`), for `full`.
- Where the backup is, and that it is their only way back to the original firmware.
- How to go back to the original firmware, with the clock on USB, from the folder of the repository:

  ```
  python tools/install.py restore --backup <path of the backup>
  ```

- That updates come from the page of the clock (Settings), and the guide: https://yayitazale.github.io/dekatron/guide/using
- That the `.venv` folder can be deleted, and the repository too as long as the backup is kept elsewhere.

## If the user wants the original firmware back

Plug the clock in over USB, make sure `.venv` exists (step 1), ask for a yes, and run `python tools/install.py restore --backup <path>`. It refuses a backup of another clock or one that changed since it was made.
