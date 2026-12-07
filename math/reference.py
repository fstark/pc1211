#!/usr/bin/env python3
"""Reference implementation of the PC-1211 math layer, digit for digit.

    python3 math/reference.py            replay math/Oracle_Math.md
    python3 math/reference.py -v         also list every matching line

The replay evaluates every line of the corpus exactly as typed on the
machine (`>` lines, and the short programs of section ME) and compares the
result with the recorded display. The corpus is the only test data.

Rules: math/Numbers.md (numbers, arithmetic, display, USING,
comparison, number to integer) and math/Functions.md (functions). The
arithmetic was measured on the PC-1211; the functions are the PC-1500 ROM
algorithms (docs/pc-1500/PC-1500_ROM-A0x.lh5801.asm, addresses in the
docstrings) with the PC-1211's three differences built in.

A number is (neg, exp, man): man is a 12-digit int, 10**11 <= man < 10**12,
value = man * 10**(exp-11); zero is (False, 0, 0). A window is a mantissa
held in 14 digits (the ROM's bytes 1..7: two overflow digits above the 12).
"""

import re
import sys

TEN14 = 10 ** 14
TEN12 = 10 ** 12
TEN11 = 10 ** 11


class Err(Exception):
    """A machine error; code is the number the display shows."""
    def __init__(self, code=1):
        super().__init__(code)
        self.code = code


ZERO = (False, 0, 0)
ONE = (False, 0, TEN11)


def neg(x):
    return (not x[0], x[1], x[2]) if x[2] else ZERO


def absv(x):
    return (False, x[1], x[2])


# ------------------------------------------------------------ number basics

def normalize(n, e, w):
    """Window w to a number: shift right while above 12 digits (truncating),
    left while the leading digit is 0. Exponent >= 100 is error 1, <= -100
    gives 0 (Numbers.md section 6)."""
    if w == 0:
        return ZERO
    while w >= TEN12:
        w //= 10
        e += 1
    while w < TEN11:
        w *= 10
        e -= 1
    if e >= 100:
        raise Err(1)
    if e <= -100:
        return ZERO
    return (n, e, w)


def shr(w, k=1):
    """Shift a window right k digits, truncating."""
    return w // 10 ** k if k < 14 else 0


def shl(w):
    """Shift a window left one digit; the top digit of the 14 is lost."""
    return (w * 10) % TEN14


def literal(txt):
    """A typed number: 10 significant digits kept, the rest dropped, the
    weight of the whole input retained; of the exponent only the last 2
    digits count (Numbers.md section 3, manual p.13: 3E123 is 3 x 10^23,
    4E-3210 is 4 x 10^-10). 'E' is the EXP key. A point after the first
    is ignored (1..2 is 1.2, 1.2.3 is 1.23: MA116, MA118); EXP with no
    digits, signed or not, is the exponent 0 (1ᴇ and 1ᴇ- are 1: MA117,
    MA119; ᴇ, the EXP key where no digit follows, is read as E). Anything else (a second EXP, a point in the exponent) is
    error 1: **choice**."""
    mant, _, ex_txt = txt.upper().replace('ᴇ', 'E').partition('E')
    m = re.fullmatch(r'([+-]?)(\d*)', ex_txt)
    if not m or not re.fullmatch(r'[\d.]*', mant):
        raise Err(1)
    ip, _, fp = mant.partition('.')
    fp = fp.replace('.', '')
    ex = int(m.group(2)[-2:]) if m.group(2) else 0
    if m.group(1) == '-':
        ex = -ex
    digits = (ip + fp).lstrip('0')
    if not digits:
        return ZERO
    kept = digits[:10]
    scale = ex - len(fp) + len(digits) - len(kept)
    return normalize(False, scale + 11, int(kept))


def from_int(k):
    return normalize(k < 0, 11, abs(k)) if k else ZERO


def round10(x):
    """The 12 digits rounded to 10, half away from zero: what a memory
    holds and what the display shows (Numbers.md sections 2, 7)."""
    n, e, m = x
    if m == 0:
        return ZERO
    r = (m + 50) // 100
    if r >= 10 ** 10:
        r //= 10
        e += 1
    if e >= 100:
        raise Err(1)
    return (n, e, r * 100)


