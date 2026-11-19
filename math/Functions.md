# PC-1211 functions

The upper layer of the math library: `^`, √, SIN, COS, TAN, ASN, ACS, ATN,
LN, LOG, EXP, the angle modes, π, DEG and DMS. Built on Numbers.md, the
lower layer (representation, the four operations, display, USING,
comparison, INT, SGN, and the mantissa primitives of its section 11);
nothing in Numbers.md depends on this file. Derived from sections MB, MC
and MD of Oracle_Math.md. This file and Numbers.md are enough to write an
implementation; reference.py is such an implementation and reproduces
every reading.

## Summary: the PC-1500 algorithms, with three PC-1211 differences

The PC-1211 computes its functions with the algorithms of the PC-1500 ROM
(docs/pc-1500/PC-1500_ROM-A0x.lh5801.asm), digit for digit, on top of its
own arithmetic. Nothing below is tuned to the readings. It differs from
the PC-1500 in three places:

1. **The add bug** (Numbers.md section 5). The PC-1500 aligns by
   pure truncation ($EFBA, shifts $F777 and $F805). The PC-1211's
   functions go through the same buggy add as the `+` and `-` operators:
   ASN 0.999999999 ends with 90 - 0.00256234515718 and ATN 22360.67975
   with 90 - 0.00256234515748, and both read 89.9974376550, the bug's
   value (MC28, MC30; the angle itself, MC29, is right). ATN 100 (MC27,
   the angle ends in 3) does not trigger it. These readings showed that
   the digit that decides is the last one of the second operand. The rest
   of the rule, found later (both operands lose a digit; a smaller first
   operand loses one too), changes no function result: in every add
   below the first operand ends in 0, or is the one shifted across
   exponent 0. DEG adds the integer degrees as the second operand, so its
   fraction is shifted across exponent 0 and nothing is lost (MD10).
2. **Trig keeps the 12th digit of the angle.** The PC-1500 shifts the
   angle right one digit before reducing it mod 360 ($F3DA, VMJ ($74)),
   losing its 12th digit; the PC-1211 does not. SIN (1000/3) =
   -0.448799180205 (MC18), the PC-1500 gives ...252. The same loop one
   digit wider reproduces it and every other trig reading. Only a computed
   angle has a 12th digit: typed input keeps 10.
3. **The checks in front of `^`.** A zero base gives 0 whatever the
   exponent, `0^0` and `0^-1` included (MB03, MB16), and a negative base is
   error 1 even with an integer exponent (MB01, MB02). The PC-1500 errors on
   0^0 and 0^-1 ($F920) and accepts a negative base with an integer
   exponent ($F8E0).

## Notation

As in Numbers.md section 11: a number is (sign, e, m) with a 12-digit
mantissa m, value m x 10^(e-11); a window is a non-negative integer below
10^14 and all window arithmetic is modulo 10^14; `shr`, `shl`,
`normalize`, `from_int` are the primitives of that section. `add`, `sub`,
`mul`, `div`, `recip`, `neg`, `abs`, `int`, `compare` are the operations
of Numbers.md, add bug included: every `add` and `sub` below is the
public one. Integer literals below are windows; ONE = (+, 0, 10^11).
Loops written `for j = 0..12` include both ends.

## Constants

The table (AUX_CONST, $FBE9), 20 entries of 12 digits, used as windows:

| index | value | meaning |
|---|---|---|
| 0 | 301029995664 | log10(1+10^-k) x 10^k, k = 0 to 11 |
| 1 | 413926851582 | |
| 2 | 432137378264 | |
| 3 | 434077479319 | |
| 4 | 434272768627 | |
| 5 | 434292310445 | |
| 6 | 434294264756 | |
| 7 | 434294460189 | |
| 8 | 434294479732 | |
| 9 | 434294481686 | |
| 10 | 434294481882 | |
| 11 | 434294481901 | |
| 12 | 434294481903 | log10 e, the limit of the above |
| 13 | 450000000000 | atan(10^-k) in degrees x 10^(k-1), k = 0 to 5 |
| 14 | 571059313750 | |
| 15 | 572938697683 | |
| 16 | 572957604145 | |
| 17 | 572957793221 | |
| 18 | 572957795111 | |
| 19 | 572957795131 | 180/π x 10^-1, the limit of the above |

