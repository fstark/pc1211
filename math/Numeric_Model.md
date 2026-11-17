# PC-1211 numeric model

Derived from oracle measurements A01 to A96 (Oracle_Math.md) on a real
PC-1211, read together with the instruction manual (pp. 13 to 15) and the
service manual (12 mantissa digits). Each rule names the measurements that
support it. Section A of the corpus is complete: every rule here is
measured, and numeric_model.py reproduces all 96 readings. Nothing is open
for the four operations and the display; the functions are the next
section of the corpus (D) and are documented in Functions.md.

## 1. Representation

* Sign, 12-digit BCD mantissa `d.ddddddddddd`, 2-digit exponent in
  -99..99. Normalised: the leading digit is non-zero unless the value is 0.
* Zero has no sign: `0*-1` shows `0.` (A25).
* Mantissa width is exactly 12: `1E11+1-1E11` = `1.` (A43) and
  `1E12+1-1E12` = `0.` (A44). `(1/3*3-0.5-0.5)*1E12` = `-1.` shows the
  twelve nines of `1/3*3` are all there (A47).

## 2. Memories hold 10 digits

A value assigned to a variable keeps only 10 mantissa digits, as the manual
says for memories (A x 10^B, 1 <= |A| <= 9.999999999), and they are
**rounded** like the display: `A=1/3*3` then `(A-0.5-0.5)*1E12` gives `0.`
(A85), so A holds exactly 1. The 12 digits exist only inside one expression,
on the data stack. Reading a variable back therefore costs the same as
printing it; this is what makes `1/3*3-1` and `A=1/3*3:PRINT A-1` differ.

## 3. Input

* The upper 10 mantissa digits are kept, the rest are dropped without
  rounding: `1234567890.5` shows `1234567890.` (A34, A35),
  `1.23456789012` shows `1.23456789` (A23), `12345678901` shows
  `1.23456789E 10` (A22).
* Last 2 exponent digits count (manual p.14, not re-measured).

## 4. Multiplication and division

* The exact result is **truncated** to 12 digits, not rounded.
  `(2/3-0.6666666666)*1E10` = `0.66` and `(5/9-0.5555555555)*1E10` = `0.55`
  (A48, A49): a rounded quotient would end in 7 and 6 and give `0.67` and
  `0.56`. `(2/3*3-2)*1E11` = `-1.` (A50): the product 1.999999999998 was cut
  to 1.99999999999, a rounded product would give `0.`. This is also the only
  reading that gives `-1E-11` for all four of A04, A05, A07 and A42:

  | expression | 12-digit quotient (truncated) | product | after `-n` |
  |---|---|---|---|
  | `1/3*3-1` | 3.33333333333E-01 | 9.99999999999E-01 | -1E-11 (see 5) |
  | `2/3*3-2` | 6.66666666666E-01 | 1.999999999998 -> 1.99999999999 | -1E-11 |
  | `1/7*7-1` | 1.42857142857E-01 | 9.99999999999E-01 | -1E-11 (see 5) |
  | `5/9*9-5` | 5.55555555555E-01 | 4.999999999995 -> 4.99999999999 | -1E-11 |

  Rounding the quotient (`...667`) would make `2/3*3-2` positive; rounding
  the product would make it 0. Neither happened.

## 5. Addition and subtraction

* Operands are aligned to the larger exponent by shifting the other one
  right; nothing is kept below the 12th digit (no guard digit, no sticky
  bit): `1E11+0.5-1E11` = `0.` (A45), `1E12+1-1E12` = `0.` (A44).
