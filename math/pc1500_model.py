#!/usr/bin/env python3
"""Digit-exact emulation of the PC-1500 transcendental functions, compared
with 12-digit values read on a real PC-1211.

Source: docs/pc-1500/PC-1500_ROM-A0x.lh5801.asm (ROM A03/A04). Every routine
below names the ROM addresses it mirrors. The question being asked: does the
PC-1211 use the same algorithms? A match means "same algorithm, same digit
widths"; a mismatch is a finding, not something to tune away.

Register model (page $7A, 8 bytes each):
    $7A00 AR-X   $7A08 AR-Z   $7A10 AR-Y   $7A18 AR-U   $7A20 AR-V
    $7A28 AR-W   $7A30 AR-S
  byte 0  exponent, binary two's complement
  byte 1  sign ($80 = negative) for a stored number; during arithmetic it is
          cleared (SIGN_TEST $F6E6, LDA_SGN_ARX $F6FB) and becomes two
          overflow digits above the mantissa
  bytes 2..7  12 BCD digits d.ddddddddddd
All mantissa helpers (shift $F777/$F79C, add $F7CE, subtract $F7DF, byte
shift $F805) work on bytes 1..7, i.e. a 14-digit window. Here a window is a
Python int 0 <= W < 10**14; a normalised number has W < 10**12 and the units
digit is the 10**11 digit. There are no guard digits beyond the 12; the only
extra room is the two digits of byte 1 above the mantissa.

The arithmetic register AR-U byte 0 ($7A18) is used by the log/atan engine as
a mode byte, bit 0 = 1 for the decimal-log tables, 0 for the atan tables.
"""

import math

# PC1211 = True switches on the three measured PC-1211 differences inside the
# shared code: the alignment bug in add() and the 12-digit angle reduction
# in trig(). The `^` front-end checks (0^0, negative base) are not modelled.
PC1211 = False

TEN14 = 10 ** 14
TEN12 = 10 ** 12
TEN11 = 10 ** 11


class Err(Exception):
    pass


# ---------------------------------------------------------------- numbers
# A number is (neg, exp, man): man is a 12-digit int with 10**11 <= man <
# 10**12, or (False, 0, 0) for zero.

ZERO = (False, 0, 0)


def from_str(s):
    """Exact 12-digit number from a decimal string (truncated, as entry)."""
    s = s.strip()
    neg = s.startswith('-')
    s = s.lstrip('+-')
    if 'E' in s.upper():
        m, e = s.upper().split('E')
        e = int(e)
    else:
        m, e = s, 0
    if '.' in m:
        ip, fp = m.split('.')
    else:
        ip, fp = m, ''
    digits = (ip + fp).lstrip('0')
    if not digits.strip('0'):
        return ZERO
    lead = len(ip.lstrip('0')) - 1 if ip.lstrip('0') else -(len(fp) - len(fp.lstrip('0')) + 1)
    digits = (digits + '0' * 12)[:12]
    return (neg, e + lead, int(digits))


def to_str(x):
    neg, e, m = x
    if m == 0:
        return '0'
    d = str(m)
    return ('-' if neg else '') + d[0] + '.' + d[1:] + 'E%+03d' % e


def value(x):
    """Exact rational-ish float for comparisons (informational only)."""
    neg, e, m = x
    v = m * 10.0 ** (e - 11)
    return -v if neg else v


def normalize(neg, e, w):
    """$F663 ARX_2_BCD_ABS_2 (VMJ $52, VEJ $E8 enters at $F661 with A=0).
    Window w (14 digits): while byte 1 is non-zero shift right one digit
    (truncating, exponent+1); then while the leading mantissa digit is zero
    shift left (exponent-1). Exponent >= 100 is error 25; <= -100 gives 0."""
    if w == 0:
        return ZERO
    while w >= TEN12:
        w //= 10
        e += 1
    while w < TEN11:
        w *= 10
        e -= 1
    if e >= 100:
        raise Err('overflow')
    if e <= -100:
        return ZERO
    return (neg, e, w)


def shr(w, n=1):
    """$F777 X_REG_SHR_4BITS (one digit) and $F7F7/$F805 (n digits: odd
    nibble then whole bytes, zero fill). Digits leaving byte 7 are lost."""
    return w // 10 ** n if n < 14 else 0