Level k of an engine reads `T(k) = TABLE[min(k, 12)]` for the logarithm
tables and `T(k) = TABLE[min(k + 13, 19)]` for the arctangent tables.
Its pseudo-multiplication step is done only while `k < 13` (logarithm) or
`k < 7` (arctangent), `live(k)` below; past that point the step would
shift everything out ($F28F to $F29E).

Numbers (mantissa digits, exponent):

| name | value | use |
|---|---|---|
| LOG10E | 0.434294481903 ($FC60) | EXP, LN |
| R2D | 57.2957795131 ($FC98) | RAD |
| GRAD | 0.9 | GRAD |
| π | 3.14159265359 (MD01, rounded) | the π key |
| 90, 180, 60, 100 | exact | ATN, ACS, DEG, DMS |

## Shared loops

```
pseudo_divide(r, k0, tables):         # $F233..$F282
    for j = 0..12:
        q[j] = 0
        while r >= T(k0+j): r -= T(k0+j); q[j] += 1
        if j < 12: r = shl(r)
    return q                          # the final remainder is discarded
```

## 10^x and EXP

```
ten_power(x = (s, e, m)):             # $F1D4
    if m == 0: e = 0
    if   e == 0: w = shl(m);            k0 = 0
    elif e <  0: w = m;                 k0 = -e - 1
    elif e == 1: w = m * 100;           k0 = 0
    else: return 0 if s negative, else error 1
    ip = w div 10^12                  # integer part, 0 to 99
    q  = pseudo_divide(w mod 10^12, k0, log)
    p  = 10^12
    for j = 12 down to 0:
        repeat q[j] times: if live(k0+j): p = p + shr(p, k0+j)
    r = normalize(+, ip, shr(p, 1))
    return recip(r) if s negative else r

EXP x = ten_power(mul(x, LOG10E))     # $F1CB; the product truncates (MC45)
```

## LOG, LN and `^`

```
log_engine(r, k0, tables):            # $F2EC..$F382
    p = 10^11
    for j = 0..12:
        q[j] = 0
        while r >= p:
            r -= p; q[j] += 1
            if live(k0+j): p = p + shr(p, k0+j)
        if j < 12: r = shl(r)
    s = 0
    for j = 12 down to 0:
        s = s + q[j] * T(k0+j)
        if j > 0: s = shr(s, 1)
    return s

LOG x:                                # $F165
    zero or negative: error 1
    inv = (e < 0);  if inv: x = recip(x)      # now x = (+, e, m), e >= 0
    f  = normalize(+, 0, m - 10^11)           # m - 1
    k0 = -exponent(f) if f != 0 else 0
    l  = normalize(+, -k0 - 1, log_engine(mantissa(f), k0, log))
    r  = add(from_int(e), l)                  # exponent added exactly
    return neg(r) if inv else r

LN x = div(LOG x, LOG10E)             # $F161
```

LOG 1E99 is exactly 99 because the exponent is added as an integer, which
also rules out LOG computed as LN / LN 10. x < 1 goes through 1/x.

```
x ^ y:                                # $F89C, after the PC-1211 checks
    x == 0: 0                         # MB03, MB04, MB16
    x <  0: error 1                   # MB01, MB02
    y == 0: 1
    return ten_power(mul(LOG x, y))
```

## Square root

```
√x:                                   # $F0E9
    negative: error 1 (MD12);  zero: 0
    r = shl(m) if e odd else m;  e = e >> 1     # arithmetic shift: floor(e/2)
    odd = 10^11;  z = 0
    for p = 11 down to 0:
        d = 0
        while r >= odd: r -= odd; odd += 2 * 10^p; d += 1
        z += d * 10^p
        if p == 0: stop
        odd = odd - 10^p + 10^(p-1)
        r = shl(r)
    return normalize(+, e, z)         # the exact root, truncated
```

## SIN, COS, TAN

The angle is in degrees (see angle modes below).

