# iperl-cam

A $15 ESP32-CAM that photographs the LCD on the Sensus iPERL 1" water meter,
reads the digits on the board and reports gallons to Home Assistant for the Energy dashboard.

The board runs the stock [AI-on-the-edge-device](https://github.com/jomjol/AI-on-the-edge-device)
firmware, **v16.1.0**. Why that and not ESPHome or custom code: [docs/decision.md](docs/decision.md).
This repo adds what's specific to the iPERL:

| Path | What it is |
|---|---|
| `firmware/release.lock` | Pinned firmware release and its SHA256 |
| `firmware/sdcard-overlay/config/config.ini` | iPERL preset: LCD digit model, 9 digit boxes, gallons, sanity limits, Eastern time, MQTT discovery |
| `firmware/sdcard-overlay/html/focus.html` | Focus and glare page, served by the board at `http://iperl-cam/focus.html` |
| `scripts/` | `setup-tools.sh`, `flash.sh`, `monitor.sh`, `format-sdcard.sh`, `make-sdcard.sh` |
| `tools/check_config.py` | Validates a `config.ini` (run automatically by `make-sdcard.sh`) |
| `tools/mock_device.py` | Stand-in for the board, to try `focus.html` with any photo |
| `ha/` | Manual MQTT sensors and a webhook fallback for Home Assistant |
| `hardware/` | Enclosure files from nurb (to come) |

## Status

The boards have not arrived. Everything that can run without one has run on this Mac:
`esptool` installs, the release downloads and matches its checksum, the SD card tree builds,
the config validates, and the focus page works against the stand-in server.

Steps marked **⚠️ untested** need the real board and may need adjusting the first time.

## What you need

- ESP32-CAM with the ESP32-CAM-MB USB base (the Aideepen 2-pack), OV2640 camera
- microSD card, **32 GB or smaller**, name brand
- A micro-USB **data** cable for flashing (charge-only cables show no port), then any 5 V
  ≥ 0.5 A USB supply at the meter
- The printed mount from `hardware/`
- Tweezers or small pliers and a craft knife, for the lens focus

## 1. Flash the board

```bash
cd ~/Documents/AntigravityProjects/iperl-cam
scripts/setup-tools.sh
```

Seat the camera board on the MB base, plug the base into the Mac, and check a port appeared:

```bash
ls /dev/cu.usbserial-* /dev/cu.wchusbserial*
```

Then flash. It reads the chip first (harmless), then asks you to type `flash` before erasing:

```bash
scripts/flash.sh
```

⚠️ untested with these boards. If it can't reach the bootloader: hold **IO0** on the MB base,
tap **RST** on the camera board, let go of IO0, and run it again; or add `--baud 115200`.
No port at all usually means a charge-only cable.

Alternative with no scripts: the project's [Web Installer](https://jomjol.github.io/AI-on-the-edge-device)
flashes from Chrome over Web Serial.

## 2. Prepare the SD card

Put the card in the Mac. Format it (**erases the card**; the script refuses internal disks and
anything over 32 GB, and asks you to type the disk name):

```bash
diskutil list external
```

```bash
scripts/format-sdcard.sh disk4
```

Then write the files. This copies the release's SD card contents plus the iPERL preset and the
focus page, and asks before replacing what's on the card:

```bash
scripts/make-sdcard.sh --volume /Volumes/IPERLCAM
```

Options:

- `--wifi` asks for the Wi-Fi name and password now and puts them on the card. Without it the
  board asks for Wi-Fi itself on first boot (step 4). Either way the password never touches git.
- `--mqtt-host <HA IP> --mqtt-user <user>` turns MQTT on and asks for the broker password.
  Use your Home Assistant IP address. You can also do
  this later in the web UI (step 6).

Eject the card and put it in the ESP32-CAM's slot.

## 3. First boot on the bench

Power it from the MB base and watch the log:

```bash
scripts/monitor.sh
```

Press RST on the board. ⚠️ untested. Look for:

- **PSRAM**: it must report 4 MB or more. 2 MB boards don't work; return that one and use the spare.
- **SD card** mounted (a fast, endless blink of the red LED means the card is the problem;
  try another, 32 GB or smaller).
- **Camera** initialised.

Quit with `Ctrl-]`.

## 4. Wi-Fi

If you used `--wifi`, skip this. Otherwise the board starts its own network:

1. On a phone or the Mac, join the Wi-Fi network **AI-on-the-Edge** (no password).
2. Open <http://192.168.4.1>.
3. Enter your Wi-Fi name and password (2.4 GHz; the ESP32 has no 5 GHz) and press
   **Write wlan.ini**, then reboot from the page.
4. Rejoin your normal Wi-Fi. After up to 3 minutes the board is on the network. It takes its
   `iperl-cam` name from the preset on the boot *after* Wi-Fi is set, so the first time it may
   answer at <http://watermeter.local>; after one more reboot it is <http://iperl-cam.local>.
   The UniFi client list shows it either way.

Mistyped the password? Take the card out, delete `wlan.ini`, and repeat.

## 5. Mount it and calibrate

Do this at the meter, with the lid open and the mount seated, because every step depends on
the camera's final position.

### Focus and glare (`/focus.html`)

The OV2640 lens ships focused at ~40 cm to infinity; at ~80 mm it must be turned in.

1. Open <http://iperl-cam.local/focus.html>.
2. Drag a box tightly around the digits, then press **Start live**.
3. Cut the dab of glue on the lens thread with a craft knife. Holding the camera body (not the
   ribbon cable), turn the lens a few degrees at a time and pause for a frame. **Sharpness**
   rises to a peak and falls once you pass it; stop at the peak. The lens is fragile.
4. **Glare** should be 0%. If not: tilt the board slightly in the mount, tape a small piece of
   paper or frosted tape over the LED, or lower the LED intensity (next step), then re-check.
5. **Stop live** before moving on.

The main UI's **Live Stream (Light on)** is handy for rough positioning first; the focus page
is for the fine turn.

### Setup wizard (main UI)

The board boots into the setup wizard (`SetupMode = true` in the preset):

1. **Reference Image and Camera Settings**: take a picture; adjust **LED intensity** (preset starts at 30),
   brightness, contrast and **rotation** until the digits are level, clear and glare-free. Save.
2. **Alignment marks**: pick two small, high-contrast, fixed features that are always in view,
   away from the digits: for example parts of the printed *iPERL* logo, the *Gal* label or
   corners of the label stickers. Not the LCD digits themselves; they change.
3. **Digit ROI**: the preset has nine placeholder boxes. Drag each onto one LCD digit, a little
   larger than the digit, all the same size. Delete any position the display never uses.
4. **Analog ROI**: none; the iPERL has no dials. Leave it empty.
5. Finish the wizard. The board starts reading every 2 minutes.

### Check the reading

- **Recognition** page: each digit with what the model saw. All nine should be right.
  If some aren't, try another digit model in Settings > Configuration > Digits
  (`dig-class100-0182`, `dig-cont_0900`), then re-check.
- **Units and decimals**: the iPERL prints no decimal point, but the last two digits are
  hundredths of a gallon, so `0 1046504 5` is 104,650.45 gal. The preset sets
  `DecimalShift = -2` for that. Confirmed on Sean's 1" iPERL: the last digits race whenever a
  tap runs. Check yours the same way, or compare with a water bill; whole gallons would be `0`.
- **Set the previous value**: in the main UI, **Set "Previous Value"** to the number on the meter.
  The sanity checks (no going backwards, at most 30 gal/min) compare against it.

⚠️ unconfirmed: whether the iPERL display ever shows another screen (for example flow rate).
If it does, those frames fail the sanity checks and are skipped. Lots of skipped readings on
the Recognition page would show it.

## 6. Home Assistant

Uses the MQTT broker Home Assistant already runs (the one govee2mqtt uses).

1. Create a broker login for the camera: in Home Assistant, **Settings > People > Users > Add
   user**, e.g. `iperl-cam`, not an administrator, local access only. The Mosquitto add-on accepts
   Home Assistant users. (You create this one; it isn't automated.)
2. On the board: **Settings > Configuration > MQTT**: enable; URI `mqtt://<HA IP>:1883`;
   user and password from step 1. The preset already sets main topic `iperl-cam`,
   **Home Assistant discovery on**, **retain on** and meter type **`water_gal_min`**
   (gallons with gal/min rate; plain `water_gal` is rejected by Home Assistant 2025.7+).
   Save and reboot. ⚠️ untested.
3. In **Settings > Devices & services > MQTT** an **iperl-cam** device appears, with a *Value*
   sensor (`gal`, water, total_increasing), a rate sensor, error and diagnostics.
4. **Settings > Dashboards > Energy > Water consumption > Add water source**: pick the
   iperl-cam *Value* sensor. Optionally a price per gallon from the water bill.

The LinkTap flow meters already in the Energy dashboard only measure irrigation; this is the
whole-house total.

Fallbacks: `ha/mqtt-manual.yaml` if discovery is off; `ha/webhook-fallback.yaml` to use the
board's webhook output instead of MQTT (same approach as the gas meter).

Note: the board's file browser can read `config/config.ini`, which holds the MQTT password
(`wlan.ini` is hidden). Give the camera its own broker user rather than reusing one.

## Updating

**System > OTA Update** in the web UI takes the `AI-on-the-edge-device__update__*.zip` from a
newer release. Updates replace the `html` folder, so re-upload `focus.html` afterwards through
**System > File Server** (into `/html/`). To move this repo to a newer release, change the three
lines in `firmware/release.lock` and re-run the scripts.

## Trying the focus page without the board

```bash
python3 tools/mock_device.py --image some-meter-photo.jpg
```

Then open <http://localhost:8099/focus.html>.
