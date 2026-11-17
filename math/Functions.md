# PC-1211 functions

What the readings of Oracle_Math.md sections B, D, E and F say about the
mathematical functions, USING, comparison and number to integer, and the
model that reproduces the functions.
Facts carry the test that established them.

## Summary: the PC-1500 algorithms, with three PC-1211 differences

math/pc1500_model.py emulates, digit for digit, the function routines of
the PC-1500 ROM (docs/pc-1500/PC-1500_ROM-A0x.lh5801.asm, addresses in its
comments). Nothing in it is tuned to the readings. Of 62 readings it
reproduces 56 with the plain ROM, and 60 with the PC-1211 differences
switched on (`PC1211 = True`): all of them. So the PC-1211 runs the PC-1500's function
algorithms (or their common ancestor), and the plan is to port them onto
the PC-1211's own arithmetic.

The PC-1211 differs in:

1. **The add bug** (Numeric_Model.md section 5). The PC-1500 aligns by
   pure truncation ($EFBA, shifts $F777 and $F805). The PC-1211's
   functions go through the same buggy add as the `+` and `-` operators:
   ATN 22360.67975 and ASN 0.999999999 both end with 90 -
   0.00256234515718 and read 89.9974376550, the bug's value (D26, D24;
   the angle itself, D25, matches the model), and so does DEG 12.345678
   (E10). ATN 100 (D23, dropped `83`) does not trigger it. Together these refined the bug's trigger to "the
   first digit shifted out is 8 or 9". One add serves both layers.
2. **Trig keeps the 12th digit of the angle.** The PC-1500 shifts the
   angle right one digit before reducing it mod 360 ($F3DA, VMJ ($74)),
   losing its 12th digit; the PC-1211 does not. SIN (1000/3) =
   -0.448799180205 (D14), the PC-1500 gives ...252. The same loop one
   digit wider reproduces it and every other trig reading. Only a computed
   angle has a 12th digit: typed input keeps 10.
3. **The checks in front of `^`.** A zero base gives 0, even `0^0` and
   `0^-1` (B10, B29), and a negative base is
   error 1 even with an integer exponent (B07, B08). The PC-1500 rejects
   0^0 ($F920) and accepts a negative base with an integer exponent
   ($F8E0), and errors on 0^-1.

