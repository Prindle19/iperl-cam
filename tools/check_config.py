#!/usr/bin/env python3
"""Sanity-check an AI-on-the-edge-device config.ini for the iPERL setup.

    python3 tools/check_config.py firmware/sdcard-overlay/config/config.ini
    python3 tools/check_config.py build/sdcard/config/config.ini --release-sd build/sdcard

This is not the firmware's own parser; it catches the mistakes that are easy to make by
hand (wrong prefixes, a model file that isn't on the card, a meter type Home Assistant
rejects, secrets left in the repo copy). Exit status 1 on any error.
"""
import argparse
import re
import sys
from pathlib import Path

REQUIRED = ["TakeImage", "Alignment", "Digits", "PostProcessing", "AutoTimer", "System"]
PER_NUMBER = {
    "DecimalShift", "AnalogDigitTransitionStart", "ChangeRateThreshold", "AllowNegativeRates",
    "MaxRateValue", "MaxRateType", "ExtendedResolution", "IgnoreLeadingNaN",
    "CheckDigitIncreaseConsistency",
}
METER_TYPES = {
    "other", "water_m3", "water_l", "water_gal", "water_gal_min", "water_ft3",
    "gas_m3", "gas_ft3", "energy_wh", "energy_kwh", "energy_mwh",
}
HA_REJECTS = {"water_l", "water_gal"}  # per the firmware docs, since Home Assistant 2025.7
IMG_W, IMG_H = 640, 480  # VGA frame the firmware works on
ROI_RE = re.compile(r"^(\w+)\.(\w+)\s+(-?\d+)\s+(-?\d+)\s+(\d+)\s+(\d+)\s+(true|false)$")


def parse(path):
    """Return {section: {"enabled": bool, "items": [(key, value)], "lines": [raw]}}."""
    sections, cur = {}, None
    for raw in Path(path).read_text().splitlines():
        line = raw.strip()
        m = re.match(r"^(;?)\[(\w+)\]$", line)
        if m:
            cur = m.group(2)
            sections[cur] = {"enabled": m.group(1) == "", "items": [], "lines": []}
            continue
        if cur is None or not line or line.startswith(";"):
            continue
        sections[cur]["lines"].append(line)
        if "=" in line:
            k, v = line.split("=", 1)
            sections[cur]["items"].append((k.strip(), v.strip()))
    return sections


def check(path, release_sd=None):
    errors, warnings = [], []
    s = parse(path)
    get = lambda sec, key: next((v for k, v in s.get(sec, {}).get("items", []) if k == key), None)

    for sec in REQUIRED:
        if sec not in s or not s[sec]["enabled"]:
            errors.append(f"[{sec}] section missing or disabled")

    # Model on the card
    model = get("Digits", "Model")
    if not model:
        errors.append("[Digits] Model not set")
    elif not re.match(r"^/config/[\w.-]+\.tflite$", model):
        errors.append(f"[Digits] Model '{model}' should look like /config/<name>.tflite")
    elif release_sd and not (Path(release_sd) / model.lstrip("/")).is_file():
        errors.append(f"[Digits] Model {model} is not on the card ({release_sd})")

    # Digit ROIs
    rois = [ROI_RE.match(l) for l in s.get("Digits", {}).get("lines", []) if "=" not in l]
    if not rois:
        errors.append("[Digits] no ROI lines")
    for m, l in zip(rois, [l for l in s.get("Digits", {}).get("lines", []) if "=" not in l]):
        if not m:
            errors.append(f"[Digits] bad ROI line: {l}")
            continue
        x, y, w, h = map(int, m.group(3, 4, 5, 6))
        if x < 0 or y < 0 or x + w > IMG_W or y + h > IMG_H or w < 8 or h < 8:
            errors.append(f"[Digits] ROI {m.group(1)}.{m.group(2)} {x},{y} {w}x{h} falls outside the {IMG_W}x{IMG_H} frame")
    numbers = {m.group(1) for m in rois if m}

    # Post-processing prefixes and values
    for k, v in s.get("PostProcessing", {}).get("items", []):
        base = k.split(".", 1)[-1]
        if base in PER_NUMBER and "." not in k:
            errors.append(f"[PostProcessing] {k} must be prefixed with the number name, e.g. main.{k}")
        if "." in k and k.split(".", 1)[0] not in numbers:
            errors.append(f"[PostProcessing] {k} refers to number '{k.split('.', 1)[0]}', which has no ROIs")
    for n in numbers:
        mrt = get("PostProcessing", f"{n}.MaxRateType")
        if mrt and mrt not in ("AbsoluteChange", "RateChange"):
            errors.append(f"[PostProcessing] {n}.MaxRateType '{mrt}' is not AbsoluteChange or RateChange")
        if get("PostProcessing", f"{n}.AllowNegativeRates") != "false":
            warnings.append(f"{n}.AllowNegativeRates is not false: Home Assistant gets 'total', not 'total_increasing'")

    # Camera
    led = get("TakeImage", "LEDIntensity")
    if led is None or not led.isdigit() or not 0 <= int(led) <= 100:
        errors.append(f"[TakeImage] LEDIntensity '{led}' must be 0..100")

    # Timer
    try:
        if float(get("AutoTimer", "Interval")) <= 0:
            raise ValueError
    except (TypeError, ValueError):
        errors.append("[AutoTimer] Interval must be a positive number of minutes")

    # MQTT
    mt = get("MQTT", "MeterType")
    if mt is not None:
        if mt.lower() not in METER_TYPES:
            errors.append(f"[MQTT] MeterType '{mt}' unknown")
        elif mt.lower() in HA_REJECTS:
            errors.append(f"[MQTT] MeterType '{mt}' is rejected by Home Assistant 2025.7+; use water_gal_min")
    if s.get("MQTT", {}).get("enabled"):
        uri = get("MQTT", "Uri") or ""
        if "HA_HOST" in uri or not uri.startswith("mqtt://"):
            errors.append(f"[MQTT] enabled but Uri '{uri}' is not a real broker address")

    # Secrets must never be in the repo copy
    in_repo = "sdcard-overlay" in Path(path).resolve().parts
    if in_repo:
        for sec in ("MQTT", "InfluxDB", "InfluxDBv2", "Webhook"):
            for k, v in s.get(sec, {}).get("items", []):
                if k.lower() in ("password", "user", "token", "apikey") and v not in ("", "unused"):
                    errors.append(f"[{sec}] {k} is set in the repo copy; secrets belong on the card only")

    tz = get("System", "TimeZone") or ""
    if not re.match(r"^[A-Z]{3,5}-?\d", tz):
        warnings.append(f"[System] TimeZone '{tz}' does not look like a POSIX TZ string")

    if release_sd:
        for rel in ("html/focus.html", "html/index.html.gz", "config/reference.jpg"):
            if not (Path(release_sd) / rel).exists():
                errors.append(f"card is missing {rel}")
        if (Path(release_sd) / "wlan.ini").exists():
            warnings.append("wlan.ini is present, so the setup access point will not start")

    return errors, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("config")
    ap.add_argument("--release-sd", help="SD card tree to check the model and pages against")
    a = ap.parse_args()
    errors, warnings = check(a.config, a.release_sd)
    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("error:", e)
    print(f"{a.config}: {'OK' if not errors else 'FAILED'} ({len(errors)} errors, {len(warnings)} warnings)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
