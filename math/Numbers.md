# PC-1211 numbers

The lower layer of the math library: how the PC-1211 holds, computes,
shows and converts numbers, and the mantissa primitives the functions are
built from (section 11). Functions.md, the upper layer, uses this document;
nothing here depends on it. Derived from sections MA and ME of
Oracle_Math.md (plus MD14 to MD16 for INT and SGN) on a real PC-1211, read together
with the instruction manual (pp. 13 to 15) and the service manual (12
mantissa digits). Each rule names the measurements that support it;
reference.py implements all of them and reproduces every reading.

## 1. Representation

* Sign, 12-digit BCD mantissa `d.ddddddddddd`, 2-digit exponent in
  -99..99. Normalised: the leading digit is non-zero unless the value is 0.
* Zero has no sign: `0*-1` shows `0.` (MA25).
* Mantissa width is exactly 12: `1E11+1-1E11` = `1.` (MA43) and
  `1E12+1-1E12` = `0.` (MA44). `(1/3*3-0.5-0.5)*1E12` = `-1.` shows the
  twelve nines of `1/3*3` are all there (MA47).

## 2. Memories hold 10 digits

A value assigned to a variable keeps only 10 mantissa digits, as the manual
says for memories (A x 10^B, 1 <= |A| <= 9.999999999), and they are
**rounded** like the display: `A=1/3*3` then `(A-0.5-0.5)*1E12` gives `0.`
(MA85), so A holds exactly 1. The 12 digits exist only inside one expression,
on the data stack. Reading a variable back therefore costs the same as
printing it; this is what makes `1/3*3-1` and `A=1/3*3:PRINT A-1` differ.

## 3. Input

* The upper 10 mantissa digits are kept, the rest are dropped without
  rounding: `1234567890.5` shows `1234567890.` (MA34, MA35),
  `1.23456789012` shows `1.23456789` (MA23), `12345678901` shows
  `1.23456789E 10` (MA22).
* The weight of the whole input is kept: `0.00001234567E24` is
  1.234567 x 10^19 (manual p.13).
* Of the exponent only the last 2 digits count: `3E123` is 3 x 10^23 and
  `4E-3210` is 4 x 10^-10 (manual p.13); `1E199` shows `1.E 99` (MA100).
* A point after the first is ignored: `1..2` is 1.2, `1.2.3` is 1.23
  (MA116, MA118).
* EXP with no digits after it, signed or not, is the exponent 0: `1ᴇ`
  and `1ᴇ-` are 1 (MA117, MA119; `ᴇ` is the EXP key where no digit
  follows).
* Anything else in a number (a second EXP, a point in the exponent) is
  error 1. **choice**

## 4. Multiplication and division

* The exact result is **truncated** to 12 digits, not rounded.
  `(2/3-0.6666666666)*1E10` = `0.66` and `(5/9-0.5555555555)*1E10` = `0.55`
  (MA48, MA49): a rounded quotient would end in 7 and 6 and give `0.67` and
  `0.56`. `(2/3*3-2)*1E11` = `-1.` (MA50): the product 1.999999999998 was cut
  to 1.99999999999, a rounded product would give `0.`. This is also the only
  reading that gives `-1E-11` for all four of MA04, MA05, MA07 and MA42:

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
  bit): `1E11+0.5-1E11` = `0.` (MA45), `1E12+1-1E12` = `0.` (MA44).
* Equal exponents: nothing is lost on either side.
  `(0.5-1/3*3+0.5)*1E12` = `1.`, `(0.6666666666-2/3)*1E10` = `-0.66`
  (MA55, MA56).
* A zero operand leaves the other one whole, whatever its exponent. Seen
  through the functions: LOG of a number between 1 and 10 adds 0 to a
  12-digit fraction and keeps all of it (MC31, MC38).
