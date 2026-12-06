"""Tests of the Portal machine: its devices, the real boot ROM, Prologue
and the PC-1211 on a disk.

Run: python3 machine/portal/test_portal.py
"""
import os
import sys
import tempfile
import unittest

from portal import ROM, Portal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'emu'))
from asm import assemble                    # noqa: E402
import mkdisk                               # noqa: E402

HAVE_ROM = os.path.exists(ROM)
DISK_0010 = os.path.join(HERE, 'disks', '0010.img')   # Prologue 1.5


def program(source):
    """Assemble 8085 source (org included) to an image."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'prog.asm')
        with open(path, 'w') as f:
            f.write('        cpu     8085undoc\n' + source)
        return assemble(path, [])


def booted(img, ms=3000):
    """A Portal that booted a disk loading img (its ENTRY), from the ROM."""
    p = Portal()
    p.insert(0, mkdisk.disk(img))
    p.run_ms(50)
    p.type('\r')
    p.run_ms(ms)
    return p


@unittest.skipUnless(HAVE_ROM, 'no Portal ROM (PORTAL_ROM, ../portal)')
class BootRom(unittest.TestCase):
    def test_prompt(self):
        p = Portal()
        p.run_ms(50)
        self.assertEqual(p.display(), ' PORTAL.._'.ljust(32))

    def test_typing_echoes(self):
        p = Portal()
        p.run_ms(50)
        p.type('&12')
        self.assertEqual(p.display(), ' PORTAL..&12_'.ljust(32))

    def test_bad_command(self):
        p = Portal()
        p.run_ms(50)
        p.type('X')
        self.assertTrue(p.display().startswith(' PORTAL.._'), p.display())

    def test_no_disk(self):
        # Booting an empty drive: the ROM retries the read for ever.
        p = Portal()
        p.run_ms(50)
        p.type('\r')
        p.run_ms(500)
        self.assertTrue(p.cpu.pc >= 0xF800, '%04X' % p.cpu.pc)


@unittest.skipUnless(HAVE_ROM, 'no Portal ROM (PORTAL_ROM, ../portal)')
class Devices(unittest.TestCase):
    def test_loader_and_display(self):
        img = program('''
        org     2000h
ENTRY:  mvi     a,'O'
        out     9Fh                     ; the leftmost cell
        mvi     a,'K'
        out     9Eh
        mvi     a,'!'
        out     80h                     ; the rightmost
        hlt
''')
        p = booted(img, 1500)
        self.assertEqual(p.display(), 'OKORTAL..'.ljust(31) + '!')  # over the ROM's

    def test_timer_interrupts(self):
        # 8253 counters 0 and 1 at 100 each: IR7 a hundred times a second.
        img = program('''
        org     2000h
ENTRY:  di
        lxi     sp,8000h
        lxi     h,0
        shld    3000h
        mvi     a,0C3h
        sta     0FFCh
        lxi     h,TICK
        shld    0FFDh
        mvi     a,0F6h
        out     60h
        mvi     a,0Fh
        out     61h
        mvi     a,7Fh
        out     61h
        mvi     a,34h
        out     73h
        mvi     a,100
        out     70h
        xra     a
        out     70h
        mvi     a,74h
        out     73h
        mvi     a,100
        out     71h
        xra     a
        out     71h
        ei
WAIT:   hlt
        jmp     WAIT
TICK:   push    h
        lhld    3000h
        inx     h
        shld    3000h
        mvi     a,20h
        out     60h
        pop     h
        ei
        ret
''')
        p = booted(img, 1500)
        before = int.from_bytes(p.mem(0x3000, 2), 'little')
        p.run_ms(1000)
        after = int.from_bytes(p.mem(0x3000, 2), 'little')
        self.assertEqual(after - before, 100)

    def test_probe(self):
        """probe.asm: Esc steps from the cursors to the undefined codes, then the keys."""
        p = booted(assemble(os.path.join(HERE, 'probe.asm'), []))
        self.assertEqual(p.display()[:3], 'IN ')
        p.type('\x1b\x1b', 60)
        self.assertEqual(p.display()[:8], '`abcdefg')
        p.type('\x1ba\n', 60)
        self.assertEqual(p.display(), '-- 42   -- -- -- 1B 1B 1B 61 0A ')

    def test_write_sector(self):
        # Seek to track 3, then write sector 5 from 3000H by DMA; poll the
        # result.
        img = program('''
        org     2000h
ENTRY:  di
        lxi     sp,8000h
        lxi     h,3000h
        mvi     b,0
FILL:   mov     m,b
        inx     h
        inr     b
        jnz     FILL
        lxi     h,SEEK
        mvi     c,3
        call    SEND
SEEKW:  in      50h                     ; drive 0 seeking, then Sense Interrupt Status
        ani     01h
        jnz     SEEKW
        lxi     h,SENSE
        mvi     c,1
        call    SEND
        lxi     h,4000h
        call    RESULT
        mvi     a,0
        out     40h
        mvi     a,30h
        out     40h
        mvi     a,0FFh
        out     41h
        mvi     a,80h                   ; read memory, 256 bytes
        out     41h
        mvi     a,41h                   ; TC stop, channel 0
        out     48h
        lxi     h,WRITE
        mvi     c,9
        call    SEND
        lxi     h,4010h
        call    RESULT
        hlt
SEND:   in      50h
        ani     0C0h
        cpi     80h
        jnz     SEND
        mov     a,m
        out     51h
        inx     h
        dcr     c
        jnz     SEND
        ret
RESULT: in      50h
        ani     0C0h
        cpi     0C0h
        jz      RES1
        in      50h
        ani     10h
        jnz     RESULT                  ; busy: executing
        ret
RES1:   in      51h
        mov     m,a
        inx     h
        jmp     RESULT
SEEK:   db      0Fh, 0, 3
SENSE:  db      08h
WRITE:  db      45h, 0, 3, 0, 5, 1, 16, 32, 0FFh
''')
        p = booted(img, 1500)
        self.assertEqual(p.mem(0x4000, 2), bytes([0x20, 3]))          # SE, PCN 3
        self.assertEqual(p.mem(0x4010, 7), bytes([0, 0, 0, 3, 0, 6, 1]))
        at = (3 * 16 + 4) * 256
        self.assertEqual(p.disk(0)[at:at + 256], bytes(range(256)))


@unittest.skipUnless(HAVE_ROM, 'no Portal ROM (PORTAL_ROM, ../portal)')
class Prologue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(DISK_0010, 'rb') as f:
            cls.image = f.read()

    def test_boots_and_lists(self):
        p = Portal()
        p.insert(0, self.image)
        p.run_ms(50)
        p.type('\r')
        p.run_ms(3000)
        self.assertEqual(p.display(), '-> _'.ljust(32))
        # The banner, NULs included (the date's day and month fields).
        self.assertIn('P R O L O G U E  Version 1.5 Date 9\0/3\0/81\r\n'
                      'Espace  Utilisateur   [ 44C4 , FF60 ]\r\n', p.printed)
        p.type('/\r', 60)
        seen = set()
        for _ in range(500):
            p.run_ms(10)
            seen.add(p.display())
        text = ' '.join(seen)
        self.assertIn('NBFIC = 63', text)
        self.assertIn('SYSTPOT-O', text)
        self.assertEqual(p.display(), '-> _'.ljust(32))

    def test_serial_printer(self):
        # IMP-O sends the printer's characters to the serial line (port 00H).
        p = Portal()
        p.insert(0, self.image)
        p.run_ms(50)
        p.type('\r')
        p.run_ms(3000)
        p.type('IMP\r', 60)
        p.run_ms(1000)
        p.type('/,LIS=LO\r', 60)
        p.run_ms(3000)
        self.assertIn('VOL: SYST        NBFIC = 63', p.serial)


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

if __name__ == '__main__':
    unittest.main()
