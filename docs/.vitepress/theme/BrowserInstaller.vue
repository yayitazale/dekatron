<!--
Copyright (c) 2026 Joseba Egia and Dekatron contributors
SPDX-License-Identifier: GPL-3.0-or-later

The installer in the browser: Web Serial and esptool-js, in Chrome or Edge on a computer. The same steps as
tools/install.py, in the same order: the chip, a backup read twice and saved by the user, the firmware, the Wi-Fi.
-->
<script setup>
import { computed, onMounted, ref } from 'vue';
import { withBase } from 'vitepress';
import {
  FLASH_BYTES, PROFILES, USB_FILTERS, STATES, ERRORS, IMPROV, RPC,
  backupName, checkChip, hex, hostForMac, improvParse, improvRpc, improvStrings, improvWifi, md5, pickFactory, withTheme,
} from './installer.js';

const supported = ref(true);
const step = ref('connect'); // connect, backup, saved, choose, flash, wifi, done
const busy = ref(false);
const status = ref('');
const error = ref('');
const progress = ref(0);
const log = ref([]);

const chip = ref({ description: '', mac: '', flash: '' });
let port = null;
let transport = null;
let loader = null;

const backup = ref({ url: '', name: '', sha256: '' });
const versions = ref(null);
const themes = ref([]);
const profile = ref('full');
const theme = ref('');
const ssid = ref('');
const password = ref('');
const address = ref('');

const host = computed(() => (chip.value.mac ? hostForMac(chip.value.mac) : ''));
const terminal = {
  clean() {},
  writeLine(line) { log.value.push(line); },
  write(text) { log.value.push(text); },
};

onMounted(() => {
  supported.value = typeof navigator !== 'undefined' && 'serial' in navigator;
});

async function sha256(bytes) {
  return hex(await crypto.subtle.digest('SHA-256', bytes));
}

async function run(what, work) {
  busy.value = true;
  error.value = '';
  status.value = what;
  progress.value = 0;
  try {
    await work();
  } catch (problem) {
    error.value = (problem && problem.message) || String(problem);
  } finally {
    busy.value = false;
    status.value = '';
  }
}

async function load() {
  const { ESPLoader, Transport } = await import('esptool-js');
  return { ESPLoader, Transport };
}

async function connect() {
  await run('Connecting to the clock…', async () => {
    const { ESPLoader, Transport } = await load();
    if (!port) port = await navigator.serial.requestPort({ filters: USB_FILTERS });
    transport = new Transport(port, false);
    loader = new ESPLoader({ transport, baudrate: 460800, romBaudrate: 115200, terminal });
    await loader.main();
    const description = await loader.chip.getChipDescription(loader);
    const mac = await loader.chip.readMac(loader);
    const flash = await loader.detectFlashSize();
    chip.value = { description, mac, flash };
    const wrong = checkChip(description, flash);
    if (wrong) {
      await release();
      throw new Error(wrong);
    }
    step.value = 'backup';
  });
}

async function release() {
  try {
    if (loader) await loader.after('hard_reset');
  } catch (_) { /* the clock restarts anyway when it is unplugged */ }
  try {
    if (transport) await transport.disconnect();
  } catch (_) { /* already closed */ }
  loader = null;
  transport = null;
}

async function readAll(label) {
  status.value = label;
  return loader.readFlash(0, FLASH_BYTES, (_, done, total) => { progress.value = Math.round((done / total) * 100); });
}

async function makeBackup() {
  await run('Reading the flash…', async () => {
    const first = await readAll('Reading the 4 MB of the flash, the first time…');
    const second = await readAll('Reading it again, to compare…');
    const [a, b] = [await sha256(first), await sha256(second)];
    if (first.length !== FLASH_BYTES || a !== b) throw new Error('The two readings differ, so neither can be trusted. Use another cable or USB port and try again.');
    if (backup.value.url) URL.revokeObjectURL(backup.value.url);
    backup.value = { url: URL.createObjectURL(new Blob([first], { type: 'application/octet-stream' })), name: backupName(chip.value.mac, new Date()), sha256: a };
    step.value = 'saved';
  });
}

async function checkSaved(event) {
  const file = event.target.files && event.target.files[0];
  if (!file) return;
  await run('Checking the file you saved…', async () => {
    const digest = await sha256(await file.arrayBuffer());
    if (digest !== backup.value.sha256) throw new Error('That file is not the backup of this clock. Choose the file you just downloaded.');
    const [found, list] = await Promise.all([
      fetch(withBase('/versions.json'), { cache: 'no-store' }).then((r) => (r.ok ? r.json() : null)),
      fetch(withBase('/themes/index.json'), { cache: 'no-store' }).then((r) => (r.ok ? r.json() : { themes: [] })),
    ]);
    if (!found) throw new Error('There is no release of Dekatron yet, so there is nothing to install. Your backup is kept.');
    versions.value = found;
    themes.value = list.themes || [];
    theme.value = themes.value.some((t) => t.id === 'space') ? 'space' : '';
    step.value = 'choose';
  });
}