* Write `X op Y` for the operands in source order.
  * When `X` is the one shifted, the shift simply truncates:
    `1/3*3-1` = `-1.E-11` (A04), `(1/3*3-10+9)*1E12` = `-100.` (A58),
    `(1/3*3+1-2)*1E11` = `-1.` (A63), `(0.05-1/3*3+0.95)*1E12` = `1.` (A61).
  * When `Y` is the one shifted, the shift also truncates for every value
    built by division or addition, whatever the kept and dropped digits:
    `(10-(1E11+91)/1E11-9)*1E12` = `-900.` (A72), kept 9 dropped 5 =
    `-900.` (A73), kept 4 dropped 9 = `-400.` (A76), kept 0 dropped 9 =
    `0.` (A71), `(1-2/3-0.3333333333)*1E12` = `40.` (A68, A69). No rounding.
  * **Measured exception.** When the alignment carries the second
    operand's exponent from negative to non-negative (its exponent is
    below 0 and the first operand's is 0 or more) and the first digit
    shifted out (the least significant one) is 8 or 9, the last kept digit
    is set to 0. In section A every multi-digit shift dropped only 9s, so
    "first shifted out" and "most significant dropped" could not be told
    apart; the functions did it, since they go through this same add:
    ATN 100 computes 90 - 0.572938697683, dropped `83`, no effect (D23);
    ATN 22360.67975 computes 90 - 0.00256234515718, dropped `5718`, the
    kept 0.0025623451 becomes 0.0025623450 and the result 89.9974376550
    instead of ...549 (D26, D24, with the angle itself read in D25).
    `1-1/3*3` = `1.E-10` instead of `1.E-11` (A46: 0.99999999999|9 becomes
    0.9999999999|0); `1-((1E11-1)/1E11+8E-12)` = `1.E-10` (A88, dropped 8);
    `(1-(2/3+3E-12)-0.3333333333)*1E12` = `100.` (A95: 0.66666666666|9
    becomes 0.6666666666|0, so the digit is zeroed, not incremented);
    `(1-1/3*3/10)*1E12` = `9.000000001E 11` (A96: exponent -2 to 0).
    Independent of sign and of the other operand (A90, A91, A57, A64, A65,
    A67, A78 to A80). Not triggered by a dropped 7 or less (A93, A94, A68,
    A84), nor when both exponents are negative (A92) or both non-negative
    (A87, A89). The same value is intact as first operand (A04, A58, A63)
    or without a shift (A47, A55).
    Reading: the alignment loop increments the exponent one digit at a
    time; the step from -1 to 0 (99 to 00 in BCD, or FF to 00) leaves a
    carry, and the digit shift that follows uses it in a way that, when the
    dropped nibble has its high bit set (8 or 9 are 1000 and 1001), clears
    the kept nibble. A firmware accident, not a design choice. The
    implementation copies the measured condition: `eY < 0 <= eX` and
    first digit shifted out >= 8, then zero the last kept digit.
    The PC-1500, whose function routines the PC-1211 shares
    (Functions.md), does not have this exception: its add ($EFBA) aligns
    by pure truncation. The exponent subtraction there also leaves the
    carry clear exactly when eY < 0 <= eX, but a compare overwrites it
    before any digit moves; a 4-bit PC-1211 that fed it into the shift
    loop would give the measured quirk.
  * Equal exponents: nothing is lost on either side.
    `(0.5-1/3*3+0.5)*1E12` = `1.`, `(0.6666666666-2/3)*1E10` = `-0.66`
    (A55, A56).
* Multiply and divide are not affected: both operands contribute all 12
  digits. `((1/3*3)*(1/3*3)-0.5-0.5)*1E12` = `-2.` (A59),
  `(1/(1/3*3)-0.5-0.5)*1E12` = `0.` (A60).
* Rejected along the way: "the second operand has 11 digits" (A55, A56);
  "one extra digit lost per shift" (A43, and it changes the value tenfold);
  "the 12th digit of the aligned second operand is zeroed" (A66, A68);
  "subtraction only" (A62, A64); "the dropped digit rounds the kept one
  without carry" (A69, A73, A74, A76, A77).

## 6. Overflow and underflow

* |x| > 9.999999999E99 after an operation is error 1 (A28, A29, A33).
  `1E99*9.999999999` is still fine (A27), `1E50*1E49` = `1.E 99` (A32).
* Results below 1E-99 become 0, with no error: `1E-99/10` and `1E-99/2`
  both give `0.` (A30, A31). `1.5E-99*2` = `3.E-99` (A24).
* In manual mode an error is shown as the error code followed by 16 dots,
  right-justified: `|       1................|` (A28, A29, A33; manual p.10
  and p.37). The E annunciator is not lit. The word ERROR never appears.

## 7. Display

* The 12-digit value is **rounded** to 10 significant digits for display:
  `2/3` -> `6.666666667E-01` (A02), `1/7` -> `1.428571429E-01` (A06),
  `5/9` -> `5.555555556E-01` (A40, checked twice; the service manual check
  chart, which shows `...555`, is wrong for this machine). Rounding is on the
  displayed copy only: the stored value keeps its 12 digits (A20, A41).
  An exact half rounds away from zero: `1+5E-10` shows `1.000000001` and
  `-1-5E-10` shows `-1.000000001` (A51, A52). The carry propagates:
  `9.999999999+9E-10` shows `10.` (A53) and `9999999999+0.9` shows `1.E 10`
  (A54), so rounding can push a value from fixed into floating format.
* Trailing zeros of the 10-digit mantissa are dropped; a trailing decimal
  point stays: `1.`, `0.`, `9999999999.`, `3.E-99`, `1.E 10`.
