# Install from the browser

The same steps as the [installer with an assistant](/guide/getting-started), in this page: it finds the clock, reads its whole flash twice and has you save it, writes Dekatron and gives the clock your Wi-Fi. It needs **Chrome or Edge on a computer** (they can talk to USB devices; Firefox and Safari cannot) and the driver of the clock's USB chip, as the [install guide](/guide/getting-started#_1-on-the-clock) says.

Nothing leaves your computer but the downloads of the firmware and the theme from this site. The backup is made in your browser and saved where you choose.

<ClientOnly>
  <BrowserInstaller />
</ClientOnly>

## If something goes wrong

- **No port to choose, or the port is busy.** Close anything else that uses the clock (a terminal, the ESPHome log, another tab with this page), unplug it and plug it again. Try another cable: many only charge.
- **It stopped while writing.** Plug the clock in again and start from the beginning: the clock always takes a new write over USB. Your backup is the file you saved, so skip saving a new one only if you are sure you have it.
- **Back to the original firmware.** With the backup you saved, keep its name as it is (it carries the MAC of the clock) and run `python tools/install.py restore --backup <file>`, or ask an assistant to do it, as [Is it safe?](/guide/safety) says.

The installer uses [esptool-js](https://github.com/espressif/esptool-js) by Espressif, under the Apache License 2.0.
