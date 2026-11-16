# PC-1211 functions

What is known about the mathematical functions, ahead of the D section of
Oracle_Math.md. Facts carry the test that established them.

## Power

* `^` is computed through logarithms. A negative base is error 1 even with
  an integer exponent: `(-2)^2` and `(-2)^3` both show `1....` (basic
  corpus B07, B08). There is no integer-power path.
* Precision is about 11 digits: `3^4^2` = 3^16 shows `43046720.97`, the
  exact value is 43046721 (basic corpus B02). D93 asks for the full 12
  digits; D92, D94, D95, D96 and B20 ask whether small integer and
  half-integer powers come out exact.
* `^` is right-associative: `2^3^2` = `512.` (basic corpus B01).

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
rounds up. More points (D11 onwards) will narrow the algorithm down.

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
