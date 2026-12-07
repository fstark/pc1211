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

BOOK = sorted(                  # the typed programs, not the tapes'
    os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(
        ROOT, 'basic', 'programs')) for f in fs
    if f.endswith('.bas') and f != 'driver.bas'
    and os.sep + 'tape' + os.sep not in dp + os.sep)


def analog_wav(path, sig, rate=44100, speed=1.0, noise=0.0, dc=0.0,
               invert=False, seed=1):
    """A continuous-phase FSK sine, 16 bits, the tape running at `speed`
    (1.05 is 5% fast), with noise and a DC offset, as a recording."""
    rnd = random.Random(seed)
    out, phase, t = [], 0.0, 0.0
    step = speed / rate
    for f, halves in sig:
        end = t + halves / (2.0 * f)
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


REAL = os.path.join(ROOT, 'basic', 'programs', 'tape')


def real_tapes():
    """(wav, bin, tap, bas) of each program from a real tape, found by its
    .tap (the recordings are kept out of git: too big)."""
    for dp, _, fs in sorted(os.walk(REAL)):
        for f in sorted(fs):
            if f.endswith('.tap'):
                base = os.path.join(dp, f[:-4])
                yield tuple(base + x for x in ('.wav', '.bin', '.tap', '.bas'))


def tap_stream(body, name):
    """The bytes of a file as wav2bin's .tap keeps them: identifier, name,
    checksums, body, one end mark."""
    out, s = [tape.IDENT_PROGRAM], 0
    for b in tape.name_bytes(name):
        out.append(b)
        s = tape.checksum(s, b)
    out.append(s)
    s = count = 0
    for b in body:
        out.append(b)
        s = tape.checksum(s, b)
        count += 1
        if count % 8 == 0:
            out.append(s)
            if count == 80:
                s = count = 0
    return bytes(out + [tape.END])


class RealTapes(unittest.TestCase):
    """Programs recorded from a real tape (basic/programs/tape)."""

    def test_read(self):
        """Each recording reads with every checksum right, and our
        identifier, name, checksums and body give its .tap stream byte for
        byte. The .bin is the body, or for SV a part of it: the tool that
        made it stopped at the last line, which has no 00H on the tape."""
        n = 0
        for wav, bin_, tap, _ in real_tapes():
            if not os.path.exists(wav):
                continue
            f = tape.read_wav(wav)
            self.assertEqual(f.errors, [], wav)
            self.assertTrue(f.ended, wav)
            with open(tap, 'rb') as th, open(bin_, 'rb') as fh:
                self.assertEqual(tap_stream(f.body, f.name), th.read(), wav)
                b = fh.read()
            body = bytes(f.body)
            if body.endswith(b'\0'):
                self.assertEqual(body, b, wav)
            else:
                self.assertTrue(body.startswith(b), wav)
            n += 1
        if not n:
            self.skipTest('no recordings in ' + REAL)

    def test_tokenizer(self):
        """Each line of the listing (.bas, written from the tape by
        tape.listing) through basic/reference.py's tokenizer gives the
        tape's bytes; the .bin is the tape's body. Line by line: PLAY line
        5 is longer than our typing limit (Language.md section 8)."""
        B = tape._basic()
        for wav, bin_, tap, bas in real_tapes():
            with open(tap, 'rb') as fh:
                body = bytes(tape.parse_stream(fh.read()).body)
            with open(bin_, 'rb') as fh:
                self.assertEqual(fh.read(), body, bin_)
            lines = []
            with open(bas, encoding='utf-8') as fh:
                for ln in fh:
                    if ln[:1].isdigit():
                        num, text = ln.rstrip('\n').split(' ', 1)
                        lines.append((int(num), bytes(B.tokenize(text))))
            self.assertEqual(lines, tape.lines_of(body), bas)

class Tape(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def roundtrip(self, body, name, **kw):
        sig = tape.program_signal(body, name, lead=4000)
        path = os.path.join(self.tmp, 't.wav')
        if kw:
            analog_wav(path, sig, **kw)
        else:
            tape.write_wav(path, sig)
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
            tape.write_wav(wav, tape.program_signal(body, 'X'))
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
        sig = tape.program_signal(body, 'X', lead=4000)
        # 6 segments a nibble, 12 a byte: lead, ident, 8 of name, its
        # checksum, then 19 bytes and 2 checksums before body byte 19;
        # its first nibble's second data bit flipped
        k = 1 + 12 * (1 + 8 + 1) + 12 * (19 + 2) + 2
        sig[k] = (tape.F0, 8) if sig[k][0] == tape.F1 else (tape.F1, 16)
        path = os.path.join(self.tmp, 'bad.wav')
        tape.write_wav(path, sig)
        f = tape.read_wav(path)
        self.assertTrue(f.errors)

    def test_checksum(self):
        s = 0
        for b in (0xF0, 0xF0, 0x0F):
            s = tape.checksum(s, b)
        self.assertEqual(s, 0x2D)              # 0F, 1E, then 1E + 0 + F
        self.assertEqual(tape.checksum(0xFF, 0x10), 0x01)   # end-around carry

    def test_load_and_run(self):
        """A program from tape runs as the typed one does, on the
        implementation PC1211_IMPL names (basic/impl.py)."""
        import impl
        Basic = impl.load().Basic
        p = os.path.join(ROOT, 'basic', 'programs', 'aldweb',
                         'kind_of_blackjack.bas')
        body = tape.program_of(p)
        f = self.roundtrip(body, 'KOB')
        typed, loaded = Basic(), Basic()
        with open(p) as fh:
            for ln in fh:
                if ln[:1].isdigit():
                    typed.enter(ln.strip())
        tape.load(loaded, f.body)
        for m in (typed, loaded):
            m.budget = 2000
        B = tape._basic()
        def image(ram):                 # not the stacks nor the input buffer
            return bytes(ram[:B.STACKS]) + bytes(ram[B.AV:B.MEM_SIZE])
        self.assertEqual(image(typed.ram), image(loaded.ram))
        self.assertEqual(typed.command('RUN'), loaded.command('RUN'))


if __name__ == '__main__':
    unittest.main()
