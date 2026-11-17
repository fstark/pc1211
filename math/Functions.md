# PC-1211 functions

The mathematical functions of the PC-1211: `^`, √, SIN, COS, TAN, ASN,
ACS, ATN, LN, LOG, EXP, the angle modes, π, DEG, DMS, INT, SGN. Derived
from sections MB, C and D of Oracle_Math.md; numbers, arithmetic, display,
USING and conversions are in Numeric_Model.md. Facts carry the test that
established them. pc1211_model.py implements everything here and
reproduces every reading.

## Summary: the PC-1500 algorithms, with three PC-1211 differences

The PC-1211 computes its functions with the algorithms of the PC-1500 ROM
(docs/pc-1500/PC-1500_ROM-A0x.lh5801.asm), digit for digit, on top of its
own arithmetic. The model's function routines are those of the ROM,
addresses in their docstrings, with nothing tuned to the readings. It
differs from the PC-1500 in three places:

1. **The add bug** (Numeric_Model.md section 5). The PC-1500 aligns by
   pure truncation ($EFBA, shifts $F777 and $F805). The PC-1211's
   functions go through the same buggy add as the `+` and `-` operators:
   ATN 22360.67975 and ASN 0.999999999 both end with 90 -
   0.00256234515718 and read 89.9974376550, the bug's value (MC30, MC28;
   the angle itself, MC29, is right). ATN 100 (MC27, first digit shifted out
   3) does not trigger it. These readings refined the bug's trigger to
   "the first digit shifted out is 8 or 9". DEG adds the integer degrees
   as the second operand, so its fraction is the shifted one and the bug
   cannot fire (MD10).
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

The algorithms (details in the model's docstrings):

* All engines share one table (AUX_CONST, $FBE9): log10(1+10^-k) x 10^k
  for k = 0 to 11, then log10 e = 0.434294481903; atan(10^-k) in degrees
  x 10^k for k = 0 to 5 (the first is 45), then 180/pi. Pseudo-division
  (count subtractions of the table entry, shift x10), 13 steps, final
  remainder discarded; then pseudo-multiplication with truncating shifts.
* 10^x ($F1D4): integer part to the exponent, fraction through the engine.
  EXP x = 10^(x x 0.434294481903), the product truncated (EXP 230, MC45).
* LOG x = e + log10 m for x = m x 10^e; **LN = LOG / 0.434294481903**
  (truncating divide). x < 1 goes through 1/x.
* `^` = 10^(y x LOG x), every step truncating.
* √: digit-by-digit subtraction of odd numbers, the exact root truncated.
* SIN, COS, TAN in degrees: x mod 360 by repeated subtraction, quadrant,
  r >= 45 becomes 90 - r; the atan table drives a rotation giving
  tan = Y/X; SIN and COS are t/√(1+t²) and 1/√(1+t²).
* ATN by vectoring on the same table, 90 - angle for arguments >= 1;
  ASN x = ATN(x/√(1-x²)), ACS uses the inverse ratio, so ACS = 90 - ASN
  falls out (MC22, MC23).
* Multiply and divide are exact truncation on both machines; only add
  differs.
* RAD and GRAD: the angle is multiplied by 180/pi = 57.2957795131 or by
  0.9 before the degree engine, the inverse functions divide their result
  by the same constant (MD02 to MD06). The ROM has a rounding step after the
  multiply ($EF8A) that no reading has separated from truncation.
* DEG and DMS are built from the four operations, the integer part added
  last as the second operand (MD07 to MD11).
* INT is a floor on all 12 digits (MD14, MD15).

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

The model reproduces all of them, the small errors of SIN 30 and COS 1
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

## Angle modes, π, DMS and DEG, √, INT, SGN (MD01 to MD16)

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
| MD14 | INT -0.5 | -1 | | floor |
| MD15 | INT (2/3*3) | 1 | | sees all 12 digits |
| MD16 | SGN 0, SGN -1E-99 | 0, -1 | | |

## Lineage

The PC-1500 ROM is dumped and disassembled; the PC-1211's is not (it sits
inside a custom microcontroller). The PC-1500's constant table contains
0.434294481903, the truncated log10 e that EXP 230 forced on the PC-1211,
which first pointed to shared code. A plain emulation of the PC-1500
routines (pc1500_model.py, in git history up to commit caf00cc) then
matched every function reading except those of the three differences
above. The EL-5100 (1979, algebraic entry, 10 digits) is
another possible relative, not examined.
