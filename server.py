#!/usr/bin/env python3
"""Phone keyboard for an Android media box.

Run this in Termux ON the media box. Open the printed address on your phone
(same Wi-Fi), enter the PIN, and type: text appears in whatever app is focused
on the box. Uses only the Python standard library plus `adb`.
"""
import json
import os
import random
import shlex
import socket
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))
ADB_TARGET = os.environ.get("ADB_TARGET", "127.0.0.1:5555")
PIN = os.environ.get("PIN") or str(random.randint(1000, 9999))
HERE = os.path.dirname(os.path.abspath(__file__))

KEYS = {
    "enter": 66, "backspace": 67, "delete": 112, "tab": 61, "space": 62,
    "up": 19, "down": 20, "left": 21, "right": 22, "ok": 23,
    "back": 4, "home": 3, "menu": 82, "play_pause": 85,
    "vol_up": 24, "vol_down": 25, "mute": 164,
}


def adb(*args):
    cmd = ["adb", "-s", ADB_TARGET, "shell", *args]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
    except FileNotFoundError:
        return False, "adb not installed (pkg install android-tools)"
    except subprocess.TimeoutExpired:
        return False, "adb timed out"
    ok = out.returncode == 0 and "error" not in (out.stdout + out.stderr).lower()
    return ok, (out.stdout + out.stderr).strip()


def connect():
    try:
        out = subprocess.run(["adb", "connect", ADB_TARGET], capture_output=True,
                             text=True, timeout=8)
        return (out.stdout + out.stderr).strip()
    except Exception as exc:  # noqa: BLE001
        return str(exc)


def send_text(text):
    # `input text` is run by the box's shell, so quote it; %s means space.
    if not text:
        return True, ""
    if not text.isascii():
        return False, "Only plain ASCII characters can be typed (adb limit)."
    safe = text.replace(" ", "%s")
    return adb("input", "text", shlex.quote(safe))


def send_key(name):
    code = KEYS.get(name)
    if code is None:
        return False, "unknown key"
    return adb("input", "keyevent", str(code))


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def _json(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] not in ("/", "/index.html"):
            return self._json(404, {"error": "not found"})
        with open(os.path.join(HERE, "index.html"), "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.headers.get("X-Pin") != PIN:
            return self._json(401, {"ok": False, "error": "Wrong PIN"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self._json(400, {"ok": False, "error": "bad request"})
        if self.path == "/auth":
            return self._json(200, {"ok": True})
        if self.path == "/type":
            ok, msg = send_text(str(data.get("text", ""))[:500])
        elif self.path == "/key":
            ok, msg = send_key(str(data.get("key", "")))
        else:
            return self._json(404, {"ok": False, "error": "not found"})
        self._json(200, {"ok": ok, "error": None if ok else msg})


def main():
    print("adb:", connect())
    print(f"\nOn your phone open:  http://{lan_ip()}:{PORT}")
    print(f"PIN: {PIN}\n(Ctrl+C to stop)")
    try:
        ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