async function download(url, digest) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Could not download ${url}`);
  const bytes = new Uint8Array(await response.arrayBuffer());
  if ((await sha256(bytes)) !== digest) throw new Error(`${url} does not match its checksum. Try again.`);
  return bytes;
}

async function flash() {
  await run('Downloading the firmware…', async () => {
    const pick = pickFactory(versions.value, profile.value);
    if (pick.error) throw new Error(pick.error);
    let image = await download(pick.url, pick.sha256);
    const chosen = themes.value.find((t) => t.id === theme.value);
    if (chosen && chosen.id !== 'space') image = withTheme(image, await download(withBase('/themes/' + chosen.file), chosen.sha256));
    status.value = `Erasing the flash and writing Dekatron ${pick.version}…`;
    await loader.writeFlash({
      fileArray: [{ data: image, address: 0 }],
      flashMode: 'keep', flashFreq: 'keep', flashSize: 'keep',
      eraseAll: true, compress: true,
      reportProgress: (_, written, total) => { progress.value = Math.round((written / total) * 100); },
      calculateMD5Hash: md5,
    });
    await release();
    step.value = 'wifi';
  });
}

async function sendWifi() {
  await run('Waiting for the clock…', async () => {
    const secret = password.value;
    password.value = '';
    const packet = improvWifi(ssid.value.trim(), secret);
    await port.open({ baudRate: 115200 });
    await port.setSignals({ dataTerminalReady: false, requestToSend: false });
    const writer = port.writable.getWriter();
    const reader = port.readable.getReader();
    let buffer = new Uint8Array(0);
    const wait = async (ms, want) => {
      const end = Date.now() + ms;
      while (Date.now() < end) {
        const timer = new Promise((resolve) => setTimeout(() => resolve({ value: null }), Math.max(50, end - Date.now())));
        const { value } = await Promise.race([reader.read(), timer]);
        if (!value) continue;
        const { packets, rest } = improvParse(new Uint8Array([...buffer, ...value]));
        buffer = rest;
        for (const p of packets) {
          const found = want(p);
          if (found !== undefined) return found;
        }
      }
      return undefined;
    };
    try {
      let state;
      for (let i = 0; i < 30 && state === undefined; i++) {
        await writer.write(improvRpc(RPC.STATE));
        state = await wait(1000, (p) => (p.type === IMPROV.STATE ? p.data[0] : undefined));
      }
      if (state === undefined) throw new Error('The clock does not answer over USB. Unplug it and plug it again, or set up the Wi-Fi from the code the clock shows.');
      status.value = `The clock is ${STATES[state] || state}. Sending the Wi-Fi…`;
      await writer.write(packet);
      const outcome = await wait(60000, (p) => {
        if (p.type === IMPROV.ERROR && p.data[0]) return { error: ERRORS[p.data[0]] || String(p.data[0]) };
        if (p.type === IMPROV.RESULT && p.data[0] === RPC.WIFI) return { urls: improvStrings(p.data).strings };
        return undefined;
      });
      if (!outcome) throw new Error('The clock did not say whether it joined. Check the name and the password, and that it is a 2.4 GHz network.');
      if (outcome.error) throw new Error(`The clock says: ${outcome.error}. Check the name and the password (2.4 GHz only).`);
      address.value = outcome.urls[0] || `http://${host.value}/`;
      step.value = 'done';
    } finally {
      await reader.cancel().catch(() => {});
      reader.releaseLock();
      writer.releaseLock();
      await port.close().catch(() => {});
    }
  });
}

function skipWifi() {
  address.value = `http://${host.value}/`;
  step.value = 'done';
}
</script>

