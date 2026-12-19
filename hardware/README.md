# Sensus iPERL Water Meter ESP32-CAM Mount

![The mount, turning](images/mount_turntable.gif)

A one-piece, support-free, light-blocking camera hood for a **Sensus iPERL 1-inch water meter**. It holds an **AI-Thinker ESP32-CAM + ESP32-CAM-MB** board stack face-down above the LCD register at a fixed focal height for reliable automated meter reading (AI-on-the-Edge / Home Assistant), with built-in clearance for the microSD card, micro-USB power plug, external RP-SMA Wi-Fi antenna, and tie-down zip ties.

Files: [`water_meter_camera_mount.3mf`](water_meter_camera_mount.3mf) · [`water_meter_camera_mount.stl`](water_meter_camera_mount.stl) (GitHub shows an interactive 3D view). Renders are made from the 3MF by [`../tools/render_model.py`](../tools/render_model.py).

## Highlights
- **360° light-tight optical hood:** Blocks ambient light for consistent flash exposure; every cutout sits outside the optical chamber or above the PCB floor.
- **6.4° tapered slip-on collar:** Flares smoothly from **98.8 mm** at the top rim to **103.3 mm** at 20 mm down to match the conical Sensus iPERL housing.
- **4-point anti-rock seating:** Sweeping rear 45° ledges rest across the flat white back deck on both sides of the rear radio dome, paired with two stepped-down front pads **10 mm** lower on the front crescent rim beside the LCD so the hood sits dead level in every direction.
- **Anti-spin indexing:** Open cutouts for the rear radio connector bump (**33.4 mm wide × 32 mm tall**) and front flip-lid hinge bracket (**27 mm wide**) keep the camera locked straight over the digits.
- **Drop-in ESP32-CAM cradle:** **41.0 × 27.5 × 8.0 mm** pocket with 35° PCB support rails, a **16.0 × 4.2 mm** recessed internal microSD card bay at one end, and a **15.0 mm** chamfered micro-USB power-cord notch at the opposite end.
- **Integrated RP-SMA Wi-Fi antenna tab:** Flat horizontal tab behind the power-cord end with a **6.7 mm** vertical hole, **2.8 mm** clamping wall, **8.5 mm** anti-spin hex pocket underneath, and a 45° root gusset.
- **Support-free zip-tie fins:** Left and right 45° corbeled side fins with roomy **3.4 × 7.2 mm** peaked slots (default for 4.8 mm zip ties, adjustable up to 7.6 mm).

| As printed | Installed orientation | Underside | Top |
|---|---|---|---|
| ![](images/mount_iso.png) | ![](images/mount_installed_orientation.png) | ![](images/mount_underside.png) | ![](images/mount_top.png) |

## Key Dimensions (Default)
| Feature | Size |
| --- | --- |
| Overall size | **130.4 × 105.7 × 126.0 mm** |
| Tapered collar bore (rim → 20 mm down) | **98.8 mm → 103.3 mm** (6.4° taper) |
| Collar skirt depth | **20.0 mm** |
| Front resting pad step-down | **10.0 mm** below rear white deck |
| Rear radio bump cutout | **33.4 mm** wide × **32.0 mm** tall above meter face |
| Front hinge notch (*Lid removed*) | **27.0 mm** wide |
| Camera height (meter face to PCB) | **98.0 mm** |
| Camera forward offset toward LCD | **8.0 mm** |
| Hood & collar wall thickness | **3.2 mm** |
| ESP32-CAM cradle pocket | **41.0 × 27.5 × 8.0 mm** |
| Internal microSD clearance bay | **16.0 mm** wide × **4.2 mm** deep |
| USB power-cord notch | **15.0 mm** wide (stops 0.5 mm above PCB floor) |
| RP-SMA antenna bulkhead mount | **6.7 mm** hole, **2.8 mm** clamping wall, **8.5 mm** hex pocket |
| Zip-tie fin slots (4.8 mm default) | **3.4 mm** wide × **7.2 mm** tall (45° peaked top) |

