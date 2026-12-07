"""The PC-1211 on the Portal: its disk booted by portal's emulator, the
keys, the cursors, the help, the tape's files on the floppy.

Run: python3 pc1211-portal/portal/test_portal.py

Needs the Portal's boot ROM (PORTAL_ROM, or the portal repository next
to pc1211): without it the tests are skipped, unless PORTAL_REQUIRE_ROM
is set, and then they fail.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import paths                                # noqa: E402
paths.use(HERE, paths.PORTAL_EMULATOR)

from portal import ROM, Portal              # noqa: E402
import mkdisk                               # noqa: E402

HAVE_ROM = os.path.exists(ROM)
if not HAVE_ROM and os.environ.get('PORTAL_REQUIRE_ROM'):
    sys.exit(f'no Portal ROM at {ROM} (PORTAL_ROM), and PORTAL_REQUIRE_ROM is set')


def booted(img, ms=3000, data=None):
    """A Portal that booted a disk loading img (its ENTRY), from the ROM;
    or the disk image data."""
    p = Portal()
    p.insert(0, data if data is not None else mkdisk.disk(img))
    p.run_ms(50)
    p.type('\r')
    p.run_ms(ms)
    return p


@unittest.skipUnless(HAVE_ROM, 'no Portal ROM (PORTAL_ROM, ../portal)')
class PC1211(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.img = mkdisk.assemble_pc1211()

    def test_boots_and_calculates(self):
        p = booted(self.img)
        self.assertEqual(p.display(), '>'.ljust(25) + 'RUN DEG')
        p.type('1+2\r', 60)
        p.run_ms(200)
        self.assertEqual(p.display(), '3.'.rjust(24) + ' RUN DEG')

    def test_program(self):
        p = booted(self.img)
        p.type('\n10 A=6*7:PRINT A\r', 60)       # LINE FEED: MODE
        self.assertEqual(p.display(), '10:A=6*7:PRINT A'.ljust(25) + 'PRO DEG')
        p.type('\n\n\nRUN\r', 60)
        p.run_ms(300)
        self.assertEqual(p.display(), '42.'.rjust(24) + ' RUN DEG')

    def test_second_functions(self):
        p = booted(self.img)
        p.type('&', 60)                         # SHFT alone
        self.assertEqual(p.display(), '>'.ljust(24) + 'SRUN DEG')
        p.type('\x1b"', 60)                     # CL, then " (SHFT W)
        self.assertTrue(p.display().startswith('"'), p.display())


    def test_cursors_and_help(self):
        p = booted(self.img)
        p.type('12\x08', 60)                   # the ← key: the block on 2
        seen = set()
        for _ in range(150):
            p.run_ms(7)
            seen.add(p.display()[1])
        self.assertEqual(seen, {'*', 'O', '2'})   # O and * flipped, then the 2
        p.type('\x1d', 60)                     # Ctrl+H: the help
        self.assertTrue(p.display().startswith('HELP. '), p.display())
        p.type('\x1b', 60)                     # Esc: the cells back
        self.assertTrue(p.display().endswith('RUN DEG'), p.display())


ERROR5 = '       5................ RUN DEG'


@unittest.skipUnless(HAVE_ROM, 'no Portal ROM (PORTAL_ROM, ../portal)')
class PC1211Files(unittest.TestCase):
    """The tape's statements on the floppy: one file a track (Portal.md
    section 3), the demo disk, Ctrl+L."""

    @classmethod
    def setUpClass(cls):
        cls.img = mkdisk.assemble_pc1211()

    def booted(self, files=(), **kw):
        return booted(self.img, data=mkdisk.disk(self.img, files), **kw)

    def typed(self, p, text, ms=300):
        p.type(text, 60)
        p.run_ms(ms)
        return p.display()

    def test_save_load(self):
        p = self.booted()
        p.type('\n10 A=6*7:PRINT A\r\n\n\n', 60)
        self.assertEqual(self.typed(p, 'CSAVE "ANSWER"\r', 3000), '>'.ljust(25) + 'RUN DEG')
        self.assertEqual([f[:3] for f in mkdisk.files(p.disk(0))],
                         [(0, 0x80, 'ANSWER')])
        self.typed(p, 'NEW\r')
        self.typed(p, 'CLOAD "ANSWER"\r', 3000)
        self.assertEqual(self.typed(p, 'RUN\r'), '42.'.rjust(24) + ' RUN DEG')
        p.type('\r', 60)
        p.type('\n10 A=6*8:PRINT A\r\n\n\n', 60)
        self.typed(p, 'CSAVE "ANSWER"\r', 3000)      # replaced: on a new track,
        got = mkdisk.files(p.disk(0))           # the old one free again
        self.assertEqual([f[:3] for f in got], [(1, 0x80, 'ANSWER')])
        self.assertEqual(p.disk(0)[:256], b'\xE5' * 256)
        self.typed(p, 'NEW\r')
        self.typed(p, 'CSAVE "ANSWER"\r', 3000)      # empty: deleted
        self.assertEqual(mkdisk.files(p.disk(0)), [])
        self.assertEqual(self.typed(p, 'CLOAD "ANSWER"\r', 3000), ERROR5)

    def test_data(self):
        p = self.booted()
        self.typed(p, 'B$="PORTAL"\r')
        self.typed(p, 'PRINT #"MEMS"\r', 3000)
        self.typed(p, 'CLEAR\r')
        self.typed(p, 'INPUT #"MEMS"\r', 3000)
        self.assertEqual(self.typed(p, 'B$\r').split(), ['PORTAL', 'RUN', 'DEG'])
        (t, kind, name, body), = mkdisk.files(p.disk(0))
        self.assertEqual((kind, name, len(body)), (0x8F, 'MEMS', 204 * 8))

    def test_demo_disk(self):
        p = booted(self.img, data=mkdisk.pc1211_disk())
        lines = [self.typed(p, k, 3000).rstrip() for k in '\x0c\r\r']
        self.assertEqual(lines, ['PRO CANNON   393 STEPS',
                                 'PRO TUNNELS 1349 STEPS',
                                 '2 FILES, 33 TRACKS FREE'])
        self.assertEqual(self.typed(p, '\r'), '>'.ljust(25) + 'RUN DEG')
        self.typed(p, 'CLOAD "CANNON"\r', 3000)
        self.assertTrue(self.typed(p, 'RUN\r').startswith('INITIAL='))

    def test_short_disk(self):
        # A 35-track disk: Ctrl+L shows the tracks it cannot read (ST0 40H,
        # ST1 04H: no data), and stops after two in a row.
        p = booted(self.img, data=mkdisk.disk(self.img)[:35 * 4096])
        lines = [self.typed(p, k, 4000).rstrip() for k in '\x0c\r\r']
        self.assertEqual(lines, ['TRACK 35 NOT READ: 40 04 00',
                                 'TRACK 36 NOT READ: 40 04 00',
                                 '0 FILES, 30 TRACKS FREE'])

    def test_full_disk(self):
        free = sum(1 for t in range(40)
                   if mkdisk.disk(self.img)[t * 4096:t * 4096 + 256] == b'\xE5' * 256)
        p = self.booted([(0x80, 'P%d' % i, b'\xE1\x00\x00') for i in range(free)])
        p.type('\n10 A=1\r\n\n\n', 60)
        self.assertEqual(self.typed(p, 'CSAVE "NEW"\r', 3000), ERROR5)
        self.typed(p, '\x1b')
        self.assertEqual(self.typed(p, 'CSAVE "P3"\r', 3000), '>'.ljust(25) + 'RUN DEG')
        self.assertEqual(len(mkdisk.files(p.disk(0))), free)

    def test_write_protected_and_no_disk(self):
        p = Portal()
        p.insert(0, mkdisk.disk(self.img), write_protected=True)
        p.run_ms(50)
        p.type('\r')
        p.run_ms(3000)
        p.type('\n10 A=1\r\n\n\n', 60)
        self.assertEqual(self.typed(p, 'CSAVE "P"\r', 3000), ERROR5)
        p.insert(0, None)
        self.typed(p, '\x1b')
        self.assertEqual(self.typed(p, 'CLOAD "P"\r', 3000), ERROR5)

    def test_motor(self):
        # 30H on port 11H before the disk, as the ROM boots; off 3 s after.
        p = self.booted()
        n = len(p.log)
        self.typed(p, 'CLOAD "X"\r', 1000)
        self.assertIn('OUT 11 = 30', p.log[n:][0])
        p.run_ms(4000)
        self.assertIn('OUT 11 = 00', p.log[-1])


if __name__ == '__main__':
    unittest.main()