def shl(w):
    """$F79C ARX_SHL_4BITS: one digit left, the top nibble of byte 1 lost."""
    return (w * 10) % TEN14


# ---------------------------------------------------------- four operations

def add(x, y):
    """$EFBA ADDIT (and $EFB6 SUBTR, which flips the sign of AR-Y first).
    Align the smaller exponent by shifting its window right (truncating,
    $F7F7); a difference of 12 or more clears it ($F003). Add or subtract
    the 14-digit windows, ten's complement on borrow ($F7EB), normalise."""
    xn, xe, xm = x
    yn, ye, ym = y
    if xm == 0:
        return normalize(yn, ye, ym) if ym else ZERO   # $EFF6 -> $F65D
    if ym == 0:
        return x                                       # $F065
    d = xe - ye
    if d > 0:
        if PC1211 and ye < 0 <= xe and d < 12 and ym % 10 >= 8:
            # PC-1211 alignment bug (Numeric_Model.md section 5): Y shifted
            # across exponent 0 and the first digit shifted out is 8 or 9:
            # the last kept digit becomes 0. Not in the PC-1500 ($F7F7).
            ym = (ym // 10 ** d) // 10 * 10 * 10 ** d
        ym = 0 if d >= 12 else shr(ym, d)
        e = xe
    elif d < 0:
        xm = 0 if -d >= 12 else shr(xm, -d)
        e = ye
    else:
        e = xe
    if xn == yn:
        return normalize(xn, e, (xm + ym) % TEN14)
    # different signs: AR-X - AR-Y ($F7DD); on borrow negate ($F7EB)
    if xm >= ym:
        return normalize(xn, e, xm - ym)
    return normalize(not xn, e, ym - xm)


def sub(x, y):
    yn, ye, ym = y
    return add(x, (not yn, ye, ym) if ym else y)


def mul(x, y):
    """$F01A MULTIPLY. Exponents added. AR-U, AR-V, AR-W get 2Y, 4Y, 8Y
    ($F820). The multiplier digits are taken from the least significant
    one up ($F031): add the multiples its bits select ($F067), then shift
    the accumulator right one digit (truncating) before the next digit; no
    shift after the leading digit. Then normalise ($F057 -> $F663)."""
    xn, xe, xm = x
    yn, ye, ym = y
    neg = xn != yn
    if xm == 0 or ym == 0:
        return ZERO
    acc = 0
    digits = [int(c) for c in str(xm)]          # d1 .. d12
    for i in range(11, -1, -1):
        acc = (acc + digits[i] * ym) % TEN14
        if i > 0:
            acc = shr(acc)
    return normalize(neg, xe + ye, acc)


def div(x, y):
    """$F084 DIVISION. Error if the divisor is 0. Exponent eX-eY-1 (SBC with
    carry clear). Restoring division with 4Y and 2Y ($F81C), 13 quotient
    digits into AR-Z (count 12 down to 0, $F0A2..$F0DE), remainder shifted
    left between digits. Normalise: a 13th digit is dropped (truncation)."""
    xn, xe, xm = x
    yn, ye, ym = y
    if ym == 0:
        raise Err('divide by zero')
    if xm == 0:
        return ZERO  # (exponent arithmetic gives 0 through normalize)
    r, q = xm, 0
    for i in range(13):
        dgt = r // ym
        assert dgt <= 9
        r -= dgt * ym
        q = q * 10 + dgt
        if i < 12:
            r = shl(r)
    return normalize(xn != yn, xe - ye - 1, q)


def recip(x):
    """$F080 RECIPRICAL: 1 to AR-Y ($F88F), swap ($F7B9), divide."""
    return div(ONE, x)


def from_int(n):
    """$DD2D CONV_UREG with data byte 00: U-Reg to AR-X, exact."""
    if n == 0:
        return ZERO
    return from_str(str(n))


ONE = (False, 0, TEN11)

# ------------------------------------------------------------- constants
# AUX_CONST $FBE9; from $FC00 eight-byte entries. Bytes 2..7 as a window
# (byte 1 is 00). Index 0..11: log10(1+10^-k)*10^k, 12: log10 e,
# 13..18: atan(10^-k) degrees *10^(k-1), 19: 180/pi (exponent 01).
TABLE = [
    301029995664, 413926851582, 432137378264, 434077479319,
    434272768627, 434292310445, 434294264756, 434294460189,
    434294479732, 434294481686, 434294481882, 434294481901,
    434294481903,
    450000000000, 571059313750, 572938697683, 572957604145,
    572957793221, 572957795111, 572957795131,
]
LOG10E = (False, -1, 434294481903)     # $FC60, loaded by $F87B
R2D = (False, 1, 572957795131)         # $FC98, 180/pi, loaded by $F85A (DEG)


def table_index(k, logmode):
    """$F23C..$F254 / $F341..$F359: k capped at 12 (log), or 13+k capped at
    19 (atan)."""
    if logmode:
        return min(k, 12)
    return min(k + 13, 19)


def mult_limit(k, logmode):
    """$F28F..$F29E / $F2F5..$F304: the pseudo-multiplication shift count
    stored in AR-Z byte 0 is k+1 when k < 13 (log) or k < 7 (atan), else
    0, which makes $F83C/$F84D skip the update."""
    return k < (13 if logmode else 7)


# ------------------------------------------------- 10^x engine $F1D4..$F2EB

def pseudo_divide(r, k0, logmode):
    """$F233..$F282 (EXPONENT_12..17). Thirteen steps j=0..12, k=k0+j:
    count how many times table[k] can be subtracted from the remainder
    (digit into AR-W), then remainder*10 and k+1. The final remainder is
    discarded ($F283 clears AR-X)."""
    qs = []
    for j in range(13):
        k = k0 + j
        t = TABLE[table_index(k, logmode)]
        q = 0
        while r >= t:
            r -= t
            q += 1
        qs.append(q)
        if j < 12:
            r = shl(r)
    return qs


def ten_power(x):
    """$F1D4 EXPONENT: AR-X = 10^AR-X.
    Split x into integer part I (byte 1, up to 2 digits) and fraction F:
      exponent 0:  shift left one digit ($F226) -> F has 11 digits
      exponent 1:  shift left one byte ($F1EA) -> F has 10 digits
      exponent <0: F = mantissa as is, k0 = -exp-1 ($F222)
      exponent >=2: 0 for negative x, error for positive ($F229).
    Pseudo-division of F by the log10(1+10^-k) table (13 digits), then
    pseudo-multiplication ($F283..$F2CF): P = 1 (byte 1 = 01, so P has 12
    fraction digits), for each digit q_k, from the last one back to k0,
    P += P >> k (truncating), skipped for k >= 13. Result: exponent I,
    mantissa P shifted right one digit ($F1FF..$F217, truncating). Negative
    x: reciprocal ($F218, truncating divide)."""
    neg, e, m = x
    if m == 0:
        e = 0
    if e == 0:
        w = shl(m)
        k0 = 0
    elif e < 0:
        w = m
        k0 = -e - 1
    elif e == 1:
        w = (m * 100) % TEN14
        k0 = 0
    else:
        if neg:
            return ZERO
        raise Err('overflow')
    ipart = w // TEN12
    r = w % TEN12
    qs = pseudo_divide(r, k0, True)
    p = TEN12
    for j in range(12, -1, -1):
        k = k0 + j
        for _ in range(qs[j]):
            if mult_limit(k, True):
                p = (p + shr(p, k)) % TEN14
    res = (False, ipart, shr(p))
    assert TEN11 <= res[2] < TEN12
    if neg:
        res = recip(res)
    return res


def exp_(x):
    """$F1CB BCMD_EXP: AR-X * 0.434294481903 ($F87B, $F01A), then $F1D4."""
    return ten_power(mul(x, LOG10E))


# --------------------------------------------- logarithm $F161..$F1CA, $F2EC

def log_engine(r, k0, logmode):
    """$F2EC..$F382 (EXPONENT_26..41). AR-Y = P = 1 ($F88F, so P has 11
    fraction digits), remainder R in AR-X. Thirteen steps j=0..12, k=k0+j:
    while R >= P: R -= P, count, P += P >> k (skipped when k >= limit).
    Then R*10, k+1. R is then discarded and the logarithm is summed from
    the last digit back ($F341..$F382): S += q*table[k], S >> 1 digit
    (truncating) between steps. Returns the window S; its scale is
    10^-(k0+12) per unit."""
    p = TEN11
    qs = []
    for j in range(13):
        k = k0 + j
        q = 0
        while r >= p:
            r -= p
            q += 1
            if mult_limit(k, logmode):
                p = (p + shr(p, k)) % TEN14
        qs.append(q)
        if j < 12:
            r = shl(r)
    s = 0
    for j in range(12, -1, -1):
        k = k0 + j
        t = TABLE[table_index(k, logmode)]
        s = (s + qs[j] * t) % TEN14
        if j > 0:
            s = shr(s)
    return s


def log_(x, natural):
    """$F161 LN (A=2) / $F165 LOG (A=0).
    0 is error, negative is error. x < 1: reciprocal first ($F1C2, a
    truncating divide) and negate at the end. Exponent E kept aside;
    mantissa m: m-1 by decrementing the leading digit, normalise
    ($F180..$F18B), k0 = -exponent of (m-1). log10 m from the engine, AR-X
    exponent = that exponent - 1 ($F196), normalise. Then E + log10 m
    (exact integer $DD2D, ADDIT $EFBA). LN: divide by 0.434294481903
    ($F87B, $F084)."""
    neg, e, m = x
    if m == 0 or neg:
        raise Err('domain')
    inv = False
    if e < 0:
        inv = True
        x = recip(x)
        neg, e, m = x
    big_e = e
    mm1 = normalize(False, 0, m - TEN11)
    k0 = -mm1[1] if mm1[2] else 0
    s = log_engine(mm1[2], k0, True)
    l10m = normalize(False, -k0 - 1, s)
    res = add(from_int(big_e), l10m)
    if inv and res[2]:
        res = (True, res[1], res[2])
    if natural:
        res = div(res, LOG10E)
    return res


def power(x, y):
    """$F89C ARX_POW_ARY: 10^(y * LOG x).
    Base 0: y = 0 or y < 0 is error ($F920), else 0. y = 0: 1 ($F8DA).
    Negative base: allowed for an integer y, sign from its parity
    ($F8E0..$F91F); modelled at value level only.
    Otherwise LOG x ($F165), times y ($F01A), 10^ ($F1D4).
    PC1211: 0^0 = 0 (B10) and a negative base is error 1 whatever the
    exponent (B07, B08); a zero base gives 0 whatever the exponent (B10,
    B11, B29: 0^-1 = 0)."""
    xn, xe, xm = x
    yn, ye, ym = y
    if PC1211 and xn and xm:
        raise Err('negative base')
    if xm == 0:
        if not PC1211 and (yn or ym == 0):
            raise Err('0^y')
        return ZERO
    if ym == 0:
        return ONE
    sign = False
    if xn:
        if ye < 0:
            raise Err('negative base, non-integer exponent')
        if ye < 11:                       # ye >= 11 counts as even ($F8EC)
            yv = int(str(ym)[:ye + 1])
            if from_int(yv) != (False, ye, ym):
                raise Err('negative base, non-integer exponent')
            sign = yv % 2 == 1
        x = (False, xe, xm)
    r = ten_power(mul(log_(x, False), y))
    if sign and r[2]:
        r = (True, r[1], r[2])
    return r


# ------------------------------------------------------------ square root

def sqr(x):
    """$F0E9 SQR_ROOT. Negative is error 27. Exponent halved (arithmetic
    shift right); odd exponent: mantissa shifted left one digit into byte 1.
    Digit-by-digit subtraction of odd numbers: AR-Y holds 2*root+1 with the
    marker 1 moving one digit right per root digit ($F109..$F14C), AR-X
    shifted left one digit per root digit; 12 root digits into AR-Z, no
    remainder rounding (exact truncated root), then normalise."""
    neg, e, m = x
    if neg:
        raise Err('negative')
    if m == 0:
        return ZERO
    r = m
    if e & 1:
        r = shl(r)
    e >>= 1
    odd = TEN11            # marker 1 at the units digit ($F104 ORI (ARY+2),$10)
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
        odd = odd - 10 ** p + 10 ** (p - 1)   # $F11C ADI $F1 / $F124..$F128
        r = shl(r)
    return normalize(False, e, z)


# ----------------------------------------------- circular (atan tables)

def rotate(r, k0):
    """$F233 entered from $F42C with AR-U bit 0 = 0: pseudo-division of the
    angle by atan(10^-k) (table 13+k, capped at 19 = 180/pi, so k >= 6 is
    linear), 13 digits; remainder discarded. Then rotation ($F283..$F2CE):
    X = 1 (AR-Y byte 1 = 01), Y' = 0 (AR-X, Y' = Y*10^k). From the last
    digit back to k0, per unit of q: Z = Y'; Y' += X; X -= Z >> 2k (byte
    shift by k bytes, $F805), the X update skipped for k >= 7. Between
    levels Y' >> 1 digit (truncating, $F2DC). Returns windows (X, Y')."""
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


def trig(x, fn, pc1211=None):
    """$F3A2 SIN, $F391 COS, $F39E TAN, degree mode (no conversion: the
    RAD/GRAD branch at $F85A multiplies by 57.29.. or 0.9 and rounds).
    |x| >= 1E10 is error. |x| >= 1: x mod 360 by aligned repeated
    subtraction of 360 ($F3D4..$F3F6; the mantissa is first shifted right
    one digit, so its 12th digit is lost), quadrant by subtracting 90
    ($F3F8), remainder r in [0,90); r >= 45 becomes 90-r with a flag
    ($F402..$F424). Then the rotation gives tan = Y/X (truncating divide,
    $F432..$F43C). TAN: reciprocal when the octant flag says so. SIN/COS:
    t/SQR(1+t*t) or 1/SQR(1+t*t) ($F444..$F46A). Sign from the quadrant.
    pc1211=True: the PC-1211 does not drop the 12th digit before the
    reduction (oracle D14: SIN (1000/3) = -0.448799180205, where this ROM
    gives -0.448799180252); same loop, one more digit of width.
    TODO(pc1211): is that wider reduction also what the PC-1211 does for
    exponents near 9 (the ROM errors at 1E10)?"""
    if pc1211 is None:
        pc1211 = PC1211
    neg, e, m = x
    if fn == 'cos':
        neg = False
    arv = 1 if fn == 'cos' else 0
    if m != 0 and e >= 0:
        if e >= 10:
            raise Err('range')
        sc = 10 if pc1211 else 1                 # one more digit kept
        ax = m if pc1211 else shr(m)             # $F3DA VMJ ($74): AR-X /10
        ay = 36 * sc * TEN11
        while True:
            while ax >= ay:
                ax -= ay
            e -= 1
            if e < 0:
                break
            ax = shl(ax) if not pc1211 else ax * 10
        q = 0
        while ax >= 9 * sc * TEN11:
            ax -= 9 * sc * TEN11
            q += 1
        if not pc1211:
            ax = shl(ax)
        q = (q + arv) & 0xFF
        arv = q | ((q << 4) & 0xFF)
        if ax >= 45 * TEN11:
            ax = 90 * TEN11 - ax
            arv = (arv + 1) & 0xFF
        th = normalize(False, 0, ax)
    else:
        th = (False, e, m) if m else ZERO
    te = th[1] if th[2] else 0
    k0 = 1 - te
    xw, yw = rotate(th[2], k0)
    yv = normalize(False, te - 1, yw)
    xv = normalize(False, 0, xw)
    t = div(yv, xv)
    t = (neg, t[1], t[2]) if t[2] else ZERO
    if fn == 'tan':
        if arv & 1:
            t = recip(t)
        flip = bool(arv & 0x10)
    else:
        c = sqr(add(mul(t, t), ONE))
        num = ONE if arv & 1 else (False, t[1], t[2])
        res = div(num, c)
        sgn = t[0]
        t = (sgn, res[1], res[2]) if res[2] else ZERO
        flip = bool(arv & 0x20)
    if flip and t[2]:
        t = (not t[0], t[1], t[2])
    return t


def atan_engine(t):
    """$F2EC entered from $F4ED with AR-U bit 0 = 0 (vectoring). X = 1
    (AR-Y, $F88F), Y' = t*10^k0 in AR-X, k0 = -exponent of t. Thirteen
    levels: while Y' >= X: Z = Y'; Y' -= X; X += Z >> 2k (byte shift,
    skipped for k >= 7); count. Y' * 10 between levels. Remainder
    discarded; angle summed from the atan table as in log_engine. AR-X
    exponent = exponent of t + 1 ($F4F7), normalise."""
    neg, e, m = t
    k0 = -e
    xw, yw = TEN11, m
    qs = []
    for j in range(13):
        k = k0 + j
        q = 0
        while yw >= xw:
            z = yw
            yw -= xw
            q += 1
            if mult_limit(k, False):
                xw = (xw + shr(z, 2 * k)) % TEN14
        qs.append(q)
        if j < 12:
            yw = shl(yw)
    s = 0
    for j in range(12, -1, -1):
        k = k0 + j
        s = (s + qs[j] * TABLE[table_index(k, False)]) % TEN14
        if j > 0:
            s = shr(s)
    return normalize(False, e + 1, s)


NINETY = (False, 1, 9 * TEN11)        # $FBEF
ONE80 = (False, 2, 18 * 10 ** 10)     # $FBF2


def arc(x, fn):
    """$F49A ASN, $F492 ACS, $F496 ATN (degree mode).
    ASN/ACS: c = SQR(1 - x*x) ($F4A9..$F4C0); t = |x|/c (ASN) or c/|x|
    (ACS); a zero divisor gives 90 ($F4F0). ATN: t = |x|. t >= 1: t = 1/t
    and the result is 90 - angle ($F4DD, $F4FE). Negative ACS argument:
    180 - angle ($F516)."""
    neg, e, m = x
    ax = (False, e, m) if m else ZERO
    comp = False
    if fn == 'atn':
        t = ax
    else:
        c = sqr(add(ONE, (True,) + mul(ax, ax)[1:] if m else ZERO))
        num, den = (c, ax) if fn == 'acs' else (ax, c)
        if den[2] == 0:
            t = None
        else:
            t = div(num, den)
    if t is None:
        res = NINETY
    elif t[2] == 0:
        res = ZERO
    else:
        if t[1] >= 0:
            t = recip(t)
            comp = True
        res = atan_engine(t)
        if comp:
            res = add(NINETY, (True, res[1], res[2]) if res[2] else ZERO)
    if neg and res[2]:
        res = (True, res[1], res[2])
    if neg and fn == 'acs':
        res = add(ONE80, res)
    return res


# ------------------------------------------- angle modes, DEG and DMS

GRAD_K = (False, -1, 9 * TEN11)       # 0.9 degrees per grad


def to_degrees(x, mode):
    """$F85A: RAD multiplies by 180/pi ($FC98), GRAD by 0.9, then $EF8A
    rounds. Section E readings (E02 to E06) do not separate rounding from
    truncation here, so the product is left truncated."""
    if mode == 'deg':
        return x
    return mul(x, R2D if mode == 'rad' else GRAD_K)


def from_degrees(x, mode):
    """Inverse functions: the angle in degrees divided by the same constant."""
    if mode == 'deg':
        return x
    return div(x, R2D if mode == 'rad' else GRAD_K)


def int_(x):
    neg, e, m = x
    if m == 0 or e >= 11:
        return x
    if e < 0:
        return (True, 0, TEN11) if neg else ZERO
    q = m // 10 ** (11 - e) * 10 ** (11 - e)
    if neg and q != m:
        q += 10 ** (11 - e)
    return normalize(neg, e, q)


def deg_(x):
    """$F531 DEG: dd.mmss -> d + (mm + ss.ss/60)/60. The last add goes
    through the add bug (E10: DEG 12.345678 = 12.5824388880)."""
    neg, e, m = x
    a = (False, e, m) if m else ZERO
    d = int_(a)
    f = mul(sub(a, d), F('100'))
    mm = int_(f)
    ss = mul(sub(f, mm), F('100'))
    r = add(d, div(add(mm, div(ss, F('60'))), F('60')))
    return (neg, r[1], r[2]) if (neg and r[2]) else r


def dms_(x):
    """$F564 DMS: d.ddd -> dd.mmss; the sign stays outside (E09)."""
    neg, e, m = x
    a = (False, e, m) if m else ZERO
    d = int_(a)
    f = mul(sub(a, d), F('60'))
    mm = int_(f)
    ss = mul(sub(f, mm), F('60'))
    r = add(d, div(add(mm, div(ss, F('100'))), F('100')))
    return (neg, r[1], r[2]) if (neg and r[2]) else r


# ------------------------------------------------------------ comparison

def display10(x):
    """The 12-digit value rounded to 10 digits, half away from zero."""
    neg, e, m = x
    if m == 0:
        return ZERO
    r = (m + 50) // 100
    if r >= 10 ** 10:
        r //= 10
        e += 1
    return (neg, e, r * 100)


def run(fn, *args):
    try:
        return fn(*[from_str(a) for a in args])
    except Err:
        return 'error'


F = from_str
# (label, thunk, machine reading, kind): kind '12' = decoded 12-digit value,
# 'disp' = 10-digit display only, 'err' = error.
READINGS = [
    ('EXP 1', lambda: run(exp_, '1'), '2.71828182844', '12'),
    ('EXP 0.5', lambda: run(exp_, '0.5'), '1.64872127066', '12'),
    ('EXP 10', lambda: run(exp_, '10'), '22026.4657945', '12'),
    ('EXP 0.001', lambda: run(exp_, '0.001'), '1.00100050016', '12'),
    ('EXP 2.30258509299', lambda: run(exp_, '2.30258509299'), '9.99999999984', '12'),
    ('EXP 230', lambda: run(exp_, '230'), '7.722018497E99', 'disp'),
    ('EXP 231', lambda: run(exp_, '231'), None, 'err'),
    ('LN 2', lambda: run(lambda x: log_(x, True), '2'), '0.693147180560', '12'),
    ('LN 10', lambda: run(lambda x: log_(x, True), '10'), '2.30258509299', '12'),
    ('LN 9.999999999', lambda: run(lambda x: log_(x, True), '9.999999999'), '2.30258509289', '12'),
    ('LN 1.5', lambda: run(lambda x: log_(x, True), '1.5'), '0.405465108106', '12'),
    ('LN 22026.4657945', lambda: run(lambda x: log_(x, True), '22026.4657945'), '9.99999999997', '12'),
    ('LN 1', lambda: run(lambda x: log_(x, True), '1'), '0', '12'),
    ('LN 1E-99', lambda: run(lambda x: log_(x, True), '1E-99'), '-227.9559242', 'disp'),
    ('LOG 2', lambda: run(lambda x: log_(x, False), '2'), '0.301029995664', '12'),
    ('LOG 1000', lambda: run(lambda x: log_(x, False), '1000'), '3', '12'),
    ('LOG 1E99', lambda: run(lambda x: log_(x, False), '1E99'), '99', '12'),
    ('2^0.5', lambda: run(power, '2', '0.5'), '1.41421356236', '12'),
    ('2^10', lambda: run(power, '2', '10'), '1023.99999999', '12'),
    ('1.1^100', lambda: run(power, '1.1', '100'), '13780.6123395', '12'),
    ('10^2.5', lambda: run(power, '10', '2.5'), '316.227766012', '12'),
    ('4^2', lambda: run(power, '4', '2'), '15.9999999994', '12'),
    ('0^0', lambda: run(power, '0', '0'), '0', '12'),
    ('0^-1', lambda: run(power, '0', '-1'), '0', '12'),
    ('10^99', lambda: run(power, '10', '99'), '1E99', '12'),
    ('10^100', lambda: run(power, '10', '100'), None, 'err'),
    ('(-2)^2', lambda: run(power, '-2', '2'), None, 'err'),
    ('SQR 2', lambda: run(sqr, '2'), '1.41421356237', '12'),
    ('SIN 30', lambda: run(lambda x: trig(x, 'sin'), '30'), '0.500000000001', '12'),
    ('SIN 1', lambda: run(lambda x: trig(x, 'sin'), '1'), '0.0174524064372', '12'),
    ('COS 1', lambda: run(lambda x: trig(x, 'cos'), '1'), '0.999847695160', '12'),
    ('COS 60', lambda: run(lambda x: trig(x, 'cos'), '60'), '0.500000000001', '12'),
    ('TAN 1', lambda: run(lambda x: trig(x, 'tan'), '1'), '0.0174550649281', '12'),
    ('TAN 45', lambda: run(lambda x: trig(x, 'tan'), '45'), '1', '12'),
    ('SIN 180', lambda: run(lambda x: trig(x, 'sin'), '180'), '0', '12'),
    ('COS 90', lambda: run(lambda x: trig(x, 'cos'), '90'), '0', '12'),
    ('ATN 1', lambda: run(lambda x: arc(x, 'atn'), '1'), '45', '12'),
    ('ATN 1E99', lambda: run(lambda x: arc(x, 'atn'), '1E99'), '90', '12'),
    ('ASN 0.5', lambda: run(lambda x: arc(x, 'asn'), '0.5'), '30.0000000004', '12'),
    ('ACS 0.5', lambda: run(lambda x: arc(x, 'acs'), '0.5'), '59.9999999996', '12'),
    ('ASN 1', lambda: run(lambda x: arc(x, 'asn'), '1'), '90', '12'),
    ('COS 420.69', lambda: run(lambda x: trig(x, 'cos'), '420.69'), '0.489534649097', '12'),
    ('TAN 89', lambda: run(lambda x: trig(x, 'tan'), '89'), '57.2899616311', '12'),
    ('SIN 0.001', lambda: run(lambda x: trig(x, 'sin'), '0.001'), '0.0000174532925190', '12'),
    ('ASN 0.999999999', lambda: run(lambda x: arc(x, 'asn'), '0.999999999'), '89.9974376550', '12'),
    ('SIN (1000/3)', lambda: trig(div(F('1000'), F('3')), 'sin'), '-0.448799180205', '12'),
    ('ATN 100', lambda: run(lambda x: arc(x, 'atn'), '100'), '89.4270613024', '12'),
    ('ACS 0.999999999', lambda: run(lambda x: arc(x, 'acs'), '0.999999999'), '0.00256234515718', '12'),
    ('ATN 22360.67975', lambda: run(lambda x: arc(x, 'atn'), '22360.67975'), '89.9974376550', '12'),
    ('3^16', lambda: run(power, '3', '16'), '43046720.9979', '12'),
    ('RAD SIN 1', lambda: trig(to_degrees(F('1'), 'rad'), 'sin'), '0.841470984813', '12'),
    ('RAD SIN PI', lambda: trig(to_degrees(F('3.14159265359'), 'rad'), 'sin'), '0', '12'),
    ('RAD ATN 1', lambda: from_degrees(arc(F('1'), 'atn'), 'rad'), '0.785398163397', '12'),
    ('GRAD SIN 50', lambda: trig(to_degrees(F('50'), 'grad'), 'sin'), '0.707106781188', '12'),
    ('GRAD ATN 0.5', lambda: from_degrees(arc(F('0.5'), 'atn'), 'grad'), '29.5167235300', '12'),
    ('DMS 12.345', lambda: run(dms_, '12.345'), '12.2042', '12'),
    ('DMS 0.999999999', lambda: run(dms_, '0.999999999'), '0.59599999964', '12'),
    ('DMS -1.5', lambda: run(dms_, '-1.5'), '-1.3', '12'),
    ('DEG 12.345678', lambda: run(deg_, '12.345678'), '12.5824388880', '12'),
    ('DEG 1.6', lambda: run(deg_, '1.6'), '2', '12'),
    ('SQR 1E99', lambda: run(sqr, '1E99'), '3.16227766016E49', '12'),
    ('INT -0.5', lambda: run(int_, '-0.5'), '-1', '12'),
    ('INT (2/3*3)', lambda: int_(mul(div(F('2'), F('3')), F('3'))), '1', '12'),
]


def main():
    global PC1211
    PC1211 = False
    n1500 = sum(compare(*r)[0] for r in READINGS)
    PC1211 = True
    print('%-20s %-22s %-22s %s' % ('input', 'PC-1211', 'model, PC1211=True', ''))
    n_ok = 0
    for r in READINGS:
        ok, ms, gs = compare(*r)
        n_ok += ok
        print('%-20s %-22s %-22s %s' % (r[0], ms, gs, 'ok' if ok else 'DIFF'))
    print('\n%d of %d readings match with PC1211=True (%d with the plain '
          'PC-1500 ROM)' % (n_ok, len(READINGS), n1500))


def compare(label, thunk, machine, kind):
    got = thunk()
    if kind == 'err':
        return got == 'error', 'error', got if got == 'error' else to_str(got)
    if got == 'error':
        return False, to_str(F(machine)), 'error'
    if kind == 'disp':
        t = to_str(F(machine))
        return (display10(got) == F(machine),
                t[:t.index('E') - 2] + t[t.index('E'):] + ' disp', to_str(got))
    return got == F(machine), to_str(F(machine)), to_str(got)

if __name__ == '__main__':
    main()
