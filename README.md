# iperl-cam

**Read a Sensus iPERL water meter into Home Assistant with a $15 camera and a 3D-printed hood.**
No plumber, no utility account and no cloud. You get the whole-house gallon count every two minutes,
use and cost in the Energy dashboard, trends, time-of-day patterns, an overnight leak check and a
running estimate of your next water bill.

<p align="center">
  <img src="hardware/images/install_photo.jpg" alt="The printed hood on a Sensus iPERL meter, ESP32-CAM on top with its antenna" width="300">
  &nbsp;
  <img src="hardware/images/mount_turntable.gif" alt="The printed hood, turning" width="420">
</p>

![How it works: the camera photographs the meter's LCD, reads the digits itself, and sends gallons to Home Assistant over MQTT](docs/images/how-it-works.svg)

An ESP32-CAM sits face-down in a light-tight hood over the meter's LCD. Every two minutes it flashes its
LED, takes a photo, and reads the nine digits with the neural network built into the open-source
[AI-on-the-edge-device](https://github.com/jomjol/AI-on-the-edge-device) firmware. It sends the result to
Home Assistant over MQTT, where it appears as a normal water sensor.

> **Status: working pilot.** It has run on one 1" iPERL since December 2026. It reads correctly most
> of the time, and the firmware throws out readings that go backwards or jump too fast. It still
> sometimes mistakes a **7** for a **1** or a **6** for a **5** on this LCD. See
> [Known issues](#known-issues). Treat the numbers as a good estimate, not a billing-grade meter.

---

## Contents

1. [What you need](#1-what-you-need)
2. [Print the hood](#2-print-the-hood)
3. [Flash the camera](#3-flash-the-camera-no-terminal)
4. [Prepare the SD card](#4-prepare-the-sd-card)
5. [Connect it to Wi-Fi](#5-connect-it-to-wi-fi)
6. [Install it on the meter](#6-install-it-on-the-meter)
7. [Calibrate](#7-calibrate)
8. [Home Assistant](#8-home-assistant)
9. [Dashboards and bill estimate](#9-dashboards-and-bill-estimate)
10. [Known issues](#known-issues), [troubleshooting](#troubleshooting), [for tinkerers](#for-tinkerers)

![Setup roadmap: print, flash, SD card, Wi-Fi, mount, then focus, reference image, marks and digits, check, Home Assistant](docs/images/setup-roadmap.svg)

---

## 1. What you need

| | Part | Notes | Link |
|---|---|---|---|
| ✅ | **ESP32-CAM with ESP32-CAM-MB USB base**, OV2640 camera, external antenna | The 2-pack gives you a spare. Needs 4 MB or more of PSRAM (these have 8 MB). | [Amazon: Aideepen 2-pack with antennas](https://www.amazon.com/dp/B0FLPMGHLR) ([1-pack](https://www.amazon.com/dp/B0FLP81B44)) |
| ✅ | **microSD card, 32 GB or smaller** | Name brand. Larger cards often fail on the ESP32. | [Amazon: Lexar 32 GB 3-pack](https://www.amazon.com/dp/B09KL71CFN) |
| ✅ | **Micro-USB cable** that carries **data** | Charge-only cables don't work for flashing. 6 ft reaches an outlet. | [Amazon: MYFON 6 ft 2-pack](https://www.amazon.com/dp/B098DW7485) |
| ✅ | **USB power adapter**, 5 V, 1 A or more | Any phone charger. | [Amazon: Amazon Basics 12 W](https://www.amazon.com/dp/B0773J79KC) |
| ✅ | **2 zip ties**, 4.8 mm wide, 8 in or longer | They hold the hood to the meter body or pipe. | [Amazon: 8 in UV-black](https://www.amazon.com/dp/B00004WLJ4) |
| ✅ | **The printed hood** | [Section 2](#2-print-the-hood). About 150 g of filament. | [Amazon: SUNLU matte black PLA](https://www.amazon.com/dp/B0BFHJ4131) |
| ➕ | U.FL to RP-SMA bulkhead pigtail | Only if your board's antenna has no RP-SMA bulkhead. The hood's tab takes a ~6.35 mm RP-SMA thread with an ~8 mm hex. | [Amazon: 6 in 2-pack](https://www.amazon.com/dp/B0CS61VY1J) |
| 🔧 | A computer with **Chrome or Edge**, a phone, a craft knife and small pliers | The knife and pliers are for turning the camera lens to focus it. | |

Total: about **$35** for one meter, less if neighbors split the packs. Prices checked December 2026.

> **The antenna is not optional.** These boards come with the antenna selector set to the external
> socket. Measured on the bench: **-79 dBm** with nothing attached and **-37 dBm** with the antenna.
> A basement meter needs every bit of that.

## 2. Print the hood

The hood is a one-piece, support-free, light-blocking cup. It slides over the iPERL's register,
indexes on the radio bump and the lid hinge so it can't spin, and holds the camera **98 mm** above the
LCD.

| As printed (collar up) | Installed (collar down) | Underside, antenna tab | From the top |
|---|---|---|---|
| ![](hardware/images/mount_iso.png) | ![](hardware/images/mount_installed_orientation.png) | ![](hardware/images/mount_underside.png) | ![](hardware/images/mount_top.png) |

- **Files:** [`hardware/water_meter_camera_mount.3mf`](hardware/water_meter_camera_mount.3mf) and
  [`.stl`](hardware/water_meter_camera_mount.stl). Click the STL on GitHub to spin it in 3D in your browser.
- **Orientation:** print it **upside down, as modeled**: camera cradle and antenna tab flat on the bed,
  collar at the top.
- **Supports: off.** Every overhang is self-supporting.
- **Material:** PLA, 0.4 mm nozzle, **matte black or another dark opaque color**, to block light and cut
  glare from the LED. An optional 5–8 mm brim helps the tall body stay put.
- Full dimensions, design notes and the options it was generated with: [`hardware/README.md`](hardware/README.md).

## 3. Flash the camera (no terminal)

1. Seat the ESP32-CAM on the MB base: the camera faces up, and the pins line up with the base.
2. Plug the base into your computer with the **data** cable.
3. In **Chrome or Edge**, open the AI-on-the-edge
   [**Web Installer**](https://jomjol.github.io/AI-on-the-edge-device/). Click **Install**, pick the serial
   port that appears (on a Mac it looks like `usbserial-…`, on Windows `COM…`), and wait about two minutes.
4. No port in the list? Try another cable first; most are charge-only. On Windows you may need the
   [CH340 driver](https://www.wch-ic.com/downloads/CH341SER_EXE.html).

This project was tested with firmware **v16.1.0**. The Web Installer installs the latest release, which
should work the same. Want exactly v16.1.0? The `bootloader.bin`, `partitions.bin` and `firmware.bin`
files are on the [release page](../../releases/latest), and [For tinkerers](#for-tinkerers) shows how to flash them.

## 4. Prepare the SD card

1. Download **`iperl-cam-sdcard-v1.0.zip`** from the [latest release](../../releases/latest). It holds the
   firmware's SD card files plus this project's iPERL settings, already calibrated for this hood.
2. Format the card as **FAT32** (Windows) or **MS-DOS (FAT)** with the **Master Boot Record** scheme
   (Mac Disk Utility: click **Show All Devices**, select the card itself, then **Erase**).
   **This erases the card.**
3. Unzip the file and copy **everything inside it** onto the card, so `config`, `html` and the rest sit
   at the top level of the card, not inside another folder.
4. Eject the card and push it into the slot on the ESP32-CAM, contacts facing the board.

## 5. Connect it to Wi-Fi

With the card in, power the camera from any USB charger. With no Wi-Fi saved, it makes its own
network:

1. On your phone, join the Wi-Fi network **`AI-on-the-Edge`**. It has no password.
2. In the phone's browser, type **`192.168.4.1`**. No page pops up on its own; you have to type it.
   This address is the same for everyone. It belongs to the camera's own temporary setup network,
   not to your home network, and it goes away once the camera joins your Wi-Fi.
3. Type your home Wi-Fi name and password exactly. It's 2.4 GHz only; most routers offer that
   alongside 5 GHz under the same name. Save, then reboot from the page.
4. Rejoin your normal Wi-Fi. After a minute or two the camera answers at
   **<http://iperl-cam.local>**. If that doesn't open, find `iperl-cam` or `watermeter` in your router's
   list of connected devices and use its IP address.

Mistyped the password? Take the card out, delete `wlan.ini` from it, and repeat.

## 6. Install it on the meter

![Exploded view: antenna, ESP32-CAM, printed hood, Sensus iPERL](hardware/images/install_exploded.png)

1. **Antenna.** Push the RP-SMA bulkhead up through the tab from underneath so its hex sits in the hex
   pocket. Add the washer and nut, then screw on the antenna. Snap the small U.FL plug onto the
   ESP32-CAM's antenna socket. It clicks on; press straight down.
2. **Camera.** With the SD card in, drop the board stack into the cradle **face down**: the camera looks
   through the hole, the micro-USB port faces the notch by the antenna, and the SD card slides into the
   recess at the other end.
3. **Hood.** Flip open the meter's lid and pop it off its hinge. Line up the wide cutout with the radio
   bump at 12 o'clock and the narrow notch with the hinge at 6 o'clock, then press the hood straight
   down until it sits level.
4. **Secure and power.** Run a zip tie through each side fin and around the meter body or pipe, and
   pull them snug. Plug in the USB cable.

| Assembled (render) | Assembled (real) |
|---|---|
| ![](hardware/images/install_assembled.png) | ![](hardware/images/install_photo.jpg) |

## 7. Calibrate

Do this at the meter, with the hood on, from a phone or laptop on your Wi-Fi. Because the hood fixes the
camera's height and rotation, the SD card already has working settings from the reference install
(zoom, rotation, alignment marks, digit boxes). Usually you just **focus, check and nudge**.

The camera starts in the **setup wizard**:

![The firmware's setup wizard welcome page](docs/images/setup/01-setup-wizard.png)

### 7.1 Focus and glare: `http://iperl-cam.local/focus.html`

The camera lens comes focused for across a room. At 98 mm the digits are a blur until you turn it in.
This project adds a focus page that scores sharpness live.

![Focus page: live picture with sharpness, glare and brightness scores](docs/images/setup/02-focus-glare.png)

1. Open `/focus.html`. Drag a box tightly around the digits, then press **Start live**.
2. With a craft knife, cut the dab of glue on the lens thread. Hold the camera body, not the ribbon
   cable, and turn the lens with small pliers a few degrees at a time, pausing for a new frame.
   **Sharpness** climbs to a peak, then falls once you pass it. Go back to the peak. Turning
   counter-clockwise brings the focus closer.
3. **Glare** should be near 0%. If it isn't, lower the LED intensity in the next step, or tape a small
   piece of paper over the LED as a diffuser.
4. Press **Stop live**.

### 7.2 Reference image

![Reference image page: rotation, LED intensity, brightness and contrast](docs/images/setup/03-reference-image.png)

**Create New Reference**, then adjust until the digits are **level, sharp and evenly lit**.
The preset uses rotation **88°**, LED intensity **100** with a **fixed exposure of 800** (auto exposure
off), and a zoom of the center of the sensor. The fixed exposure matters: see [Known issues](#known-issues). If your
digits look tilted, change the rotation by a degree or two. Save.

### 7.3 Alignment marks

![Alignment marks: the green "sensus" logo and the iPERL logo](docs/images/setup/04-alignment-marks.png)

Two small, high-contrast features that never change, so each new photo can be lined up with the
reference. The preset uses the green **sensus** logo and the **iPERL** logo. Check that the red box sits
on each one; drag it there if not. Never use the LCD digits: they change.

### 7.4 Digit boxes

![Digit boxes: nine red boxes, one per LCD digit](docs/images/setup/05-digit-boxes.png)

There are nine boxes, one per digit, all the same size. Each box should hold one digit with a little
margin. **Keep the tops of the boxes just below the row of small bars above the digits.** When those
bars touch a box, a **1** reads as a **7**.
With **Synchronize y, Δx and Δy** ticked, moving one box moves them all up or down.

There are no analog dials on an iPERL, so skip the analog step.

### 7.5 Check the reading and set the previous value

![Set previous value page](docs/images/setup/06-previous-value.png)

The iPERL shows nine digits. A **tiny decimal point** sits before the last two. You can see it on the
meter, but it's too small to show up in the camera's photo. So the **last two digits are hundredths of a
gallon**: `0104656.50` on the meter is **104,656.50 gallons**. Run a tap and the last digits race. The
preset already divides by 100 (`DecimalShift = -2`), so the camera reads the nine digits as one number
and puts the point back.

1. Finish the wizard. The camera starts reading every two minutes.
2. Compare the overview page with the meter. Then **Set "Previous Value"** to the number on the meter,
   so the sanity checks start from the truth.

![Overview: value, raw value, status and the latest picture with the digit boxes](docs/images/setup/07-overview.png)

## 8. Home Assistant

The camera talks to Home Assistant through **MQTT**, and Home Assistant finds it on its own.

1. **MQTT broker.** If you don't have one, install the **Mosquitto broker** add-on
   (**Settings → Add-ons**) and the **MQTT** integration it offers.
2. **A login for the camera.** **Settings → People → Users → Add user**, e.g. `iperl-cam`, not an
   administrator, local access only. Mosquitto accepts Home Assistant users.
3. **On the camera:** **Settings → Configuration → MQTT**. Tick it on, then:
   - URI `mqtt://<your Home Assistant IP>:1883`
   - user and password from step 2
   - The preset already sets topic `iperl-cam`, Home Assistant discovery on, retained messages, and meter
     type `water_gal_min`. Plain `water_gal` is rejected by Home Assistant 2025.7 and later.
   - Save and reboot.
4. **Settings → Devices & services → MQTT** now has an **iperl-cam** device:

![The iperl-cam device in Home Assistant: value in gallons, rate, error and diagnostics](docs/images/ha/mqtt-device.png)

| Entity | What it is |
|---|---|
| `sensor.iperl_cam_value` | **Meter total, gal**: device class water, total_increasing. This is the one to use. |
| `sensor.iperl_cam_rate_per_time_unit` | Flow, gal/min |
| `sensor.iperl_cam_error` | `no error`, or why a reading was skipped |
| `binary_sensor.iperl_cam_problem` | On while readings are being rejected |
| `sensor.iperl_cam_raw`, `_timestamp`, `_wifirssi`, `_uptime`, … | Diagnostics |

5. **Energy dashboard:** **Settings → Dashboards → Energy → Water consumption → Add water source**. Pick
   *iperl-cam Value*, and optionally a price per gallon from your bill: price per 1,000 gal ÷ 1,000.
   Home Assistant then creates `sensor.iperl_cam_value_cost`.

![Energy dashboard with water next to gas](docs/images/ha/energy-dashboard.png)

Not using discovery? [`ha/mqtt-manual.yaml`](ha/mqtt-manual.yaml) defines the sensors by hand, and
[`ha/webhook-fallback.yaml`](ha/webhook-fallback.yaml) uses the camera's webhook instead of MQTT.

## 9. Dashboards and bill estimate

### Gas & Water dashboard

[`ha/dashboard-gas-water.yaml`](ha/dashboard-gas-water.yaml) is a two-view dashboard. Paste it into a new
dashboard's raw configuration editor. It needs [apexcharts-card](https://github.com/RomRider/apexcharts-card)
from HACS.

- Today, this week, this month and cost this month.
- Per hour (2 days), per day (30 days), per week (6 months) and per month (12 months), with daily cost.
- **Time of day**: average use for each hour over 28 days.
- **Day of week**: average daily use per weekday over 12 weeks.
- **Overnight 1–5 am leak check**: steady use while everyone sleeps usually means a running toilet or a leak.
- Flow rate over 24 hours, the bill estimate, and the camera's health.
- A matching gas view, if you also read your gas meter (delete it otherwise).

| Water | Gas |
|---|---|
| ![Water view](docs/images/ha/dashboard-water.png) | ![Gas view](docs/images/ha/dashboard-gas.png) |

### Quarterly bill estimate

[`ha/water-bill.yaml`](ha/water-bill.yaml) is a Home Assistant package with:

- **bill so far**
- **projected bill** for the quarter
- **gallons since the last reading**
- **billed units** (whole 1,000s of gallons, the way the meter is read)
- an automation that stores the reading on each read day

It comes set up for a bill with a flat quarterly water and sewer charge plus a charge per 1,000
gallons. The example rates are from one Brielle, NJ bill in 2026: $245 flat per quarter, plus $5.214
per 1,000 gal. Change `FLAT`, `RATE` and the read months to match your own bill.

Then set **Last bill reading** and **Last bill read date** from your most recent bill, once.

## Known issues

- **Torn pictures in the dark (fixed in the preset).** With auto exposure in an unlit room, the
  ESP32-CAM exposes so long that the picture tears: the top half of each digit shifts sideways from the
  bottom half, and every model misreads it. In a night test, 15 of 18 auto-exposure photos were torn.
  The preset turns auto exposure off (`CamAec = false`, `CamAec2 = false`), sets `CamAecValue = 800`
  and the LED to 100. Exposures from 650 to 1000 all read correctly; 400 was too dark and 1200 tore.
- **7 vs 1, and 6 vs 5.** `dig-class11_1910` sometimes confused these on the iPERL's LCD. The preset
  uses `dig-class11_1900`, which read every clean test photo correctly; `dig-class100` misread even
  clean ones. A wrong reading **lower** than the last good one is rejected (`Neg. Rate` on the
  overview); a wrong reading slightly **higher** gets through and costs a few gallons until the next
  correct one.
- **A correction can show as negative use.** If a bad high reading got through and you then set the
  previous value back down, Home Assistant counts the drop as negative water for that hour. Fix it in
  **Developer tools → Statistics → `sensor.iperl_cam_value` → adjust sum** for that hour.
- **No captive portal.** Step 5 needs `192.168.4.1` typed by hand. That's how the firmware works.
- **Weak Wi-Fi.** Basements are hard on 2.4 GHz. The board's file uploads can fail halfway on a weak
  link and leave an empty file. If the camera won't start after you change a setting, check
  `config/config.ini` in the file server (**System → File Server**) and restore it from the release zip.

## Troubleshooting

| Symptom | Fix |
|---|---|
| No serial port when flashing | Charge-only cable. Try another, or install the CH340 driver (Windows). |
| Red LED blinks fast and nonstop | SD card problem: reformat FAT32 with MBR, or use a card of 32 GB or smaller. |
| Can't find the `AI-on-the-Edge` network | Wait two minutes after power-on. Make sure `wlan.ini` is **not** on the card. |
| `iperl-cam.local` won't open | Use the IP address from your router. Some Android phones don't resolve `.local`. |
| Picture is blurry | Turn the lens in further: [7.1](#71-focus-and-glare-iperl-camlocalfocushtml). |
| Bright white blob on the digits | Lower LED intensity and raise `CamAecValue` a little (stay under ~1000), or add a paper diffuser over the LED. |
| Digits look torn or doubled | Auto exposure is on in a dark room. Use the preset's fixed exposure (`CamAec = false`, `CamAecValue = 800`). |
| `Neg. Rate` errors that don't stop | A bad high reading got accepted. Set the previous value to the real meter number. |
| Entities `Unavailable` in Home Assistant | The camera rebooted or dropped Wi-Fi. Check the antenna and power. |

## For tinkerers

Everything above works without a terminal. This repo also has Mac/Linux scripts for doing it from a shell:

```bash
scripts/setup-tools.sh                     # esptool in a local venv
scripts/flash.sh                           # flash the pinned v16.1.0 (asks before erasing)
scripts/monitor.sh                         # serial log: PSRAM size, SD card, camera, Wi-Fi RSSI
scripts/format-sdcard.sh disk4             # FAT32/MBR; refuses internal disks and cards over 32 GB
scripts/make-sdcard.sh --volume /Volumes/IPERLCAM [--wifi] [--mqtt-host IP --mqtt-user NAME]
```

Passwords given to `make-sdcard.sh` are written only to the card, never to the repo.

| Path | What it is |
|---|---|
| `firmware/release.lock` | The pinned firmware release and its SHA256 |
| `firmware/sdcard-overlay/` | The iPERL preset (`config/config.ini`), alignment marks, reference image, and `html/focus.html` |
| `hardware/` | The hood (3MF, STL), renders, and design notes |
| `ha/` | Dashboard, bill estimate package, manual MQTT and webhook configs |
| `tools/check_config.py` | Validates a `config.ini` |
| `tools/mock_device.py` | Stand-in for the board, to try `focus.html` with any photo |
| `tools/render_model.py` | Renders the images in `hardware/images` from the 3MF |
| `docs/decision.md` | Why AI-on-the-edge-device, and not ESPHome or custom firmware |

**Updating the firmware:** use **System → OTA Update** in the web UI with a newer
`AI-on-the-edge-device__update__*.zip`. Updates replace the `html` folder, so upload `focus.html` again
afterwards (**System → File Server → /html/**).

## Credits and license

- **Firmware:** [AI-on-the-edge-device](https://github.com/jomjol/AI-on-the-edge-device) by jomjol and
  contributors. It is licensed for **private, non-commercial use only**; see
  [`firmware/AI-on-the-edge-device-LICENSE.md`](firmware/AI-on-the-edge-device-LICENSE.md). The SD card zip
  is that firmware's card image, **modified** by this project (preset, reference images, focus page). It
  is not provided by the firmware's authors.
- **Hood:** designed for this project with nurb. Another iPERL adapter for the same firmware, for
  comparison: [Printables 611686](https://www.printables.com/model/611686-sensus-iperl-water-meter-adapter-for-jomjols-ai-on).
- **This project** (hood, docs, images, scripts, Home Assistant configs) is licensed
  [**CC BY-NC-SA 4.0**](LICENSE). Share and adapt it with credit, not commercially, under the same
  license. It's non-commercial to match the firmware it depends on.
- Not affiliated with Sensus or Xylem. *Sensus* and *iPERL* are their trademarks. Fitting the hood needs
  no tools and changes nothing on the meter. Check your utility's rules if you're unsure.