* Different exponents. Write `X op Y` for the operands in source order.
  What happens depends on which operand is the smaller, on whether the two
  exponents have the same sign, and in two of the four cases on the last
  (12th) digit of `Y`:

  | smaller | exponents | `Y` ends in 0 to 7 | `Y` ends in 8 or 9 |
  |---|---|---|---|
  | `Y` | same sign | exact | exact |
  | `X` | eX < 0 <= eY | exact | exact |
  | `Y` | eY < 0 <= eX | exact | **one place too far** |
  | `X` | same sign | **one place too far** | exact |

  * **Exact** is the plain shift: the smaller operand is shifted right and
    truncated, whatever the kept and dropped digits.
    `Y` smaller, same sign: `(10-(1E11+91)/1E11-9)*1E12` = `-900.` (MA72),
    kept 9 dropped 5 (MA73), kept 4 dropped 9 (MA76), kept 9 dropped 9
    (MA87), all nines at exponent 0 (MA89) and at exponent -2 (MA92).
    `X` smaller across exponent 0: `1/3*3-1` = `-1.E-11` (MA04),
    `(1/3*3-10+9)*1E12` = `-100.` (MA58), `(1/3*3+1-2)*1E11` = `-1.` (MA63),
    and the `t*t+1` inside SIN and COS (MC08 to MC11).
  * **One place too far**: both mantissas end one digit further right than
    the alignment needs, so each operand loses its 12th aligned digit: the
    larger one its last digit, the smaller one the digit that should have
    landed in the 12th place. The sum is otherwise right.
    * `Y` smaller, eY < 0 <= eX, `Y` ends in 8 or 9: `1-1/3*3` = `1.E-10`
      instead of `1.E-11` (MA46: 0.99999999999|9 is taken as 0.9999999999);
      ending in 8 (MA88); `(1-(2/3+3E-12)-0.3333333333)*1E12` = `100.`
      (MA95: the kept 6 is dropped, not rounded); two, three and eleven
      places (MA57, MA65, MA64); exponent -2 to 0 (MA96); addition as well
      (MA62, MA90). Ending in 0, 3, 5, 6 or 7 nothing is lost (MA84, MC27,
      MA93, MA68, MA94). The digit that decides is `Y`'s own last one, the
      first to be shifted out, not the one next to the kept digits: ATN 100
      computes 90 - 0.572938697683, nothing lost (MC27); ASN 0.999999999
      computes 90 - 0.00256234515718 and ATN 22360.67975 computes
      90 - 0.00256234515748, and both give 89.9974376550 instead of ...549
      (MC28 with the angle itself read in MC29, MC30). `X` loses its last
      digit too:
      `100/9-1/3*3-10` = `0.111111112`, where 11.1111111111 keeping its
      final 1 would give `1.111111121E-01` (MA111).
    * `X` smaller, exponents of the same sign, `Y` ends in 0 to 7. This is
      the ordinary case: `1.0000000004 + 30` gives 31 (MA101), so
      `small + big` is an 11-digit add while `big + small` keeps 12.
      Whatever the sign of `X` and the operation (MA102, MA103), the
      distance (two places MA104, eleven MA110: `1+1E11-1E11` = `0.`),
      the side of 1 (MA105), the digit shifted out of `X` (MA109) and the
      11th digit of `Y` (MA114). `Y` loses its last digit too:
      77.7777777777 - 1.0000000004 gives 76.777777777 (MA107; MA113 with a
      final 1), and it does so even when `X` is too small to count at all:
      `1E-20+2/3-0.6666666666` = `6.E-11` (MA115). Ending in 8 or 9 nothing
      is lost (MA106, MA108; both below 1: MA112, MA61). Found through the
      book's Coordinate Translation program, whose `9S-17S+25K-14K` shows
      7.600457683 where exact 12-digit arithmetic gives ...682 (BC27 of
      the basic corpus).
    * Not measured: `Y` ending in 2 to 6 in the last case (0, 1 and 7
      are, and the threshold of the case above is taken); `Y` too small to
      count in the case above (taken as the mirror of MA115: `X` loses its
      last digit).
  * With typed numbers and memories (10 digits) the lost digit is usually
    a zero. It shows when the smaller first operand comes straight from a
    multiplication, a division or a function, or sits two or more places
    below the second one: `1.234567891+100` holds 101.23456789 (MA104).
  * Reading: the two lossy cases are the two where a subtraction of the
    exponents as two BCD digits (99 for -1) borrows. The alignment seems to
    go one digit at a time, and in those cases its first step is aimed by
    the top bit of `Y`'s last digit (8 and 9 are 1000 and 1001): set, `X`
    is shifted; clear, `Y`. After that step the alignment is right. When
    the first step hit the larger operand, the smaller one needs one more
    step than it should, and both have lost a digit. A firmware accident,
    not a design choice; the implementation copies the measured table.
    The PC-1500, whose function routines the PC-1211 shares
    (Functions.md), does not have it: its add ($EFBA) aligns by pure
    truncation.
