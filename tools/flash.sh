#!/usr/bin/env bash
# MattLED field flashing tool, for any piece under pieces/<name>/.
#
# Flashes an ESP32 over USB, or a running WLED device over the network, from a PREBUILT
# firmware image. Deliberately does not build anything by default: a fresh build needs
# `npm ci` and PlatformIO's ESP32 toolchain, which are hundreds of megabytes of downloads
# and the first thing to fail on festival internet. Build at home, flash in the field.
#
#   ./tools/flash.sh -p hexawobble --check               PREFLIGHT: run this at home, before you travel
#   ./tools/flash.sh -p hexawobble --stage               refresh firmware/ from the current build (at home)
#   ./tools/flash.sh -p hexawobble --usb --full          BRAND NEW or bricked board: whole-chip factory image
#   ./tools/flash.sh -p hexawobble --usb                 board already running WLED: app only, keeps settings
#   ./tools/flash.sh -p hexawobble --usb --erase         wipe settings too (loses saved WiFi - see below)
#   ./tools/flash.sh -p hexawobble --ota 192.168.0.24    flash a device already on the network (curl only)
#   ./tools/flash.sh -p hexawobble --build --usb         rebuild first (needs toolchain + network)
#
# -p/--piece is required: USB flashing has no device-name check, so a default piece could
# silently put one piece's firmware on another piece's board. Each piece's pieces/<name>/piece.conf
# gives its build env, WLED device name (the OTA guard) and flash size.
#
# NOTE ON "FRYING" BOARDS: nothing here can prevent hardware damage - that comes from
# wiring (5V onto a 3V3 pin, LED current drawn through the board, reverse polarity,
# brownout under load), not from flashing. What this does prevent is the software ways to
# lose a board in a field: wrong flash offsets, flashing the wrong device on a shared
# network, and wiping WiFi settings so the device can never be reached again.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

MODE="" PORT="" TARGET="" FULL=0 ERASE=0 DOBUILD=0 ASSUME_YES=0 CHECK=0 STAGE=0 PIECE=""
while [ $# -gt 0 ]; do
  case "$1" in
    -p|--piece) PIECE="${2:-}"; shift ;;
    --usb)   MODE=usb; [ "${2:-}" ] && [ "${2#--}" = "$2" ] && { PORT="$2"; shift; } ;;
    --ota)   MODE=ota; TARGET="${2:-}"; shift ;;
    --full)  FULL=1 ;;
    --erase) ERASE=1 ;;
    --build) DOBUILD=1 ;;
    -y|--yes) ASSUME_YES=1 ;;
    --check) CHECK=1; MODE=check ;;
    --stage) STAGE=1; MODE=stage ;;
    -h|--help) sed -n '2,29p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done
[ -n "$MODE" ] || { echo "specify --usb or --ota <ip>; --help for details" >&2; exit 2; }
PIECES="$(cd "$REPO/pieces" && ls -d */ 2>/dev/null | tr -d / | tr '\n' ' ')"
[ -n "$PIECE" ] || { echo "specify --piece <name> (one of: $PIECES)" >&2; exit 2; }
PDIR="$REPO/pieces/$PIECE"
[ -f "$PDIR/piece.conf" ] || { echo "unknown piece '$PIECE' (one of: $PIECES)" >&2; exit 2; }
ENV="" NAME="" FLASH_SIZE=""
# shellcheck source=/dev/null
. "$PDIR/piece.conf"
ENVNAME="${MATTLED_ENV:-$ENV}"
EXPECT_NAME="${MATTLED_NAME:-$NAME}"   # OTA guard: refuse anything else
FLASHSZ="${FLASH_SIZE:-4MB}"
[ -n "$ENVNAME" ] && [ -n "$EXPECT_NAME" ] || { echo "$PDIR/piece.conf must set ENV and NAME" >&2; exit 2; }
BUILD="$REPO/.pio/build/$ENVNAME"

FWDIR="$PDIR/firmware"          # committed images, so a clone is a complete offline kit
FACTORY="$FWDIR/factory.bin"    # whole chip, flashes at 0x0
APPONLY="$FWDIR/app.bin"        # app partition only, at 0x10000

say()  { printf '\033[1m%s\033[0m\n' "$*"; }
warn() { printf '\033[33m%s\033[0m\n' "$*" >&2; }
die()  { printf '\033[31m%s\033[0m\n' "$*" >&2; exit 1; }

