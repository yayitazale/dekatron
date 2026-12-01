# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Install Dekatron on an EleksTube IPS Gen2 clock over USB, and put the original firmware back.

Usage: python tools/install.py COMMAND [options]

  ports      the serial ports, and which ones look like the clock
  detect     the chip, its MAC and its flash; stops if it is not the clock
  backup     read the whole flash twice, compare, and keep it outside the project
  catalog    the latest release, its profiles and the themes of the gallery
  flash      write the firmware (and a theme); only with a backup of this same clock
  wifi       give the clock your Wi-Fi over USB (Improv); the password is never saved
  verify     check that the clock answers on the network, set its timezone and password
  restore    write a backup back: the clock is as it was

It is what AGENTS.md has an assistant run, so that nobody improvises with esptool. Needs the packages of
tools/requirements-install.txt (esptool, tzdata). Every command prints what it did; a failure ends with a line
that starts with "ERROR:" and says what to do.
"""

import argparse
import getpass
import hashlib
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_URL = "https://yayitazale.github.io/dekatron/"
FLASH_BYTES = 0x400000
STORE_OFFSET = 0x2E0000  # tools/make_clips.py FLASH_OFFSET, repeated so that this file needs no Pillow
CHIP = "ESP32-PICO-D4"
PROFILES = ("clock", "full")
DEFAULT_BACKUPS = Path.home() / "dekatron-backups"
# The USB to serial chips of the clock: CH340 (and its CH9102 sibling) and CP210x.
USB_SERIAL = {(0x1A86, 0x7523): "CH340", (0x1A86, 0x55D4): "CH9102", (0x10C4, 0xEA60): "CP210x"}
DRIVERS = {
    "CH340": "https://www.wch-ic.com/downloads/CH341SER_EXE.html",
    "CP210x": "https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers",
}


class InstallError(Exception):
    pass


# ---------------------------------------------------------------------------------------------- pure helpers


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def mac_text(mac):
    return ":".join(f"{byte:02x}" for byte in mac)


def host_for_mac(mac):
    """The name the clock takes on the network: the firmware adds the last three bytes of its MAC (name_add_mac_suffix)."""
    return "elekstube-" + "".join(f"{byte:02x}" for byte in mac[-3:]) + ".local"


def clock_ports(ports):
    """(device, chip) for the ports that are a USB to serial chip the clock uses."""
    found = []
    for port in ports:
        chip = USB_SERIAL.get((port.vid, port.pid))
        if chip:
            found.append((port.device, chip))
    return found


def is_inside(path, folder):
    try:
        Path(path).resolve().relative_to(Path(folder).resolve())
        return True
    except ValueError:
        return False


def backup_name(mac, when):
    return f"dekatron-flash-{''.join(f'{byte:02x}' for byte in mac)}-{when:%Y%m%d-%H%M%S}.bin"


def backup_record(mac, chip, data, when):
    return {"mac": mac_text(mac), "chip": chip, "bytes": len(data), "sha256": sha256(data), "date": when.isoformat(timespec="seconds")}


def check_backup(path, mac=None):
    """The bytes of a backup that is whole and matches its record, and of this clock when mac is given."""
    path = Path(path)
    record_path = path.with_suffix(".json")
    if not path.is_file():
        raise InstallError(f"There is no {path}. Make a backup first: install.py backup")
    data = path.read_bytes()
    if not record_path.is_file():
        # The installer in the browser saves only the .bin, with the MAC in its name.
        match = re.fullmatch(r"dekatron-flash-([0-9a-f]{12})-\d{8}-\d{6}(?: ?\(\d+\))?\.bin", path.name)
        if not match:
            raise InstallError(f"{path} has no record {record_path.name} and is not named as a backup of Dekatron. Make a backup first: install.py backup")
        record = {"mac": mac_text(bytes.fromhex(match.group(1))), "bytes": FLASH_BYTES, "sha256": sha256(data)}
        print(f"{path.name} has no record of its checksum (it was made in the browser): only its size and its MAC are checked", flush=True)
    else:
        record = json.loads(record_path.read_text(encoding="utf-8"))
    if len(data) != FLASH_BYTES or record.get("bytes") != FLASH_BYTES:
        raise InstallError(f"{path} is {len(data)} bytes, not the {FLASH_BYTES} of the whole flash")
    if sha256(data) != record.get("sha256"):
        raise InstallError(f"{path} does not match the SHA-256 in {record_path.name}: the file changed or is damaged")
    if mac is not None and record.get("mac") != mac_text(mac):
        raise InstallError(f"{path} is the backup of {record.get('mac')}, and this clock is {mac_text(mac)}. Back up this clock first")
    return data


def parse_sums(text):
    """{file name: sha256} from a SHA256SUMS file."""
    sums = {}
    for line in text.splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})\s+\*?(\S+)", line.strip())
        if match:
            sums[match.group(2)] = match.group(1)
    return sums


def release_files(versions, profile):
    """The factory image of a profile in versions.json: (version, url, sha256)."""
    if profile not in PROFILES:
        raise InstallError(f"The profile is one of {', '.join(PROFILES)}")
    entry = (versions.get("firmware") or {}).get(profile) or {}
    factory = entry.get("factory") or {}
    if not factory.get("url") or not re.fullmatch(r"[0-9a-f]{64}", factory.get("sha256", "")):
        raise InstallError(f"versions.json has no factory image for {profile}")
    return versions["latest"], factory["url"], factory["sha256"]


def with_theme(factory, theme):
    """The factory image with its store replaced by a theme. The factory image carries the default theme at the store."""
    if len(factory) < STORE_OFFSET or factory[0x20000] != 0xE9:
        raise InstallError("This is not a factory image of Dekatron: there is no app at 0x20000")
    if len(theme) > FLASH_BYTES - STORE_OFFSET:
        raise InstallError("The theme does not fit in the store")
    return factory[:STORE_OFFSET] + theme


def posix_timezone(name):
    """The POSIX rule of an IANA zone such as Europe/Madrid, from the last line of its TZif file (tzdata)."""
    if not re.fullmatch(r"[A-Za-z0-9_+\-]+(/[A-Za-z0-9_+\-]+)*", name or ""):
        raise InstallError(f"{name!r} is not a timezone name such as Europe/Madrid")
    data = None
    try:
        from importlib import resources

        data = resources.files("tzdata").joinpath("zoneinfo", *name.split("/")).read_bytes()
    except (ImportError, FileNotFoundError, OSError):
        for folder in ("/usr/share/zoneinfo", "/usr/lib/zoneinfo"):
            candidate = Path(folder, *name.split("/"))
            if candidate.is_file():
                data = candidate.read_bytes()
                break
    if data is None:
        raise InstallError(f"There is no timezone called {name}. Use a name such as Europe/Madrid or America/New_York")
    return tzif_footer(data)


def tzif_footer(data):
    if data[:4] != b"TZif" or data[4:5] not in (b"2", b"3", b"4"):
        raise InstallError("That timezone file has no POSIX rule (TZif v2 or later)")
    footer = data.rstrip(b"\n").rsplit(b"\n", 1)[-1].decode("ascii")
    if not footer or len(footer) > 47:
        raise InstallError("That timezone has no rule the clock can keep")
    return footer


# ------------------------------------------------------------------------------------- Improv over serial
# https://www.improv-wifi.com/serial/ : "IMPROV", version 1, type, length, data, checksum (the sum of every byte before it).

IMPROV_HEADER = b"IMPROV"
IMPROV_CURRENT_STATE, IMPROV_ERROR_STATE, IMPROV_RPC, IMPROV_RPC_RESULT = 1, 2, 3, 4
RPC_WIFI, RPC_STATE, RPC_INFO, RPC_SCAN = 1, 2, 3, 4
STATES = {2: "ready", 3: "provisioning", 4: "provisioned"}
ERRORS = {0: "no error", 1: "invalid packet", 2: "unknown command", 3: "could not connect to that Wi-Fi", 0xFF: "unknown error"}


def improv_packet(kind, data):
    body = IMPROV_HEADER + bytes([1, kind, len(data)]) + bytes(data)
    return body + bytes([sum(body) & 0xFF]) + b"\n"


def improv_rpc(command, data=b""):
    return improv_packet(IMPROV_RPC, bytes([command, len(data)]) + data)


def improv_wifi(ssid, password):
    ssid_bytes, password_bytes = ssid.encode(), password.encode()
    if not 0 < len(ssid_bytes) <= 32 or len(password_bytes) > 64:
        raise InstallError("A Wi-Fi name has 1 to 32 bytes and a password up to 64")
    return improv_rpc(RPC_WIFI, bytes([len(ssid_bytes)]) + ssid_bytes + bytes([len(password_bytes)]) + password_bytes)


def improv_parse(buffer):
    """The packets in a stream that also carries the log of the clock: ([(type, data)], what is left to read)."""
    packets = []
    while True:
        at = buffer.find(IMPROV_HEADER)
        if at < 0:
            return packets, buffer[-(len(IMPROV_HEADER) - 1):]
        buffer = buffer[at:]
        if len(buffer) < 9:
            return packets, buffer
        length = buffer[8]
        end = 9 + length
        if len(buffer) < end + 1:
            return packets, buffer
        if buffer[6] == 1 and sum(buffer[:end]) & 0xFF == buffer[end]:
            packets.append((buffer[7], bytes(buffer[9:end])))
            buffer = buffer[end + 1:]
        else:
            buffer = buffer[1:]


def improv_strings(data):
    """The strings of an RPC result: [command, total length, (length, text)...]."""
    command, strings, at = data[0], [], 2
    while at < len(data):
        size = data[at]
        strings.append(data[at + 1:at + 1 + size].decode("utf-8", "replace"))
        at += 1 + size
    return command, strings


# ------------------------------------------------------------------------------------------------ hardware


def need(module, package):
    try:
        return __import__(module, fromlist=["_"])
    except ImportError:
        raise InstallError(f"{package} is missing: pip install -r tools/requirements-install.txt") from None


def find_port(port=None):
    if port:
        return port
    list_ports = need("serial.tools.list_ports", "pyserial")
    found = clock_ports(list_ports.comports())
    if not found:
        raise InstallError("No clock on USB. Use a data cable (not one that only charges) and plug it straight into the computer. "
                           f"If it still does not show, install the driver: CH340 {DRIVERS['CH340']} or CP210x {DRIVERS['CP210x']}")
    if len(found) > 1:
        raise InstallError("More than one serial chip like the clock's: " + ", ".join(device for device, _ in found) + ". Say which with --port")
    return found[0][0]


class Clock:
    """A connection to the bootloader of the clock through esptool."""

    def __init__(self, port):
        self.cmds = need("esptool.cmds", "esptool")
        self.port = find_port(port)
        print(f"Port: {self.port}", flush=True)
        try:
            self.esp = self.cmds.detect_chip(self.port, 115200)
        except Exception as error:  # esptool raises its own errors, which say what went wrong
            raise InstallError(f"Could not talk to the chip on {self.port}: {error}. Close any other program that uses the port "
                               "(the ESPHome log, a terminal), unplug and plug the clock again, and retry") from None
        self.chip = self.esp.get_chip_description()
        self.mac = bytes(self.esp.read_mac())
        self.esp = self.cmds.run_stub(self.esp)
        self.cmds.attach_flash(self.esp)
        self.flash = self.cmds.detect_flash_size(self.esp)
        try:
            self.esp.change_baud(460800)
        except Exception:
            pass  # some cables do not take it; 115200 is slower but works

    def check(self):
        print(f"Chip: {self.chip}\nMAC: {mac_text(self.mac)}\nFlash: {self.flash}\nName on the network: {host_for_mac(self.mac)}", flush=True)
        if not self.chip.startswith(CHIP) or self.flash != "4MB":
            raise InstallError(f"This is a {self.chip} with {self.flash} of flash, and an EleksTube IPS Gen2 has an {CHIP} with 4MB. "
                               "Stop here: it is not the clock Dekatron is made for (a Gen1 or a clone?)")

    def slow_down(self):
        """Back to 115200 baud, which every cable takes: some CH340 lose bytes at 460800 in a long reading."""
        if self.esp._port.baudrate != 115200:
            print("Going on at 115200 baud, slower but sure...", flush=True)
            self.esp.change_baud(115200)

    def read(self):
        for attempt in range(3):
            try:
                data = self.cmds.read_flash(self.esp, 0, FLASH_BYTES)
                if len(data) == FLASH_BYTES:
                    return data
            except Exception as error:
                if not type(error).__module__.startswith("esptool") or attempt == 2:
                    raise
                print(f"The reading failed ({error}).", flush=True)
            self.slow_down()
        raise InstallError("The flash could not be read whole. Use another cable or USB port and retry")

    def write(self, image, erase=True):
        if erase:
            print("Erasing the flash...", flush=True)
            self.cmds.erase_flash(self.esp)
        self.cmds.write_flash(self.esp, [(0, image)])

    def reset(self):
        self.cmds.reset_chip(self.esp, "hard-reset")
        self.esp._port.close()


def download(url, expected=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "dekatron-install"}), timeout=60) as response:
            data = response.read()
    except urllib.error.URLError as error:
        raise InstallError(f"Could not download {url}: {error}") from None
    if expected and sha256(data) != expected:
        raise InstallError(f"{url} does not match its SHA-256: the download is damaged, try again")
    return data


def catalog(site):
    try:
        versions = json.loads(download(site + "versions.json"))
    except InstallError:
        raise InstallError(f"There is no release yet at {site}versions.json. Build the firmware with ESPHome instead (CONTRIBUTING.md)") from None
    themes = json.loads(download(site + "themes/index.json")).get("themes", [])
    return versions, themes


# ------------------------------------------------------------------------------------------------ commands


def cmd_ports(args):
    list_ports = need("serial.tools.list_ports", "pyserial")
    ports = list(list_ports.comports())
    clocks = dict(clock_ports(ports))
    for port in ports:
        mark = f"  <- {clocks[port.device]}, can be the clock" if port.device in clocks else ""
        print(f"{port.device}  {port.description}{mark}")
    if not clocks:
        raise InstallError("None of these is the clock. Try another cable or port, or install the driver: "
                           f"CH340 {DRIVERS['CH340']} or CP210x {DRIVERS['CP210x']}")


def cmd_detect(args):
    clock = Clock(args.port)
    clock.check()
    clock.reset()
    print("OK: this is the clock")


def cmd_backup(args):
    folder = Path(args.dir).expanduser()
    if is_inside(folder, ROOT):
        raise InstallError(f"Keep the backup outside the project ({ROOT}), so that it is never committed. Choose another --dir")
    clock = Clock(args.port)
    clock.check()
    print("Reading the 4 MB of the flash, the first time (a few minutes)...", flush=True)
    first = clock.read()
    print("Reading it again, to compare...", flush=True)
    second = clock.read()
    clock.reset()
    if len(first) != FLASH_BYTES or first != second:
        raise InstallError("The two readings differ, so neither can be trusted. Use another cable or USB port and run backup again")
    when = datetime.now()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / backup_name(clock.mac, when)
    path.write_bytes(first)
    path.with_suffix(".json").write_text(json.dumps(backup_record(clock.mac, clock.chip, first, when), indent=2) + "\n", encoding="utf-8")
    check_backup(path, clock.mac)
    print(f"SHA-256: {sha256(first)}\nBACKUP: {path}\nOK: two readings match. Keep this file: it is the only way back to the original firmware")


def cmd_catalog(args):
    versions, themes = catalog(args.site)
    print(f"Latest release: {versions['latest']} ({versions.get('date', '')})")
    for profile in PROFILES:
        if profile in versions.get("firmware", {}):
            print(f"Profile: {profile}")
    for theme in themes:
        face = f", digits {args.site}themes/{theme['face_preview']}" if theme.get("face_preview") else ""
        print(f"Theme: {theme['id']} - {theme['name']} by {theme['author']}, {theme['license']}: {theme['description']}. "
              f"Preview {args.site}themes/{theme['preview']}{face}")


def cmd_flash(args):
    if args.firmware:
        factory = Path(args.firmware).read_bytes()
        version = Path(args.firmware).name
    else:
        versions, themes = catalog(args.site)
        version, url, digest = release_files(versions, args.profile)
        print(f"Downloading Dekatron {version} ({args.profile})...", flush=True)
        factory = download(url, digest)
    image = factory
    if args.theme_file:
        check_bin = load_check_bin()
        theme = Path(args.theme_file).read_bytes()
        report = check_bin.check(theme)
        if report.type != "theme" or not report.ok:
            raise InstallError(f"{args.theme_file} is not a theme the clock takes: {report.problems}")
        image = with_theme(factory, theme)
    elif args.theme:
        _, themes = catalog(args.site)
        match = next((theme for theme in themes if theme["id"] == args.theme), None)
        if not match:
            raise InstallError(f"There is no theme {args.theme!r}. The themes are: {', '.join(theme['id'] for theme in themes)}")
        image = with_theme(factory, download(args.site + "themes/" + match["file"], match["sha256"]))
    # The bootloader of the ESP32 is at 0x1000 and the app at 0x20000; before them the image is erased flash.
    if len(image) > FLASH_BYTES or len(image) <= 0x20000 or image[0x1000] != 0xE9 or image[0x20000] != 0xE9:
        raise InstallError("This is not a factory image for the 4 MB of the clock")

    clock = Clock(args.port)
    clock.check()
    check_backup(args.backup, clock.mac)
    print(f"Backup checked: {args.backup}", flush=True)
    print(f"Writing {version}...", flush=True)
    clock.write(image, erase=not args.no_erase)
    clock.reset()
    print(f"Name on the network: {host_for_mac(clock.mac)}\nOK: the firmware is written and the clock restarts. Next: install.py wifi")


def load_check_bin():
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import check_bin
    except ImportError:
        raise InstallError("Checking a theme file needs Pillow: pip install pillow") from None
    return check_bin


class ImprovLink:
    """Improv over the cable to a clock that runs Dekatron. Opening the port must not reset it, so both lines stay released."""

    def __init__(self, port):
        serial = need("serial", "pyserial")
        self.link = serial.Serial()
        self.link.port, self.link.baudrate, self.link.timeout = find_port(port), 115200, 0.2
        self.link.dtr = self.link.rts = False
        self.link.open()
        self.buffer = b""
        self.queue = []

    def close(self):
        self.link.close()

    def send(self, packet):
        self.link.write(packet)

    def wait(self, seconds, want):
        end = time.time() + seconds
        while True:
            while self.queue:
                result = want(*self.queue.pop(0))
                if result is not None:
                    return result
            if time.time() >= end:
                return None
            self.buffer += self.link.read(256)
            packets, self.buffer = improv_parse(self.buffer)
            self.queue.extend(packets)

    def ready(self):
        print("Waiting for the clock (it may be starting)...", flush=True)
        for _ in range(30):
            self.send(improv_rpc(RPC_STATE))
            state = self.wait(1, lambda kind, data: data[0] if kind == IMPROV_CURRENT_STATE and data else None)
            if state is not None:
                print(f"The clock is {STATES.get(state, state)}", flush=True)
                return state
        raise InstallError("The clock does not answer over USB. Is it running Dekatron (install.py flash)? "
                           "Close any other program on the port. Or set up the Wi-Fi from the code on the clock instead")

    def scan(self, attempts=4):
        """A clock without Wi-Fi scans by itself every few seconds and answers with what it saw; one that is on a
        network keeps no list, and one that has just started may not have scanned yet, so an empty answer is asked again."""
        print("Looking for Wi-Fi networks...", flush=True)
        for attempt in range(attempts):
            found = self.scan_once()
            if found or attempt == attempts - 1:
                return found
            time.sleep(4)
        return []

    def scan_once(self):
        self.send(improv_rpc(RPC_SCAN))
        found = []

        def collect(kind, data):
            if kind != IMPROV_RPC_RESULT or not data or data[0] != RPC_SCAN:
                return None
            strings = improv_strings(data)[1]
            if not strings:
                return True  # the end of the list
            found.append(strings)
            return None

        self.wait(20, collect)
        return networks(found)


def networks(results):
    """[(ssid, rssi, secured)], each name once with its strongest signal, the strongest first."""
    best = {}
    for strings in results:
        if not strings or not strings[0]:
            continue
        try:
            rssi = int(strings[1])
        except (IndexError, ValueError):
            rssi = -100
        secured = len(strings) > 2 and strings[2] == "YES"
        if strings[0] not in best or best[strings[0]][1] < rssi:
            best[strings[0]] = (strings[0], rssi, secured)
    return sorted(best.values(), key=lambda network: -network[1])


def computer_wifi():
    """The Wi-Fi this computer is on, when the system tells: a suggestion, never required."""
    import subprocess

    commands = {"win32": (["netsh", "wlan", "show", "interfaces"], r"^\s*SSID\s*:\s*(.+?)\s*$"),
                "linux": (["nmcli", "-t", "-f", "active,ssid", "dev", "wifi"], r"^(?:yes|sí|si):(.+)$")}
    if sys.platform not in commands:
        return None
    command, pattern = commands[sys.platform]
    try:
        output = subprocess.run(command, capture_output=True, text=True, timeout=10, errors="replace").stdout
    except (OSError, subprocess.SubprocessError):
        return None
    match = re.search(pattern, output, re.M)
    return match.group(1) if match else None


def bars(rssi):
    # Plain characters: a console of Windows may not print block characters.
    level = 4 if rssi >= -55 else 3 if rssi >= -65 else 2 if rssi >= -75 else 1
    return "[" + "#" * level + "." * (4 - level) + "]"


def choose_network(found, current):
    """Asks for a number in the list, or a name typed by hand."""
    for number, (ssid, rssi, secured) in enumerate(found, 1):
        notes = (" (this computer's)" if ssid == current else "") + ("" if secured else " (open)")
        print(f"  {number:2}. {ssid} {bars(rssi)}{notes}")
    print(f"  {len(found) + 1:2}. Another network, by its name")
    default = next((number for number, (ssid, _, _) in enumerate(found, 1) if ssid == current), 1 if found else len(found) + 1)
    while True:
        answer = input(f"Which one? [{default}] ").strip() or str(default)
        if answer.isdigit() and 1 <= int(answer) <= len(found):
            return found[int(answer) - 1][0]
        if answer.isdigit() and int(answer) == len(found) + 1:
            name = input("Name of the Wi-Fi: ").strip()
            if name:
                return name


def cmd_wifi(args):
    interactive = sys.stdin.isatty()
    password = os.environ.get("DEKATRON_WIFI_PASSWORD")
    if not args.scan and (password is None or not args.ssid) and not interactive:
        raise InstallError("Run this command yourself in a terminal, to choose the Wi-Fi and type its password")
    link = ImprovLink(args.port)
    try:
        link.ready()
        if args.scan or not args.ssid:
            found = link.scan()
            if args.scan:
                current = computer_wifi()
                for ssid, rssi, secured in found:
                    print(f"Network: {ssid} {bars(rssi)}{' (this computer)' if ssid == current else ''}{'' if secured else ' (open)'}")
                if not found:
                    print("No networks found: the clock only sees 2.4 GHz ones")
                return
            if not found:
                print("The clock found no networks (it only sees 2.4 GHz ones). Type the name by hand.", flush=True)
            ssid = choose_network(found, computer_wifi())
        else:
            ssid = args.ssid
        if password is None:
            password = getpass.getpass(f"Password of {ssid} (not shown, not saved): ")
        print(f"Sending the Wi-Fi {ssid}...", flush=True)
        link.send(improv_wifi(ssid, password))

        def outcome(kind, data):
            if kind == IMPROV_ERROR_STATE and data and data[0]:
                return ("error", ERRORS.get(data[0], data[0]))
            if kind == IMPROV_RPC_RESULT and data and data[0] == RPC_WIFI:
                return ("ok", improv_strings(data)[1])
            return None

        result = link.wait(args.timeout, outcome)
    finally:
        link.close()
    if result is None:
        raise InstallError("The clock did not say whether it joined. Check the name and password, and that it is a 2.4 GHz network")
    if result[0] == "error":
        raise InstallError(f"The clock says: {result[1]}. Check the password (2.4 GHz networks only)")
    for url in result[1]:
        print(f"URL: {url}")
    print("OK: the clock is on the Wi-Fi")


def http(host, method, path, body=None, password=None, timeout=10):
    import base64
    import http.client

    headers = {}
    if method == "POST":
        headers["X-Dekatron"] = "1"
        headers["Content-Type"] = "application/json"
    if password:
        headers["Authorization"] = "Basic " + base64.b64encode(f"admin:{password}".encode()).decode()
    connection = http.client.HTTPConnection(host, 80, timeout=timeout)
    try:
        connection.request(method, path, body=json.dumps(body).encode() if body is not None else None, headers=headers)
        response = connection.getresponse()
        data = response.read()
    finally:
        connection.close()
    try:
        return response.status, json.loads(data)
    except ValueError:
        return response.status, {}


def cmd_verify(args):
    host = args.host
    if not host:
        raise InstallError("Say which clock with --host: its name (elekstube-xxxxxx.local, which detect and flash print) or its IP")
    address = None
    for _ in range(args.tries):
        try:
            address = socket.gethostbyname(host)
            break
        except OSError:
            time.sleep(2)
    if not address:
        raise InstallError(f"{host} is not on the network. Give it a minute after the Wi-Fi, or use its IP (the router lists it, "
                           "and wifi printed it). Windows needs Bonjour or Windows 10 or later to find .local names")
    print(f"{host} is {address}", flush=True)
    try:
        status, info = http(address, "GET", "/api/info")
    except OSError:
        status, info = None, {}
    if status != 200 or info.get("product") != "dekatron":
        try:
            socket.create_connection((address, 3232), timeout=5).close()
        except OSError:
            raise InstallError(f"{address} does not answer as a Dekatron clock") from None
        print("OK: the clock is on the network. The clock profile has no web page, so the timezone and the password stay as built")
        return
    print(f"OK: Dekatron answers at http://{address}/ ({info.get('name', '')})", flush=True)
    password = os.environ.get("DEKATRON_PASSWORD")
    if info.get("auth") and not password:
        raise InstallError("The clock has a password: set DEKATRON_PASSWORD to change its settings")
    if args.timezone:
        rule = posix_timezone(args.timezone)
        status, answer = http(address, "POST", "/api/settings", {"timezone": rule}, password)
        if status != 200:
            raise InstallError(f"The clock refused the timezone: {answer}")
        print(f"Timezone: {args.timezone} ({rule})")
    if args.set_password:
        new = os.environ.get("DEKATRON_NEW_PASSWORD")
        if new is None:
            if not sys.stdin.isatty():
                raise InstallError("Run this command yourself in a terminal to type the password, or set DEKATRON_NEW_PASSWORD")
            new = getpass.getpass("New password of the clock (not shown, not saved): ")
        status, answer = http(address, "POST", "/api/password", {"password": new}, password)
        if status != 200:
            raise InstallError(f"The clock refused the password: {answer}")
        print("Password set. The page of the clock will ask for it (any user name)")
    print(f"PAGE: http://{address}/")


def cmd_restore(args):
    clock = Clock(args.port)
    clock.check()
    data = check_backup(args.backup, clock.mac)
    print(f"Writing the backup {args.backup} back...", flush=True)
    clock.write(data, erase=False)
    clock.reset()
    print("OK: the original firmware is back, as it was when you made the backup")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name, function, help_text, port=True):
        sub = commands.add_parser(name, help=help_text, description=help_text)
        sub.set_defaults(function=function)
        if port:
            sub.add_argument("--port", help="the serial port, when there is more than one (COM5, /dev/ttyUSB0)")
        return sub

    command("ports", cmd_ports, "the serial ports, and which ones look like the clock", port=False)
    command("detect", cmd_detect, "the chip, its MAC and its flash")
    sub = command("backup", cmd_backup, "read the whole flash twice and keep it")
    sub.add_argument("--dir", default=str(DEFAULT_BACKUPS), help=f"where to keep it, outside the project (default {DEFAULT_BACKUPS})")
    sub = command("catalog", cmd_catalog, "the latest release and the themes", port=False)
    sub.add_argument("--site", default=SITE_URL)
    sub = command("flash", cmd_flash, "write Dekatron, only with a backup of this clock")
    sub.add_argument("--backup", required=True, help="the .bin that backup made of this clock")
    sub.add_argument("--profile", choices=PROFILES, default="full")
    sub.add_argument("--theme", help="a theme of the gallery (catalog lists them); without it, the default one")
    sub.add_argument("--theme-file", help="a .theme.bin of your own")
    sub.add_argument("--firmware", help="a factory image you built, instead of the release")
    sub.add_argument("--no-erase", action="store_true", help="do not erase the flash first (keeps the settings of a Dekatron clock)")
    sub.add_argument("--site", default=SITE_URL)
    sub = command("wifi", cmd_wifi, "give the clock your Wi-Fi over USB")
    sub.add_argument("--ssid", help="the name of the Wi-Fi (2.4 GHz); without it, the clock looks for networks and you choose")
    sub.add_argument("--scan", action="store_true", help="only list the networks the clock sees")
    sub.add_argument("--timeout", type=int, default=60)
    sub = command("verify", cmd_verify, "check the clock on the network, set its timezone and password", port=False)
    sub.add_argument("--host", help="elekstube-xxxxxx.local or the IP of the clock")
    sub.add_argument("--timezone", help="a name such as Europe/Madrid")
    sub.add_argument("--set-password", action="store_true", help="ask for a new password and set it")
    sub.add_argument("--tries", type=int, default=15)
    sub = command("restore", cmd_restore, "write a backup back")
    sub.add_argument("--backup", required=True)

    args = parser.parse_args(argv)
    if hasattr(args, "site") and not args.site.endswith("/"):
        args.site += "/"
    try:
        args.function(args)
    except InstallError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except Exception as error:
        if not type(error).__module__.startswith(("esptool", "serial")):
            raise
        print(f"ERROR: the clock stopped answering: {error}. Unplug it and plug it again, try another cable or USB port, "
              "and run the same command again", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("ERROR: stopped by hand. If it was writing the flash, run the same command again before unplugging", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