```
rotate(r, k0):                        # $F233 on the arctangent tables
    q = pseudo_divide(r, k0, atan)
    X = 10^12;  Y = 0
    for j = 12 down to 0:
        repeat q[j] times:
            Z = Y;  Y = Y + X
            if live(k0+j): X = X - shr(Z, 2*(k0+j))
        if j > 0: Y = shr(Y, 1)
    return X, Y

trig(x = (s, e, m), fn):              # $F3A2 SIN, $F391 COS, $F39E TAN
    if fn == COS: s = +
    oct = 1 if fn == COS else 0
    if m != 0 and e >= 0:
        e >= 10: error 1
        a = m                         # x mod 360, all 12 digits kept;
        loop:                         # a is a plain integer here, not a
                                      # window: a * 10 reaches 15 digits
            while a >= 360*10^11: a -= 360*10^11
            e -= 1;  if e < 0: exit loop
            a = a * 10
        q = 0
        while a >= 90*10^11: a -= 90*10^11; q += 1
        q   = (q + oct) AND FFh
        oct = (q OR (q << 4)) AND FFh     # bitwise, one byte
        if a >= 45*10^11: a = 90*10^11 - a; oct = (oct + 1) AND FFh
        th = normalize(+, 0, a)
    else:
        th = |x|                      # below 1 degree: no reduction
    te = exponent(th) if th != 0 else 0
    X, Y = rotate(mantissa(th), 1 - te)
    t = div(normalize(+, te - 1, Y), normalize(+, 0, X))   # tan th
    t takes the sign s (a zero t stays 0, unsigned)
    TAN: if oct bit 0: t = recip(t)          # TAN 90: divide by 0, error 1
         flip = oct bit 4
    SIN, COS:
         c = √(add(mul(t, t), ONE))
         r = div(ONE if oct bit 0 else abs(t), c)
         t = r with the sign of t
         flip = oct bit 5
    return neg(t) if flip else t
```

## ATN, ASN, ACS

```
atan_engine(t = (+, e, m)):           # $F2EC on the arctangent tables
    k0 = -e;  X = 10^11;  Y = m
    for j = 0..12:
        q[j] = 0
        while Y >= X:
            Z = Y;  Y -= X;  q[j] += 1
            if live(k0+j): X = X + shr(Z, 2*(k0+j))
        if j < 12: Y = shl(Y)
    s = 0
    for j = 12 down to 0:
        s = s + q[j] * T(k0+j)
        if j > 0: s = shr(s, 1)
    return normalize(+, e + 1, s)

arc(x, fn):                           # $F49A ASN, $F492 ACS, $F496 ATN
    a = abs(x)
    ATN: t = a
    ASN, ACS:
        compare(a, ONE) > 0: error 1
        c = √(sub(ONE, mul(a, a)))
        ASN: t = div(a, c);  ACS: t = div(c, a)
        divisor zero: result 90
    t == 0: result 0
    exponent(t) >= 0: result = sub(90, atan_engine(recip(t)))   # MC27, MC28, MC30
    else:             result = atan_engine(t)
    if x negative:
        result = neg(result)
        if ACS: result = add(180, result)
```

## Angle modes

* DEGREE (the power-on mode, MC05 to MC07): angles go through unchanged.
* SIN, COS, TAN: RADIAN multiplies the angle by R2D, GRAD by 0.9
  (`mul`, $F85A) before `trig`. ASN, ACS, ATN: the result of `arc` is
  divided by the same constant (`div`). The ROM has a rounding step after
  the multiply ($EF8A) that no reading has separated from truncation; the
  reference implementation truncates (MD02 to MD06).

## DEG and DMS

Built from the operations of Numbers.md; the sign stays outside
(MD09), the integer part is added last as the second operand (MD10).

```
DEG x:                                # $F531, dd.mmss to degrees
    a = abs(x);  d = int(a)
    f  = mul(sub(a, d), 100);  mm = int(f)
    ss = mul(sub(f, mm), 100)
    r  = add(div(add(mm, div(ss, 60)), 60), d)
    return neg(r) if x negative else r

DMS x:                                # $F564, degrees to dd.mmss
    same with 60 and 100 exchanged:
    f  = mul(sub(a, d), 60);  mm = int(f)
    ss = mul(sub(f, mm), 60)
    r  = add(div(add(mm, div(ss, 100)), 100), d)
```

DEG 1.6 = 2: 60 minutes are accepted (MD11).

## Accuracy