* Fixed or floating: after rounding and stripping, let `d` be the number of
  significant digits and `e` the decimal exponent (`m.mmm x 10^e`). The
  number is shown in fixed point when it fits in **10 digit positions**,
  counting the `0` before the point for |x| < 1:
  * `e >= 0`: fits when `e <= 9` (integer part at most 10 digits).
  * `e < 0`: fits when `d - e <= 10`.
  Otherwise it is shown in floating point. This is the manual's rule
  (p.15: "a number within the range that can not be displayed in the fixed
  decimal point system" switches to floating, example
  `0.00012345678` -> `1.2345678E-04`) made explicit. Evidence:
  `1/3` (d=10, e=-1, 11 positions) is `3.333333333E-01` (A01) while `0.3`
  (d=1, e=-1) is `0.3` (A08); `0.000000001` (d=1, e=-9, 10 positions) is
  fixed (A15) and `0.0000000001` is `1E-10` (A16); `1.5E-10` (12 positions)
  is floating (A37); `9999999999` is fixed and `9999999999+1` is `1.E 10`
  (A10, A11). Values below 1E-9 are therefore always floating, and the
  manual's range `1E-9 <= |x| <= 9999999999` is the one-digit case of this
  rule, not a sufficient condition.
* Floating format: mantissa with its point, `E`, then the exponent as a
  sign position and two digits. Negative exponent: `E-01`. Positive
  exponent: a space in the sign position, `E 10`, `E 99` (A11, A27, A32,
  manual p.8 `1.8E 15`). A lone mantissa digit keeps its point: `1.E 10`,
  `-1.E-11`, `1.E-10` (A11, A04, A16, re-read by the user).
* Negative numbers carry a leading `-`: `-0.000001` (A17), `-1.E-99` (A26).
* Numbers are right-justified on the 24-cell display (manual p.10).

## 8. Why the rules look like this

Every rule above is the cheapest choice on a digit-serial BCD machine, not
the most accurate one. That is the lens to read the rest of the machine
through, and it is the user's working principle for this project: when two
behaviours fit the data, prefer the one that is less code.

* Truncating multiply and divide: the digit loop stops after 12 quotient
  digits, the top 12 digits of the product are kept. No rounding pass.
* Alignment by shifting a register right and letting digits fall off, on
  both sides. The alignment exception (section 5) is not a design choice but
  an accident that the model has to copy.
* Display rounding is done once, on a copy, with a proper carry: here the
  loop was worth writing because the user sees the result.
* Underflow to zero and overflow to error are the exponent going out of two
  digits; nothing else is checked.
* Power through logarithms only (basic corpus B07, B08: a negative base is
  error 1 even for `(-2)^2`), so no integer-power code path exists.

8085 fit: none of this is foreign to the 8085. Twelve BCD digits are six
packed bytes; DAA gives decimal addition; subtraction is 9's complement
plus DAA, which is also how a 4-bit calculator CPU does it; the quirky
alignment rounding is one nibble increment masked to 4 bits. The PC-1211's
SC43157 is a 4-bit digit-serial CPU, so the 8085 is at least as capable at
every step. The impedance mismatch, if any, will be in the functions
(section D), where a table-driven or CORDIC algorithm may rely on digit
operations that are awkward on bytes.

## 9. Executable model

numeric_model.py implements sections 1 to 7 on integer mantissas and
replays section A of Oracle_Math.md. It reproduces all 96 readings, the
alignment exception of section 5 included. Its predictions for unread
tests are printed. Any change to this document should keep that script
agreeing with the corpus.

## 10. Consequences for the implementation

* Working format: 6 bytes of packed BCD mantissa (12 digits), 1 byte of
  exponent, 1 byte of sign and flags; this is what the data stack holds.
  A memory (8 bytes in the service manual RAM map) stores the value rounded
  to 10 digits (section 2); the conversion on store is the display rounding
  without the formatting.
* Multiply and divide must produce at least 12 correct digits and then
  truncate. Divide by repeated subtraction into a 12-digit quotient does
  this naturally; multiply into a 24-digit product then take the top 12.
* Add and subtract use a 12-digit accumulator, shifting the smaller operand
  right and discarding what falls off, before the digit-serial operation.
  No sticky bit, no rounding. The alignment exception (section 5) is a
  compare of two exponent signs and one nibble test: a few instructions.
* Display conversion is a separate routine: copy, round to 10 digits with
  carry propagation, strip zeros, then choose fixed or floating by the
  10-position rule.
* Functions (section D) are not covered here: how `^`, SIN, LN and friends
  fill the 12 digits is measured separately.
