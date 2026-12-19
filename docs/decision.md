# Firmware decision: AI-on-the-edge-device

*Decided 2026-12-14, before the boards arrived.*

## Choice

Run the stock **AI-on-the-edge-device v16.1.0** firmware (pinned in `firmware/release.lock`)
with this repo's iPERL preset, setup scripts and a focus/glare page on the SD card.
No fork, no compiling.

## Options compared

| | AI-on-the-edge-device | ESPHome + OCR in Home Assistant | Custom firmware |
|---|---|---|---|
| Reads digits | On the board (TensorFlow Lite digit models, including LCD) | In HA: snapshot, ImageMagick crop, `ssocr` | Would have to build it |
| Wi-Fi without code | Yes: "AI-on-the-Edge" access point at 192.168.4.1 if `wlan.ini` is missing | Needs a captive-portal config, built in | Would have to build it |
| Calibration UI | Yes: reference image with LED intensity, brightness, contrast, rotation; alignment marks; digit-box editor; recognition view | Camera stream only; crop coordinates in shell scripts | Would have to build it |
| Bad-reading protection | Yes: no negative rates, max rate, previous value | Hand-written template checks | Would have to build it |
| Home Assistant | MQTT discovery with `water` device class and `gal`, or webhook | Native API | Would have to build it |
| Mac toolchain | `esptool` only (~50 MB venv), prebuilt binaries | ESPHome + PlatformIO toolchain, ~1–2 GB | ESP-IDF, ~2–3 GB |
| Updates | OTA from its web page | OTA from ESPHome | Would have to build it |

## Why

- **It already does every step the project needed**: setup access point for Wi-Fi, a calibration
  web UI with LED and exposure control and live preview, digit boxes, sanity checks, and
  Home Assistant discovery. The only gap was a focus aid, added as `html/focus.html`
  (it uses the firmware's own `/capture_with_flashlight` endpoint; same-origin, so no
  firmware change is needed).
- **The reading happens on the board.** The ESPHome route used by the one public iPERL
  project ([sarabveer/sensus-iperl-water-meter](https://github.com/sarabveer/sensus-iperl-water-meter))
  runs `ssocr` and ImageMagick from Home Assistant shell commands, which Home Assistant OS
  does not ship; it is also more moving parts on the HA box.
- **LCD digits are supported.** The project's model guide describes `dig-class11` as
  "well suited for LCD digits"; v16.1.0 ships `dig-class11_1910_s2_q`, with
  `dig-class100` / `dig-cont` as fallbacks to try.
- **Someone has printed an iPERL adapter for exactly this firmware**:
  [printables 611686](https://www.printables.com/model/611686-sensus-iperl-water-meter-adapter-for-jomjols-ai-on).
- **Disk space**: the Mac had about 1.8 GB free on 2026-12-14. Prebuilt binaries plus
  `esptool` fit easily; an ESPHome/PlatformIO or ESP-IDF toolchain might not.
- **Maintained**: v16.1.0 released 2026-01-11, repository pushed 2026-12-04, ~9k stars.

## Facts checked (2026-12-14)

- Release v16.1.0 assets: `bootloader.bin` @ 0x1000, `partitions.bin` @ 0x8000,
  `firmware.bin` @ 0x10000, plus `sd-card.zip` (manual-setup package). SHA256 pinned.
- Hardware needs: ESP32-CAM with OV2640, microSD, **4 or 8 MB PSRAM** (clones with 2 MB
  PSRAM do not work; the boot log says which), 5 V supply of at least 500 mA.
- SD card: single MBR partition, FAT32, 32 GB or smaller recommended (1-line SD mode).
- Setup access point starts when `/wlan.ini` or `/config/config.ini` is missing
  (`code/main/softAP.cpp`).
- MQTT meter types: `water_gal` and `water_l` are documented as **not supported by
  Home Assistant 2025.7 and later**; `water_gal_min` (gal with gal/min rate) is.
  The reference install runs Home Assistant 2026.12.
- Topics: `<MainTopic>/main/value`, `/main/rate_per_time_unit`, `/main/error`,
  availability on `<MainTopic>/connection` (`connected` / `connection lost`).

## Open risks

- **dig-class11 on this particular LCD is unproven.** Mitigation: try the other digit
  models; the project accepts training images if it really struggles.
- **iPERL display behaviour.** It is a 9-digit LCD in gallons with a flow indicator. I could
  not confirm from Sensus documents whether it ever switches to another screen, or the
  resolution of the last digit. The preset's `AllowNegativeRates = false` and
  `MaxRateValue = 30 gal/min` discard any frame that is not the running total, and the
  calibration step sets `DecimalShift` once the last digit's meaning is known.
- **Glare** from the LED on the clear cover, with no other light in the room. The focus
  page measures it; the enclosure and a paper diffuser address it.