* Multiply and divide are not affected: both operands contribute all 12
  digits. `((1/3*3)*(1/3*3)-0.5-0.5)*1E12` = `-2.` (MA59),
  `(1/(1/3*3)-0.5-0.5)*1E12` = `0.` (MA60).
* Rejected along the way: "the second operand has 11 digits" (MA55, MA56);
  "one extra digit lost per shift" (MA43, and it changes the value tenfold);
  "the 12th digit of the aligned second operand is zeroed" (MA66, MA68);
  "subtraction only" (MA62, MA64); "the dropped digit rounds the kept one
  without carry" (MA69, MA73, MA74, MA76, MA77); "only the shifted
  operand loses a digit" (MA107, MA111); for the last case, "a borrow in
  the last column" and "a negative first operand" (MA103, MA102).

## 6. Overflow and underflow

* An operation whose 12-digit result reaches exponent 100 is error 1
  (MA28, MA29, MA33). `1E99*9.999999999` is still fine (MA27), `1E50*1E49`
  = `1.E 99` (MA32). A 12-digit result between 9.999999999E99 and
  9.99999999999E99 is kept inside the expression; rounding it to 10 digits
  for the display or a memory carries into exponent 100, and that is error
  1 too. `9.999999999E99+9E89-1E99` = `9.E 99` (MA97): the sum
  9.9999999999E99 survived; shown directly it is error 1 (MA98).
  Stored in a memory it is error 1 as well, and the memory keeps its old
  value (MA99): the store is abandoned, not half done.
* Results below 1E-99 become 0, with no error: `1E-99/10` and `1E-99/2`
  both give `0.` (MA30, MA31). `1.5E-99*2` = `3.E-99` (MA24).
* In manual mode an error is shown as the error code followed by 16 dots,
  right-justified: `|       1................|` (MA28, MA29, MA33; manual p.10
  and p.37). The E annunciator is not lit. The word ERROR never appears.

## 7. Display

* The 12-digit value is **rounded** to 10 significant digits for display:
  `2/3` -> `6.666666667E-01` (MA02), `1/7` -> `1.428571429E-01` (MA06),
  `5/9` -> `5.555555556E-01` (MA40, checked twice; the service manual check
  chart, which shows `...555`, is wrong for this machine). Rounding is on the
  displayed copy only: the stored value keeps its 12 digits (MA20, MA41).
  An exact half rounds away from zero: `1+5E-10` shows `1.000000001` and
  `-1-5E-10` shows `-1.000000001` (MA51, MA52). The carry propagates:
  `9.999999999+9E-10` shows `10.` (MA53) and `9999999999+0.9` shows `1.E 10`
  (MA54), so rounding can push a value from fixed into floating format.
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
  `1/3` (d=10, e=-1, 11 positions) is `3.333333333E-01` (MA01) while `0.3`
  (d=1, e=-1) is `0.3` (MA08); `0.000000001` (d=1, e=-9, 10 positions) is
  fixed (MA15) and `0.0000000001` is `1E-10` (MA16); `1.5E-10` (12 positions)
  is floating (MA37); `9999999999` is fixed and `9999999999+1` is `1.E 10`
  (MA10, MA11). Values below 1E-9 are therefore always floating, and the
  manual's range `1E-9 <= |x| <= 9999999999` is the one-digit case of this
  rule, not a sufficient condition.
