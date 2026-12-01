# Copyright (c) 2026 Joseba Egia and Dekatron contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercises the HTTP API of a real clock, which tests/ cannot do without one.

Usage: python tools/check_api.py HOST THEME_FILE [REPORT_FILE]

It replaces the theme of the clock with THEME_FILE and changes its timezone, so use a clock that is
not in service. Needs aioesphomeapi, which ESPHome installs, as the reference for the timezones.
"""
import base64
import hashlib
import http.client
import json
import socket
import sys
import time

HOST, STORE = sys.argv[1], sys.argv[2]
REPORT = sys.argv[3] if len(sys.argv) > 3 else None
results = []


def call(method, path, body=None, headers=None, password=None, timeout=60):
    headers = dict(headers or {})
    if method == "POST":
        headers.setdefault("X-Dekatron", "1")
    if password is not None:
        headers["Authorization"] = "Basic " + base64.b64encode(f"admin:{password}".encode()).decode()
    if isinstance(body, (dict, list)):
        body = json.dumps(body).encode()
        headers.setdefault("Content-Type", "application/json")
    elif body is not None:
        headers.setdefault("Content-Type", "application/octet-stream")
    connection = http.client.HTTPConnection(HOST, 80, timeout=timeout)
    started = time.time()
    connection.request(method, path, body=body, headers=headers)
    response = connection.getresponse()
    data = response.read()
    elapsed = time.time() - started
    connection.close()
    try:
        parsed = json.loads(data) if response.getheader("Content-Type", "").startswith("application/json") else data
    except ValueError:
        parsed = data
    return response.status, parsed, elapsed


def check(name, condition, detail=""):
    results.append((name, bool(condition), detail))
    print(("PASS " if condition else "FAIL ") + name + (f"  {detail}" if detail else ""), flush=True)


store = open(STORE, "rb").read()

status, info, _ = call("GET", "/api/info")
check("info is public", status == 200 and info.get("product") == "dekatron", info)

status, state, _ = call("GET", "/api/state")
check("state answers", status == 200 and "store" in state, state["store"])
print("   free heap", state["free_heap"], "largest", state["largest_block"], "theme", state["store"]["theme"], flush=True)

status, error, _ = call("POST", "/api/stop", headers={"X-Dekatron": ""})
check("post without X-Dekatron header is refused", status == 400, (status, error))
connection = http.client.HTTPConnection(HOST, 80, timeout=10)
connection.request("POST", "/api/stop", body=b"x=1", headers={"Content-Type": "application/x-www-form-urlencoded"})
response = connection.getresponse()
response.read()
check("form post is refused", response.status == 400, response.status)
connection.close()

status, error, _ = call("GET", "/api/nothing")
check("unknown call is 404", status == 404, (status, error))

# Upload while a countdown is drawing.
status, played, _ = call("POST", "/api/countdown", {"seconds": 40})
check("countdown starts", status == 200, (status, played))
status, refused, _ = call("POST", "/api/countdown", {"seconds": 0})
check("a countdown of 0 s is refused", status == 422, (status, refused))
time.sleep(2)
status, state, _ = call("GET", "/api/state")
print("   animation", state["animation"], flush=True)
status, uploaded, took = call("POST", "/api/store", store)
check("store upload", status == 200 and uploaded.get("ok") is True, uploaded)
if status == 200:
    ms, frames = uploaded["ms"], uploaded["frames"]
    print(f"   {len(store)} bytes in {ms} ms ({len(store) / ms * 1000 / 1024:.0f} KB/s), {frames} frames drawn meanwhile "
          f"= {frames / (ms / 1000):.1f} fps, round trip {took:.1f} s", flush=True)
status, state, _ = call("GET", "/api/state")
check("store is ready", state["store"]["ready"] is True, state["store"])
check("the theme is the uploaded one", state["store"]["theme"] != "", state["store"])
check("no faces or clips listed any more", "faces" not in state and "clips" not in state, sorted(state))
print("   free heap after", state["free_heap"], "largest", state["largest_block"], flush=True)

status, downloaded, took = call("GET", "/api/store")
check("store download equals what was sent", status == 200 and hashlib.sha256(downloaded).digest() == hashlib.sha256(store).digest(),
      f"{len(downloaded)} bytes in {took:.1f} s")

# A wrong file keeps the store.
status, error, _ = call("POST", "/api/store", b"this is not a store" * 50)
check("garbage is refused", status in (422, 400), (status, error))
status, state, _ = call("GET", "/api/state")
check("store survives garbage", state["store"]["ready"] is True, state["store"])
damaged = bytearray(store)
damaged[2000] ^= 0xFF
status, error, _ = call("POST", "/api/store", bytes(damaged))
check("damaged store is refused by its CRC", status == 422, (status, error))
status, state, _ = call("GET", "/api/state")
print("   after a damaged upload the store is ready:", state["store"]["ready"], state["store"]["status"], flush=True)
if not state["store"]["ready"]:
    status, uploaded, _ = call("POST", "/api/store", store)
    check("store restored", status == 200, uploaded)

# A client that goes away halfway.
sock = socket.create_connection((HOST, 80), timeout=10)
sock.sendall((f"POST /api/store HTTP/1.1\r\nHost: {HOST}\r\nX-Dekatron: 1\r\nContent-Type: application/octet-stream\r\n"
              f"Content-Length: {len(store)}\r\n\r\n").encode() + store[: len(store) // 3])
time.sleep(1)
sock.close()
time.sleep(1)
status, state, _ = call("GET", "/api/state")
print("   after a cut upload:", state["store"], flush=True)
status, error, _ = call("POST", "/api/store", store)
print("   upload right after the cut:", status, error, flush=True)
time.sleep(11)
status, uploaded, _ = call("POST", "/api/store", store)
check("upload works again after the abandoned one times out", status == 200 and uploaded.get("ok") is True, (status, uploaded))

# Time zones against the reference of ESPHome.
sys.path.insert(0, "")
from aioesphomeapi.posix_tz import DSTRuleType, parse_posix_tz

for zone in ("CET-1CEST,M3.5.0,M10.5.0/3", "EST5EDT,M3.2.0,M11.1.0", "<-03>3", "UTC0", "IST-5:30",
             "NZST-12NZDT,M9.5.0,M4.1.0/3", "AEST-10AEDT,M10.1.0,M4.1.0/3"):
    status, answer, _ = call("POST", "/api/settings", {"timezone": zone})
    reference = parse_posix_tz(zone)
    ok = status == 200 and answer["parsed"]["std"] == reference.std_offset_seconds
    if reference.dst_start.type != DSTRuleType.NONE and ok:
        mine = answer["parsed"]
        ok = (mine["dst"] == reference.dst_offset_seconds
              and mine["start"] == [int(reference.dst_start.type), reference.dst_start.month, reference.dst_start.week,
                                    reference.dst_start.day_of_week, reference.dst_start.day, reference.dst_start.time_seconds]
              and mine["end"] == [int(reference.dst_end.type), reference.dst_end.month, reference.dst_end.week,
                                  reference.dst_end.day_of_week, reference.dst_end.day, reference.dst_end.time_seconds])
    check(f"timezone {zone}", ok, answer.get("parsed") if status == 200 else (status, answer))
for bad in ("Europe/Madrid", "CET", "CET-1CEST", "CET-1CEST,M13.1.0,M10.5.0", "x" * 60):
    status, answer, _ = call("POST", "/api/settings", {"timezone": bad})
    check(f"bad timezone {bad[:20]!r} is refused", status == 422, (status, answer))
status, answer, _ = call("POST", "/api/settings", {"timezone": "CET-1CEST,M3.5.0,M10.5.0/3", "boot_animation": False})
check("boot animation off", status == 200 and answer["boot_animation"] is False, answer)
status, answer, _ = call("POST", "/api/settings", {"boot_animation": True})
check("boot animation on, timezone kept", status == 200 and answer["timezone"].startswith("CET"), answer)

# Controls of the clock: change, read back, refuse, and leave everything as it was.
status, before, _ = call("GET", "/api/state")
controls = before.get("controls", {})
check("state has controls", status == 200 and "brightness" in controls and "leds" in controls, controls)


def controls_after(body):
    status, answer, _ = call("POST", "/api/controls", body)
    time.sleep(1.5)
    return status, call("GET", "/api/state")[1]["controls"]


status, now = controls_after({"brightness": 60, "hour24": False, "transition": "Fade", "night": {"start": 22, "end": 6, "brightness": 30}})
check("controls change", status == 200 and now["brightness"] == 60 and now["hour24"] is False and now["transition"] == "Fade"
      and now["night"]["start"] == 22 and now["night"]["end"] == 6 and now["night"]["brightness"] == 30, now)
status, now = controls_after({"leds": {"on": True, "color": "#3fb6ff", "brightness": 40, "effect": "Pulse"}})
check("lights change", status == 200 and now["leds"]["on"] and now["leds"]["color"] == "#3fb6ff" and now["leds"]["brightness"] == 40
      and now["leds"]["effect"] == "Pulse", now["leds"])
status, now = controls_after({"leds": {"effect": "None", "on": False}})
check("lights off with no effect in one call", status == 200 and now["leds"]["on"] is False and now["leds"]["effect"] == "None", now["leds"])
for label, body in (("brightness too low", {"brightness": 1}), ("night hour 24", {"night": {"start": 24}}), ("bad color", {"leds": {"color": "blue"}}),
                    ("unknown effect", {"leds": {"effect": "Nope"}}), ("unknown transition", {"transition": "Spin"}), ("not json", b"x"),
                    ("leds brightness 0", {"leds": {"brightness": 0}})):
    status, answer, _ = call("POST", "/api/controls", body, headers={"Content-Type": "application/json"} if isinstance(body, bytes) else None)
    check(f"controls: {label} is refused", status in (400, 422), (status, answer))
restore = {key: controls[key] for key in ("brightness", "hour24", "leading_zero", "transition") if key in controls}
restore["night"] = {key: controls["night"][key] for key in ("start", "end", "brightness")}
restore["leds"] = {"color": controls["leds"]["color"], "brightness": controls["leds"]["brightness"], "effect": controls["leds"]["effect"], "on": controls["leds"]["on"]}
status, now = controls_after(restore)
check("controls restored", status == 200 and now["brightness"] == controls["brightness"] and now["hour24"] == controls["hour24"], now)

# Firmware: refused without a password, and refused when it is not a firmware, and the clock goes on running.
status, answer, _ = call("POST", "/api/firmware", bytes([0xE9]) * 200000)
check("firmware is refused without a password", status == 422 and "password" in answer.get("error", ""), (status, answer))

# Password.
status, answer, _ = call("POST", "/api/password", {"password": "correct horse"})
check("password set", status == 200, (status, answer))
status, answer, _ = call("GET", "/api/state")
check("state needs the password", status == 401, (status, answer))
status, answer, _ = call("GET", "/api/state", password="wrong")
check("wrong password is refused", status == 401, (status, answer))
status, answer, _ = call("GET", "/api/state", password="correct horse")
check("right password works", status == 200, status)
status, answer, _ = call("GET", "/api/info")
check("info stays public and says auth", status == 200 and answer["auth"] is True, answer)
status, answer, _ = call("POST", "/api/stop")
check("stop needs the password", status == 401, (status, answer))
for label, extra, expected in (("form post with the header but no password", {"X-Dekatron": "1"}, 401),
                               ("form post without the header", {}, 400)):
    connection = http.client.HTTPConnection(HOST, 80, timeout=10)
    connection.request("POST", "/api/stop", body=b"x=1", headers={"Content-Type": "application/x-www-form-urlencoded", **extra})
    response = connection.getresponse()
    response.read()
    check(label + " is refused", response.status == expected, response.status)
    connection.close()
status, answer, _ = call("POST", "/api/firmware", b"x" * 300000, password="correct horse")
check("junk is refused as firmware", status == 422, (status, answer))
status, answer, _ = call("POST", "/api/firmware", bytes([0xE9]) * 300000, password="correct horse")
check("an invalid image is refused as firmware", status == 422, (status, answer))
status, answer, _ = call("POST", "/api/firmware", b"abc", password="wrong")
check("firmware needs the password", status == 401, (status, answer))
status, answer, _ = call("POST", "/api/countdown", b"x" * 2000, headers={"Content-Type": "text/plain"}, password="correct horse")
check("an oversized body is refused", status == 422, (status, answer))
status, answer, _ = call("POST", "/api/settings", {"boot_animation": True}, password="correct horse")
check("settings with the password work", status == 200, (status, answer))
status, answer, _ = call("POST", "/api/store", store[:100])
check("upload needs the password", status == 401, (status, answer))
status, answer, _ = call("POST", "/api/password", {"password": ""}, password="correct horse")
check("password removed with the password", status == 200, (status, answer))
status, answer, _ = call("GET", "/api/state")
check("open again", status == 200, status)

status, state, _ = call("GET", "/api/state")
print("   final heap", state["free_heap"], "largest", state["largest_block"], flush=True)
failed = [name for name, ok, _ in results if not ok]
if REPORT:
    open(REPORT, "w").write(json.dumps({"failed": failed, "total": len(results)}))
print(f"\n{len(results) - len(failed)} of {len(results)} passed", flush=True)
