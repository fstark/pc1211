#!/usr/bin/env python3
"""HxC .afi floppy dumps (../portal/disks/dumps) to raw sector images.

    python3 machine/portal/afi.py DUMP.afi OUT.img      one disk
    python3 machine/portal/afi.py --all OUTDIR          every dump of ../portal

An .afi file (HxC2001's format, libhxcfe/sources/loaders/afi_loader) holds
each track's MFM cells, zlib-packed. This decodes the cells: the A1 sync
marks, then the ID fields (C H R N) and the data fields, CRC-checked. The
image is the Portal's: single sided, 40 tracks of 16 sectors of 256 bytes,
in track and sector order; a sector that is missing or fails its CRC
everywhere on the track is filled with E5 and reported.
"""
import glob
import os
import struct
import sys
import zlib

TRACKS, SECTORS, SIZE = 40, 16, 256
SYNC = '0100010010001001'                   # A1 with a missing clock


def crc16(data, crc=0xFFFF):
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else crc << 1
            crc &= 0xFFFF
    return crc


def tracks(path):
    """(track, side, cell bits as a '0'/'1' string) for each track of the dump."""
    with open(path, 'rb') as fh:
        f = fh.read()
    tag, _, _, _, _, tl, _ = struct.unpack_from('<16sBBIIIH', f, 0)
    if not tag.startswith(b'AFI_FLOPPY_IMG'):
        raise ValueError(f'{path}: not an AFI image')
    _, n = struct.unpack_from('<16sI', f, tl)
    for o in struct.unpack_from('<%dI' % n, f, tl + 20):
        base = tl + o
        _, track, side, _, cells, chunks = struct.unpack_from('<16sIIIII', f, base)
        for d in struct.unpack_from('<%dI' % chunks, f, base + 36):
            at = base + d
            _, kind, _, _, packed, packer, _ = struct.unpack_from('<16sI16sIIII', f, at)
            if kind not in (1, 6):          # MFM_DATA, CELL_DATA
                continue
            raw = f[at + 52:at + 52 + packed]
            data = zlib.decompress(raw) if packer == 1 else raw
            bits = bin(int.from_bytes(data, 'big'))[2:].zfill(len(data) * 8)[:cells]
            yield track, side, bits


def decode(bits, at, n):
    """n bytes from the MFM cells starting at bit `at` (each byte 16 cells)."""
    out = bytearray()
    for k in range(n):
        cell = bits[at + 16 * k:at + 16 * k + 16]
        if len(cell) < 16:
            break
        out.append(int(cell[1::2], 2))
    return bytes(out)


def sectors(bits):
    """{R: data} of the track's good sectors, and the ID fields seen."""
    # The track read twice over, so a sector across the index is found.
    bits = bits + bits
    found, ids = {}, []
    pos = bits.find(SYNC * 3)
    last_id = None
    while pos >= 0:
        mark_at = pos + 48
        mark = decode(bits, mark_at, 1)
        if mark == b'\xFE':
            field = decode(bits, mark_at, 7)
            if len(field) == 7 and crc16(b'\xA1\xA1\xA1' + field) == 0:
                last_id = field[1:5]
                ids.append(tuple(last_id))
            else:
                last_id = None
        elif mark in (b'\xFB', b'\xF8') and last_id:
            n = 128 << last_id[3]
            field = decode(bits, mark_at, 1 + n + 2)
            if len(field) == 1 + n + 2 and crc16(b'\xA1\xA1\xA1' + field) == 0:
                found.setdefault(last_id[2], field[1:1 + n])
            last_id = None
        pos = bits.find(SYNC * 3, mark_at + 16)
    return found, ids


def image(path, report=print):
    """The raw image of a dump, and the number of sectors that were bad."""
    img = bytearray(b'\xE5' * (TRACKS * SECTORS * SIZE))
    seen = {}
    for track, side, bits in tracks(path):
        if side != 0 or track >= TRACKS:
            continue
        good, _ = sectors(bits)
        seen.setdefault(track, {}).update(good)
    bad = 0
    for t in range(TRACKS):
        for r in range(1, SECTORS + 1):
            data = seen.get(t, {}).get(r)
            if data is None or len(data) != SIZE:
                bad += 1
                report(f'{os.path.basename(path)}: track {t} sector {r} unreadable')
                continue
            at = (t * SECTORS + r - 1) * SIZE
            img[at:at + SIZE] = data
    return bytes(img), bad


def main(argv):
    if len(argv) == 3 and argv[1] == '--all':
        here = os.path.dirname(os.path.abspath(__file__))
        repo = os.environ.get('PORTAL_REPO', os.path.join(here, '..', '..', '..', 'portal'))
        os.makedirs(argv[2], exist_ok=True)
        for dump in sorted(glob.glob(os.path.join(repo, 'disks', 'dumps', '*.afi'))):
            img, bad = image(dump)
            name = os.path.splitext(os.path.basename(dump))[0] + '.img'
            with open(os.path.join(argv[2], name), 'wb') as f:
                f.write(img)
            print(f'{name}: {bad} bad sectors')
    elif len(argv) == 3:
        img, bad = image(argv[1])
        with open(argv[2], 'wb') as f:
            f.write(img)
        print(f'{argv[2]}: {bad} bad sectors')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv)
