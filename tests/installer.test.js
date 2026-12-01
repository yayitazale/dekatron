// Copyright (c) 2026 Joseba Egia and Dekatron contributors
// SPDX-License-Identifier: GPL-3.0-or-later
// The installer in the browser, against the same cases as tools/install.py (tests/test_install.py).
const test = require("node:test");
const assert = require("node:assert");
const crypto = require("node:crypto");

const installer = require("../docs/.vitepress/theme/installer.js");

test("only an ESP32-PICO-D4 with 4 MB is taken for the clock", () => {
  assert.strictEqual(installer.checkChip("ESP32-PICO-D4 (revision v1.1)", "4MB"), "");
  assert.match(installer.checkChip("ESP32-D0WD-V3 (revision v3.0)", "4MB"), /not the clock/);
  assert.match(installer.checkChip("ESP32-PICO-D4 (revision v1.1)", "8MB"), /not the clock/);
});

test("the backup and the name on the network come from the MAC, as in install.py", () => {
  const mac = "24:6f:28:e0:5b:74";
  assert.strictEqual(installer.hostForMac(mac), "elekstube-e05b74.local");
  assert.strictEqual(installer.backupName(mac, new Date(2026, 11, 1, 10, 30, 0)), "dekatron-flash-246f28e05b74-20261201-103000.bin");
});

test("the factory image is taken from versions.json only with https and its checksum", () => {
  const versions = { latest: "0.1.0", firmware: { full: { url: "u", sha256: "c".repeat(64), factory: { url: "https://x/f.bin", sha256: "d".repeat(64) } } } };
  assert.deepStrictEqual(installer.pickFactory(versions, "full"), { version: "0.1.0", url: "https://x/f.bin", sha256: "d".repeat(64) });
  assert.ok(installer.pickFactory(versions, "clock").error);
  versions.firmware.full.factory.url = "http://x/f.bin";
  assert.ok(installer.pickFactory(versions, "full").error);
  // A preview of the site may serve its own build.
  versions.firmware.full.factory.url = "http://localhost:4173/dekatron/f.bin";
  assert.ok(!installer.pickFactory(versions, "full", "http://localhost:4173").error);
  assert.ok(installer.pickFactory(versions, "full", "http://localhost:41").error);
});

test("a theme replaces the store of the factory image", () => {
  const factory = new Uint8Array(installer.STORE_OFFSET + 100).fill(0xff);
  factory[installer.APP_OFFSET] = 0xe9;
  const image = installer.withTheme(factory, new Uint8Array([1, 2, 3]));
  assert.strictEqual(image.length, installer.STORE_OFFSET + 3);
  assert.deepStrictEqual([...image.slice(installer.STORE_OFFSET)], [1, 2, 3]);
  assert.throws(() => installer.withTheme(new Uint8Array(installer.STORE_OFFSET + 1), new Uint8Array(1)));
});

test("md5 matches the one of node", () => {
  for (const size of [0, 1, 55, 56, 63, 64, 65, 1000, 70000]) {
    const data = crypto.randomBytes(size);
    assert.strictEqual(installer.md5(new Uint8Array(data)), crypto.createHash("md5").update(data).digest("hex"), `size ${size}`);
  }
});

test("Improv packets are those of install.py", () => {
  const state = installer.improvRpc(installer.RPC.STATE);
  assert.deepStrictEqual([...state], [...Buffer.from("IMPROV"), 1, 3, 2, 2, 0, [...Buffer.from("IMPROV"), 1, 3, 2, 2, 0].reduce((a, b) => a + b) & 0xff, 10]);
  const wifi = installer.improvWifi("Home", "secret");
  assert.deepStrictEqual([...wifi.slice(9, 9 + wifi[8])], [1, 12, 4, ...Buffer.from("Home"), 6, ...Buffer.from("secret")]);
  assert.throws(() => installer.improvWifi("", "x"));
});

test("Improv packets are found among the log of the clock, also when cut", () => {
  const state = installer.improvPacket(installer.IMPROV.STATE, [4]);
  const result = installer.improvPacket(installer.IMPROV.RESULT, [1, 21, 20, ...Buffer.from("http://192.168.1.198")]);
  const damaged = installer.improvPacket(installer.IMPROV.ERROR, [3]);
  damaged[damaged.length - 2] ^= 0xff;
  const stream = new Uint8Array([...Buffer.from("[I][wifi]: ok\r\n"), ...state, ...damaged, ...result.slice(0, 12)]);
  let { packets, rest } = installer.improvParse(stream);
  assert.deepStrictEqual(packets.map((p) => [p.type, [...p.data]]), [[1, [4]]]);
  ({ packets, rest } = installer.improvParse(new Uint8Array([...rest, ...result.slice(12)])));
  assert.strictEqual(packets.length, 1);
  assert.deepStrictEqual(installer.improvStrings(packets[0].data), { command: 1, strings: ["http://192.168.1.198"] });
});

test("a scan lists each network once, the strongest first", () => {
  const networks = installer.improvNetworks([["Home", "-70", "YES"], ["Cafe", "-50", "NO"], ["Home", "-60", "YES"], []]);
  assert.deepStrictEqual(networks, [{ ssid: "Cafe", rssi: -50, secured: false }, { ssid: "Home", rssi: -60, secured: true }]);
  assert.deepStrictEqual([-50, -60, -70, -90].map(installer.signalBars), [4, 3, 2, 1]);
});