Every multiply, divide, shift and add above truncates, so the results lean
low: all the powers are below the true value (MB05 to MB15). The readings
below are 12-digit values read with the guard method of Oracle_Math.md.

## Power and square root (section MB, MC49)

* `^` is right-associative: `2^3^2` = `512.` (basic corpus BA01).
* `0^0` = `0.`, `0^2` = `0.` and `0^-1` = `0.` (MB03, MB04, MB16). A
  negative base is error 1 whatever the exponent (MB01, MB02).
* Range: `10^-99` = `1.E-99`, `10^99` = `1.E 99`, `10^100` is error 1
  (MB08 to MB10), as for the four operations. `1/0` is error 1 (MB13).
* `√` is a separate routine from `^0.5`, and exact:

  | test | input | machine (12 digits) | true | error |
  |---|---|---|---|---|
  | MB06 | √2 | 1.41421356237 | 1.414213562373095 | truncated, exact |
  | MB07 | √2*√2 | 1.99999999999 | | product truncated (section MA rule) |

* Powers, 12 digits. Every one is low, never high, as 10^x makes them:

  | test | input | machine (12 digits) | true | error (units of the 12th digit) |
  |---|---|---|---|---|
  | MB05 | 2^0.5 | 1.41421356236 | 1.414213562373 | -1.3 |
  | MB11 | 2^10 | 1023.99999999 | 1024 | -1 |
  | MB12 | 1.1^100 | 13780.6123395 | 13780.61233982 | -3.2 |
  | MB14 | 10^2.5 | 316.227766012 | 316.2277660168 | -4.8 |
  | MB15 | 4^2 | 15.9999999994 | 16 | -6 |
  | MC49 | 3^16 | 43046720.9979 | 43046721 | -21 |

* MB15 explains basic BA02: `3^4^2` is 3^15.9999999994, which is
  43046721 x (1 - 6.6E-10) = 43046720.9716, shown `43046720.97`.

## SIN, COS, TAN in degrees (MC05 to MC21)

Power-on angle mode is DEG; the DEGREE statement displays nothing and
returns to the prompt (MC05 to MC07).

| test | input | machine (12 digits) | true | note |
|---|---|---|---|---|
| MC08 | SIN 30 | 0.500000000001 | 0.5 | one unit high |
| MC09 | SIN 1 | 0.0174524064372 | 0.01745240643728 | true value truncated |
| MC10 | COS 60 | 0.500000000001 | 0.5 | same as SIN 30 |
| MC11 | COS 1 | 0.999847695160 | 0.9998476951564 | 4 units high |
| MC12 | TAN 45 | 1.00000000000 | 1 | exact |
| MC13 | TAN 1 | 0.0174550649281 | 0.01745506492822 | true value truncated |
| MC14 | TAN 90 | error 1 | | |
| MC15 | SIN 180 | 0 | 0 | exact zero at a quadrant point |
| MC16 | COS 90 | 0 | 0 | |
| MC17 | SIN 720000001 | 1.745240644E-02 (display) | | reduction exact for a 9-digit angle |
| MC18 | SIN (1000/3) | -0.448799180205 | -0.4487991802005 | 12th digit of the angle kept |
| MC19 | COS 420.69 | 0.489534649097 | 0.4895346490954 | |
| MC20 | TAN 89 | 57.2899616311 | 57.28996163076 | |
| MC21 | SIN 0.001 | 1.74532925190E-05 | 1.745329251906E-05 | small-angle start of the loop |

The reference implementation reproduces all of them, the small errors of SIN 30 and COS 1
included.

## ASN, ACS, ATN (MC22 to MC30)

| test | input | machine (12 digits) | true | note |
|---|---|---|---|---|
| MC22 | ASN 0.5 | 30.0000000004 | 30 | 4 units high, from √ and the division |
| MC23 | ACS 0.5 | 59.9999999996 | 60 | exactly 90 - ASN 0.5 |
| MC24 | ATN 1 | 45.0000000000 | 45 | first table entry |
| MC25 | ASN 1 | 90.0000000000 | 90 | zero divisor gives 90 |
| MC26 | ATN 1E99 | 90.0000000000 | 90 | |
| MC27 | ATN 100 | 89.4270613024 | 89.42706130231 | 90 - angle, add bug not triggered |
| MC28 | ASN 0.999999999 | 89.9974376550 | 89.99743765484 | 90 - angle, add bug triggered |
| MC29 | ACS 0.999999999 | 0.00256234515718 | 0.002562345156515 | the angle of MC28 itself |
| MC30 | ATN 22360.67975 | 89.9974376550 | 89.99743765484 | same angle through ATN |