def fmt12(x):
    """All 12 digits, for messages: 1.23456789012E+00."""
    n, e, m = x
    if m == 0:
        return '0'
    d = str(m)
    return ('-' if n else '') + d[0] + '.' + d[1:] + 'E%+03d' % e


def display(x):
    """The display: 10 digits rounded; fixed notation when the digits fit
    in 10 places, else mantissa and a two-digit exponent (section 7)."""
    n, e, m = round10(x)
    if m == 0:
        return '0.'
    digits = str(m // 100).rstrip('0')
    d = len(digits)
    if 0 <= e <= 9:
        txt = (digits.ljust(e + 1, '0') + '.' if d <= e + 1
               else digits[:e + 1] + '.' + digits[e + 1:])
    elif e < 0 and d - e <= 10:
        txt = '0.' + '0' * (-e - 1) + digits
    else:
        txt = (digits[0] + '.' + digits[1:] + 'E'
               + ('-' if e < 0 else ' ') + '%02d' % abs(e))
    return ('-' if n else '') + txt


# --------------------------------------------------------- four operations

def add(x, y):
    """X + Y (Numbers.md section 5). The operand with the smaller exponent
    is shifted right, truncating. The PC-1211 alignment rule: when X is
    the smaller one and the exponents have the same sign, or Y is the
    smaller one and eY < 0 <= eX, the machine takes its first one-digit
    step on the operand Y's last digit names (8 or 9: X; 0 to 7: Y). If
    that is the larger operand, both end up one place too far right and
    each loses its 12th aligned digit, even when the smaller one vanishes
    altogether (MA101 to MA115). The functions go through this same add
    (MC28, MC30). A zero operand leaves the other one whole. Different
    signs: the smaller window is subtracted from the larger."""
    xn, xe, xm = x
    yn, ye, ym = y
    if xm == 0:
        return y
    if ym == 0:
        return x
    d = xe - ye
    if d:
        x_smaller = d < 0
        zone = x_smaller != ((xe < 0) != (ye < 0))
        too_far = zone and (ym % 10 >= 8) != x_smaller
        if x_smaller:
            xm = shr(xm, -d)
        else:
            ym = shr(ym, d)
        if too_far:
            xm -= xm % 10
            ym -= ym % 10
    e = max(xe, ye)
    if xn == yn:
        return normalize(xn, e, xm + ym)
    if xm >= ym:
        return normalize(xn, e, xm - ym)
    return normalize(yn, e, ym - xm)


def sub(x, y):
    return add(x, neg(y))


def mul(x, y):
    """Exact product truncated to 12 digits (section 4; the ROM's
    digit-serial loop at $F01A gives the same)."""
    if x[2] == 0 or y[2] == 0:
        return ZERO
    p = x[2] * y[2]                    # 22 or 23 digits, value scale 10**-22
    e = x[1] + y[1]
    if p >= 10 ** 23:
        p //= 10 ** 12
        e += 1
    else:
        p //= 10 ** 11
    return normalize(x[0] != y[0], e, p)


def div(x, y):
    """Exact quotient truncated to 12 digits (section 4, $F084). Divide by
    0 is error 1."""
    if y[2] == 0:
        raise Err(1)
    if x[2] == 0:
        return ZERO
    q = x[2] * TEN12 // y[2]            # 12 or 13 digits
    return normalize(x[0] != y[0], x[1] - y[1] - 1, q)


def recip(x):
    return div(ONE, x)


def compare(x, y):
    """-1, 0 or 1 on all 12 digits (ME04)."""
    if x == y:
        return 0
    d = sub(x, y)
    return -1 if d[0] else 1


def to_int(x):
    """Number to integer for an index or a line number: rounded to 10
    digits, then truncated (ME05, ME06)."""
    n, e, m = round10(x)
    if m == 0 or e < 0:
        return 0
    k = m // 10 ** (11 - e) if e <= 11 else m * 10 ** (e - 11)
    return -k if n else k


# ------------------------------------------------- shared constant table
# AUX_CONST $FBE9: log10(1+10^-k)*10^k for k = 0..11, log10 e, then
# atan(10^-k) in degrees *10^(k-1) for k = 0..5, then 180/pi.
TABLE = [
    301029995664, 413926851582, 432137378264, 434077479319,
    434272768627, 434292310445, 434294264756, 434294460189,
    434294479732, 434294481686, 434294481882, 434294481901,
    434294481903,
    450000000000, 571059313750, 572938697683, 572957604145,
    572957793221, 572957795111, 572957795131,
]
LOG10E = (False, -1, 434294481903)     # $FC60
R2D = (False, 1, 572957795131)         # $FC98, 180/pi
GRAD_K = (False, -1, 900000000000)     # 0.9 degree per grad
PI = (False, 0, 314159265359)          # MD01: rounded
NINETY = (False, 1, 900000000000)
ONE80 = (False, 2, 180000000000)


def table_index(k, logmode):
    return min(k, 12) if logmode else min(k + 13, 19)


def mult_limit(k, logmode):
    """The pseudo-multiplication update is skipped from k = 13 (log tables)
    or k = 7 (atan tables): $F28F..$F29E."""
    return k < (13 if logmode else 7)


def pseudo_divide(r, k0, logmode):
    """$F233..$F282: 13 steps, count subtractions of table[k] from the
    remainder, remainder x10; the final remainder is discarded."""
    qs = []
    for j in range(13):
        t = TABLE[table_index(k0 + j, logmode)]
        q = 0
        while r >= t:
            r -= t
            q += 1
        qs.append(q)
        if j < 12:
            r = shl(r)
    return qs


# ------------------------------------------------------- 10^x, EXP, LN, LOG

def ten_power(x):
    """$F1D4: integer part to the exponent, the fraction through the
    pseudo-division by the log table, then pseudo-multiplication P += P >> k
    (truncating). Negative x: reciprocal of the result. Exponent >= 2: 0 for
    negative x, error for positive."""
    n, e, m = x
    if m == 0:
        e = 0
    if e == 0:
        w, k0 = shl(m), 0
    elif e < 0:
        w, k0 = m, -e - 1
    elif e == 1:
        w, k0 = (m * 100) % TEN14, 0
    else:
        if n:
            return ZERO
        raise Err(1)
    ipart, r = w // TEN12, w % TEN12
    qs = pseudo_divide(r, k0, True)
    p = TEN12
    for j in range(12, -1, -1):
        k = k0 + j
        for _ in range(qs[j]):
            if mult_limit(k, True):
                p = (p + shr(p, k)) % TEN14
    res = normalize(False, ipart, shr(p))
    return recip(res) if n else res


def exp_(x):
    """$F1CB: 10^(x * 0.434294481903), the product truncated (MC45)."""
    return ten_power(mul(x, LOG10E))


def engine(r, k0, logmode):
    """$F2EC..$F382, the one loop under LOG (logarithm tables) and ATN
    (arctangent tables): pseudo-division of r by P = 1, 13 steps; after
    each subtraction P grows by P >> k (logarithm) or by the remainder
    before the subtraction >> 2k (arctangent, vectoring), skipped past
    live(k). Then the result is summed from the table, last digit first,
    shifting right between steps."""
    p = TEN11
    qs = []
    for j in range(13):
        k = k0 + j
        q = 0
        while r >= p:
            z = p if logmode else r
            r -= p
            q += 1
            if mult_limit(k, logmode):
                p = (p + shr(z, k if logmode else 2 * k)) % TEN14
        qs.append(q)
        if j < 12:
            r = shl(r)
    s = 0
    for j in range(12, -1, -1):
        s = (s + qs[j] * TABLE[table_index(k0 + j, logmode)]) % TEN14
        if j > 0:
            s = shr(s)
    return s


def log_engine(r, k0, logmode=True):
    return engine(r, k0, logmode)


def log_(x, natural):
    """$F165 LOG, $F161 LN. Zero or negative is error 1. x < 1 goes
    through 1/x and is negated. LOG x = E + log10 m for x = m x 10^E (E
    added as an exact integer, so LOG 1E99 = 99). LN = LOG / log10 e."""
    n, e, m = x
    if m == 0 or n:
        raise Err(1)
    inv = e < 0
    if inv:
        n, e, m = recip(x)
    mm1 = normalize(False, 0, m - TEN11)
    k0 = -mm1[1] if mm1[2] else 0
    l10m = normalize(False, -k0 - 1, log_engine(mm1[2], k0, True))
    res = add(from_int(e), l10m)
    if inv:
        res = neg(res)
    return div(res, LOG10E) if natural else res


def power(x, y):
    """$F89C: 10^(y * LOG x), every step truncating. PC-1211 checks: a
    zero base gives 0 whatever the exponent (MB03, MB04, MB16), a negative base
    is error 1 whatever the exponent (MB01, MB02)."""
    if x[2] == 0:
        return ZERO
    if x[0]:
        raise Err(1)
    if y[2] == 0:
        return ONE
    return ten_power(mul(log_(x, False), y))


def sqr(x):
    """$F0E9: digit-by-digit subtraction of odd numbers, 12 root digits,
    the exact root truncated. Negative is error 1 (MD12)."""
    n, e, m = x
    if n:
        raise Err(1)
    if m == 0:
        return ZERO
    r = shl(m) if e & 1 else m
    e >>= 1
    odd = TEN11
    z = 0
    for p in range(11, -1, -1):
        d = 0
        while r >= odd:
            r -= odd
            odd += 2 * 10 ** p
            d += 1
        z += d * 10 ** p
        if p == 0:
            break
        odd = odd - 10 ** p + 10 ** (p - 1)
        r = shl(r)
    return normalize(False, e, z)


# ------------------------------------------------------ circular functions

def rotate(r, k0):
    """$F233 with the atan tables: pseudo-division of the angle (13 steps,
    remainder discarded), then the rotation X = 1, Y' = 0: per unit of
    q_k, from the last digit back, Z = Y'; Y' += X; X -= Z >> 2k (skipped
    for k >= 7); Y' >> 1 digit between levels. Returns windows (X, Y')."""
    qs = pseudo_divide(r, k0, False)
    xw, yw = TEN12, 0
    for j in range(12, -1, -1):
        k = k0 + j
        for _ in range(qs[j]):
            z = yw
            yw = (yw + xw) % TEN14
            if mult_limit(k, False):
                xw = (xw - shr(z, 2 * k)) % TEN14
        if j > 0:
            yw = shr(yw)
    return xw, yw


def trig(x, fn):
    """$F3A2 SIN, $F391 COS, $F39E TAN, on an angle in degrees.
    |x| >= 1E10 is error 1. |x| >= 1: x mod 360 by aligned repeated
    subtraction, all 12 digits kept (the PC-1211 difference: the PC-1500
    drops the 12th digit at $F3DA; MC18), quadrant by subtracting 90, then
    r >= 45 becomes 90 - r. The rotation gives tan = Y/X; SIN and COS are
    t/√(1+t²) and 1/√(1+t²). TAN 90 divides by 0: error 1."""
    n, e, m = x
    if fn == 'cos':
        n = False
    oct_ = 1 if fn == 'cos' else 0
    if m != 0 and e >= 0:
        if e >= 10:
            raise Err(1)
        ax, ay = m, 360 * TEN11
        while True:
            while ax >= ay:
                ax -= ay
            e -= 1
            if e < 0:
                break
            ax *= 10
        q = 0
        while ax >= 90 * TEN11:
            ax -= 90 * TEN11
            q += 1
        q = (q + oct_) & 0xFF
        oct_ = q | ((q << 4) & 0xFF)
        if ax >= 45 * TEN11:
            ax = 90 * TEN11 - ax
            oct_ = (oct_ + 1) & 0xFF
        th = normalize(False, 0, ax)
    else:
        th = (False, e, m) if m else ZERO
    te = th[1] if th[2] else 0
    xw, yw = rotate(th[2], 1 - te)
    t = div(normalize(False, te - 1, yw), normalize(False, 0, xw))
    t = (n, t[1], t[2]) if t[2] else ZERO
    if fn == 'tan':
        if oct_ & 1:
            t = recip(t)
        flip = bool(oct_ & 0x10)
    else:
        c = sqr(add(mul(t, t), ONE))
        res = div(ONE if oct_ & 1 else absv(t), c)
        t = (t[0], res[1], res[2]) if res[2] else ZERO
        flip = bool(oct_ & 0x20)
    return neg(t) if flip else t


def atan_engine(t):
    """$F2EC with the arctangent tables (vectoring), on t = (+, e, m) with
    e < 0: the angle in degrees."""
    n, e, m = t
    return normalize(False, e + 1, engine(m, -e, False))


def arc(x, fn):
    """$F49A ASN, $F492 ACS, $F496 ATN, result in degrees.
    ASN/ACS: c = √(1 - x²); t = |x|/c (ASN) or c/|x| (ACS); a zero divisor
    gives 90. t >= 1: t = 1/t and the result is 90 - angle (through the
    add, hence MC28 and MC30). Negative argument: negated, or 180 - angle for
    ACS. |x| > 1 for ASN/ACS: error 1."""
    n, e, m = x
    ax = absv(x)
    if fn == 'atn':
        t = ax
    else:
        if compare(ax, ONE) > 0:
            raise Err(1)
        c = sqr(sub(ONE, mul(ax, ax)))
        num, den = (c, ax) if fn == 'acs' else (ax, c)
        t = div(num, den) if den[2] else None
    if t is None:
        res = NINETY
    elif t[2] == 0:
        res = ZERO
    elif t[1] >= 0:
        res = sub(NINETY, atan_engine(recip(t)))
    else:
        res = atan_engine(t)
    if n:
        res = neg(res)
        if fn == 'acs':
            res = add(ONE80, res)
    return res


def to_degrees(x, mode):
    """RAD multiplies by 180/pi = 57.2957795131, GRAD by 0.9 ($F85A). The
    ROM's rounding step after the product ($EF8A) has not been separated
    from truncation by any reading (MD02 to MD05)."""
    return x if mode == 'DEG' else mul(x, R2D if mode == 'RAD' else GRAD_K)


def from_degrees(x, mode):
    """ASN, ACS, ATN: the angle in degrees divided by the same constant."""
    return x if mode == 'DEG' else div(x, R2D if mode == 'RAD' else GRAD_K)


# -------------------------------------------------- INT, SGN, DEG and DMS

def int_(x):
    """The largest integer <= x, on all 12 digits (MD14, MD15)."""
    n, e, m = x
    if m == 0 or e >= 11:
        return x
    if e < 0:
        return neg(ONE) if n else ZERO
    unit = 10 ** (11 - e)
    q = m - m % unit
    if n and q != m:
        q += unit
    return normalize(n, e, q)


def sgn(x):
    return ZERO if x[2] == 0 else (neg(ONE) if x[0] else ONE)


HUNDRED = literal('100')
SIXTY = literal('60')


def deg_(x):
    """$F531: dd.mmss to degrees, (mm + ss.ss/60)/60 + d. The integer part
    is the second operand of the last add, so the fraction is the one
    shifted and the add bug cannot fire: DEG 12.345678 = 12.5824388888
    (MD10), where d + fraction would give ...880. The sign stays outside."""
    a = absv(x)
    d = int_(a)
    f = mul(sub(a, d), HUNDRED)
    mm = int_(f)
    ss = mul(sub(f, mm), HUNDRED)
    r = add(div(add(mm, div(ss, SIXTY)), SIXTY), d)
    return neg(r) if x[0] else r


def dms_(x):
    """$F564: degrees to dd.mmss; the sign stays outside (MD09)."""
    a = absv(x)
    d = int_(a)
    f = mul(sub(a, d), SIXTY)
    mm = int_(f)
    ss = mul(sub(f, mm), SIXTY)
    r = add(div(add(mm, div(ss, HUNDRED)), HUNDRED), d)
    return neg(r) if x[0] else r


# ------------------------------------------------------------------ USING

def using(x, mask):
    """Format a number under a USING mask (ME01 to ME08). The value is first
    rounded to 10 digits, then truncated to the mask.
    Fixed '##.##': the first '#' is kept for the sign, so the integer part
    may have one digit less than there are '#' before the point; more is
    error 6. Floating '#.##^': one digit, the decimals, E and a two-digit
    exponent; the sign takes no '#'. A point shows whenever the mask has
    one, decimals or not (manual p.60)."""
    n, e, m = round10(x)
    ip, point, fp = mask.rstrip('^').partition('.')
    nd = min(len(fp), 9)            # at most 9 decimals (manual p.59, ME10)
    if mask.endswith('^'):
        if m == 0:
            e = 0
        mant = ('%012d' % m)[:1 + nd]
        txt = mant[0] + point + mant[1:]
        return (('-' if n else '') + txt + 'E'
                + ('-' if e < 0 else ' ') + '%02d' % abs(e))
    # fixed point: digits of the value truncated to nd decimals
    k = m * 10 ** nd
    sh = 11 - e
    k = k // 10 ** sh if sh >= 0 else k * 10 ** -sh
    s = str(k).rjust(nd + 1, '0')
    whole, frac = s[:len(s) - nd], s[len(s) - nd:]
    if len(whole) > len(ip) - 1:
        raise Err(6)
    txt = whole + point + frac      # the point shows whenever the mask has one (manual p.60: ####. gives 123.)
    return (('-' if n and k else '') + txt).rjust(len(mask))


# ----------------------------------------------------- expression evaluator

FUNCS = {
    'SIN': lambda s, x: trig(to_degrees(x, s.mode), 'sin'),
    'COS': lambda s, x: trig(to_degrees(x, s.mode), 'cos'),
    'TAN': lambda s, x: trig(to_degrees(x, s.mode), 'tan'),
    'ASN': lambda s, x: from_degrees(arc(x, 'asn'), s.mode),
    'ACS': lambda s, x: from_degrees(arc(x, 'acs'), s.mode),
    'ATN': lambda s, x: from_degrees(arc(x, 'atn'), s.mode),
    'LN': lambda s, x: log_(x, True),
    'LOG': lambda s, x: log_(x, False),
    'EXP': lambda s, x: exp_(x),
    'DEG': lambda s, x: deg_(x),
    'DMS': lambda s, x: dms_(x),
    'INT': lambda s, x: int_(x),
    'SGN': lambda s, x: sgn(x),
    'ABS': lambda s, x: absv(x),
    '√': lambda s, x: sqr(x),
}
TOKEN = re.compile(r'\s*((?:\d|\.)[\d.]*(?:E[+-]?\d+|ᴇ[+-]?\d*)?|"[^"]*"|'
                   r'SIN|COS|TAN|ASN|ACS|ATN|LN|LOG|EXP|DEG|DMS|INT|SGN|ABS|'
                   r'<=|>=|<>|[A-Z]|[-+*/^()=<>√π,;:])')


def tokenize(src):
    toks, i = [], 0
    src = src.rstrip()
    while i < len(src):
        m = TOKEN.match(src, i)
        if not m:
            raise SyntaxError(src[i:])
        toks.append(m.group(1))
        i = m.end()
    return toks


class Machine:
    """Calculator state: angle mode and the 26 memories A..Z (A(1) is A)."""

    def __init__(self):
        self.mode = 'DEG'
        self.mem = {}

    # memories hold 10 digits (Numbers.md section 2)
    def store(self, idx, x):
        self.mem[idx] = round10(x)
        return self.mem[idx]

    def recall(self, idx):
        return self.mem.get(idx, ZERO)

    def index(self, x):
        k = to_int(x)
        if not 1 <= k <= 26:
            raise Err(4)
        return k

    # expression := term {(+|-) term}; term := unary {(*|/) unary};
    # unary := - unary | power; power := operand [^ unary] (right to left);
    # operand := function operand | number | π | variable | A(expr) | (expr)
    def parse(self, toks):
        self.t, self.i = toks, 0
        return self.expr()

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self):
        self.i += 1
        return self.t[self.i - 1]

    def expr(self):
        v = self.term()
        while self.peek() in ('+', '-'):
            op = self.take()
            w = self.term()
            v = add(v, w) if op == '+' else sub(v, w)
        return v

    def term(self):
        v = self.unary()
        while self.peek() in ('*', '/'):
            op = self.take()
            w = self.unary()
            v = mul(v, w) if op == '*' else div(v, w)
        return v

    def unary(self):
        if self.peek() == '-':
            self.take()
            return neg(self.unary())
        v = self.operand()
        if self.peek() == '^':
            self.take()
            v = power(v, self.unary())
        return v

    def operand(self):
        tok = self.take()
        if tok in FUNCS:
            if self.peek() == '-':
                self.take()
                arg = neg(self.operand())
            else:
                arg = self.operand()
            return FUNCS[tok](self, arg)
        if tok == '(':
            v = self.expr()
            self.take()
            return v
        if tok == 'π':
            return PI
        if re.fullmatch(r'[A-Z]', tok):
            if tok == 'A' and self.peek() == '(':
                self.take()
                k = self.index(self.expr())
                self.take()
                return self.recall(k)
            return self.recall(ord(tok) - 64)
        return literal(tok)

    def condition(self, toks):
        """A comparison, on all 12 digits (ME04)."""
        self.t, self.i = toks, 0
        a = self.expr()
        op = self.take()
        b = self.expr()
        c = compare(a, b)
        return {'=': c == 0, '<': c < 0, '>': c > 0, '<=': c <= 0,
                '>=': c >= 0, '<>': c != 0}[op]

    def assign(self, toks):
        v = self.parse(toks[2:])
        return self.store(ord(toks[0]) - 64, v)