* Floating format: mantissa with its point, `E`, then the exponent as a
  sign position and two digits. Negative exponent: `E-01`. Positive
  exponent: a space in the sign position, `E 10`, `E 99` (MA11, MA27, MA32,
  manual p.8 `1.8E 15`). A lone mantissa digit keeps its point: `1.E 10`,
  `-1.E-11`, `1.E-10` (MA11, MA04, MA16).
* Negative numbers carry a leading `-`: `-0.000001` (MA17), `-1.E-99` (MA26).
* Numbers are right-justified on the 24-cell display (manual p.10).

## 8. USING

A USING mask formats a number for PRINT (ME01 to ME08).

* The value is first **rounded to 10 digits**, as for the display, then
  **truncated** to the mask: 2/3*3 (1.99999999999) gives `2.00` under
  `##.##` and `2.00E 00` under `#.##^` (ME01, ME03); 1.236 gives `1.23` and
  `1.23E 00`; the manual's `123.4567891` under `#######.###` gives
  `123.456` (ME07). 0.004 under `##.##` is `0.00` (ME01).
* Fixed format: **the first `#` is always kept for the sign**, so the
  integer part may have one digit less than there are `#` before the
  point. Under `##.##`, 1.5 and -1.5 fit (`1.50`, `-1.50`), and 10, 99.991,
  99.996 and -12.5 are error 6 (ME01, ME02, ME08). Right-justified.
* Floating format `#.##^`: one digit, the decimals, `E` and the exponent as
  on the display; the sign takes no `#`: -1E-99 is `-1.00E-99`. 9.999E99
  is `9.99E 99`: truncated, no overflow (ME03). Several `^` act as one
  (manual p.59).
* A point in the mask always shows, decimals or not: `####.` gives `123.`
  (manual p.59).
* At most **9 decimals** are shown: the manual's `####.##########` gives
  `123.456789100` and `###.##########^` gives `1.234567891E 02`, both with
  10 `#` after the point. It is a cap of 9 decimals, not of 12 digits in
  all: `##.##########` shows 0.5 as `0.500000000` (ME10). Zero in floating
  format shows its decimals: `0.00E 00` under `#.##^` (not measured; the
  same rule as every other number).

## 9. Comparison and number to integer

* Comparison sees all **12 digits**: `2/3*3<2` is true and `2/3*3=2` is
  false (ME04).
* Comparison **subtracts**: `IF 9E99>-9E99` is error 1 (ME09), the
  overflow of 9E99 + 9E99; a compare that looked at the signs first would
  have answered. The result is the sign of X - Y from the ordinary
  subtract (section 5).
* Where a statement needs an integer (an index, a line number), the value
  is **rounded to 10 digits, then truncated**, the rounding being the one
  of a memory (section 2): A(2/3*3) is B, A(1.5) is A, A(2.9) is B (ME05),
  `GOTO 2/3*3*5` goes to line 10 (ME06). A(0) and A(-1) are error 4.
* A FOR limit is stored like a memory, 10 digits: `FOR I=1 TO 2/3*3` runs
  for I = 1 and 2 (ME04), the limit being 2.

## 10. INT, SGN, ABS

* INT is a floor on all **12 digits**: `INT -0.5` = `-1.` (MD14),
  `INT (2/3*3)` = `1.` (MD15, the 1.99999999999 is seen). Exponent 11 or
  more: the value is already an integer. Exponent below 0: 0, or -1 for a
  negative value. Otherwise clear the digits below the units, and add one
  unit to the magnitude of a negative value if any of them was non-zero.
* SGN gives -1, 0 or 1: `SGN 0` = `0.`, `SGN -1E-99` = `-1.` (MD16).
* ABS clears the sign.

## 11. Mantissa primitives for the functions

The functions (Functions.md) use the public operations above (add, sub,
mul, div, 1/x, negate, ABS, INT, compare) and, inside their digit loops,
a few operations on bare mantissas:

