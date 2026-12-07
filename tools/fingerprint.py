#!/usr/bin/env python3
"""Fingerprints of what our scripts produce (PLAN.md, step 0).

    python3 tools/fingerprint.py            compare with fingerprints.txt
    python3 tools/fingerprint.py --update   rewrite fingerprints.txt

Each fingerprint is the SHA-256 of data our own scripts make: the
assembled 8085 programs (their memory blocks and entry point), the boot
disks mkdisk.py makes, the Portal front end's ROM, built-in disks and
cheat sheets. Not the files the generators write: those name the
generator's path, which moves. Nor what a compiler builds (.wasm, native
binaries): that depends on the compiler's version.

Moving files changes no fingerprint. An output that changes on purpose
gets an --update, in a commit of its own saying why.
"""
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
FILE = os.path.join(HERE, 'fingerprints.txt')

# Where the producers are: the one part of this file that moves follow.
EMU = os.path.join(ROOT, 'portal', 'emu')
PORTAL = os.path.join(ROOT, 'pc1211-portal', 'portal')
PORTAL_SDL = os.path.join(ROOT, 'portal', 'emulator', 'sdl')
PORTAL_EMULATOR = os.path.join(ROOT, 'portal', 'emulator')
PORTAL_DEBUG = os.path.join(ROOT, 'portal', 'debug')
MATH_CORE = os.path.join(ROOT, 'pc1211-portal', 'math')
BASIC_CORE = os.path.join(ROOT, 'pc1211-portal', 'basic')
MACHINE_CORE = os.path.join(ROOT, 'pc1211-portal', 'machine')

for p in (EMU, PORTAL, PORTAL_EMULATOR, PORTAL_SDL):
    sys.path.insert(0, p)

from asm import assemble                    # noqa: E402
import mkdisk                               # noqa: E402
import make_assets                          # noqa: E402
from portal import ROM                      # noqa: E402


def image(img):
    """An assembled program as bytes: each block's address, length and
    data, then the entry point (FFFFH if none)."""
    out = bytearray()
    for addr, data in img.blocks:
        out += struct.pack('<HI', addr, len(data)) + data
    out += struct.pack('<H', img.sym.get('ENTRY', 0xFFFF))
    return bytes(out)


def produced():
    """(name, bytes) for everything fingerprinted, in a fixed order."""
    yield 'asm math/core test', image(assemble(
        os.path.join(MATH_CORE, 'test_main.asm')))
    yield 'asm basic/core test', image(assemble(
        os.path.join(BASIC_CORE, 'test_main.asm'), [MATH_CORE]))
    yield 'asm machine image', image(assemble(
        os.path.join(MACHINE_CORE, 'test_main.asm'), [MATH_CORE, BASIC_CORE]))
    yield 'asm pc1211.asm', image(mkdisk.assemble_pc1211())
    yield 'disk pc1211', mkdisk.pc1211_disk()
    for src in (os.path.join(PORTAL, 'fdtest.asm'),
                os.path.join(PORTAL_DEBUG, 'probe.asm')):
        yield 'disk ' + os.path.basename(src), mkdisk.disk(assemble(src))
    with open(ROM, 'rb') as f:
        yield 'front end ROM', f.read()
    for name, img, sheet in make_assets.DISKS:
        if img is None:
            data = mkdisk.pc1211_disk()
        else:
            with open(os.path.join(ROOT, 'portal', 'disks', 'images', img), 'rb') as f:
                data = f.read()
        yield 'front end disk ' + name, data
        with open(os.path.join(PORTAL_SDL, 'sheets', sheet), 'rb') as f:
            yield 'front end sheet ' + name, f.read()


def current():
    return [(hashlib.sha256(data).hexdigest(), name)
            for name, data in produced()]


def main(argv):
    now = current()
    if '--update' in argv:
        with open(FILE, 'w') as f:
            f.write(''.join('%s  %s\n' % h for h in now))
        print('%s: %d fingerprints written' % (os.path.relpath(FILE, ROOT),
                                               len(now)))
        return 0
    with open(FILE) as f:
        kept = [tuple(ln.rstrip('\n').split('  ', 1)) for ln in f if ln.strip()]
    kept_by, now_by = {n: h for h, n in kept}, {n: h for h, n in now}
    bad = 0
    for name in dict.fromkeys([n for _, n in kept] + [n for _, n in now]):
        if kept_by.get(name) != now_by.get(name):
            bad += 1
            what = ('new' if name not in kept_by else
                    'gone' if name not in now_by else 'changed')
            print('fingerprint %s: %s' % (what, name))
    print('%d fingerprints, %d differ' % (len(now), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