The algorithms (details in the model's docstrings):

* All engines share one table (AUX_CONST, $FBE9): log10(1+10^-k) x 10^k
  for k = 0 to 11, then log10 e = 0.434294481903; atan(10^-k) in degrees
  x 10^k for k = 0 to 5 (the first is 45), then 180/pi. Pseudo-division
  (count subtractions of the table entry, shift x10), 13 steps, final
  remainder discarded; then pseudo-multiplication with truncating shifts.
* 10^x ($F1D4): integer part to the exponent, fraction through the engine.
  EXP x = 10^(x x 0.434294481903), the product truncated (EXP 230, D41).
* LOG x = e + log10 m for x = m x 10^e; **LN = LOG / 0.434294481903**
  (truncating divide). x < 1 goes through 1/x.
* `^` = 10^(y x LOG x), every step truncating.
* √: digit-by-digit subtraction of odd numbers, the exact root truncated.
* SIN, COS, TAN in degrees: x mod 360 by repeated subtraction, quadrant,
  r >= 45 becomes 90 - r; the atan table drives a rotation giving
  tan = Y/X; SIN and COS are t/√(1+t²) and 1/√(1+t²).
* ATN by vectoring on the same table, 90 - angle for arguments >= 1;
  ASN x = ATN(x/√(1-x²)), ACS uses the inverse ratio, so ACS = 90 - ASN
  falls out (D18, D19).
* Multiply and divide are exact truncation on both machines; only add
  differs.
* RAD and GRAD: the angle is multiplied by 180/pi = 57.2957795131 or by
  0.9 before the degree engine, the inverse functions divide their result
  by the same constant (section E). The ROM has a rounding step after the
  multiply ($EF8A) that no reading has separated from truncation.
* DEG and DMS are built from the four operations (E07 to E11).

## Power and square root (section B, D45)

* `^` is right-associative: `2^3^2` = `512.` (basic corpus B01).
* `0^0` = `0.`, `0^2` = `0.` and `0^-1` = `0.` (B10, B11, B29). A negative base is error 1
  whatever the exponent (B07, B08).
* Range: `10^-99` = `1.E-99`, `10^99` = `1.E 99`, `10^100` is error 1
  (B17 to B19), as for the four operations. `1/0` is error 1 (B23).
* `√` is a separate routine from `^0.5`, and exact:

  | test | input | machine (12 digits) | true | error |
  |---|---|---|---|---|
  | B14 | √2 | 1.41421356237 | 1.414213562373095 | truncated, exact |
  | B15 | √2*√2 | 1.99999999999 | | product truncated (section A rule) |

* Powers, 12 digits. Every one is low, never high, as 10^x makes them:

  | test | input | machine (12 digits) | true | error (units of the 12th digit) |
  |---|---|---|---|---|
  | B12 | 2^0.5 | 1.41421356236 | 1.414213562373 | -1.3 |
  | B20 | 2^10 | 1023.99999999 | 1024 | -1 |
  | B21 | 1.1^100 | 13780.6123395 | 13780.61233982 | -3.2 |
  | B27 | 10^2.5 | 316.227766012 | 316.2277660168 | -4.8 |
  | B28 | 4^2 | 15.9999999994 | 16 | -6 |
  | D45 | 3^16 | 43046720.9979 | 43046721 | -21 |

* B28 explains basic B02: `3^4^2` is 3^15.9999999994, which is
  43046721 x (1 - 6.6E-10) = 43046720.9716, shown `43046720.97`.

## SIN, COS, TAN in degrees (D01 to D17)

Power-on angle mode is DEG; the DEGREE statement displays nothing and
returns to the prompt (D01 to D03).

| test | input | machine (12 digits) | true | note |
|---|---|---|---|---|
| D04 | SIN 30 | 0.500000000001 | 0.5 | one unit high |
| D05 | SIN 1 | 0.0174524064372 | 0.01745240643728 | true value truncated |
| D06 | COS 60 | 0.500000000001 | 0.5 | same as SIN 30 |
| D07 | COS 1 | 0.999847695160 | 0.9998476951564 | 4 units high |
| D08 | TAN 45 | 1.00000000000 | 1 | exact |
| D09 | TAN 1 | 0.0174550649281 | 0.01745506492822 | true value truncated |
| D10 | TAN 90 | error 1 | | |
| D11 | SIN 180 | 0 | 0 | exact zero at a quadrant point |
| D12 | COS 90 | 0 | 0 | |
| D13 | SIN 720000001 | 1.745240644E-02 (display) | | reduction exact for a 9-digit angle |
| D14 | SIN (1000/3) | -0.448799180205 | -0.4487991802005 | 12th digit of the angle kept |
| D15 | COS 420.69 | 0.489534649097 | 0.4895346490954 | |
| D16 | TAN 89 | 57.2899616311 | 57.28996163076 | |
| D17 | SIN 0.001 | 1.74532925190E-05 | 1.745329251906E-05 | small-angle start of the loop |

All match the model (D14 with the PC-1211 difference), the small errors
of SIN 30 and COS 1 included.

## ASN, ACS, ATN (D18 to D26)

| test | input | machine (12 digits) | true | note |
|---|---|---|---|---|
| D18 | ASN 0.5 | 30.0000000004 | 30 | 4 units high, from √ and the division |
| D19 | ACS 0.5 | 59.9999999996 | 60 | exactly 90 - ASN 0.5 |
| D20 | ATN 1 | 45.0000000000 | 45 | first table entry |
| D21 | ASN 1 | 90.0000000000 | 90 | zero divisor gives 90 |
| D22 | ATN 1E99 | 90.0000000000 | 90 | |
| D23 | ATN 100 | 89.4270613024 | 89.42706130231 | 90 - angle, add bug not triggered |
| D24 | ASN 0.999999999 | 89.9974376550 | 89.99743765484 | 90 - angle, add bug triggered |
| D25 | ACS 0.999999999 | 0.00256234515718 | 0.002562345156515 | the angle of D24 itself |
| D26 | ATN 22360.67975 | 89.9974376550 | 89.99743765484 | same angle through ATN |

## LN, LOG, EXP (D27 to D44)

| test | input | machine (12 digits) | true | error |
|---|---|---|---|---|
| D27 | LN 2 | 0.693147180560 | 0.69314718055995 | +0.05 |
| D28 | LN 10 | 2.30258509299 | 2.30258509299405 | -0.4 |
| D29 | LN 1.5 | 0.405465108106 | 0.40546510810816 | -2.2 |
| D30 | LN 9.999999999 | 2.30258509289 | 2.30258509289405 | -0.4 |
| D33 | LN 1E-99 | -227.9559242 (display) | -227.955924206 | |
| D34 | LOG 2 | 0.301029995664 | 0.30102999566398 | +0.02 |
| D35 | LOG 1000 | 3.00000000000 | 3 | exact |
| D36 | LOG 1E99 | 99.0000000000 | 99 | exact |
| D37 | EXP 1 | 2.71828182844 | 2.71828182845905 | -1.9 |
| D38 | EXP 0.5 | 1.64872127066 | 1.64872127070013 | -4.0 |
| D39 | EXP 10 | 22026.4657945 | 22026.4657948067 | -3.1 |
| D40 | EXP 0.001 | 1.00100050016 | 1.00100050016671 | -0.7 |
| D41 | EXP 230 | 7.722018497E 99 (display) | 7.7220184999838E 99 | about -390 |
| D43 | EXP LN 10 | 9.99999999984 | 10 | -1.6 |
| D44 | LN EXP 10 | 9.99999999997 | 10 | -0.3 |

Also: `LN 1` = `0.` (D31), `LN 0` is error 1 (D32), `EXP 231` is error 1
(D42).

All match the model. EXP 230 is the clearest: 230 x 0.434294481903 =
99.8877308376|9, cut after 10 decimals because of the two integer digits,
-3.8E-10 relative. LOG 1E99 is exact because the exponent is added as an
integer, which also rules out LOG computed as LN / LN 10. Generic
pseudo-multiplication fits failed earlier because the ROM's 13-step loop,
its log10 e cap and its discarded remainder are specific.

## Angle modes, π, DMS and DEG, √, INT, SGN (E01 to E16)

| test | input | machine (12 digits) | true | note |
|---|---|---|---|---|
| E01 | π | 3.14159265359 | 3.14159265358979 | rounded, as the PC-1500 |
| E02 | SIN 1 (RAD) | 0.841470984813 | 0.8414709848079 | 5 units high, from the degree engine |
| E03 | SIN π (RAD) | 0 | | π x 180/pi gives exactly 180 |
| E04 | ATN 1 (RAD) | 0.785398163397 | 0.78539816339745 | 45 / 57.2957795131 |
| E05 | SIN 50 (GRAD) | 0.707106781188 | 0.70710678118655 | same as SIN 45 in DEG |
| E06 | ATN 0.5 (GRAD) | 29.5167235300 | 29.51672353001 | |
| E07 | DMS 12.345 | 12.2042 | 12.2042 | exact |
| E08 | DMS 0.999999999 | 0.59599999964 | 0.59599999964 | exact |
| E09 | DMS -1.5 | -1.3 | | sign kept outside |
| E10 | DEG 12.345678 | 12.5824388880 | 12.58243888889 | 12 + 0.582438888888 hits the add bug |
| E11 | DEG 1.6 | 2 | | 60 minutes accepted |
| E12 | √-1 | error 1 | | |
| E13 | √1E99 | 3.16227766016E 49 | 3.162277660168E 49 | odd exponent, truncated |
| E14 | INT -0.5 | -1 | | floor |
| E15 | INT (2/3*3) | 1 | | sees all 12 digits |
| E16 | SGN 0, SGN -1E-99 | 0, -1 | | |

## USING, comparison, number to integer (F01 to F08)

What basic hands to math beyond the functions. Not in the model yet.

* **USING formats the value rounded to 10 digits, then truncates** to the
  format, fixed and floating alike: 2/3*3 gives `2.00` and `2.00E 00`
  (F01, F03), 1.236 gives `1.23` and `1.23E 00`, the manual's 123.4567891
  under `#######.###` gives `123.456` (F07).
* **Fixed format: the first `#` is always kept for the sign**, so `##.##`
  holds one integer digit: 1.5 and -1.5 fit, 10, 99.991 and -12.5 are
  error 6 (F02, F08). The output is right-justified. 0.004 shows `0.00`.
* **Floating format** `#.##^`: the sign does not take a `#`, -1E-99 shows
  `-1.00E-99`; 9.999E99 shows `9.99E 99` (truncated, no overflow) (F03).
* **Comparison uses all 12 digits**: `2/3*3<2` is true, `2/3*3=2` false
  (F04).
* **Number to integer rounds to 10 digits, then truncates**, as storing in
  a memory does: A(2/3*3) is B, A(1.5) is A, A(2.9) is B (F05);
  `GOTO 2/3*3*5` goes to line 10 (F06). A(0) and A(-1) are error 4.
* **A FOR limit is stored with 10 digits**: `FOR I=1 TO 2/3*3` runs I = 1
  and 2 (F04).

## How to read the corpus entries

Each function point in Oracle_Math.md has a display reading (10 digits,
rounded) and a guard reading `(X*1E8-INT(X*1E8))*1000`. The guard reading
is the fractional part of X*1E8 times 1000, so its digits are the digits of
X beyond the 8th decimal place. For a result in [0.01, 0.1) that is digits
8 to 12; in [1, 10) it is digits 10 to 12 (two decimals, so a reading of
`0.1` means `...0001`). A result outside 0.001 to 100 is first divided by
a power of ten (exact). Combine with the display to get the 12 digits; the
overlapping digits must agree.

## Lineage

The PC-1500 ROM is dumped and disassembled; the PC-1211's is not (it sits
inside a custom microcontroller). The PC-1500's constant table contains
0.434294481903, the truncated log10 e that EXP 230 forced on the PC-1211,
which first pointed to shared code; the model then confirmed it. The
EL-5100 (1979, algebraic entry, 10 digits) is another possible relative,
not examined.
