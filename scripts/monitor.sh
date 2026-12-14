#!/usr/bin/env bash
# Show the board's serial log (115200 baud). Quit with Ctrl-].
#   scripts/monitor.sh [--port /dev/cu.usbserial-XXXX]
source "$(dirname "$0")/common.sh"
PORT=""
[[ "${1:-}" == "--port" ]] && PORT="$2"
require_esptool
PORT="$(pick_port "$PORT")"
info "Serial log from $PORT — press RST on the board to see it boot; Ctrl-] quits"
# RTS/DTR held low so the MB base's auto-reset circuit doesn't keep the chip in reset.
exec "$VENV/bin/python" -m serial.tools.miniterm --raw --rts 0 --dtr 0 "$PORT" 115200