## What You Need
- **1×** Printed mount
- **1×** AI-Thinker ESP32-CAM (OV2640) + ESP32-CAM-MB USB board
- **1×** microSD card
- **1×** micro-USB power cable
- **1×** IPEX/U.FL to RP-SMA bulkhead pigtail (~6.35 mm thread, ~8 mm hex base) + external 2.4 GHz Wi-Fi antenna (strongly recommended; see below)
- **2×** 4.8 mm zip ties *(or 3.6 mm / 7.6 mm to match your chosen slot size)*

Shopping links are in the [main README](../README.md#1-what-you-need).

## Print Settings
- **Orientation:** Print **upside-down** as modeled (camera cradle and antenna tab flat on the build plate, tapered meter collar at the top).
- **Supports:** **OFF.** All overhangs, internal seating pads, microSD bay roof, USB notch, and zip-tie fins print cleanly without supports (outer hood walls stay within 23.5°–33.6°).
- **Material & nozzle:** PLA with a **0.4 mm nozzle**; **matte black or dark opaque filament** is recommended to block ambient light and minimize internal flash glare.
- **Bed adhesion:** Optional **5–8 mm outer brim** for extra grip on the tall flared body.

## Assembly & Installation

![Exploded view](images/install_exploded.png)

### Step 1 — Mount the External Wi-Fi Antenna
Push the brass RP-SMA bulkhead up from underneath the mounting tab so its hex shoulder locks into the underside hex pocket. Place the lock washer and tighten the hex nut on top, then screw on the Wi-Fi antenna.

### Step 2 — Seat the ESP32-CAM & microSD Card
Insert your microSD card into the ESP32-CAM, snap the IPEX antenna pigtail onto the board, and plug the ESP32-CAM onto the ESP32-CAM-MB board. Drop the stack face-down into the cradle with the micro-USB port facing the notched/antenna end and the protruding microSD card sliding into the recessed bay at the opposite end.

### Step 3 — Fit the Hood onto the Water Meter
Pop off the meter's flip-lid (for *Lid removed* mode). Align the wide rear cutout over the 12 o'clock radio bump and the front notch over the 6 o'clock hinge bracket, then press the hood straight down until all four internal pads seat firmly.

### Step 4 — Secure & Power Up
Thread two 4.8 mm zip ties through the left and right side fins, loop them around the meter body or pipe spuds, and cinch snug. Plug in the micro-USB power cable and dial in your camera focus and exposure ([calibration](../README.md#7-calibrate)).

| Render | Installed |
|---|---|
| ![](images/install_assembled.png) | ![](images/install_photo.jpg) |

## Customizable Options
The model was generated in nurb with these options; the files here are the defaults.
- **Front style:** *Lid removed* (full circular collar with front hinge notch, default) or *Lid attached* (recessed D-shaped front wall).
- **Antenna & USB side:** *Right* (default), *Left* (mirrors both the antenna tab and USB notch, moving the microSD bay to the opposite end), or *None*.
- **Zip-tie size:** *3.6*, *4.8* (default), or *7.6* mm.
- **Fit & camera tuning:** `camera_height` (98 mm default), `camera_offset` (8 mm), `cradle_height` (8 mm), `collar_depth` (20 mm), `wall` (3.2 mm), and `lid_clearance` (8 mm).

## Notes from the firmware side
- **Camera height sets focus.** The OV2640 ships focused at ~40 cm to infinity; at 98 mm the lens must be turned in once ([focus step](../README.md#71-focus-and-glare-iperl-camlocalfocushtml)). The calibrated preset on the SD card assumes the default `camera_height` and `camera_offset`; change those and redo the reference image and digit boxes.
- **Antenna:** the Aideepen boards ship with the antenna selector resistor on the IPEX socket. Measured on the bench: -79 dBm with nothing attached, -37 dBm with the supplied antenna. Use the antenna.
- **Light:** the flash LED is the only light inside the hood. Matte filament and, if needed, a paper diffuser over the LED keep glare off the meter's clear cover.

## License
[CC BY-NC-SA 4.0](../LICENSE), like the rest of this repository.
