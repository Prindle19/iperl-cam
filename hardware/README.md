# Hardware

Reserved for the printable enclosure Sean is designing in nurb (`water_meter_camera_mount`):
a cup that slips over the iPERL's round top, clears the hinged lid and the white
radio wire, and holds the ESP32-CAM looking straight down at the LCD.

STL / 3MF exports go here when they are ready, ideally with a note of the parameter
values used (camera height, offset, lid clearance, collar depth, wall, cradle height,
wire slot width).

Things the firmware side cares about:

- **Camera height** sets focus. The OV2640 ships focused at ~40 cm to infinity; at
  the ~80 mm in the current draft the lens must be turned in (see the README's
  "Focus" step). Whatever height is printed, it must not move afterwards.
- **Light**: the board's flash LED is the only light. A matte (not glossy) interior
  and a slight tilt of the board, or a paper diffuser over the LED, cut glare on the
  meter's clear cover.
- **Access**: leave the micro-USB port on the MB base reachable for power, and the
  microSD slot reachable without taking the mount apart if possible.
- **Antenna (required)**: Sean's Aideepen boards ship with the selector resistor set
  to the IPEX socket, not the printed antenna. Measured 2026-12-15 on the desk:
  -79 dBm with nothing attached, -37 dBm with the supplied antenna. The external
  antenna must always be attached, so the mount needs a cable path out of the cup
  and somewhere to hold the antenna, ideally away from the pipe and meter body.

A community iPERL adapter for the same firmware exists for reference:
<https://www.printables.com/model/611686-sensus-iperl-water-meter-adapter-for-jomjols-ai-on>