confirm() {
  [ "$ASSUME_YES" = 1 ] && return 0
  [ -e /dev/tty ] && [ -r /dev/tty ] || die "needs confirmation but there is no terminal; re-run with -y if you are sure"
  printf '%s [y/N] ' "$1"; read -r reply </dev/tty
  case "$reply" in [yY]*) return 0 ;; *) die "aborted" ;; esac
}

# --- locate esptool -------------------------------------------------------------------
find_esptool() {
  if command -v esptool.py >/dev/null 2>&1; then ESPTOOL=(esptool.py); return; fi
  if command -v esptool    >/dev/null 2>&1; then ESPTOOL=(esptool);    return; fi
  local bundled="$HOME/.platformio/packages/tool-esptoolpy/esptool.py"
  local py="$HOME/.platformio/penv/bin/python"
  [ -f "$bundled" ] || die "esptool not found. Install with: pip3 install esptool"
  [ -x "$py" ] || py="$(command -v python3)"
  ESPTOOL=("$py" "$bundled")
}

# --- preflight: verify the field kit is complete, while you still have internet ---------
if [ "$CHECK" = 1 ]; then
  ok=0
  say "Preflight for field flashing $PIECE (no network required at flash time)"
  if find_esptool 2>/dev/null; then echo "  [ok]   esptool: ${ESPTOOL[*]}"
  else echo "  [FAIL] esptool missing - run: pip3 install esptool"; ok=1; fi
  if [ -f "$FACTORY" ]; then
    echo "  [ok]   factory image: $(basename "$FACTORY") ($(( $(wc -c <"$FACTORY") / 1024 )) KB, $(date -r "$FACTORY" '+%Y-%m-%d'))"
  else echo "  [FAIL] no factory image - run: ./tools/flash.sh --piece $PIECE --stage"; ok=1; fi
  [ -f "$APPONLY" ] && echo "  [ok]   app image:     $(basename "$APPONLY")" || echo "  [warn] no app-only image (only needed to update a board without wiping settings)"
  P="$(ls /dev/cu.usbserial-* /dev/cu.usbmodem* /dev/cu.SLAB_USBtoUART* /dev/ttyUSB* /dev/ttyACM* 2>/dev/null | head -1 || true)"
  [ -n "$P" ] && echo "  [ok]   board detected on $P" || echo "  [note] no board plugged in right now (fine - plug one in when flashing)"
  [ "$ok" = 0 ] && say "Ready. A blank ESP32 can be flashed offline with: ./tools/flash.sh --piece $PIECE --usb --full" \
                || die "Preflight FAILED - fix the above before you travel"
  exit 0
fi

# --- stage: copy the current build into pieces/<piece>/firmware/ so it travels with the repo -----------
if [ "$STAGE" = 1 ]; then
  find_esptool
  BOOT="$BUILD/bootloader.bin"; PART="$BUILD/partitions.bin"
  APP0="$(ls "$HOME"/.platformio/packages/framework-arduinoespressif32*/tools/partitions/boot_app0.bin 2>/dev/null | head -1 || true)"
  for f in "$BUILD/firmware.bin" "$BOOT" "$PART" "$APP0"; do
    [ -n "$f" ] && [ -f "$f" ] || die "missing build artifact ($f) - run: pio run -e $ENVNAME"
  done
  mkdir -p "$FWDIR"
  say "Merging whole-chip factory image..."
  "${ESPTOOL[@]}" --chip esp32 merge_bin -o "$FACTORY" --flash_mode dio --flash_freq 40m --flash_size "$FLASHSZ" \
    0x1000 "$BOOT" 0x8000 "$PART" 0xe000 "$APP0" 0x10000 "$BUILD/firmware.bin"
  cp "$BUILD/firmware.bin" "$APPONLY"
  say "Staged into pieces/$PIECE/firmware/ - commit these so a clone is a complete offline kit."
  exit 0
fi

# --- build (opt-in) -------------------------------------------------------------------
if [ "$DOBUILD" = 1 ]; then
  say "Building $ENVNAME (needs toolchain and network)..."
  command -v pio >/dev/null 2>&1 || die "pio not found"
  ( cd "$REPO" && pio run -e "$ENVNAME" )
fi

# Committed images first: in the field the build directory will not exist.
FW="$APPONLY"
[ -f "$FW" ] || FW="$BUILD/firmware.bin"
[ -n "$FW" ] && [ -f "$FW" ] || die "no firmware image found. At home run: ./tools/flash.sh --piece $PIECE --stage"
say "Firmware: $FW ($(( $(wc -c <"$FW") / 1024 )) KB, built $(date -r "$FW" '+%Y-%m-%d %H:%M'))"

