#!/usr/bin/env python3
"""machine/tape.py against itself, against docs/wav2bin.c, and against
signals that look like real tapes.

    python3 machine/test_tape.py
"""
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'basic'))

import tape                                  # noqa: E402

BOOK = sorted(
    os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(
        ROOT, 'basic', 'programs')) for f in fs
    if f.endswith('.bas') and f != 'driver.bas')


def analog_wav(path, bits, rate=44100, speed=1.0, noise=0.0, dc=0.0,
               invert=False, seed=1):
    """A continuous-phase FSK sine, 16 bits, the tape running at `speed`
    (1.05 is 5% fast), with noise and a DC offset, as a recording."""
    rnd = random.Random(seed)
    out, phase, t = [], 0.0, 0.0
    step = speed / rate
    for b in bits:
        f = tape.F1 if b else tape.F0
        end = t + tape.BIT
        while t < end:
            v = math.sin(phase) + noise * rnd.gauss(0, 1) + dc
            if invert:
                v = -v
            out.append(max(-32767, min(32767, int(v * 12000))))
            phase += 2 * math.pi * f * step
            t += step
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack('<%dh' % len(out), *out))


class Tape(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def roundtrip(self, body, name, **kw):
        bits = tape.program_bits(body, name, lead=0.5)
        path = os.path.join(self.tmp, 't.wav')
        if kw:
            analog_wav(path, bits, **kw)
        else:
            tape.write_wav(path, bits)
        return tape.read_wav(path)

    def test_book_programs(self):
        """Every program written and read back, byte for byte."""
        for p in BOOK:
            body = tape.program_of(p)
            name = os.path.splitext(os.path.basename(p))[0][:7].upper()
            f = self.roundtrip(body, name)
            self.assertEqual(f.errors, [], p)
            self.assertEqual(bytes(f.body), body, p)
            self.assertEqual(f.name, name, p)
            self.assertTrue(f.ended, p)

    def test_wav2bin(self):
        """docs/wav2bin.c reads our files to the same image."""
        cc = shutil.which('cc')
        if not cc:
            self.skipTest('no C compiler')
        shim = os.path.join(self.tmp, 'strupr.h')
        with open(shim, 'w') as fh:
            fh.write('#include <ctype.h>\nstatic char *strupr(char *s) '
                     '{ for (char *p = s; *p; ++p) *p = toupper('
                     '(unsigned char)*p); return s; }\n')
        exe = os.path.join(self.tmp, 'wav2bin')
        subprocess.run([cc, '-w', '-include', shim, '-o', exe,
                        os.path.join(ROOT, 'docs', 'wav2bin.c')], check=True)
        for p in BOOK[::10]:
            body = tape.program_of(p)
            wav = os.path.join(self.tmp, 'p.wav')
            img = os.path.join(self.tmp, 'p.img')
            tape.write_wav(wav, tape.program_bits(body, 'X'))
            subprocess.run([exe, wav, img, 'T:IMG'], capture_output=True,
                           cwd=self.tmp)
            with open(img, 'rb') as fh:
                self.assertEqual(fh.read(), body, p)

    def test_like_a_recording(self):
        """Sine waves at 44.1 kHz, the tape 5% slow or fast, noise, a DC
        offset, the polarity inverted."""
        body = tape.program_of(BOOK[3])
        for kw in [dict(), dict(speed=0.95), dict(speed=1.05),
                   dict(noise=0.25), dict(dc=0.3), dict(invert=True),
                   dict(rate=22050, speed=1.03, noise=0.15)]:
            f = self.roundtrip(body, 'REC', **kw)
            self.assertEqual(f.errors, [], kw)
            self.assertEqual(bytes(f.body), body, kw)

    def test_too_noisy_is_reported(self):
        """Past what it can read, the decoder says so: a wrong program never
        comes back without a checksum error or a missing end mark."""
        body = tape.program_of(BOOK[3])
        for seed in range(3):
            for kw in [dict(noise=0.4), dict(noise=0.5),
                       dict(rate=22050, noise=0.3)]:
                f = self.roundtrip(body, 'N', seed=seed, **kw)
                if bytes(f.body) != body:
                    self.assertTrue(f.errors or not f.ended, kw)

    def test_checksum_catches_a_bit(self):
        body = tape.program_of(BOOK[0])
        bits = tape.program_bits(body, 'X', lead=0.5)
        # a data bit of body byte 19: 0.5 s of lead (250 bits), 20 bits a
        # byte (ident, 8 of name, its checksum), the sync, then 19 bytes
        # and 2 checksums before it
        k = 250 + 20 * 10 + SYNC + 20 * (19 + 2) + 2
        bits[k] ^= 1
        path = os.path.join(self.tmp, 'bad.wav')
        tape.write_wav(path, bits)
        f = tape.read_wav(path)
        self.assertTrue(f.errors)

    def test_checksum(self):
        s = 0
        for b in (0xF0, 0xF0, 0x0F):
            s = tape.checksum(s, b)
        self.assertEqual(s, 0x2D)              # 0F, 1E, then 1E + 0 + F
        self.assertEqual(tape.checksum(0xFF, 0x10), 0x01)   # end-around carry

    def test_load_and_run(self):
        """A program from tape runs as the typed one does, on the 8085."""
        import test_basic
        p = os.path.join(ROOT, 'basic', 'programs', 'aldweb',
                         'kind_of_blackjack.bas')
        body = tape.program_of(p)
        f = self.roundtrip(body, 'KOB')
        typed, loaded = test_basic.Emu(), test_basic.Emu()
        with open(p) as fh:
            for ln in fh:
                if ln[:1].isdigit():
                    typed.enter(ln.strip())
        tape.load(loaded, f.body)
        for m in (typed, loaded):
            m.budget = 2000
        self.assertEqual(test_basic.image(typed.ram),
                         test_basic.image(loaded.ram))
        self.assertEqual(typed.command('RUN'), loaded.command('RUN'))


SYNC = tape.SYNC_AFTER_NAME

if __name__ == '__main__':
    unittest.main()
