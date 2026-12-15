#!/usr/bin/env bash
# Restore a piece to its known-good display state (pieces/<piece>/known-good.json).
#
#   ./tools/restore-state.sh [piece] [ip]     piece defaults to hexawobble, ip to the piece's IP
#
# Every OTA flash reboots the device, which then restores its saved boot preset - and that has
# repeatedly turned out to be an older snapshot, silently reverting the palette, the colour order
# and the X mirror. Each time it cost a debugging round working out whether the change was in the
# firmware or in device state. This puts the display back to a known reference in one command.
#
# The real fix is to save the current state as the boot preset in the WLED UI; this is the
# belt-and-braces version for when that has not been done, or to get back to a clean baseline.
set -euo pipefail
PIECE="${1:-hexawobble}"
PDIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/pieces/$PIECE"
[ -f "$PDIR/piece.conf" ] || { echo "unknown piece '$PIECE'" >&2; exit 1; }
NAME="" IP=""
# shellcheck source=/dev/null
. "$PDIR/piece.conf"
EXPECT="$NAME"
IP="${2:-$IP}"
[ -n "$IP" ] || { echo "no IP for $PIECE - pass it as the second argument" >&2; exit 1; }
STATE="$PDIR/known-good.json"
[ -f "$STATE" ] || { echo "missing $STATE" >&2; exit 1; }
NAME="$(curl -s -m 5 "http://$IP/json/info" | sed -n 's/.*"name":"\([^"]*\)".*/\1/p')"
[ "$NAME" = "$EXPECT" ] || { echo "refusing: $IP is '$NAME', not $EXPECT" >&2; exit 1; }
curl -s -m 10 -X POST -H "Content-Type: application/json" --data-binary "@$STATE" "http://$IP/json/state" >/dev/null
sleep 1
curl -s -m 5 "http://$IP/json/state" | python3 -c "
import sys,json; s=json.load(sys.stdin)['seg'][0]
print('restored: fx %s pal %s mi %s mY %s c1 %s c2 %s c3 %s'%(s.get('fx'),s.get('pal'),s.get('mi'),s.get('mY'),s.get('c1'),s.get('c2'),s.get('c3')))
print('          col',s.get('col'))"
