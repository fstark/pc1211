#!/bin/sh
# Writes the PC-1211's disk on a real floppy with a Greaseweazle, built
# afresh by mkdisk.py (the PC-1211 and its demo programs), or IMAGE (such
# as the floppy test: mkdisk.py OUT.img fdtest.asm); then reads it back
# and compares. portal's disks/write.sh does the writing; its README,
# "Real disks", says how to set it all up (GW, DRIVE).
#
#   pc1211-portal/portal/write.sh [IMAGE]
set -e
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/.." && pwd)
. "$root/paths.sh"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

if [ -n "$1" ]; then
    img=$1
else
    img=$tmp/pc1211.img
    python3 "$here/mkdisk.py" "$img"
fi
"$PORTAL_ROOT/disks/write.sh" "$img"
