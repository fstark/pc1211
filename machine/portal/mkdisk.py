#!/usr/bin/env python3
"""A Portal disk that boots the PC-1211 (pc1211.asm), or another program.

    python3 machine/portal/mkdisk.py OUT.img [SOURCE.asm]

SOURCE: a program with an ENTRY, such as probe.asm (the keys' codes and
the display's cursor, on the real machine); default pc1211.asm, with the
demo programs: those of basic/programs tagged `# demo NAME`.

The boot ROM reads MOS records from sector 128 on (Portal.md): data
records (C2H) load the program at its addresses, an execute record (C6H)
jumps to ENTRY. The rest of the disk is E5, as formatted. Files go on
free tracks as pc1211.asm writes them (Portal.md section 5): sector 1
the header (MAGIC, a kind, the name in the PC-1211's codes, the length),
the data from sector 2.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'portal', 'emu'))
sys.path.insert(0, os.path.join(ROOT, 'machine'))
from asm import assemble                    # noqa: E402

TRACKS, SECTORS, SIZE = 40, 16, 256
BOOT_SECTOR = 128
CHUNK = 240
MAGIC = b'PC-1211\x01'
PROGRAM, RESERVE, DATA = 0x80, 0x81, 0x8F  # the kinds (machine.asm FK_)


def assemble_pc1211():
    return assemble(os.path.join(HERE, 'pc1211.asm'),
                    [os.path.join(ROOT, 'pc1211-portal', 'math'),
                     os.path.join(ROOT, 'pc1211-portal', 'basic'),
                     os.path.join(ROOT, 'pc1211-portal', 'machine')])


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


def disk(img, files=()):
    """The disk: img's records, then files, (kind, name, bytes) each."""
    d = bytearray(b'\xE5' * (TRACKS * SECTORS * SIZE))
    r = records(img)
    at = BOOT_SECTOR * SIZE
    if at + len(r) > len(d):
        raise ValueError('the program does not fit on the disk')
    d[at:at + len(r)] = r
    for kind, name, data in files:
        put_file(d, kind, name, data)
    return bytes(d)


def put_file(d, kind, name, data):
    """A file on the first free track (its sector 1 all E5H)."""
    if len(data) > (SECTORS - 1) * SIZE:
        raise ValueError(f'{name}: {len(data)} bytes, more than a track')
    for t in range(TRACKS):
        at = t * SECTORS * SIZE
        if d[at:at + SIZE] == b'\xE5' * SIZE:
            break
    else:
        raise ValueError(f'{name}: no free track')
    code = bytes(_basic().CODE[c] for c in name[:7])
    head = MAGIC + bytes([kind]) + code.ljust(7, b'\0') + \
        len(data).to_bytes(2, 'little')
    d[at:at + SIZE] = head.ljust(SIZE, b'\0')
    body = data.ljust(-(-len(data) // SIZE) * SIZE, b'\0')
    d[at + SIZE:at + SIZE + len(body)] = body


def files(d):
    """The files on disk image d: (track, kind, name, bytes)."""
    out = []
    for t in range(TRACKS):
        at = t * SECTORS * SIZE
        if d[at:at + 8] != MAGIC:
            continue
        kind = d[at + 8]
        name = ''.join(_basic().CHARS.get(b, '?')
                       for b in d[at + 9:at + 16].rstrip(b'\0'))
        n = int.from_bytes(d[at + 16:at + 18], 'little')
        out.append((t, kind, name, bytes(d[at + SIZE:at + SIZE + n])))
    return out


def demos():
    """The programs tagged `# demo NAME` in basic/programs: (PROGRAM,
    NAME, the program's bytes), by name."""
    import glob
    import tape
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'basic', 'programs',
                                              '*', '*.bas'))):
        with open(path, encoding='utf-8') as f:
            tags = [ln.split()[2] for ln in f if ln.startswith('# demo ')]
        if tags:
            out.append((PROGRAM, tags[0], tape.program_of(path)))
    return sorted(out, key=lambda f: f[1])


def pc1211_disk():
    """The PC-1211's disk: pc1211.asm and the demo programs."""
    return disk(assemble_pc1211(), demos())


def _basic():
    import tape
    return tape._basic()


def main(argv):
    if len(argv) not in (2, 3):
        sys.exit(__doc__)
    if len(argv) == 3:
        img = assemble(argv[2])
        data = disk(img)
    else:
        img = assemble_pc1211()
        data = disk(img, demos())
    with open(argv[1], 'wb') as f:
        f.write(data)
    size = sum(len(b) for _, b in img.blocks)
    print(f'{argv[1]}: {size} bytes of program, entry {img.sym["ENTRY"]:04X}H')
    for t, kind, name, body in files(data):
        print(f'  track {t}: {name}, {len(body)} bytes')


if __name__ == '__main__':
    main(sys.argv)
