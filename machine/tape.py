#!/usr/bin/env python3
"""PC-1211 cassette files: WAV to bytes and back (machine/Tape.md).

    python3 machine/tape.py read  file.wav [--bytes]   header, checksums, listing
    python3 machine/tape.py write prog.bas out.wav [--name N] [--rate R]
    python3 machine/tape.py run   file.wav [typed ...] load and RUN on the 8085

A program on tape is the program area as basic/reference.py stores it
(line number, body, 00H per line), so loading is a copy. Pure Python;
any PCM WAV is read (8 or 16 bits, mono or stereo, any rate).
"""
import os
import struct
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')

IDENT_PROGRAM = 0x80
IDENT_DATA = 0x8F
END = 0xF0
BIT = 0.002                     # seconds per bit
F0, F1 = 2000, 4000             # Hz: bit 0, bit 1
STOP_BITS = 5                   # after each nibble (PocketTools mode B20)
SYNC_AFTER_NAME = 151           # 1-bits between the name and the program
SYNC_BLOCK = 1803               # 1-bits after every 80 bytes
SYNC_END = 38                   # 1-bits after the end mark
LEAD = 6.0                      # seconds of 1-bits first (service manual)


# ------------------------------------------------------------ checksum

def checksum(s, b):
    """Add a byte to the checksum: the high nibble with end-around carry,
    then the low nibble, modulo 256."""
    s += b >> 4
    if s > 0xFF:
        s = (s + 1) & 0xFF
    return (s + (b & 0x0F)) & 0xFF


# ------------------------------------------------------------ writing

def nibble_bits(n):
    return [0] + [(n >> i) & 1 for i in range(4)] + [1] * STOP_BITS


def byte_bits(b, swap=False):
    hi, lo = b >> 4, b & 0x0F
    if swap:
        hi, lo = lo, hi
    return nibble_bits(hi) + nibble_bits(lo)


def name_bytes(name):
    """The name field: 7 codes, last character first, zeros in front; each
    byte goes out low nibble first; then 5FH."""
    codes = encode_text(name.upper()[:7])
    field = [0] * (7 - len(codes)) + codes[::-1]
    return [((b & 0x0F) << 4) | (b >> 4) for b in field] + [0x5F]


def program_bits(body, name='', lead=LEAD, ident=IDENT_PROGRAM):
    """The bits of a whole file: lead-in, identifier, name, program."""
    bits = [1] * int(lead / BIT)
    bits += byte_bits(ident)
    s = 0
    for b in name_bytes(name):
        bits += byte_bits(b)
        s = checksum(s, b)
    bits += byte_bits(s)
    bits += [1] * SYNC_AFTER_NAME
    s = count = 0
    for b in body:
        bits += byte_bits(b)
        s = checksum(s, b)
        count += 1
        if count % 8 == 0:
            bits += byte_bits(s)
            if count == 80:
                s = count = 0
                bits += [1] * SYNC_BLOCK
    bits += byte_bits(END)
    bits += [1] * SYNC_END
    return bits


def write_wav(path, bits, rate=16000):
    """8-bit mono, square waves: each half cycle of 4 kHz is rate/8000
    samples (rate a multiple of 8000)."""
    h = rate // 8000
    hi, lo = 0xEF, 0x11         # PocketTools' levels for the CE-121
    one = (bytes([hi]) * h + bytes([lo]) * h) * 8
    zero = (bytes([hi]) * 2 * h + bytes([lo]) * 2 * h) * 4
    data = b''.join(one if b else zero for b in bits)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(rate)
        w.writeframes(data)


# ------------------------------------------------------------ reading

