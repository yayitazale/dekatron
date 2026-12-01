// Copyright (c) 2026 Joseba Egia and Dekatron contributors
// SPDX-License-Identifier: GPL-3.0-or-later
// The theme creator as a page of its own. It runs in the browser and sends nothing anywhere: it makes a
// theme file, its digits and its animations, which the Files tab of the page of the clock takes.
(() => {
  "use strict";
  const Store = DekatronStore;
  const ROLES = [["boot", "Startup"], ["screensaver", "Screensaver"], ["countdown_end", "Countdown finale"]];
  const CAPACITY = 0x120000; // what the store of the clock holds: the whole theme
  const OVERHEAD = 8192; // the header, the entries and their tables, which the animations must leave room for

  const h = (tag, attributes = {}, ...children) => {
    const element = document.createElement(tag);
    for (const [name, value] of Object.entries(attributes)) {
      if (name === "class") element.className = value;
      else if (name.startsWith("on")) element.addEventListener(name.slice(2), value);
      else if (value === true) element.setAttribute(name, "");
      else if (value !== false && value != null) element.setAttribute(name, value);
    }
    for (const child of children.flat()) element.append(child?.nodeType ? child : document.createTextNode(child ?? ""));
    return element;
  };
  const card = (title, ...content) => h("section", { class: "card" }, h("h2", {}, title), content);
  const kilobytes = (bytes) => `${Math.round(bytes / 1024)} KB`;

  // Light or dark as the rest of the website: it keeps the choice in the key of VitePress.
  const appearance = document.getElementById("appearance");
  const showMode = () => { appearance.textContent = document.documentElement.dataset.theme === "dark" ? "☀" : "☾"; };
  showMode();
  appearance.addEventListener("click", () => {
    const dark = document.documentElement.dataset.theme !== "dark";
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    try { localStorage.setItem("vitepress-theme-appearance", dark ? "dark" : "light"); } catch (error) { /* storage can be off */ }
    showMode();
  });

  function dialog(title, content, buttons) {
    const box = h("dialog", {}, h("h3", {}, title), content, h("div", { class: "row" }, buttons));
    document.body.append(box);
    box.showModal();
    return { close: () => { box.close(); box.remove(); } };
  }

  const toast = (message, bad = false) => {
    document.querySelector(".toast")?.remove();
    const element = h("div", { class: "toast" + (bad ? " bad" : "") }, message);
    document.body.append(element);
    setTimeout(() => element.remove(), bad ? 7000 : 3000);
  };

  const name = h("input", { type: "text", maxlength: 15, placeholder: "Name of the theme", class: "grow" });
  const author = h("input", { type: "text", maxlength: 40, placeholder: "Your name (optional)", class: "grow" });
  const about = h("input", { type: "text", maxlength: 160, placeholder: "A line about it (optional)", class: "grow" });
  const license = h("input", { type: "text", maxlength: 40, value: "CC-BY-SA-4.0", class: "grow", "aria-label": "License" });
  const fit = h("select", { class: "grow", "aria-label": "Picture on the strip" },
    [h("option", { value: "fill" }, "Fill the strip, cropping"), h("option", { value: "fit" }, "Fit inside, with black around")]);
  const lights = h("select", { class: "grow", "aria-label": "Lights" },
    [h("option", { value: "follow" }, "Lights follow the picture"), h("option", { value: "flashes" }, "Only the flashes that I add"), h("option", { value: "off" }, "No lights")]);
  const still = h("select", { class: "grow", "aria-label": "What the lights follow" },
    [h("option", { value: "all" }, "Follow the whole picture"), h("option", { value: "still" }, "Follow what moves over the first picture")]);
  const gain = h("input", { type: "range", min: 20, max: 200, value: 100, "aria-label": "Strength of the lights", class: "grow" });
  const quick = h("input", { type: "range", min: 10, max: 90, value: 55, "aria-label": "How quickly the lights follow", class: "grow" });
  const preview = DekatronPreview.build({ h });
  const face = DekatronFaces.build({ h, toast });
  const result = h("div", {});

  const picks = ROLES.map(([role, label]) => {
    const pick = { role, label, files: null };
    const shown = h("span", { class: "muted" }, "Nothing chosen");
    const input = h("input", { type: "file", accept: "image/*,video/*", multiple: true, hidden: true });
    input.addEventListener("change", () => {
      pick.files = input.files.length ? [...input.files] : null;
      shown.textContent = pick.files ? (pick.files.length > 1 ? `${pick.files.length} images` : pick.files[0].name) : "Nothing chosen";
    });
    pick.seconds = h("input", { type: "number", min: 1, max: 60, value: role === "screensaver" ? 8 : 10, "aria-label": `${label} seconds` });
    pick.fps = h("input", { type: "number", min: 1, max: 30, value: 15, "aria-label": `${label} frames per second` });
    pick.row = h("div", { class: "item" }, h("div", { class: "grow" },
      h("div", { class: "name" }, label),
      h("div", { class: "row" }, h("button", { class: "btn", onclick: () => input.click() }, "Choose"), input, shown),
      h("div", { class: "row" }, h("span", { class: "muted" }, "Seconds"), pick.seconds, h("span", { class: "muted" }, "per second"), pick.fps)));
    return pick;
  });

  // The animations as the form describes them, or a word about what is missing.
  function rolesFromForm() {
    const missing = picks.find((pick) => !pick.files);
    if (missing) throw new Error(`Choose a file for ${missing.label}`);
    return picks.map((pick) => ({
      name: pick.role, label: pick.label, files: pick.files, fps: Math.min(30, Math.max(1, +pick.fps.value || 15)),
      seconds: Math.min(60, Math.max(1, +pick.seconds.value || 8)), fit: fit.value === "fit", lights: lights.value !== "off",
    }));
  }

  // What the preview was made from: when this changes, the preview and its flashes no longer match the form.
  const settingsKey = () => JSON.stringify([
    picks.map((pick) => [pick.files && pick.files.map((file) => [file.name, file.size, file.lastModified]), pick.fps.value, pick.seconds.value]),
    fit.value, lights.value, still.value, gain.value, quick.value,
  ]);
  let previewKey = null;

  // Reads the animations to play them on the six tubes and work out the lights. The flashes of the user are kept
  // as long as the form does not change.
  async function makePreview() {
    const roles = rolesFromForm();
    const progress = h("progress", { max: 1, value: 0 });
    const text = h("p", { class: "muted" }, "Reading the files…");
    const stop = { now: false };
    const shown = dialog("Preparing the preview…", h("div", {}, progress, text), [h("button", { class: "btn", onclick: () => { stop.now = true; } }, "Stop")]);
    try {
      const options = { gain: gain.value / 100, smoothing: quick.value / 100, still: still.value === "still" };
      const data = [];
      for (const [number, role] of roles.entries()) {
        data.push({ role: role.name, label: role.label, ...(await DekatronCreator.previewRole(role, options, (message, fraction) => { text.textContent = message; progress.value = (number + fraction) / roles.length; }, stop)) });
      }
      preview.load(data, lights.value !== "flashes");
      previewKey = settingsKey();
      preview.element.scrollIntoView({ behavior: "smooth", block: "start" });
    } finally {
      shown.close();
    }
  }

  async function make() {
    result.replaceChildren();
    if (!name.value.trim()) return toast("Give the theme a name", true);
    let roles;
    try {
      roles = rolesFromForm();
      // Unless there are no lights, the file takes the ones of the preview, with the flashes the user added.
      if (lights.value !== "off") {
        if (previewKey !== settingsKey()) await makePreview();
        const final = preview.leds();
        for (const role of roles) role.leds = final[role.name];
      }
    } catch (error) {
      return toast(error.message === "Stopped" ? "Stopped" : error.message, true);
    }
    preview.stop();
    let digits;
    try {
      digits = await face.digits();
    } catch (error) {
      return toast(error.message, true);
    }
    const progress = h("progress", { max: 1, value: 0 });
    const text = h("p", { class: "muted" }, "Reading the files…");
    const stop = { now: false };
    const shown = dialog("Making the theme…", h("div", {}, progress, text), [h("button", { class: "btn", onclick: () => { stop.now = true; } }, "Stop")]);
    try {
      const room = CAPACITY - OVERHEAD - digits.reduce((sum, image) => sum + image.length, 0);
      const made = await DekatronCreator.makeClips(roles, room, (message, fraction) => { text.textContent = message; progress.value = fraction; }, stop);
      const info = {};
      if (author.value.trim()) info.author = author.value.trim();
      if (license.value.trim()) info.license = license.value.trim();
      if (about.value.trim()) info.description = about.value.trim();
      const clips = Object.fromEntries(made.clips.map((clip) => [clip.name, clip]));
      const bytes = Store.buildTheme(name.value.trim(), info, digits, clips, CAPACITY);
      const report = Store.checkBin(bytes);
      if (!report.ok) throw new Error(report.problems[0].message);
      const link = h("a", { class: "btn primary", href: URL.createObjectURL(new Blob([bytes])), download: `${name.value.trim()}.theme.bin` }, `Download ${name.value.trim()}.theme.bin`);
      result.replaceChildren(
        h("p", {}, `Ready: ${kilobytes(bytes.length)}, with ${made.clips.map((clip) => `${clip.frames} frames`).join(", ")}.`),
        h("p", { class: "muted" }, "On the page of your clock, open Files and upload this file. It says what the file is before it changes anything."),
        h("div", { class: "row" }, link));
    } catch (error) {
      toast(error.message, true);
    } finally {
      shown.close();
    }
  }

  document.getElementById("app").append(
    h("h1", {}, "Creator"),
    h("p", { class: "lead" }, "Make a theme for your clock in your browser: its digits and its animations, as one file to upload in the Files tab of its page."),
    card("About the theme",
      h("div", { class: "row" }, name), h("div", { class: "row" }, author), h("div", { class: "row" }, about),
      h("div", { class: "row" }, h("span", { class: "muted" }, "License"), license)),
    card("Digits",
      h("p", { class: "muted" }, "The ten digits that the tubes show, 135 × 240 pixels each. Draw them from a font, or bring ten images."),
      face.element),
    card("Animations",
      h("p", { class: "muted" }, "Three animations: when the clock starts, the screensaver, which plays over and over while it is on, and the end of a countdown. Make the screensaver loop without a jump. Use an animated GIF, WebP or PNG, a video, or a numbered series of images for each. The animation crosses the six tubes as one wide strip, nearly six times as wide as tall. Nothing leaves your computer."),
      h("div", { class: "row" }, fit), h("div", { class: "row" }, lights),
      h("div", { class: "row" }, still),
      h("div", { class: "row" }, h("span", { class: "muted" }, "Strength"), gain, h("span", { class: "muted" }, "Speed"), quick),
      h("div", {}, picks.map((pick) => pick.row)),
      h("div", { class: "row", style: "margin-top:14px" },
        h("button", { class: "btn", onclick: () => makePreview().catch((error) => toast(error.message === "Stopped" ? "Stopped" : error.message, true)) }, "Preview and lights"),
        h("button", { class: "btn primary", onclick: make }, "Create the theme")),
      result),
    preview.element,
    card("Tips",
      h("p", { class: "muted" }, "Few colors and small movements make small files. The whole theme, digits and animations, must fit in the 1152 KB that the clock keeps for it. If it is too big, use fewer seconds or fewer frames per second."),
      h("p", { class: "muted" }, "The lights take the color of what is on each tube, and the tubes are lit left to right, so put the action where the tubes are.")));
})();
