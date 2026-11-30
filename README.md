# Phone keyboard for an Android media box

Type on your phone, text appears on the box. Runs in Termux on the box; your
phone only needs a browser on the same Wi-Fi.

## One-time setup (on the box)

1. Settings > About: tap *Build number* 7 times to enable Developer options.
2. Developer options: turn on *USB debugging* (and *ADB over network* / *Wireless debugging* if present).
3. In Termux:
   ```
   pkg install python android-tools git
   git clone https://github.com/kasiyamsoftware-afk/phone-keyboard
   cd phone-keyboard
   ```
4. If adb can't connect to itself, run `adb tcpip 5555` once from a computer, or use the pairing steps for Wireless debugging (`adb pair`).

## Run

```
python server.py
```

Open the printed address on your phone, enter the PIN, click a text field on the TV, and type.

## Notes

- Only plain ASCII characters can be typed (an `adb input text` limit).
- Anyone on your Wi-Fi who has the PIN can type on the box. The PIN changes each run; set your own with `PIN=1234 python server.py`.
- Change the port with `PORT=9000`; point at a different adb address with `ADB_TARGET=192.168.1.20:5555`.
- Typing the two characters `%s` in a row in one chunk is read by Android as a space (an `adb input text` quirk).