def immediate(m, src):
    """One RUN-mode line on machine m; the display it leaves."""
    word = src.strip().upper()
    if word in ('RADIAN', 'GRAD', 'DEGREE'):
        m.mode = {'RADIAN': 'RAD', 'GRAD': 'GRAD', 'DEGREE': 'DEG'}[word]
        return None                     # only the annunciator changes
    toks = tokenize(src)
    try:
        if len(toks) > 1 and toks[1] == '=':
            return display(m.assign(toks))
        return display(m.parse(toks))
    except Err as ex:
        return 'ERROR %d' % ex.code


# --------------------------------------------- programs (corpus section ME)

def run_program(m, lines):
    """Run one of the short programs of section ME (USING, PRINT, IF,
    FOR ... NEXT within a line, GOTO, END) and return what each PRINT
    displays. An error shows 'ERROR n' and, as the corpus asks, the run
    goes on at the next line."""
    prog = []
    for ln in lines:
        num, _, body = ln.partition(' ')
        prog.append((int(num), split_statements(body)))
    prog.sort()
    numbers = [n for n, _ in prog]
    out = []
    m.mask = None
    pc = 0
    while pc < len(prog):
        nxt = pc + 1
        try:
            jump = execute(m, prog[pc][1], out)
            if jump == 'END':
                nxt = len(prog)
            elif jump is not None:
                nxt = numbers.index(jump)
        except Err as ex:
            out.append('ERROR %d' % ex.code)
        pc = nxt
    return out