<template>
  <div class="installer">
    <div v-if="!supported" class="warning custom-block">
      <p>This browser cannot talk to a USB device. Open this page in <strong>Chrome</strong> or <strong>Edge</strong> on a computer, or install with an assistant.</p>
    </div>

    <template v-else>
      <ol class="steps">
        <li :class="{ on: step === 'connect' }">Connect</li>
        <li :class="{ on: step === 'backup' || step === 'saved' }">Backup</li>
        <li :class="{ on: step === 'choose' || step === 'flash' }">Firmware</li>
        <li :class="{ on: step === 'wifi' }">Wi-Fi</li>
        <li :class="{ on: step === 'done' }">Done</li>
      </ol>

      <section v-if="step === 'connect'">
        <p>Plug the clock into this computer with a USB data cable, then choose its port. It is called <code>USB-SERIAL CH340</code>, <code>CP210x</code> or similar.</p>
        <button class="go" :disabled="busy" @click="connect">Connect to the clock</button>
      </section>

      <section v-if="step === 'backup'">
        <p>This is the clock: <strong>{{ chip.description }}</strong>, MAC <code>{{ chip.mac }}</code>, {{ chip.flash }} of flash.</p>
        <p>Its original firmware is tied to this MAC and cannot be downloaded anywhere, so the whole flash is read first, twice, and compared. It takes a few minutes. Nothing is written.</p>
        <button class="go" :disabled="busy" @click="makeBackup">Read the backup</button>
      </section>

      <section v-if="step === 'saved'">
        <p>The two readings match. <strong>Save the file</strong>, and keep it somewhere safe: it is the only way back to the original firmware.</p>
        <p><a class="go" :href="backup.url" :download="backup.name">Save {{ backup.name }}</a></p>
        <p>Then choose the file you saved, so that the installer knows it is there and whole:</p>
        <input type="file" accept=".bin" :disabled="busy" @change="checkSaved" />
      </section>

      <section v-if="step === 'choose'">
        <p>Dekatron {{ versions.latest }}.</p>
        <fieldset>
          <legend>Profile</legend>
          <label v-for="p in PROFILES" :key="p"><input v-model="profile" type="radio" :value="p" />
            <strong>{{ p }}</strong>: {{ p === 'full' ? 'the web page of the clock, updates over the air, MQTT and Home Assistant (recommended)' : 'just the clock, with Wi-Fi for the time' }}
          </label>
        </fieldset>
        <fieldset v-if="themes.length">
          <legend>Theme</legend>
          <label v-for="t in themes" :key="t.id" class="theme"><input v-model="theme" type="radio" :value="t.id" />
            <img :src="withBase('/themes/' + t.preview)" :alt="t.name" loading="lazy" />
            <span><strong>{{ t.name }}</strong> by {{ t.author }}. {{ t.description }}</span>
          </label>
        </fieldset>
        <p>The flash is erased and Dekatron is written. Do not unplug the clock until it ends.</p>
        <button class="go" :disabled="busy" @click="flash">Install Dekatron</button>
      </section>

      <section v-if="step === 'wifi'">
        <p>Dekatron is installed and the clock is starting. Give it your Wi-Fi (2.4 GHz). The password goes over the cable to the clock and nowhere else.</p>
        <p class="row"><input v-model="ssid" placeholder="Wi-Fi name" autocomplete="off" /><input v-model="password" type="password" placeholder="Password" autocomplete="off" /></p>
        <button class="go" :disabled="busy || !ssid.trim()" @click="sendWifi">Join the Wi-Fi</button>
        <button class="plain" :disabled="busy" @click="skipWifi">I will use the code on the clock</button>
        <p class="hint">When the clock has no Wi-Fi it shows a code: scan it with your phone to set the Wi-Fi from there instead.</p>
      </section>

      <section v-if="step === 'done'">
        <p><strong>Done.</strong> The page of the clock is at <a :href="address" target="_blank" rel="noopener">{{ address }}</a> (for the <code>full</code> profile), once it is on the Wi-Fi.</p>
        <p>Next: set its timezone and a password in <strong>Settings</strong>, and read <a :href="withBase('/guide/using')">Using the clock</a>. Keep <code>{{ backup.name }}</code>: <a :href="withBase('/guide/safety')">it takes you back</a>.</p>
      </section>

      <p v-if="status" class="status">{{ status }} <span v-if="progress">{{ progress }}%</span></p>
      <progress v-if="busy && progress" :value="progress" max="100"></progress>
      <div v-if="error" class="danger custom-block"><p>{{ error }}</p></div>
      <details v-if="log.length" class="log"><summary>What the flasher said</summary><pre>{{ log.join('\n') }}</pre></details>
    </template>
  </div>
</template>

<style scoped>
.installer { margin: 1.5rem 0; }
.steps { display: flex; gap: 0.5rem; flex-wrap: wrap; list-style: none; padding: 0; margin: 0 0 1rem; }
.steps li { padding: 0.15rem 0.7rem; border-radius: 999px; border: 1px solid var(--vp-c-divider); color: var(--vp-c-text-2); font-size: 0.85rem; margin: 0; }
.steps li.on { border-color: var(--vp-c-brand-1); color: var(--vp-c-brand-1); font-weight: 600; }
.go, .plain { display: inline-block; padding: 0.45rem 1.1rem; border-radius: 8px; font-weight: 600; text-decoration: none; margin: 0.25rem 0.5rem 0.25rem 0; }
.go { background: var(--vp-c-brand-3); color: var(--vp-c-white); }
.go:hover { background: var(--vp-c-brand-2); color: var(--vp-c-white); }
.plain { border: 1px solid var(--vp-c-divider); }
button:disabled { opacity: 0.5; cursor: not-allowed; }
fieldset { border: 1px solid var(--vp-c-divider); border-radius: 8px; padding: 0.5rem 1rem; margin: 1rem 0; }
fieldset label { display: flex; gap: 0.6rem; align-items: center; margin: 0.4rem 0; }
.theme img { width: 220px; max-width: 45%; border-radius: 4px; background: #000; }
.row { display: flex; gap: 0.5rem; flex-wrap: wrap; }
.row input { flex: 1 1 12rem; border: 1px solid var(--vp-c-divider); border-radius: 8px; padding: 0.4rem 0.6rem; }
.hint, .status { color: var(--vp-c-text-2); font-size: 0.9rem; }
progress { width: 100%; }
.log pre { max-height: 16rem; overflow: auto; font-size: 0.75rem; }
</style>
