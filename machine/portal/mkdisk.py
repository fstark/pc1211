#!/usr/bin/env python3
"""A Portal disk that boots the PC-1211 (pc1211.asm), or another program.

    python3 machine/portal/mkdisk.py OUT.img [SOURCE.asm]

SOURCE: a program with an ENTRY, such as probe.asm (the keys' codes and
the display's cursor, on the real machine); default pc1211.asm.

The boot ROM reads MOS records from sector 128 on (Portal.md): data
records (C2H) load the program at its addresses, an execute record (C6H)
jumps to ENTRY. The rest of the disk is E5, as formatted.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'machine', 'emu'))
from asm import assemble                    # noqa: E402

TRACKS, SECTORS, SIZE = 40, 16, 256
BOOT_SECTOR = 128
CHUNK = 240


def assemble_pc1211():
    return assemble(os.path.join(HERE, 'pc1211.asm'),
                    [os.path.join(ROOT, 'math', 'core'),
                     os.path.join(ROOT, 'basic', 'core'),
                     os.path.join(ROOT, 'machine', 'core')])


def records(img):
    """The MOS records loading img and jumping to its ENTRY."""
    out = bytearray()
    for addr, data in img.blocks:
        for k in range(0, len(data), CHUNK):
            part = data[k:k + CHUNK]
            a = addr + k
            if a + len(part) > 0xF800:
                raise ValueError('the program reaches the boot ROM\'s RAM at F800H')
            out += bytes([4 + len(part), 0xC2, a >> 8, a & 0xFF, 0]) + part
    entry = img.sym['ENTRY']
    out += bytes([4, 0xC6, entry >> 8, entry & 0xFF, 0])
    return bytes(out)


def disk(img):
    d = bytearray(b'\xE5' * (TRACKS * SECTORS * SIZE))
    r = records(img)
    at = BOOT_SECTOR * SIZE
    if at + len(r) > len(d):
        raise ValueError('the program does not fit on the disk')
    d[at:at + len(r)] = r
    return bytes(d)


def main(argv):
    if len(argv) not in (2, 3):
        sys.exit(__doc__)
    img = assemble(argv[2]) if len(argv) == 3 else assemble_pc1211()
    data = disk(img)
    with open(argv[1], 'wb') as f:
        f.write(data)
    size = sum(len(b) for _, b in img.blocks)
    print(f'{argv[1]}: {size} bytes of program, entry {img.sym["ENTRY"]:04X}H')


if __name__ == '__main__':
    main(sys.argv)