def read_samples(path):
    """Mono samples as signed integers, and the rate."""
    with wave.open(path, 'rb') as w:
        n, width, rate = w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(w.getnframes())
    if width == 1:
        vals = [x - 128 for x in raw]
    elif width == 2:
        vals = list(struct.unpack('<%dh' % (len(raw) // 2), raw))
    else:
        raise ValueError('%d-byte samples not supported' % width)
    if n > 1:
        vals = vals[::n]
    return vals, rate


def smooth(vals, rate):
    """A moving average over about 1/12000 s: noise out, 4 kHz kept."""
    w = max(1, round(rate / 12000))
    if w == 1:
        return vals
    out, acc = [], 0
    for i, v in enumerate(vals):
        acc += v
        if i >= w:
            acc -= vals[i - w]
        out.append(acc / w)
    return out


def half_periods(vals, rate):
    """(start time, duration) of each half cycle, between crossings of a
    hysteresis band around the signal's running mean."""
    vals = smooth(vals, rate)
    peak = max(1, max(abs(v) for v in vals))
    band = peak * 0.15
    out, sign, last, mean = [], 0, None, 0.0
    for i, v in enumerate(vals):
        mean += (v - mean) / 64.0
        x = v - mean
        s = 1 if x > band else -1 if x < -band else 0
        if s and s != sign:
            if last is not None:
                out.append((last / rate, (i - last) / rate))
            last, sign = i, s
    return out


def bits_from(halves):
    """Nibbles: at each start bit (a 2 kHz half cycle after 4 kHz), the
    four data bits are read in 2 ms windows from it, scaled by the tape's
    measured speed; each window is 1 if 4 kHz half cycles fill most of it."""
    shorts = [d for _, d in halves if d < 0.75 / (2 * F1) * 2]
    speed = (sum(shorts) / len(shorts)) / (1 / (2 * F1)) if shorts else 1.0
    bit = BIT * speed
    long_ = 1.5 / (2 * F1) * speed           # between 125 and 250 µs
    nibbles, i, n = [], 0, len(halves)
    while i < n:
        t, d = halves[i]
        if d < long_:
            i += 1
            continue
        start = t                            # a start bit, if its 2 ms
        if window(halves, i, start, start + bit, long_) != 0:   # are 2 kHz
            i += 1
            continue
        value = 0
        j = i
        for k in range(1, 5):
            lo, hi_ = start + k * bit, start + (k + 1) * bit
            one = zero = 0.0
            while j < n and halves[j][0] < hi_:
                tj, dj = halves[j]
                mid = tj + dj / 2
                if mid >= lo:
                    if dj < long_:
                        one += dj
                    else:
                        zero += dj
                j += 1
            if one > zero:
                value |= 1 << (k - 1)
        nibbles.append((start, value))
        end = start + 5 * bit                # skip to the stop bits
        while j < n and halves[j][0] < end:
            j += 1
        i = j
    return nibbles


def window(halves, i, lo, hi, long_):
    """1 if 4 kHz half cycles fill most of [lo, hi), else 0 (halves from
    index i on, by their middle)."""
    one = zero = 0.0
    while i < len(halves) and halves[i][0] < hi:
        t, d = halves[i]
        if t + d / 2 >= lo:
            if d < long_:
                one += d
            else:
                zero += d
        i += 1
    return 1 if one > zero else 0


class TapeFile:
    def __init__(self):
        self.ident = None
        self.name = ''
        self.body = []
        self.errors = []
        self.ended = False


def parse(nibbles):
    """Header, name and body from the nibble stream, checksums checked."""
    f = TapeFile()
    vals = [v for _, v in nibbles]
    times = [t for t, _ in nibbles]
    pos = 0

    def byte():
        nonlocal pos
        if pos + 1 >= len(vals):
            raise EOFError
        b = vals[pos] << 4 | vals[pos + 1]
        pos += 2
        return b

    try:
        f.ident = byte()
        raw = [byte() for _ in range(8)]
        s = 0
        for b in raw:
            s = checksum(s, b)
        got = byte()
        if got != s:
            f.errors.append('name checksum %02X, computed %02X' % (got, s))
        codes = [((b & 0x0F) << 4) | (b >> 4) for b in raw[:7]]
        f.name = decode_text([c for c in codes[::-1] if c])
        s = count = 0
        while True:
            at = times[pos] if pos < len(times) else None
            b = byte()
            if b == END and f.ident == IDENT_PROGRAM:
                f.ended = True
                break
            f.body.append(b)
            s = checksum(s, b)
            count += 1
            if count % 8 == 0:
                got = byte()
                if got != s:
                    f.errors.append('checksum after byte %d (%.2f s): %02X, '
                                    'computed %02X' % (len(f.body), at, got, s))
                if count == 80:
                    s = count = 0
    except EOFError:
        pass
    return f


def read_wav(path):
    vals, rate = read_samples(path)
    return parse(bits_from(half_periods(vals, rate)))


# ------------------------------------------------------------ BASIC side

_B = None


def _basic():
    global _B
    if _B is not None:
        return _B
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'basic_reference', os.path.join(ROOT, 'basic', 'reference.py'))
    B = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(B)
    _B = B
    return B


def encode_text(text):
    B = _basic()
    return list(B.encode(text))


def decode_text(codes):
    B = _basic()
    return B.decode(bytes(codes))


def listing(body):
    """LIST lines of a program image."""
    B = _basic()
    out, p = [], 0
    while p + 2 < len(body):
        n = B.bcd(body[p]) * 100 + B.bcd(body[p + 1])
        q = body.index(0, p + 2) if 0 in body[p + 2:] else len(body)
        out.append('%d %s' % (n, B.detokenize(body[p + 2:q])))
        p = q + 1
    return out


def program_of(path):
    """The program image of a .bas file, as the reference stores it."""
    B = _basic()
    m = B.Basic()
    with open(path, encoding='utf-8', errors='replace') as fh:
        for ln in fh:
            ln = ln.strip()
            if ln and ln[0].isdigit():
                m.enter(ln)
    return bytes(m.ram[B.PROG:B.PROG + m.plen])


def load(m, body):
    """CLOAD into a machine with reference.Basic's interface (the
    reference or basic/test_basic.Emu)."""
    B = _basic()
    if hasattr(m, 'cpu'):
        base = m.sym['IMG']
        m.new()
        m.cpu.load(base + B.PROG, bytes(body))
        m.cpu.write16(m.sym['PLEN'], len(body))
    else:
        m.new()
        m.ram[B.PROG:B.PROG + len(body)] = bytes(body)
        m.plen = len(body)


# ------------------------------------------------------------ command line

def main(argv):
    if len(argv) < 2 or argv[0] not in ('read', 'write', 'run'):
        print(__doc__)
        return 2
    if argv[0] == 'write':
        args = [a for a in argv[1:] if not a.startswith('--')]
        opts = dict(a[2:].split('=', 1) for a in argv[1:]
                    if a.startswith('--') and '=' in a)
        body = program_of(args[0])
        name = opts.get('name', os.path.splitext(os.path.basename(
            args[0]))[0][:7])
        write_wav(args[1], program_bits(body, name),
                  int(opts.get('rate', 16000)))
        print('%s: "%s", %d steps' % (args[1], name.upper()[:7], len(body)))
        return 0
    f = read_wav(argv[1])
    kind = {IDENT_PROGRAM: 'program', IDENT_DATA: 'data'}.get(
        f.ident, 'unknown')
    print('%s: %s (%s), "%s", %d bytes%s' % (
        argv[1], kind, '%02X' % f.ident if f.ident is not None else '?',
        f.name, len(f.body), '' if f.ended or kind != 'program'
        else ', no end mark'))
    for e in f.errors:
        print('  ' + e)
    if argv[0] == 'read':
        if '--bytes' in argv or kind != 'program':
            for k in range(0, len(f.body), 8):
                print('  %4d: %s' % (k, ' '.join(
                    '%02X' % b for b in f.body[k:k + 8])))
        if kind == 'program':
            for ln in listing(f.body):
                print('  ' + ln)
        return 1 if f.errors else 0
    sys.path.insert(0, os.path.join(ROOT, 'basic'))
    import test_basic
    e = test_basic.Emu()
    load(e, f.body)
    e.keys = [t if t else None for t in argv[2:]]
    for d in e.command('RUN'):
        print('|%s|' % d)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
