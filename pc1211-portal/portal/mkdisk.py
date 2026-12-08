#!/usr/bin/env python3
"""A Portal disk that boots the PC-1211 (pc1211.asm), or another program
of this repository, with the tape's files on it.

    python3 pc1211-portal/portal/mkdisk.py OUT.img [SOURCE.asm]

SOURCE: a program with an ENTRY, such as fdtest.asm; default pc1211.asm,
with the demo programs: those of pc1211's basic/programs tagged
`# demo NAME`.

The bootable disk is portal's (disks/mkboot.py). Files go on free tracks
as pc1211.asm writes them (Portal.md section 3): sector 1 the header
(MAGIC, a kind, the name in the PC-1211's codes, the length), the data
from sector 2.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import paths                                # noqa: E402
paths.use(paths.EMU, paths.PORTAL_DISKS,     # asl's wrapper; mkboot.py;
          paths.PC1211_MACHINE)                # tape.py
from asm import assemble                    # noqa: E402
import mkboot                               # noqa: E402
from mkboot import TRACKS, SECTORS, SIZE   # noqa: E402

MAGIC = b'PC-1211\x01'
PROGRAM, RESERVE, DATA = 0x80, 0x81, 0x8F  # the kinds (machine.asm FK_)


def assemble_pc1211():
    return assemble(os.path.join(HERE, 'pc1211.asm'), paths.CORES)


def disk(img, files=()):
    """The disk booting img (mkboot.py), then files, (kind, name, bytes)
    each."""
    d = bytearray(mkboot.disk(img))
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
    """The programs tagged `# demo NAME` in pc1211's basic/programs: (PROGRAM,
    NAME, the program's bytes), by name."""
    import glob
    import tape
    out = []
    for path in sorted(glob.glob(os.path.join(paths.PROGRAMS, '*', '*.bas'))):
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
