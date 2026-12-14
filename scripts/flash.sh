#!/usr/bin/env bash
# Erase the ESP32-CAM and write the pinned AI-on-the-edge-device firmware over USB.
#
#   scripts/flash.sh [--port /dev/cu.usbserial-XXXX] [--baud 460800] [--yes] [--dry-run]
#
# It always asks before erasing unless --yes is given.
source "$(dirname "$0")/common.sh"

PORT="" BAUD=460800 YES=0 DRY=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --port) PORT="$2"; shift 2 ;;
    --baud) BAUD="$2"; shift 2 ;;
    --yes) YES=1; shift ;;
    --dry-run) DRY=1; shift ;;
    -h|--help) sed -n '2,7p' "$0"; exit 0 ;;
    *) die "unknown option $1" ;;
  esac
done

fetch_release
FILES=(0x1000 "$RELEASE_DIR/bootloader.bin" 0x8000 "$RELEASE_DIR/partitions.bin" 0x10000 "$RELEASE_DIR/firmware.bin")

if [[ $DRY -eq 1 ]]; then
  PORT="${PORT:-<port>}"
  echo "Would run:"
  echo "  esptool --chip esp32 --port $PORT --baud $BAUD erase-flash"
  echo "  esptool --chip esp32 --port $PORT --baud $BAUD write-flash -z ${FILES[*]}"
  exit 0
fi

require_esptool
PORT="$(pick_port "$PORT")"
ESPTOOL=("$VENV/bin/esptool" --chip esp32 --port "$PORT" --baud "$BAUD")

info "Talking to the board on $PORT (read-only)"
if ! "${ESPTOOL[@]}" flash-id; then
  cat >&2 <<'MSG'
error: could not reach the bootloader.
  The MB base normally does this automatically. If it doesn't: hold the IO0 button
  on the base, tap RST on the camera board, release IO0, then run this again.
  If it still fails, try --baud 115200.
MSG
  exit 1
fi

echo
echo "About to ERASE the whole flash on $PORT and write AI-on-the-edge-device $VERSION."
if [[ $YES -ne 1 ]]; then
  read -r -p "Type 'flash' to continue: " ans
  [[ "$ans" == "flash" ]] || die "cancelled"
fi

info "Erasing"
"${ESPTOOL[@]}" erase-flash
info "Writing firmware"
"${ESPTOOL[@]}" write-flash -z "${FILES[@]}"
info "Done. Press RST (or unplug and replug) to boot it. Watch it with scripts/monitor.sh"
