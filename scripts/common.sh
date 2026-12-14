# Shared helpers for the iperl-cam scripts. Source it; don't run it.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CACHE_DIR="$REPO_ROOT/.cache"
VENV="$REPO_ROOT/.venv"

# macOS ships bash 3.2, where `source <(...)` silently does nothing; eval works everywhere.
eval "$(grep -E '^(VERSION|ZIP|SHA256)=[A-Za-z0-9._-]+$' "$REPO_ROOT/firmware/release.lock")"
[[ -n "${VERSION:-}" && -n "${ZIP:-}" && -n "${SHA256:-}" ]] || { echo "error: bad firmware/release.lock" >&2; exit 1; }
RELEASE_DIR="$CACHE_DIR/$VERSION"
RELEASE_URL="https://github.com/jomjol/AI-on-the-edge-device/releases/download/$VERSION/$ZIP"

die()  { echo "error: $*" >&2; exit 1; }
info() { echo "==> $*"; }

# Download the pinned release once, verify its checksum, unpack it into $RELEASE_DIR.
fetch_release() {
  mkdir -p "$CACHE_DIR"
  local zip="$CACHE_DIR/$ZIP"
  if [[ ! -f "$zip" ]]; then
    info "Downloading AI-on-the-edge-device $VERSION"
    curl -fL --retry 3 -o "$zip.part" "$RELEASE_URL" || die "download failed: $RELEASE_URL"
    mv "$zip.part" "$zip"
  fi
  local got
  got="$(shasum -a 256 "$zip" | awk '{print $1}')"
  if [[ "$got" != "$SHA256" ]]; then
    rm -f "$zip"
    die "checksum mismatch for $ZIP (got $got, expected $SHA256); deleted it, run again to re-download"
  fi
  if [[ ! -f "$RELEASE_DIR/firmware.bin" ]]; then
    rm -rf "$RELEASE_DIR" && mkdir -p "$RELEASE_DIR"
    unzip -q "$zip" -d "$RELEASE_DIR"
  fi
  for f in bootloader.bin partitions.bin firmware.bin sd-card.zip; do
    [[ -f "$RELEASE_DIR/$f" ]] || die "release is missing $f"
  done
}

require_esptool() {
  [[ -x "$VENV/bin/esptool" ]] || die "esptool not installed; run scripts/setup-tools.sh first"
}

# USB serial ports the ESP32-CAM-MB base can show up as on macOS (CH340 / CP210x).
list_ports() {
  ls /dev/cu.usbserial-* /dev/cu.wchusbserial* /dev/cu.SLAB_USBtoUART* /dev/cu.usbmodem* 2>/dev/null || true
}

pick_port() {
  local wanted="${1:-}"
  if [[ -n "$wanted" ]]; then
    [[ -e "$wanted" ]] || die "port $wanted does not exist"
    echo "$wanted"; return
  fi
  local ports; ports="$(list_ports)"
  local n; n="$(printf '%s' "$ports" | grep -c . || true)"
  if [[ "$n" -eq 0 ]]; then
    cat >&2 <<'MSG'
error: no USB serial port found.
  - Is the ESP32-CAM seated on its MB base and the base plugged into this Mac?
  - Is the cable a data cable? Charge-only cables power the board but show no port.
  - Try another USB port or adapter. `ls /dev/cu.*` should show a new cu.usbserial-* entry.
MSG
    exit 1
  fi
  if [[ "$n" -gt 1 ]]; then
    echo "error: several serial ports found; pick one with --port:" >&2
    printf '  %s\n' $ports >&2
    exit 1
  fi
  echo "$ports"
}