# --- OTA ------------------------------------------------------------------------------
if [ "$MODE" = ota ]; then
  [ -n "$TARGET" ] || die "--ota needs an IP address"
  command -v curl >/dev/null 2>&1 || die "curl not found"
  say "Identifying $TARGET ..."
  INFO="$(curl -s -m 5 "http://$TARGET/json/info")" || die "no response from $TARGET"
  NAME="$(printf '%s' "$INFO" | sed -n 's/.*"name":"\([^"]*\)".*/\1/p')"
  MAC="$( printf '%s' "$INFO" | sed -n 's/.*"mac":"\([^"]*\)".*/\1/p')"
  VER="$( printf '%s' "$INFO" | sed -n 's/.*"ver":"\([^"]*\)".*/\1/p')"
  [ -n "$NAME" ] || die "$TARGET did not answer as a WLED device"
  echo "  name=$NAME  mac=$MAC  version=$VER"
  # Guard: several stock WLED devices may share this network and must not be overwritten.
  # A hard stop, not a prompt: -y answers prompts, so a prompt here could be skipped by accident.
  if [ "$NAME" != "$EXPECT_NAME" ]; then
    die "Refusing: $TARGET is named '$NAME', but piece '$PIECE' expects '$EXPECT_NAME'. Set MATTLED_NAME='$NAME' to override if this is deliberate."
  fi
  confirm "Push $(basename "$FW") to $NAME at $TARGET?"
  # Posted to WLED's own HTTP update endpoint rather than shelling out to `pio run -t upload`,
  # so this path needs nothing but curl - no PlatformIO, no toolchain, no build directory.
  # If a settings PIN is configured the device must be unlocked in the web UI first.
  RESP="$(curl -s -m 120 -F "update=@$FW" "http://$TARGET/update" || true)"
  case "$RESP" in
    *"Update successful"*) : ;;
    *"Access denied"*|*"denied"*) die "device refused the update - unlock it in the web UI (settings PIN)" ;;
    *"Update failed"*) die "device reported: update failed" ;;
    "") die "no response - the device may have rebooted mid-upload; check it before retrying" ;;
    *) warn "unexpected response from device; verifying below anyway" ;;
  esac
  say "Uploaded. Waiting for it to come back..."
  for _ in $(seq 1 20); do
    sleep 2
    NEW="$(curl -s -m 3 "http://$TARGET/json/info" | sed -n 's/.*"ver":"\([^"]*\)".*/\1/p')" || true
    [ -n "${NEW:-}" ] && { say "Back up, version $NEW"; exit 0; }
  done
  die "device did not come back within 40s - check power and WiFi"
fi

# --- USB ------------------------------------------------------------------------------
find_esptool
if [ -z "$PORT" ]; then
  PORT="$(ls /dev/cu.usbserial-* /dev/cu.usbmodem* /dev/cu.SLAB_USBtoUART* \
           /dev/ttyUSB* /dev/ttyACM* 2>/dev/null | head -1 || true)"
  [ -n "$PORT" ] || die "no serial port found. Plug the board in, or pass the port explicitly."
fi
say "Port: $PORT"
say "Reading chip..."
"${ESPTOOL[@]}" --port "$PORT" chip_id || die "could not talk to the board (try holding BOOT while connecting)"

if [ "$ERASE" = 1 ]; then
  warn "--erase wipes the whole flash INCLUDING saved WiFi credentials."
  warn "The device will come back as the WLED-AP access point and must be reconfigured by hand."
  confirm "Really erase everything on $PORT?"
  "${ESPTOOL[@]}" --port "$PORT" erase_flash
  FULL=1   # nothing left on the chip, so a full image is required
fi

COMMON=(--port "$PORT" --baud 460800 --chip esp32 write_flash -z
        --flash_mode dio --flash_freq 40m --flash_size "$FLASHSZ")

if [ "$FULL" = 1 ]; then
  # One merged image written at 0x0: everything a blank chip needs (bootloader, partition
  # table, OTA selector, app) with no offsets to get wrong in the dark.
  [ -f "$FACTORY" ] || die "no factory image - at home run: ./tools/flash.sh --piece $PIECE --stage"
  say "Whole-chip factory flash from $(basename "$FACTORY")"
  "${ESPTOOL[@]}" "${COMMON[@]}" 0x0 "$FACTORY"
else
  # App partition only: settings, WiFi credentials and presets in the filesystem survive.
  say "App-only flash at 0x10000 (settings preserved)"
  "${ESPTOOL[@]}" "${COMMON[@]}" 0x10000 "$FW"
fi

say "Flashed. Power-cycle the board if it does not start on its own."
