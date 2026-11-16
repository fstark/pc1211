# PC-1211 functions

What is known about the mathematical functions from sections B and D of
Oracle_Math.md (B closed, D read to D20 and D36 to D89 for LN, LOG, EXP). Facts carry the test that established them.

## Summary: the PC-1500 algorithms

math/pc1500_model.py emulates, digit for digit, the function routines of
the PC-1500 ROM (docs/pc-1500/PC-1500_ROM-A0x.lh5801.asm, addresses in its
comments). With nothing tuned, it reproduces **38 of the 40** PC-1211
function readings, all 12 digits: EXP, LN, LOG, `^`, √, SIN, COS, TAN,
ATN, ASN, ACS. Three differences found so far: the PC-1211 gives `0^0` =
0 where the PC-1500 gives an error, rejects a negative base where the
PC-1500 accepts one with an integer exponent, and keeps the 12th digit
of a trig argument where the PC-1500 drops it (D13, below). The add bug
of Numeric_Model.md section 5 is also absent from the PC-1500 and shows
inside the PC-1211's functions (D72, D80). With these switched on
(PC1211 = True), the model matches 47 of 49 readings; the two left are
the `^` checks, which it does not model. So the PC-1211 runs the PC-1500's function algorithms (or their
common ancestor), and the implementation plan is to port them.

In short (details in the model's docstrings):

* All engines share one table ($FBE9): log10(1+10^-k) x 10^k for k = 0
  to 11, then log10 e; atan(10^-k) in degrees x 10^k for k = 0 to 5,
  then 180/pi. Pseudo-division (count subtractions of the table entry,
  shift x10), 13 steps, final remainder discarded; then
  pseudo-multiplication with truncating shifts.
* 10^x: integer part to the exponent, fraction through the engine above.
  EXP x = 10^(x x 0.434294481903), product truncated (EXP 230).
* LOG x = e + log10 m; **LN = LOG / 0.434294481903** (truncating divide),
  not the other way round. x < 1 goes through 1/x.
* `^` = 10^(y x LOG x).
* √: digit-by-digit subtraction of odd numbers, exact then truncated.
* SIN/COS/TAN in degrees: x mod 360 by repeated subtraction, quadrant,
  r >= 45 becomes 90 - r; the atan table drives a rotation giving
  tan = Y/X; SIN and COS are t/√(1+t²) and 1/√(1+t²).
* ATN by vectoring on the same table; ASN x = ATN(x/√(1-x²)), ACS the
  inverse ratio, so ACS = 90 - ASN falls out (D15, D16).
* Arithmetic primitives: the PC-1500's add, multiply and divide replay
  section A exactly except the 14 readings of the alignment exception
  (Numeric_Model.md section 5). The PC-1500 add ($EFBA, shifts $F777 and
  $F805) aligns by pure truncation; the exception is PC-1211-only. And the
  The PC-1211's functions go through the same add, bug
  included: ATN 22360.67975 and ASN 0.999999999 end with 90 -
  0.00256234515718 and read 89.9974376550, the bug's value (D72, D80;
  the angle itself, D71, matches the model). This also refined the bug's
  condition to "first digit shifted out is 8 or 9" (Numeric_Model.md
  section 5); ATN 100 (D18, dropped 83) does not trigger it. One add for
  both layers. pc1500_model.py has it under PC1211 = True.
* **Third difference, inside SIN/COS/TAN:** the PC-1500 shifts the angle
  right one digit before reducing it mod 360 ($F3DA, VMJ ($74)), losing
  its 12th digit; the PC-1211 keeps it. SIN (1000/3) = -0.448799180205
  (D13), the PC-1500 gives ...252. The same loop one digit wider
  reproduces it and every other trig reading (trig(..., pc1211=True)).
  Only a computed angle has a 12th digit: typed input keeps 10.
* Not yet tested against the machine: RAD and GRAD (the ROM converts with
  x 57.29... or x 0.9 and a rounding step), DMS/DEG, π.

The sections below are the readings, decoded, in the order they were
taken. Where they speculate about algorithms, the summary above
supersedes them.

## Power and square root (B10 to B27)

* `^` is computed through logarithms. A negative base is error 1 even with
  an integer exponent: `(-2)^2` and `(-2)^3` both show `1....` (B07, B08).
  There is no integer-power path.