def execute(m, stmts, out):
    """Execute the statements of one line. Returns None to go on with the
    next line, 'END', or the line number of a GOTO."""
    s = 0
    while s < len(stmts):
        st = stmts[s].strip()
        word = re.match(r'[A-Z]+', st.upper()).group(0)
        if word.startswith('USING'):
            mm = re.search(r'"([^"]*)"', st)
            m.mask = mm.group(1) if mm else None
        elif word.startswith('PRINT'):
            arg = st[5:].strip()
            if arg.startswith('"'):
                out.append(arg.strip('"'))
            else:
                v = m.parse(tokenize(arg))
                out.append(using(v, m.mask) if m.mask else display(v))
        elif word.startswith('IF'):
            mm = re.fullmatch(r'IF(.*?)(PRINT.*|GOTO.*)', st, re.I)
            if not m.condition(tokenize(mm.group(1))):
                return None
            stmts, s = [mm.group(2)] + stmts[s + 1:], 0
            continue
        elif word.startswith('FOR'):
            mm = re.fullmatch(r'FOR\s*([A-Z])\s*=(.*)TO(.*)', st, re.I)
            var = ord(mm.group(1).upper()) - 64
            m.store(var, m.parse(tokenize(mm.group(2))))
            limit = round10(m.parse(tokenize(mm.group(3))))   # ME04
            rest = stmts[s + 1:]
            end = next(k for k, b in enumerate(rest)
                       if b.strip().upper().startswith('NEXT'))
            while True:
                execute(m, rest[:end], out)
                if compare(m.store(var, add(m.recall(var), ONE)), limit) > 0:
                    break
            s += end + 1
        elif word.startswith('GOTO'):
            return to_int(m.parse(tokenize(st[4:])))
        elif word.startswith('END'):
            return 'END'
        s += 1
    return None


