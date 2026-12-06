#!/bin/sh
# Writes a real Portal disk with a Greaseweazle, then reads it back and
# compares it with the image.
#
#   machine/portal/disks/write.sh [IMAGE]
#
# IMAGE: a 35 or 40 track Portal image (default: the PC-1211's, built
# afresh by mkdisk.py). GW: the gw tool (default: the venv at the repo
# root); DRIVE: gw's --drive (default 0, the Shugart unit the drive
# answers on). README.md, "Real disks", says how to set it all up.
set -e
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
GW=${GW:-$root/venv/bin/gw}
DRIVE=${DRIVE:-0}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

if [ -n "$1" ]; then
    img=$1
else
    img=$tmp/pc1211.img
    python3 "$root/machine/portal/mkdisk.py" "$img"
fi
case $(wc -c < "$img" | tr -d ' ') in
    163840) fmt=ss40 ;;
    143360) fmt=ss35 ;;
    *) echo "$img: not a 35 or 40 track Portal image" >&2; exit 1 ;;
esac

"$GW" delays --step 30000 > /dev/null     # the drive steps slowly
"$GW" write --drive "$DRIVE" --diskdefs "$here/portal.cfg" --format $fmt "$img"
"$GW" read --drive "$DRIVE" --diskdefs "$here/portal.cfg" --format $fmt "$tmp/back.img"
cmp "$img" "$tmp/back.img"
echo "the disk matches $img"
