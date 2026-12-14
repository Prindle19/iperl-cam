#!/usr/bin/env bash
# Install esptool (and pyserial, which it brings along) into a private venv at .venv.
source "$(dirname "$0")/common.sh"

command -v python3 >/dev/null || die "python3 not found (brew install python)"
if [[ ! -x "$VENV/bin/python" ]]; then
  info "Creating $VENV"
  python3 -m venv "$VENV"
fi
info "Installing esptool"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet "esptool>=5.0,<6"
"$VENV/bin/esptool" version
info "Done. Next: scripts/flash.sh"