* `^` is right-associative: `2^3^2` = `512.` (basic corpus B01).
* `0^0` = `0.` and `0^2` = `0.` (B10, B11): zero base is special-cased to
  0 before any logarithm, whatever the exponent, with no error.
* Range: `10^-99` = `1.E-99`, `10^99` = `1.E 99`, `10^100` is error 1
  (B17 to B19), as for the four operations. `1/0` is error 1 (B23).
* `√` is a separate routine, not `^0.5`, and is the more accurate one:

  | test | input | machine (12 digits) | true | error |
  |---|---|---|---|---|
  | B14 | √2 | 1.41421356237 | 1.414213562373095 | truncated, exact |
  | B12 | 2^0.5 | 1.41421356236 | | 1 unit low |
  | B15 | √2*√2 | 1.99999999999 | | product truncated (section A rule) |

* Other powers, 12 digits. Every one is low, never high:

  | test | input | machine (12 digits) | true | error (units of 12th digit) |
  |---|---|---|---|---|
  | B12 | 2^0.5 | 1.41421356236 | 1.414213562373 | -1.3 |
  | B20 | 2^10 | 1023.99999999 | 1024 | -1 |
  | B21 | 1.1^100 | 13780.6123395 | 13780.61233982 | -3.2 |
  | B27 | 10^2.5 | 316.227766012 | 316.2277660168 | -4.8 |
  | B28 | 4^2 | 15.9999999994 | 16 | -6 |

* B28 explains basic B02: `3^4^2` is 3^15.9999999994, which is
  43046721 x (1 - 6.6E-10) = 43046720.9716, shown `43046720.97`.
* Tried eight simple models: log (ln or log10, truncated or rounded to 12
  digits), multiply truncated, exponential (truncated or rounded). Only
  "ln truncated, product truncated, exp truncated" reproduces two points
  exactly (B20, B27), and it misses the other three by 1 to 3 units on the
  same side, low. Reading: `^` is EXP(y*LN x) on the natural log, every step
  truncating, with LN and EXP each a few units short of the exact value.
  LN and EXP readings (D36 to D45, D83 to D89) will pin those errors, and
  then `^` should follow with no free parameter.

## Trigonometry, degrees (D01 to D10)

Power-on angle mode is DEG; the DEGREE statement displays nothing and
returns to the prompt. Decoded 12-digit values (display, then guard line):

| test | input | machine value (12 digits) | true value (13 digits) | note |
|---|---|---|---|---|
| D04 | SIN 30 | 0.500000000001 | 0.5 | one unit too high in the 12th digit |
| D05 | SIN 1 | 0.0174524064372 | 0.01745240643728 | true value truncated |
| D06 | COS 60 | 0.500000000001 | 0.5 | same as SIN 30 |
| D07 | COS 1 | 0.999847695160 | 0.9998476951564 | 4 units too high in the 12th digit |
| D08 | TAN 45 | 1.00000000000 | 1 | exact |
| D09 | TAN 1 | 0.0174550649281 | 0.01745506492822 | true value truncated |
| D10 | TAN 90 | error 1 | | |

So the trigonometric routine is accurate to about one unit in the 12th
digit, not exact, and not a simple rounded table lookup: SIN 30 and COS 60
being equal and both slightly high suggests COS 60 is computed as SIN 30,
and that the final result is assembled from a partial sum whose last term
rounds up.

## Trigonometry, D11 to D20

* Exact zeros at quadrant points: `SIN 180` = `0.`, `COS 90` = `0.` (D11,
  D12), while `SIN 30` is one unit high. So the argument is reduced to a
  quadrant exactly first, and a zero remainder gives an exact 0. COS 90
  being 0 fits COS computed as SIN of a shifted argument (D06).
* Argument reduction is exact for a 9-digit angle: `SIN 720000001` shows
  the same `1.745240644E-02` as `SIN 1` (D14, display only).
* Inverse functions, 12 digits:

  | test | input | machine (12 digits) | true | note |
  |---|---|---|---|---|
  | D15 | ASN 0.5 | 30.0000000004 | 30 | 4 units high |
  | D16 | ACS 0.5 | 59.9999999996 | 60 | exactly 90 - ASN 0.5 |
  | D17 | ATN 1 | 45.0000000000 | 45 | exact |
  | D19 | ASN 1 | 90.0000000000 | 90 | exact (special case, or ATN of infinity) |
  | D20 | ATN 1E99 | 90.0000000000 | 90 | exact |

  ACS x = 90 - ASN x is confirmed digit for digit (D15, D16). ASN 0.5 being
  4 units off while ATN 1 is exact suggests ASN goes through ATN
  (ASN x = ATN(x/√(1-x²))): the error comes from the √ and the division,
  not from ATN. D80 (ASN 0.999999999) will test this hard.

