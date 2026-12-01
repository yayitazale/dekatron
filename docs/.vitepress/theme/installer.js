// Copyright (c) 2026 Joseba Egia and Dekatron contributors
// SPDX-License-Identifier: GPL-3.0-or-later
// What the installer in the browser decides and sends, apart from the page so that tests/installer.test.js can
// try it. It follows tools/install.py: the same checks, the same backup names and the same Improv packets.

export const FLASH_BYTES = 0x400000;
export const STORE_OFFSET = 0x2e0000;
export const APP_OFFSET = 0x20000;
export const CHIP = 'ESP32-PICO-D4';
export const PROFILES = ['full', 'clock'];
// The USB to serial chips of the clock, for the port picker of the browser: CH340, CH9102 and CP210x.
export const USB_FILTERS = [
  { usbVendorId: 0x1a86, usbProductId: 0x7523 },
  { usbVendorId: 0x1a86, usbProductId: 0x55d4 },
  { usbVendorId: 0x10c4, usbProductId: 0xea60 },
];

export function checkChip(description, flashSize) {
  if (!String(description).startsWith(CHIP) || flashSize !== '4MB') {
    return `This is a ${description} with ${flashSize || 'an unknown size of'} flash, and an EleksTube IPS Gen2 has an ${CHIP} with 4MB. It is not the clock Dekatron is made for, so nothing will be written.`;
  }
  return '';
}

export const macBytes = (text) => String(text).split(':').map((part) => parseInt(part, 16));
export const hostForMac = (text) => 'elekstube-' + macBytes(text).slice(-3).map((byte) => byte.toString(16).padStart(2, '0')).join('') + '.local';

export function backupName(mac, when) {
  const two = (n) => String(n).padStart(2, '0');
  const stamp = `${when.getFullYear()}${two(when.getMonth() + 1)}${two(when.getDate())}-${two(when.getHours())}${two(when.getMinutes())}${two(when.getSeconds())}`;
  return `dekatron-flash-${macBytes(mac).map((byte) => byte.toString(16).padStart(2, '0')).join('')}-${stamp}.bin`;
}

// The factory image of a profile in versions.json, or an explanation. It comes over https, or from the site that
// serves this page (a preview of the site on localhost, to try a build before a release).
export function pickFactory(versions, profile, origin = '') {
  const factory = versions && versions.firmware && versions.firmware[profile] && versions.firmware[profile].factory;
  const url = (factory && factory.url) || '';
  const allowed = /^https:\/\//.test(url) || (origin !== '' && url.startsWith(origin + '/'));
  if (!factory || !allowed || !/^[0-9a-f]{64}$/.test(factory.sha256 || '')) {
    return { error: `The release has no factory image for ${profile}.` };
  }
  return { version: String(versions.latest), url: factory.url, sha256: factory.sha256 };
}

// The factory image with its store replaced by another theme.
export function withTheme(factory, theme) {
  if (factory.length < STORE_OFFSET || factory[APP_OFFSET] !== 0xe9) throw new Error('This is not a factory image of Dekatron.');
  if (theme.length > FLASH_BYTES - STORE_OFFSET) throw new Error('The theme does not fit in the store.');
  const image = new Uint8Array(STORE_OFFSET + theme.length);
  image.set(factory.subarray(0, STORE_OFFSET));
  image.set(theme, STORE_OFFSET);
  return image;
}

export const hex = (bytes) => Array.from(new Uint8Array(bytes), (byte) => byte.toString(16).padStart(2, '0')).join('');

// MD5, which the flasher of the chip uses to tell that what it wrote is what it was sent.
const S = [7, 12, 17, 22, 5, 9, 14, 20, 4, 11, 16, 23, 6, 10, 15, 21];
const T = Array.from({ length: 64 }, (_, i) => Math.floor(Math.abs(Math.sin(i + 1)) * 2 ** 32) >>> 0);

