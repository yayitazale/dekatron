# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/install.py without a clock: what it decides, checks and sends. The parts that talk to the chip are esptool's."""
import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import install  # noqa: E402
from make_clips import FLASH_OFFSET  # noqa: E402

MAC = bytes.fromhex("246f28e05b74")
WHEN = datetime(2026, 12, 1, 10, 30, 0)


def write_backup(folder, data=None, mac=MAC):
    data = data if data is not None else bytes(range(256)) * (install.FLASH_BYTES // 256)
    path = Path(folder) / install.backup_name(mac, WHEN)
    path.write_bytes(data)
    path.with_suffix(".json").write_text(json.dumps(install.backup_record(mac, "ESP32-PICO-D4 (revision v1.1)", data, WHEN)))
    return path


def factory_image(size=0x2E0000 + 1000):
    image = bytearray(b"\xff" * size)
    image[0x1000] = 0xE9
    image[0x20000] = 0xE9
    return bytes(image)


class Helpers(unittest.TestCase):
    def test_the_store_starts_where_the_tools_put_it(self):
        self.assertEqual(install.STORE_OFFSET, FLASH_OFFSET)

    def test_the_name_on_the_network_comes_from_the_mac(self):
        self.assertEqual(install.host_for_mac(MAC), "elekstube-e05b74.local")
        self.assertEqual(install.mac_text(MAC), "24:6f:28:e0:5b:74")

    def test_only_the_serial_chips_of_the_clock_are_taken_for_it(self):
        ports = [SimpleNamespace(device="COM3", vid=None, pid=None), SimpleNamespace(device="COM5", vid=0x1A86, pid=0x7523),
                 SimpleNamespace(device="COM7", vid=0x10C4, pid=0xEA60), SimpleNamespace(device="COM9", vid=0x0403, pid=0x6001)]
        self.assertEqual(install.clock_ports(ports), [("COM5", "CH340"), ("COM7", "CP210x")])

    def test_a_timezone_name_becomes_the_rule_the_clock_reads(self):
        try:
            rule = install.posix_timezone("Europe/Madrid")
        except install.InstallError:
            self.skipTest("no tzdata on this computer")
        self.assertEqual(rule, "CET-1CEST,M3.5.0,M10.5.0/3")
        with self.assertRaises(install.InstallError):
            install.posix_timezone("Europe/Atlantis")
        with self.assertRaises(install.InstallError):
            install.posix_timezone("../etc/passwd")

    def test_the_rule_is_the_last_line_of_a_tzif_file(self):
        self.assertEqual(install.tzif_footer(b"TZif2" + b"\0" * 40 + b"\nJST-9\n"), "JST-9")
        with self.assertRaises(install.InstallError):
            install.tzif_footer(b"TZif\0" + b"\0" * 40)

    def test_the_sums_of_a_release_are_read_by_file_name(self):
        text = "a" * 64 + "  dekatron-0.1.0-full.factory.bin\n" + "b" * 64 + " *space.theme.bin\nnot a line\n"
        self.assertEqual(install.parse_sums(text), {"dekatron-0.1.0-full.factory.bin": "a" * 64, "space.theme.bin": "b" * 64})

    def test_the_factory_image_comes_from_versions_json(self):
        versions = {"latest": "0.1.0", "firmware": {"full": {"url": "u", "sha256": "c" * 64,
                                                             "factory": {"url": "https://x/f.bin", "sha256": "d" * 64}}}}
        self.assertEqual(install.release_files(versions, "full"), ("0.1.0", "https://x/f.bin", "d" * 64))
        with self.assertRaises(install.InstallError):
            install.release_files(versions, "clock")
        with self.assertRaises(install.InstallError):
            install.release_files(versions, "everything")

    def test_a_theme_replaces_the_store_of_the_factory_image(self):
        image = install.with_theme(factory_image(), b"THEME")
        self.assertEqual(image[:FLASH_OFFSET], factory_image()[:FLASH_OFFSET])
        self.assertEqual(image[FLASH_OFFSET:], b"THEME")
        with self.assertRaises(install.InstallError):
            install.with_theme(b"\xff" * (FLASH_OFFSET + 10), b"THEME")
        with self.assertRaises(install.InstallError):
            install.with_theme(factory_image(), b"x" * (install.FLASH_BYTES - FLASH_OFFSET + 1))

    def test_the_backup_is_kept_outside_the_project(self):
        self.assertTrue(install.is_inside(ROOT / "backups", ROOT))
        self.assertFalse(install.is_inside(Path.home() / "dekatron-backups", ROOT))


class Backups(unittest.TestCase):
    def test_a_backup_is_accepted_whole_and_for_its_own_clock(self):
        with tempfile.TemporaryDirectory() as folder:
            path = write_backup(folder)
            self.assertEqual(path.name, "dekatron-flash-246f28e05b74-20261201-103000.bin")
            self.assertEqual(len(install.check_backup(path, MAC)), install.FLASH_BYTES)
            with self.assertRaisesRegex(install.InstallError, "Back up this clock"):
                install.check_backup(path, bytes.fromhex("246f28000001"))

    def test_a_backup_that_changed_or_is_short_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = write_backup(folder)
            data = bytearray(path.read_bytes())
            data[1000] ^= 1
            path.write_bytes(bytes(data))
            with self.assertRaisesRegex(install.InstallError, "SHA-256"):
                install.check_backup(path, MAC)
        with tempfile.TemporaryDirectory() as folder:
            path = write_backup(folder, data=b"\xff" * 1024)
            with self.assertRaisesRegex(install.InstallError, "whole flash"):
                install.check_backup(path, MAC)
        with tempfile.TemporaryDirectory() as folder:
            path = write_backup(folder)
            renamed = path.rename(path.with_name("my-clock.bin"))
            with self.assertRaisesRegex(install.InstallError, "record"):
                install.check_backup(renamed, MAC)

    def test_a_backup_from_the_browser_is_checked_by_the_mac_in_its_name(self):
        with tempfile.TemporaryDirectory() as folder:
            path = write_backup(folder)
            path.with_suffix(".json").unlink()
            self.assertEqual(len(install.check_backup(path, MAC)), install.FLASH_BYTES)
            with self.assertRaisesRegex(install.InstallError, "Back up this clock"):
                install.check_backup(path, bytes.fromhex("246f28000001"))
            # A browser that saves the same name twice adds " (1)".
            copy = path.rename(path.with_name(path.stem + " (1).bin"))
            self.assertEqual(len(install.check_backup(copy, MAC)), install.FLASH_BYTES)


class Improv(unittest.TestCase):
    def test_a_packet_carries_its_header_version_length_and_checksum(self):
        packet = install.improv_rpc(install.RPC_STATE)
        self.assertEqual(packet[:6], b"IMPROV")
        self.assertEqual(packet[6:9], bytes([1, 3, 2]))
        self.assertEqual(packet[9:11], bytes([2, 0]))
        self.assertEqual(packet[11], sum(packet[:11]) & 0xFF)
        self.assertEqual(packet[-1:], b"\n")

    def test_the_wifi_goes_as_two_strings_with_their_length(self):
        packet = install.improv_wifi("Home", "secret")
        data = packet[9:9 + packet[8]]
        self.assertEqual(data, bytes([1, 12, 4]) + b"Home" + bytes([6]) + b"secret")
        with self.assertRaises(install.InstallError):
            install.improv_wifi("", "x")
        with self.assertRaises(install.InstallError):
            install.improv_wifi("x" * 33, "x")

    def test_packets_are_found_among_the_log_of_the_clock(self):
        state = install.improv_packet(install.IMPROV_CURRENT_STATE, bytes([2]))
        result = install.improv_packet(install.IMPROV_RPC_RESULT, bytes([1, 21, 20]) + b"http://192.168.1.198")
        damaged = bytearray(install.improv_packet(install.IMPROV_ERROR_STATE, bytes([3])))
        damaged[-2] ^= 0xFF
        stream = b"[I][wifi:123]: Connecting\r\n" + state + b"[D] log" + bytes(damaged) + result + b"IMPR"
        packets, rest = install.improv_parse(stream)
        self.assertEqual(packets, [(1, bytes([2])), (4, bytes([1, 21, 20]) + b"http://192.168.1.198")])
        self.assertTrue(rest.endswith(b"IMPR"))  # perhaps the start of the next packet
        self.assertEqual(install.improv_strings(packets[1][1]), (1, ["http://192.168.1.198"]))

    def test_a_packet_cut_in_two_reads_is_kept_until_it_is_whole(self):
        packet = install.improv_packet(install.IMPROV_CURRENT_STATE, bytes([4]))
        packets, rest = install.improv_parse(b"log" + packet[:7])
        self.assertEqual(packets, [])
        packets, rest = install.improv_parse(rest + packet[7:])
        self.assertEqual(packets, [(1, bytes([4]))])


class Commands(unittest.TestCase):
    def test_a_backup_inside_the_project_is_refused_before_touching_the_clock(self):
        self.assertEqual(install.main(["backup", "--dir", str(ROOT / "backups")]), 1)
        self.assertFalse((ROOT / "backups").exists())



class Networks(unittest.TestCase):
    def test_a_scan_lists_each_network_once_the_strongest_first(self):
        found = install.networks([["Home", "-70", "YES"], ["Cafe", "-50", "NO"], ["Home", "-60", "YES"], ["", "-40", "NO"], ["Odd", "x"]])
        self.assertEqual(found, [("Cafe", -50, False), ("Home", -60, True), ("Odd", -100, False)])
        self.assertEqual([install.bars(rssi) for rssi in (-50, -60, -70, -90)], ["[####]", "[###.]", "[##..]", "[#...]"])


if __name__ == "__main__":
    unittest.main()