## LN, LOG, EXP (D36 to D49, D83 to D89)

Decoded 12-digit values (error in units of the 12th digit):

| test | input | machine (12 digits) | true | error |
|---|---|---|---|---|
| D36 | LN 2 | 0.693147180560 | 0.69314718055995 | +0.05 (rounded) |
| D83 | LN 10 | 2.30258509299 | 2.30258509299405 | -0.4 (truncated) |
| D85 | LN 9.999999999 | 2.30258509289 | 2.30258509289405 | -0.4 (truncated) |
| D84 | LN 1.5 | 0.405465108106 | 0.40546510810816 | -2.2 |
| D45 | LN EXP 10 | 9.99999999997 | 10 | -0.3 |
| D37 | LOG 2 | 0.301029995664 | 0.30102999566398 | +0.02 (rounded) |
| D38 | LOG 1000 | 3.00000000000 | 3 | exact |
| D48 | LOG 1E99 | 99.0000000000 | 99 | exact |
| D40 | EXP 1 | 2.71828182844 | 2.71828182845905 | -1.9 |
| D87 | EXP 0.5 | 1.64872127066 | 1.64872127070013 | -4.0 |
| D88 | EXP 10 | 22026.4657945 | 22026.4657948067 | -3.1 |
| D89 | EXP 0.001 | 1.00100050016 | 1.00100050016671 | -0.7 (truncated) |
| D44 | EXP LN 10 | 9.99999999984 | 10 | -1.6 |
| D41 | EXP 230 | 7.722018497E 99 (display) | 7.7220184999838E 99 | about -390 |

Also: `LN 1` = `0.` (D39), `LN 0` is error 1 (D46), `EXP 231` is error 1
(D42).

All of these match the PC-1500 model (see the summary): LN 1.5 at -2.2
units, EXP 1 to 4 units low, and EXP 230 through the truncated product
230 x 0.434294481903 = 99.8877308376|9 (10 decimals left with two
integer digits). LOG 1E99 being exact is the exponent added as an
integer. Earlier fits of a generic pseudo-multiplication failed because
the ROM's 13-step loop, its log10 e cap and its discarded remainder are
specific.

## How to read the corpus entries

Each function point in Oracle_Math.md has a display reading (10 digits,
rounded) and a guard reading `(X*F-INT(X*F))*1000` with F = 1E8 unless the
test says otherwise. The guard reading is the fractional part of X*F times
1000, so its digits are the digits of X beyond the 8th decimal place. For a
result in [0.01, 0.1) that is digits 8 to 12; in [1, 10) it is digits 10 to
12 (two decimals, so a reading of `0.1` means `...0001`). Combine with the
display to get the 12 digits; the overlapping digits must agree.

## Lineage

Two other Sharp machines are at hand to compare algorithms: the EL-5100
(1979, algebraic entry, 10 digits) and the PC-1500 (whose ROM is available
and disassembled). If the same inputs give the same 12-digit results on the
PC-1211 and the PC-1500, the PC-1500 ROM shows the algorithm. The D section
is written so that its points can be typed on those machines too.

### PC-1500 ROM (docs/pc-1500/PC-1500_ROM-A0x.lh5801.asm)

The PC-1500's math constant table (AUX_CONST, $FBE9) contains
0.434294481903, the truncated log10 e that EXP 230 forced on the PC-1211,
which is strong evidence of shared lineage. The table holds, from $FC00 in
8-byte entries: log10(1+10^-k) x 10^k for k = 0 to 11, log10 e for k >= 12,
atan(10^-k) in degrees x 10^k for k = 0 to 5 (the first is 45, which fits
ATN 1 being exact), then 180/pi. 10^x ($F1D4, which EXP $F1CB enters
after multiplying by log10 e), LN/LOG ($F161/$F165) and ATN share one
pseudo-division and pseudo-multiplication loop, switched between the log
and the degree tables by a mode bit. A digit-exact Python emulation of
these routines (math/pc1500_model.py) reproduces 38 of 40 readings (see
the summary at the top).
