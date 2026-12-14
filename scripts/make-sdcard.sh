#!/usr/bin/env bash
# Build the microSD card contents: the release's sd-card.zip plus this repo's iPERL preset
# (config/config.ini) and the focus/glare page (html/focus.html).
#
#   scripts/make-sdcard.sh [--volume /Volumes/IPERLCAM] [--wifi] [--mqtt-host 192.168.x.y --mqtt-user NAME]
#
#   (no options)   build into build/sdcard only, for a look
#   --volume DIR   also copy onto a mounted, FAT32-formatted card (replaces what is there)
#   --wifi         ask for the Wi-Fi name and password now and write wlan.ini on the card.
#                  Without it there is no wlan.ini, so the board starts its own
#                  "AI-on-the-Edge" access point on first boot and asks for Wi-Fi there.
#   --mqtt-host H  turn MQTT on, pointing at Home Assistant's broker (IP address, port 1883)
#   --mqtt-user U  broker user; the password is asked for and written only to the card
#
# Secrets (Wi-Fi and MQTT passwords) are only written to the card, never to build/ or git.
source "$(dirname "$0")/common.sh"

VOLUME="" WIFI=0 MQTT_HOST="" MQTT_USER=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --volume) VOLUME="$2"; shift 2 ;;
    --wifi) WIFI=1; shift ;;
    --mqtt-host) MQTT_HOST="$2"; shift 2 ;;
    --mqtt-user) MQTT_USER="$2"; shift 2 ;;
    -h|--help) sed -n '2,19p' "$0"; exit 0 ;;
    *) die "unknown option $1" ;;
  esac
done
[[ -n "$MQTT_USER" && -z "$MQTT_HOST" ]] && die "--mqtt-user needs --mqtt-host"
if [[ $WIFI -eq 1 || -n "$MQTT_USER" ]] && [[ -z "$VOLUME" ]]; then
  die "--wifi and --mqtt-user write secrets, so they need --volume (they are never written to build/)"
fi

fetch_release
OUT="$REPO_ROOT/build/sdcard"
info "Building $OUT"
rm -rf "$OUT" && mkdir -p "$OUT"
unzip -q "$RELEASE_DIR/sd-card.zip" -d "$OUT"
cp -R "$REPO_ROOT/firmware/sdcard-overlay/." "$OUT/"
# No wlan.ini => first boot starts the setup access point.
rm -f "$OUT/wlan.ini"

CFG="$OUT/config/config.ini"
if [[ -n "$MQTT_HOST" ]]; then
  [[ "$MQTT_HOST" =~ ^[A-Za-z0-9.:-]+$ ]] || die "odd --mqtt-host '$MQTT_HOST'"
  info "Enabling MQTT to $MQTT_HOST:1883"
  python3 - "$CFG" "$MQTT_HOST" <<'PY'
import sys
p, host = sys.argv[1], sys.argv[2]
s = open(p).read()
s = s.replace(";[MQTT]", "[MQTT]", 1).replace("mqtt://HA_HOST:1883", f"mqtt://{host}:1883", 1)
open(p, "w").write(s)
PY
fi
python3 "$REPO_ROOT/tools/check_config.py" "$CFG" --release-sd "$OUT" >/dev/null || die "config check failed"
info "SD tree ready ($(du -sh "$OUT" | awk '{print $1}'))"

[[ -z "$VOLUME" ]] && { echo "Nothing copied (no --volume). Copy build/sdcard/* to the card root, or re-run with --volume."; exit 0; }

[[ -d "$VOLUME" ]] || die "$VOLUME is not mounted"
[[ "$VOLUME" == /Volumes/* ]] || die "--volume must be under /Volumes"
FS="$(diskutil info "$VOLUME" 2>/dev/null | awk -F': *' '/File System Personality/{print $2}')"
[[ "$FS" == *FAT32* ]] || die "$VOLUME is '$FS', not FAT32. Format it first (scripts/format-sdcard.sh)"
if diskutil info "$VOLUME" | grep -qE 'Internal: *Yes|Device Location: *Internal'; then die "$VOLUME is an internal disk"; fi

echo "This replaces everything on $VOLUME ($(diskutil info "$VOLUME" | awk -F': *' '/Disk Size/{print $2}' | cut -d'(' -f1))."
read -r -p "Type 'yes' to continue: " ans
[[ "$ans" == "yes" ]] || die "cancelled"

info "Copying to $VOLUME"
find "$VOLUME" -mindepth 1 -maxdepth 1 ! -name '.Spotlight-V100' ! -name '.fseventsd' ! -name '.Trashes' -exec rm -rf {} +
cp -R "$OUT/." "$VOLUME/"

if [[ $WIFI -eq 1 ]]; then
  read -r -p "Wi-Fi name (2.4 GHz network): " SSID
  read -r -s -p "Wi-Fi password: " WPW; echo
  [[ -n "$SSID" ]] || die "empty Wi-Fi name"
  # Passwords go through the environment, not the command line, so `ps` never shows them.
  IPERL_SSID="$SSID" IPERL_WPW="$WPW" python3 - "$VOLUME/wlan.ini" <<'PY'
import os, sys
dst, ssid, pw = sys.argv[1], os.environ["IPERL_SSID"], os.environ["IPERL_WPW"]
for v in (ssid, pw):
    if '"' in v or "\n" in v:
        sys.exit('error: the firmware cannot store a double quote or newline in wlan.ini')
open(dst, "w").write(f'ssid = "{ssid}"\npassword = "{pw}"\nhostname = "iperl-cam"\nRSSIThreshold = 0\n')
PY
  info "Wrote wlan.ini on the card"
fi

if [[ -n "$MQTT_USER" ]]; then
  read -r -s -p "MQTT password for $MQTT_USER: " MPW; echo
  IPERL_MUSER="$MQTT_USER" IPERL_MPW="$MPW" python3 - "$VOLUME/config/config.ini" <<'PY'
import os, sys
p, user, pw = sys.argv[1], os.environ["IPERL_MUSER"], os.environ["IPERL_MPW"]
if not pw or any(c in pw for c in "\n;\"") or pw != pw.strip():
    sys.exit("error: use an MQTT password without spaces at the ends, quotes, semicolons or newlines")
s = open(p).read()
s = s.replace(";user = USERNAME", f"user = {user}", 1).replace(";password = PASSWORD", f"password = {pw}", 1)
open(p, "w").write(s)
PY
  info "Wrote MQTT login into config/config.ini on the card"
fi

# Finder metadata files confuse nothing on the device but clutter its file browser.
dot_clean -m "$VOLUME" 2>/dev/null || true
find "$VOLUME" -name '._*' -delete 2>/dev/null || true
sync
info "Card ready. Eject it: diskutil eject \"$VOLUME\""
