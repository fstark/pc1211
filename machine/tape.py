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

# The PC-1211's own timing, measured on four real tapes (Tape.md), in
# half cycles of 4 kHz (125 µs; a 1 bit is 16 of them).
LEAD = 39296                    # 4.9 s
STOP1, STOP2 = 74, 92           # after a byte's first and second nibble
NAME_STOP = 76                  # after each nibble of the name
NAME_SUM_STOP = 15              # between the name checksum's nibbles
SYNC_NAME = 3510                # after the name checksum
SYNC_BLOCK = 29600              # after the checksum of every 80 bytes
EOF_STOP2 = 58                  # after the end mark's second nibble
EOF_F_STOP = 609                # the end mark again: F, this, then 0

# ------------------------------------------------------------ checksum

def checksum(s, b):
    """Add a byte to the checksum: the high nibble with end-around carry,
    then the low nibble, modulo 256."""
    s += b >> 4
    if s > 0xFF:
        s = (s + 1) & 0xFF
    return (s + (b & 0x0F)) & 0xFF


# ------------------------------------------------------------ writing
# A signal is a list of (frequency, half cycles).

def nibble(n, stop):
    """Start bit, 4 data bits lowest first, then `stop` half cycles of 1."""
    return ([(F0, 8)] + [(F1, 16) if n >> i & 1 else (F0, 8)
                         for i in range(4)] + [(F1, stop)])


def byte(b, stop1=STOP1, stop2=STOP2):
    return nibble(b >> 4, stop1) + nibble(b & 0x0F, stop2)


def name_bytes(name):
    """The name field: 7 codes, last character first, zeros in front; each
    byte goes out low nibble first; then 5FH."""
    codes = encode_text(name.upper()[:7])
    field = [0] * (7 - len(codes)) + codes[::-1]
    return [((b & 0x0F) << 4) | (b >> 4) for b in field] + [0x5F]


def program_signal(body, name='', lead=LEAD, ident=IDENT_PROGRAM):
    """A whole file as the PC-1211 writes it: lead-in, identifier, name,
    the program with its checksums and gaps, the end mark twice."""
    sig = [(F1, lead)] + byte(ident)
    s = 0
    for b in name_bytes(name):
        sig += byte(b, NAME_STOP, NAME_STOP)
        s = checksum(s, b)
    sig += byte(s, NAME_SUM_STOP, SYNC_NAME)
    s = count = 0
    for b in body:
        sig += byte(b)
        s = checksum(s, b)
        count += 1
        if count % 8 == 0:
            if count == 80:
                sig += byte(s, STOP1, SYNC_BLOCK)
                s = count = 0
            else:
                sig += byte(s)
    sig += byte(END, STOP1, EOF_STOP2)
    sig += nibble(END >> 4, EOF_F_STOP) + nibble(END & 0x0F, 32)
    return sig


def duration(sig):
    return sum(h / (2.0 * f) for f, h in sig)


def write_wav(path, sig, rate=16000):
    """8-bit mono square waves; rate a multiple of 8000 (a half cycle of
    4 kHz is rate/8000 samples)."""
    h = rate // 8000
    hi, lo = 0xEF, 0x11         # PocketTools' levels for the CE-121
    out, level = bytearray(), True
    for f, halves in sig:
        n = h if f == F1 else 2 * h
        for _ in range(halves):
            out += bytes([hi if level else lo]) * n
            level = not level
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(rate)
        w.writeframes(bytes(out))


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
    run = 0                                  # nothing before the lead-in:
    while i < n and run < 400:               # a click as the tone starts
        run = run + 1 if halves[i][1] < long_ else 0     # is no start bit
        i += 1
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
                f.ended = True          # (the PC-1211 writes it twice)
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


def parse_stream(data):
    """The same from a byte stream (a .tap: identifier, name, checksums,
    body, end mark)."""
    return parse([(0, n) for b in data for n in (b >> 4, b & 0x0F)])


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


def line_text(raw):
    """A stored line body as text that types back to the same bytes
    (reference.tokenize): keywords as LIST shows them, π and √, the
    exponent marker as E after a digit and before a digit or sign (ᴇ
    otherwise), a letter E that the tokenizer would take for the marker
    set off by a space."""
    B = _basic()
    out, quote, rem = [], False, False
    for i, b in enumerate(raw):
        prev = raw[i - 1] if i else None
        nxt = raw[i + 1] if i + 1 < len(raw) else None
        digitish = prev is not None and (B.is_digit(prev) or prev == B.CODE['.'])
        if b == B.CODE['"']:
            quote = not quote
        if quote or rem:
            t = B.CHARS.get(b, '?')
        elif b == B.EXPM:
            sign = nxt is not None and (B.is_digit(nxt) or nxt in (
                B.CODE['-'], B.CODE['+']))
            t = 'E' if digitish and sign else B.EXP_KEY
        elif b == B.CODE['E'] and digitish and nxt is not None and (
                B.is_digit(nxt) or nxt in (B.CODE['-'], B.CODE['+'])):
            t = ' E'
        elif b == B.PI:
            t = 'π'
        elif b == B.SQR:
            t = '√'
        elif b in B.RELATIONS.values():
            t = B.NAME[b]
        elif b >= 0x80:
            t = B.NAME[b] + ' '
            rem = b == B.TOK['REM']
        else:
            t = B.CHARS[b]
        out.append(t)
    return ''.join(out)


def lines_of(body):
    """(number, body bytes) of each line of a program image; a last line
    with no 00H ends at the end of the image."""
    B = _basic()
    out, p = [], 0
    while p + 2 < len(body):
        n = B.bcd(body[p] & 0x0F) * 100 + B.bcd(body[p + 1])
        q = body.index(0, p + 2) if 0 in body[p + 2:] else len(body)
        out.append((n, bytes(body[p + 2:q])))
        p = q + 1
    return out


def listing(body):
    """The program as text, one numbered line each, that types back to
    the same bytes."""
    out = []
    for n, raw in lines_of(body):
        t = line_text(raw)
        if raw and raw[-1] >= 0x80 and t.endswith(' '):
            t = t[:-1]                  # the space LIST puts after a keyword
        out.append('%d %s' % (n, t))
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
    reference or pc1211-portal/basic/test_basic.Emu). A last line with no 00H (the end
    mark straight after it, as on one real tape) gets one: a choice."""
    B = _basic()
    body = bytes(body)
    if body and not body.endswith(b'\0'):
        body += b'\0'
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
        write_wav(args[1], program_signal(body, name),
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
    sys.path.insert(0, os.path.join(ROOT, 'pc1211-portal', 'basic'))
    import test_basic
    e = test_basic.Emu()
    load(e, f.body)
    e.keys = [t if t else None for t in argv[2:]]
    for d in e.command('RUN'):
        print('|%s|' % d)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
