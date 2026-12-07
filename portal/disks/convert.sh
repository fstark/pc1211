#!/bin/sh
# The Portal disk images, from the HxC dumps of the portal repo, by hxcfe
# (HxCFloppyEmulator's command-line tool, built from its sources).
#
#   portal/disks/convert.sh
#
# HXC: the folder of hxcfe and its libraries (default
# ~/Development/HxCFloppyEmulator/build); PORTAL_REPO: the portal repo
# (default: next to this one).
set -e
here=$(cd "$(dirname "$0")" && pwd)
HXC=${HXC:-$HOME/Development/HxCFloppyEmulator/build}
PORTAL_REPO=${PORTAL_REPO:-$here/../../../portal}
for dump in "$PORTAL_REPO"/disks/dumps/*.afi; do
    name=$(basename "$dump" .afi)
    DYLD_LIBRARY_PATH=$HXC LD_LIBRARY_PATH=$HXC "$HXC/hxcfe" \
        -finput:"$dump" -conv:RAW_LOADER -foutput:"$here/images/$name.img" > /dev/null
    echo "$name.img: $(wc -c < "$here/images/$name.img" | tr -d ' ') bytes"
done