* **Window**: a mantissa held in 14 digits, the 12 digits plus two
  overflow digits above them (the PC-1500 ROM's bytes 1 to 7). Window
  arithmetic is modulo 10^14: a carry out of the 14th digit is lost.
* **shr(w, k)**: shift right k digits, the digits that fall off are
  dropped (truncation); k >= 14 gives 0.
* **shl(w)**: shift left one digit, the top digit of the 14 is lost.
* **Window add and subtract**: plain digit-serial BCD add or subtract of
  two aligned windows. No alignment, so the add bug of section 5 is not
  involved.
* **normalize(sign, exp, w)**: turn a window into a number: shift right,
  truncating, while it has more than 12 digits (exponent + 1 each), left
  while the leading digit is 0 (exponent - 1 each), then apply section 6
  (exponent >= 100 is error 1, <= -100 gives 0). A zero window gives 0.
* **from_int(k)**: a small integer as a number (LOG adds the decimal
  exponent this way, exactly).

In reference.py a window is a Python int below 10^14 and these are
`shr`, `shl`, `normalize`, `from_int`; the 12-digit mantissa `m` of a
number `(neg, exp, m)` has value m x 10^(exp-11), 10^11 <= m < 10^12.

## 12. Why the rules look like this

Every rule above is the cheapest choice on a digit-serial BCD machine, not
the most accurate one. That is the lens to read the rest of the machine
through, and it is the user's working principle for this project: when two
behaviours fit the data, prefer the one that is less code.

* Truncating multiply and divide: the digit loop stops after 12 quotient
  digits, the top 12 digits of the product are kept. No rounding pass.
* Alignment by shifting a register right and letting digits fall off, on
  both sides. The step taken on the wrong operand (section 5) is not a
  design choice but an accident that the implementation has to copy.
* Display rounding is done once, on a copy, with a proper carry: here the
  loop was worth writing because the user sees the result.
* Underflow to zero and overflow to error are the exponent going out of two
  digits; nothing else is checked.

8085 fit: none of this is foreign to the 8085. Twelve BCD digits are six
packed bytes; DAA gives decimal addition; subtraction is 9's complement
plus DAA, which is also how a 4-bit calculator CPU does it; the alignment
accident is two exponent sign tests, one bit test and two nibble clears. The PC-1211's SC43157 is
a 4-bit digit-serial CPU, so the 8085 is at least as capable at every step.

## 13. Reference implementation

reference.py implements this document and Functions.md on integer
mantissas. `python3 math/reference.py` replays every line of
Oracle_Math.md and reports the readings it does not reproduce (none). Any
change to either document should keep it agreeing with the corpus; it is
also the reference the 8085 code will be tested against.

## 14. Consequences for the implementation

* Working format: 6 bytes of packed BCD mantissa (12 digits), 1 byte of
  exponent, 1 byte of sign and flags; this is what the data stack holds.
  A memory's layout is in math/Cells.md; the 8085 version's calling
  convention in pc1211-portal's math/Core.md.
  A memory (8 bytes in the service manual RAM map) stores the value rounded
  to 10 digits (section 2); the conversion on store is the display rounding
  without the formatting.
* Multiply and divide must produce at least 12 correct digits and then
  truncate. Divide by repeated subtraction into a 12-digit quotient does
  this naturally; multiply into a 24-digit product then take the top 12.
* Add and subtract use a 12-digit accumulator, shifting the smaller operand
  right and discarding what falls off, before the digit-serial operation.
  No sticky bit, no rounding. The alignment accident (section 5) is a
  compare of two exponent signs and one bit test: a few instructions.
* Display conversion is a separate routine: copy, round to 10 digits with
  carry propagation, strip zeros, then choose fixed or floating by the
  10-position rule.
* USING, comparison, the number to integer conversion, INT and SGN
  (sections 8 to 10) belong to this layer too: basic hands them a number and gets text, a
  truth value or an integer back, and never looks at the digits.
