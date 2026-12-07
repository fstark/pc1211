#!/bin/sh
# The Portal disk images, from the HxC dumps of the portal repo, by hxcfe
# (HxCFloppyEmulator's command-line tool, built from its sources).
#
#   portal/disks/convert.sh
#
# HXC: the folder of hxcfe and its libraries (default
# ~/Development/HxCFloppyEmulator/build); PORTAL_REPO: the repository
# whose disks/dumps/ are converted (default: this one; staged in pc1211,
# PLAN.md, the portal repository next to it).
set -e
here=$(cd "$(dirname "$0")" && pwd)
HXC=${HXC:-$HOME/Development/HxCFloppyEmulator/build}
if [ -z "$PORTAL_REPO" ]; then
    if [ -d "$here/dumps" ]; then
        PORTAL_REPO=$here/..
    else
        PORTAL_REPO=$here/../../../portal
    fi
fi
for dump in "$PORTAL_REPO"/disks/dumps/*.afi; do
    name=$(basename "$dump" .afi)
    DYLD_LIBRARY_PATH=$HXC LD_LIBRARY_PATH=$HXC "$HXC/hxcfe" \
        -finput:"$dump" -conv:RAW_LOADER -foutput:"$here/images/$name.img" > /dev/null
    echo "$name.img: $(wc -c < "$here/images/$name.img" | tr -d ' ') bytes"
done
