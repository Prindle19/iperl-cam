#!/usr/bin/env bash
# Format a microSD card the way the firmware needs: one MBR partition, FAT32.
# ERASES THE CARD.  Usage: scripts/format-sdcard.sh disk4
# Find the disk with `diskutil list external` (the card is usually /dev/disk4 or similar).
source "$(dirname "$0")/common.sh"

DISK="${1:-}"
[[ "$DISK" =~ ^(/dev/)?disk[0-9]+$ ]] || { diskutil list external physical; die "give the whole disk, e.g. disk4 (see the list above)"; }
DISK="${DISK#/dev/}"

INFO="$(diskutil info "$DISK")" || die "no such disk $DISK"
# Newer macOS omits the "Internal:" line, so refuse on any sign of internal instead.
if grep -qE 'Internal: *Yes|Device Location: *Internal' <<<"$INFO"; then die "$DISK is an internal disk; refusing"; fi
grep -qE 'Internal: *No|Device Location: *External' <<<"$INFO" || die "$DISK is not an external disk; refusing"
grep -qE 'Device Location: *External|Removable Media: *(Removable|Yes)|Protocol: *(USB|Secure Digital)' <<<"$INFO" \
  || die "$DISK does not look like a removable card; refusing"
BYTES="$(awk -F'[()]' '/Disk Size/{print $2}' <<<"$INFO" | awk '{print $1}')"
[[ -n "$BYTES" && "$BYTES" -le 34359738368 ]] || die "$DISK is larger than 32 GB; the firmware is unreliable with big cards, use 32 GB or smaller"

echo "$INFO" | grep -E 'Device / Media Name|Disk Size|Protocol|Device Location'
echo
read -r -p "ERASE $DISK and format it FAT32 (MBR) as IPERLCAM? Type the disk name ($DISK) to continue: " ans
[[ "$ans" == "$DISK" ]] || die "cancelled"
diskutil eraseDisk FAT32 IPERLCAM MBRFormat "/dev/$DISK"
info "Formatted. The card is mounted at /Volumes/IPERLCAM"