export function md5(bytes) {
  const length = bytes.length;
  const padded = new Uint8Array(((length + 8) >> 6 << 6) + 64);
  padded.set(bytes);
  padded[length] = 0x80;
  const view = new DataView(padded.buffer);
  view.setUint32(padded.length - 8, (length << 3) >>> 0, true);
  view.setUint32(padded.length - 4, Math.floor(length / 0x20000000), true);
  let a0 = 0x67452301, b0 = 0xefcdab89, c0 = 0x98badcfe, d0 = 0x10325476;
  const m = new Uint32Array(16);
  for (let at = 0; at < padded.length; at += 64) {
    for (let i = 0; i < 16; i++) m[i] = view.getUint32(at + i * 4, true);
    let a = a0, b = b0, c = c0, d = d0;
    for (let i = 0; i < 64; i++) {
      let f, g;
      if (i < 16) { f = (b & c) | (~b & d); g = i; }
      else if (i < 32) { f = (d & b) | (~d & c); g = (5 * i + 1) % 16; }
      else if (i < 48) { f = b ^ c ^ d; g = (3 * i + 5) % 16; }
      else { f = c ^ (b | ~d); g = (7 * i) % 16; }
      const sum = (a + f + T[i] + m[g]) | 0;
      const shift = S[(i >> 4) * 4 + (i % 4)];
      a = d; d = c; c = b;
      b = (b + ((sum << shift) | (sum >>> (32 - shift)))) | 0;
    }
    a0 = (a0 + a) | 0; b0 = (b0 + b) | 0; c0 = (c0 + c) | 0; d0 = (d0 + d) | 0;
  }
  const out = new DataView(new ArrayBuffer(16));
  [a0, b0, c0, d0].forEach((word, i) => out.setUint32(i * 4, word, true));
  return hex(out.buffer);
}

// Improv over serial (https://www.improv-wifi.com/serial/): "IMPROV", version 1, type, length, data, checksum.
const HEADER = [0x49, 0x4d, 0x50, 0x52, 0x4f, 0x56];
export const IMPROV = { STATE: 1, ERROR: 2, RPC: 3, RESULT: 4 };
export const RPC = { WIFI: 1, STATE: 2, INFO: 3, SCAN: 4 };
export const STATES = { 2: 'ready', 3: 'joining the Wi-Fi', 4: 'on the Wi-Fi' };
export const ERRORS = { 1: 'invalid packet', 2: 'unknown command', 3: 'could not connect to that Wi-Fi', 255: 'unknown error' };

export function improvPacket(type, data) {
  const body = [...HEADER, 1, type, data.length, ...data];
  return new Uint8Array([...body, body.reduce((sum, byte) => sum + byte, 0) & 0xff, 10]);
}

export const improvRpc = (command, data = []) => improvPacket(IMPROV.RPC, [command, data.length, ...data]);

export function improvWifi(ssid, password) {
  const name = [...new TextEncoder().encode(ssid)];
  const secret = [...new TextEncoder().encode(password)];
  if (name.length < 1 || name.length > 32 || secret.length > 64) throw new Error('A Wi-Fi name has 1 to 32 bytes and a password up to 64.');
  return improvRpc(RPC.WIFI, [name.length, ...name, secret.length, ...secret]);
}

// The packets in a stream that also carries the log of the clock: { packets: [{type, data}], rest }.
export function improvParse(buffer) {
  const packets = [];
  let bytes = buffer;
  for (;;) {
    let at = -1;
    for (let i = 0; i + HEADER.length <= bytes.length; i++) {
      if (HEADER.every((byte, j) => bytes[i + j] === byte)) { at = i; break; }
    }
    if (at < 0) return { packets, rest: bytes.slice(Math.max(0, bytes.length - (HEADER.length - 1))) };
    bytes = bytes.slice(at);
    if (bytes.length < 9) return { packets, rest: bytes };
    const end = 9 + bytes[8];
    if (bytes.length < end + 1) return { packets, rest: bytes };
    const sum = bytes.slice(0, end).reduce((total, byte) => total + byte, 0) & 0xff;
    if (bytes[6] === 1 && sum === bytes[end]) {
      packets.push({ type: bytes[7], data: bytes.slice(9, end) });
      bytes = bytes.slice(end + 1);
    } else {
      bytes = bytes.slice(1);
    }
  }
}

export function improvStrings(data) {
  const strings = [];
  for (let at = 2; at < data.length; at += 1 + data[at]) strings.push(new TextDecoder().decode(data.slice(at + 1, at + 1 + data[at])));
  return { command: data[0], strings };
}

// The answers to a scan (RPC.SCAN): one result per network with its name, signal (dBm) and "YES" when it has a
// password, and an empty one at the end. The same name from several access points is shown once, the strongest.
export function improvNetworks(results) {
  const best = new Map();
  for (const strings of results) {
    const [name, rssi, secured] = strings;
    if (!name) continue;
    const network = { ssid: name, rssi: Number(rssi) || -100, secured: secured === 'YES' };
    if (!best.has(name) || best.get(name).rssi < network.rssi) best.set(name, network);
  }
  return [...best.values()].sort((a, b) => b.rssi - a.rssi);
}

export const signalBars = (rssi) => (rssi >= -55 ? 4 : rssi >= -65 ? 3 : rssi >= -75 ? 2 : 1);