def split_statements(body):
    parts, cur, quote = [], '', False
    for c in body:
        if c == '"':
            quote = not quote
        if c == ':' and not quote:
            parts.append(cur)
            cur = ''
        else:
            cur += c
    parts.append(cur)
    return parts


# ------------------------------------------------------------ corpus replay

def reading(txt):
    """A display in comparable form: no bars, no spaces; an error recorded
    as `1....` and the implementation's 'ERROR 1' both become 'ERROR1'.
    An error in a program shows its line first (`10:    1....`, ME09);
    the math corpus does not test the line, so it is dropped."""
    t = txt.strip().strip('|').strip()
    mm = re.fullmatch(r'(?:\d+:\s*)?(\d)\.{3,}', t)
    if mm:
        return 'ERROR' + mm.group(1)
    return re.sub(r'\s+', '', t)


def same(ours, recorded):
    return reading(ours) == reading(recorded)


def entries(text):
    """(id, lines) for every ### entry of the corpus."""
    for mm in re.finditer(r'^### ([A-Z]+\d+)[^\n]*\n(.*?)(?=^### |^## |\Z)',
                          text, re.S | re.M):
        yield mm.group(1), mm.group(2).splitlines()


def replay(path, verbose=False):
    with open(path, encoding='utf-8') as f:
        text = f.read()
    m = Machine()
    ok = bad = 0
    for tid, lines in entries(text):
        prog = [ln for ln in lines if re.match(r'^\d+ \S', ln)]
        if prog:
            got = run_program(m, prog)
            rec = [ln[1:].strip() for ln in lines if ln.startswith('=')]
            for g, r in zip(got, rec):
                if not r:
                    continue
                if same(g, r):
                    ok += 1
                    if verbose:
                        print('%-5s %-28s %s' % (tid, 'program', g))
                else:
                    bad += 1
                    print('%-5s %-28s machine %-18s ours %s' %
                          (tid, 'program', r, g))
            continue
        cmd = None
        for ln in lines:
            if ln.startswith('> '):
                cmd = ln[2:].strip()
                got = immediate(m, cmd)
            elif ln.startswith('=') and cmd is not None:
                r = ln[1:].strip()
                if not r or got is None:
                    continue
                if same(got, r):
                    ok += 1
                    if verbose:
                        print('%-5s %-50s %s' % (tid, cmd, got))
                else:
                    bad += 1
                    print('%-5s %-50s machine %-18s ours %s' %
                          (tid, cmd, r, got))
                cmd = None
    print('%d readings match, %d differ' % (ok, bad))
    return bad


if __name__ == '__main__':
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    sys.exit(1 if replay(os.path.join(here, 'Oracle_Math.md'),
                         '-v' in sys.argv) else 0)