## LN, LOG, EXP (MC31 to MC48)

| test | input | machine (12 digits) | true | error |
|---|---|---|---|---|
| MC31 | LN 2 | 0.693147180560 | 0.69314718055995 | +0.05 |
| MC32 | LN 10 | 2.30258509299 | 2.30258509299405 | -0.4 |
| MC33 | LN 1.5 | 0.405465108106 | 0.40546510810816 | -2.2 |
| MC34 | LN 9.999999999 | 2.30258509289 | 2.30258509289405 | -0.4 |
| MC37 | LN 1E-99 | -227.9559242 (display) | -227.955924206 | |
| MC38 | LOG 2 | 0.301029995664 | 0.30102999566398 | +0.02 |
| MC39 | LOG 1000 | 3.00000000000 | 3 | exact |
| MC40 | LOG 1E99 | 99.0000000000 | 99 | exact |
| MC41 | EXP 1 | 2.71828182844 | 2.71828182845905 | -1.9 |
| MC42 | EXP 0.5 | 1.64872127066 | 1.64872127070013 | -4.0 |
| MC43 | EXP 10 | 22026.4657945 | 22026.4657948067 | -3.1 |
| MC44 | EXP 0.001 | 1.00100050016 | 1.00100050016671 | -0.7 |
| MC45 | EXP 230 | 7.722018497E 99 (display) | 7.7220184999838E 99 | about -390 |
| MC47 | EXP LN 10 | 9.99999999984 | 10 | -1.6 |
| MC48 | LN EXP 10 | 9.99999999997 | 10 | -0.3 |

Also: `LN 1` = `0.` (MC35), `LN 0` is error 1 (MC36), `EXP 231` is error 1
(MC46).

EXP 230 is the clearest: 230 x 0.434294481903 =
99.8877308376|9, cut after 10 decimals because of the two integer digits,
-3.8E-10 relative. LOG 1E99 is exact because the exponent is added as an
integer, which also rules out LOG computed as LN / LN 10.

## Angle modes, π, DMS and DEG, √ (MD01 to MD13)

| test | input | machine (12 digits) | true | note |
|---|---|---|---|---|
| MD01 | π | 3.14159265359 | 3.14159265358979 | rounded, as the PC-1500 |
| MD02 | SIN 1 (RAD) | 0.841470984813 | 0.8414709848079 | 5 units high, from the degree engine |
| MD03 | SIN π (RAD) | 0 | | π x 180/pi gives exactly 180 |
| MD04 | ATN 1 (RAD) | 0.785398163397 | 0.78539816339745 | 45 / 57.2957795131 |
| MD05 | SIN 50 (GRAD) | 0.707106781188 | 0.70710678118655 | same as SIN 45 in DEG |
| MD06 | ATN 0.5 (GRAD) | 29.5167235300 | 29.51672353001 | |
| MD07 | DMS 12.345 | 12.2042 | 12.2042 | exact |
| MD08 | DMS 0.999999999 | 0.59599999964 | 0.59599999964 | exact |
| MD09 | DMS -1.5 | -1.3 | | sign kept outside |
| MD10 | DEG 12.345678 | 12.5824388888 | 12.58243888889 | fraction + 12: no add bug |
| MD11 | DEG 1.6 | 2 | | 60 minutes accepted |
| MD12 | √-1 | error 1 | | |
| MD13 | √1E99 | 3.16227766016E 49 | 3.162277660168E 49 | odd exponent, truncated |

## Lineage

The PC-1500 ROM is dumped and disassembled; the PC-1211's is not (it sits
inside a custom microcontroller). The PC-1500's constant table contains
0.434294481903, the truncated log10 e that EXP 230 forced on the PC-1211,
which first pointed to shared code. A plain emulation of the PC-1500
routines (pc1500_model.py, in git history up to commit caf00cc) then
matched every function reading except those of the three differences
above. The EL-5100 (1979, algebraic entry, 10 digits) is another possible
relative, not examined.
