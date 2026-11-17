# PC-1211 Oracle Corpus: math

Measurements on a real PC-1211 that pin down the number representation,
the four operations, the display conversion and the mathematical functions.
Nothing here is guessed: every `=` line is filled in by reading the
machine's display. The rules derived from section A are in Numeric_Model.md
and are checked by numeric_model.py. The companion corpora are
basic/Oracle_Basic.md (expressions, statements) and
machine/Oracle_Machine.md (modes, memory, listing).

## How to record

* Immediate tests: in RUN mode type the line after `>`, press ENTER, write
  what the display shows after `=`. Numbers are right-justified; leading
  spaces and `|` bars are not needed. Write the number exactly, including
  the trailing point (`512.`, `-4.`, `0.25`). An error shows as the code
  followed by dots: write `1....` for error 1.
* Program tests: in PRO mode enter the numbered lines, switch to RUN, type
  `RUN`, ENTER. Each `=` line is one display content. Press ENTER after each
  PRINT to continue. When the layout matters the test says so: then write
  the full 24 columns between two `|` characters, counting spaces.
* Also note the annunciators when a test asks for them (DEG, RAD, GRAD, E).
* "fresh" means `NEW` then `CLEAR` first.
* `π` and `√` are the machine's own keys.
* Do not fix what looks like a typo in a test. If a line does not enter, or
  the machine refuses it, write `REFUSED` and what the display shows.

Priority: P1 lines are needed for the numeric core. P2 can wait.

---

## A. Number display and precision (P1)

What this tells us: whether the machine truncates or rounds at the 10th
digit, whether it keeps guard digits internally, and the exact display
format at every boundary of the manual's display rules (page 15).
Section A is complete (A01 to A96); its rules are in Numeric_Model.md and
numeric_model.py reproduces every reading. A43 onwards each test one rule of Numeric_Model.md.

### A01 fresh
> 1/3
= |         3.333333333E-01|

### A02
> 2/3
= 6.666666667E-01

### A03
> 1/3*3
= 1.

### A04
> 1/3*3-1
= -1.E-11

### A05
> 2/3*3-2
= -1.E-11

### A06
> 1/7
= 1.428571429E-01

### A07
> 1/7*7-1
= -1.E-11

### A08
> 0.1+0.2
= 0.3

### A09
> 0.1+0.2-0.3
= 0.

### A10
> 9999999999
= 9999999999.

### A11
> 9999999999+1
= 1.E 10

### A12 (P2, manual already says; confirms display text only)
> 1E10
= 1.E 10

### A13
> 123456.789*1000
= 123456789.

### A14
> 100000*100000
= 1.E 10

### A15 (P2, manual already says; confirms display text only)
> 0.000000001
= 0.000000001

### A16 (P2, manual already says; confirms display text only)
> 0.0000000001
= 1.E-10

### A17
> -0.000001
= -0.000001

### A18
> 1E-5
= 0.00001

### A19
> 5E-3
= 0.005

### A20
> 1E10+1-1E10
= 1.

### A21
> 1E10+1
= 1.E 10

### A22 (P2, manual already says; confirms display text only)
> 12345678901
= 1.23456789E 10

### A23 (P2, manual already says; confirms display text only)
> 1.23456789012
= 1.23456789

### A24
> 1.5E-99*2
= 3.E-99

### A25
> 0*-1
= 0.

### A26
> -1E-99
= -1.E-99

### A27
> 1E99*9.999999999
= 9.999999999E 99

### A28 (P2, manual already says; confirms display text only)
> 1E99*10
= |       1................|
note: no error indicator

### A29 (P2, manual already says; confirms display text only)
> -1E99*10
= |       1................|

### A30 (P2, manual already says; confirms display text only)
> 1E-99/10
= 0.

### A31
> 1E-99/2
= 0.

### A32
> 1E50*1E49
= 1.E 99

### A33
> 1E50*1E50
= |       1................|

### A34
> 1234567890.5
= 1234567890.

### A35
> 1234567890.5+0
= 1234567890.

### A36 (P2, manual already says; confirms display text only)
> 1E99
= 1.E 99

### A37
> 1.5E-10
= 1.5E-10

### A38
> 123456789.123
= 123456789.1

### A39
> 0.5-0.5
= 0.

### A40 (service manual check chart says 5.555555555E-01; confirm on this machine)
> 5/9
= 5.555555556E-01

### A41
> 5/9*9
= 5.

### A42
> 5/9*9-5
= -1.E-11

### A43 mantissa has at least 12 digits (expect 1.)
> 1E11+1-1E11
= 1.

### A44 mantissa has no 13th digit (expect 0.)
> 1E12+1-1E12
= 0.

### A45 digits shifted out on add are dropped, not rounded (expect 0.; 1. means rounding)
> 1E11+0.5-1E11
= 0.

### A46 no guard digit below the 12th on subtract (expected 1.E-11; read 1.E-10, see A55 onwards)
> 1-1/3*3
= 1.E-10

### A47 same-exponent subtract keeps all 12 nines of 1/3*3 (expect -1.; -10. means an 11-digit quotient)
> (1/3*3-0.5-0.5)*1E12
= -1.

### A48 division truncates at the 12th digit (expect 0.66; 0.67 means rounding)
> (2/3-0.6666666666)*1E10
= 0.66

### A49 same, other value (expect 0.55; 0.56 means rounding)
> (5/9-0.5555555555)*1E10
= 0.55

### A50 multiplication truncates at the 12th digit (expect -1.; 0. means rounding)
> (2/3*3-2)*1E11
= -1.

### A51 display rounding of an exact half (1.000000001 means half rounds up; 1. means half rounds down)
> 1+5E-10
= 1.000000001

### A52 same for a negative value (-1.000000001 means rounding is on the magnitude)
> -1-5E-10
= -1.000000001

### A53 display rounding carries into a new digit (expect 10.)
> 9.999999999+9E-10
= 10.

### A54 display rounding pushes a 10-digit integer into floating point (expect 1.E 10)
> 9999999999+0.9
= 1.E 10

Add and subtract, after A46. Write `X op Y` for the two operands in source
order. A04 (`X` = 0.999999999999, `Y` = 1) lost one digit of `X` when it was
shifted to align; A46 (`X` = 1, `Y` = 0.999999999999) lost two digits of
`Y`. Candidate explanations: (M1) the second operand is held with 11
digits whether or not it is shifted; (M2) both hold 12 digits but shifting
the second operand drops one digit more than the shift count. A55 and A56
separate them without any shift; A57 and A58 check a shift by two
positions; A59 and A60 ask whether multiply and divide see the same loss.

### A55 second operand, no shift (1. means Y keeps 12 digits, M2; 10. means Y has 11 digits, M1)
> (0.5-1/3*3+0.5)*1E12
= 1.

### A56 same, other value (-0.66 means 12 digits, M2; -0.6 means 11, M1)
> (0.6666666666-2/3)*1E10
= -0.66

### A57 second operand shifted by two (100. means M1 or a plain shift; 1000. means one extra digit per shift, M2)
> (10-1/3*3-9)*1E12
= 1000.

### A58 first operand shifted by two (expect -100.; -1000. means X also loses an extra digit)
> (1/3*3-10+9)*1E12
= -100.

### A59 multiply with two 12-digit operands (-2. means both operands have 12 digits; -11. means the second has 11)
> ((1/3*3)*(1/3*3)-0.5-0.5)*1E12
= -2.

### A60 divide by a 12-digit divisor (0. means 12-digit divisor; 10. means 11)
> (1/(1/3*3)-0.5-0.5)*1E12
= 0.

After A55 to A60. Write `X op Y` for the operands in source order and `d`
for the exponent difference. `Y` keeps 12 digits when no shift is needed
(A55, A56) and multiply and divide see all 12 digits of both operands (A59,
A60). In the two subtractions where `Y` was shifted (A46 d=1, A57 d=2) the
aligned `Y` ended one digit short: the digit in the 12th position was 0
where a 9 belonged. In the additions where `Y` was shifted (A20 d=10, A43
d=11, A51, A53) the 12th position was intact. When `X` is shifted (A04, A58)
nothing extra is lost. Working rule (M8): **in a subtraction where `Y` has
the smaller exponent, the 12th digit of the aligned `Y` is zeroed**; every
other case is a plain truncating shift. A61 to A68 test M8 from the sides
not yet observed; each header gives M8's prediction first.

### A61 subtraction, X shifted, Y has 12 digits (M8: 1.; 10. means Y lost a digit although it was not shifted)
> (0.05-1/3*3+0.95)*1E12
= 1.

### A62 addition, Y 12 digits shifted by one (M8: -1.; -10. means addition zeroes the 12th digit too)
> (1+1/3*3-2)*1E11
= -10.

### A63 addition, X 12 digits shifted by one (M8: -1.)
> (1/3*3+1-2)*1E11
= -1.

### A64 addition, Y shifted by eleven (M8: 9.E 11, the leading 9 lands in the 12th position and stays; 0. means it is zeroed)
> (1E10+1/3*3-1E10)*1E12
= 0.

### A65 subtraction, Y shifted by three (M8: 10000.; 1000. means nothing beyond the shift was lost)
> (100-1/3*3-99)*1E12
= 10000.

### A66 subtraction, Y shifted by one, the digit shifted out is 0 (M8: 0.; -100. means the 12th digit is zeroed only when a non-zero digit fell off)
> (10-(1E10+1)/1E10-9)*1E12
= -100.

### A67 subtraction, Y shifted by eleven (M8: 0.; -9.E 11 means the 12th digit survived as in A64)
> (1E10-1/3*3-1E10)*1E12
= 0.

### A68 subtraction with sixes instead of nines (M8: 100.; 40. means a plain shift)
> (1-2/3-0.3333333333)*1E12
= 40.


Alignment rounding, after A61 to A68. Every reading from A43 on fits one
rule except A68: when the second operand is shifted right, the first digit
dropped is examined and, if it is 5 or more, the last kept digit is
incremented **without carry** (a 9 becomes 0). That reproduces A46, A57,
A62, A64, A65, A67 (all-nines values lose their last 9) and A66 (a dropped
0 changes nothing). It predicts `30.` for A68, which read `40.`: a dropped 6
should have turned the last 6 into a 7. A69 repeats A68; A70 to A77 vary
the last kept digit and the dropped digit independently, using
`(1E11+nn)/1E11` to build 12-digit values ending in the digits `nn`. Each
header gives: the no-rounding value / the rounding value.

### A69 A68 again (plain 40. / rounding 30.)
> (1-2/3-0.3333333333)*1E12
= 40.

### A70 sixes shifted by two (plain 3.333333334E 11 / rounding 3.333333333E 11)
> (10-2/3-9)*1E12
= 3.333333334E 11

### A71 last kept digit 0, dropped 9 (plain 0. / rounding -100.)
> (10-(1E11+9)/1E11-9)*1E12
= 0.

### A72 last kept 9, dropped 1 (both -900.; 0. would mean any dropped digit kills a 9)
> (10-(1E11+91)/1E11-9)*1E12
= -900.

### A73 last kept 9, dropped 5 (plain -900. / rounding without carry 0. / rounding with carry -1000.)
> (10-(1E11+95)/1E11-9)*1E12
= -900.

### A74 last kept 4, dropped 5 (plain -400. / rounding -500.)
> (10-(1E11+45)/1E11-9)*1E12
= -400.

### A75 last kept 4, dropped 4 (control, -400. either way)
> (10-(1E11+44)/1E11-9)*1E12
= -400.

### A76 last kept 4, dropped 9 (plain -400. / rounding -500.)
> (10-(1E11+49)/1E11-9)*1E12
= -400.

### A77 last kept 4, dropped 7 (plain -400. / rounding -500.)
> (10-(1E11+47)/1E11-9)*1E12
= -400.


After A69 to A77: every constructed value shifts with plain truncation,
whatever the kept and dropped digits (A71: kept 0 dropped 9; A73: kept 9
dropped 5; A76: kept 4 dropped 9). So there is no rounding at all in the
alignment, and the six readings that lose a digit (A46, A57, A62, A64, A65,
A67) all have one thing in common: the shifted operand is the value
`1/3*3`. Either that value is special (all nines), or the way it was made
is (a multiplication, where every well-behaved shifted value came from a
division or an addition). A78 to A84 separate the two; A85 and A86 check
that a variable keeps 12 digits, which section D relies on. Headers give
the plain-shift value / the value if the operand loses its last digit.

### A78 all nines from a different multiplication (1.E-11 / 1.E-10)
> 1-2/3*1.5
= 1.E-10

### A79 all nines built without any multiplication (1.E-11 / 1.E-10)
> 1-((1E11-1)/1E11+9E-12)
= 1.E-10

### A80 the 1/3*3 value passed through a division by 1 (1.E-11 / 1.E-10)
> 1-(1/3*3)/1
= 1.E-10

### A81 a product that is not all nines (70. / 100.)
> (1-2/3*1.4-0.0666666666)*1E12
= 70.

### A82 A72's value passed through a multiplication by 1 (-900. / 0.)
> (10-(1E11+91)/1E11*1-9)*1E12
= -900.

### A83 a 13-digit product truncated to 12, then shifted (-100. / -1000.)
> (10+2/3*3-12)*1E12
= -100.

### A84 eleven nines then a 0, passed through a multiplication by 1 (0. / 9.E-11)
> 1-(1E11-1)/1E11*1-1E-11
= 0.

### A85 a variable holds 10 digits (the guard program printed 0): are they truncated or rounded? (-100. truncated / 0. rounded; -1. would mean 12 after all)
> A=1/3*3
= 1.
> (A-0.5-0.5)*1E12
= 0.

### A86 1-A with A from A85 (1.E-10 if A is 0.9999999999; 0. if A is 1)
> 1-A
= 0.

After A78 to A86: the anomaly is a property of the **value**, not of how
it was made. Twelve nines built by addition (A79) or by another product
(A78) lose the extra digit; eleven nines followed by a 0 (A84), ...091
(A82), a 13-digit product cut to 12 (A83) and a non-nines product (A81)
all shift plainly. A85: a variable stores the value rounded to 10 digits
(`1/3*3` becomes exactly 1). A87 to A91 ask what exactly "the value" means:
is it the whole mantissa being nines, or just the last kept digit and the
first dropped digit both being 9? And is it independent of exponent, sign
and of X. Headers: plain / anomaly.

### A87 ends in 99 but is not all nines; kept 9, dropped 9 (-900. / 0.)
> (10-(1E11+99)/1E11-9)*1E12
= -900.

### A88 eleven nines then an 8 (1.E-11 / 1.E-10)
> 1-((1E11-1)/1E11+8E-12)
= 1.E-10

### A89 all nines at exponent 0 instead of -1 (10. / 100.)
> (10-1/3*3*10)*1E11
= 10.

### A90 all nines, negative (-1. / -10.)
> (1-(-1/3*3)-2)*1E11
= -10.

### A91 all nines, X not a power of ten (10. / 100.)
> (1.5-1/3*3-0.5)*1E12
= 100.

After A87 to A91. The condition is narrower and odder than "all nines":
`0.999999999998` is hit (A88) but `9.99999999999` at exponent 0 is not
(A89), and `1.00000000099` is not (A87). Everything hit so far has
exponent -1, a mantissa of at least 999999999998, and loses exactly one
extra digit whatever the other operand (A90, A91). Four last lines close
section A: the exponent (A92), the mantissa threshold (A93, A94) and
whether a non-nine kept digit is touched (A95). Headers: plain / anomaly.

### A92 all nines at exponent -2 (1. / 10.)
> (0.1-1/3*3/10)*1E12
= 1.

### A93 exponent -1, mantissa 999999999995 (1.E-11 / 1.E-10)
> 1-((1E11-1)/1E11+5E-12)
= 1.E-11

### A94 exponent -1, mantissa 999999999997 (1.E-11 / 1.E-10)
> 1-((1E11-1)/1E11+7E-12)
= 1.E-11

### A95 exponent -1, mantissa 666666666669: dropped 9, kept 6 (40. untouched / 30. incremented / 100. zeroed)
> (1-(2/3+3E-12)-0.3333333333)*1E12
= 100.

After A92 to A95 the condition is measured, if not understood: the second
operand has **exponent -1** and the **first dropped digit is 8 or 9**; then
the **last kept digit becomes 0** (a 6 as well as a 9: A95). Dropped 7 or
less does nothing (A93, A94, A68), exponent 0 (A87, A89) and exponent -2
(A92) do nothing. One line remains: is it exponent -1 itself, or the
exponents of the two operands lying on both sides of zero (A92 had both
negative, A87 and A89 both positive)?

### A96 Y at exponent -2, X at exponent 0, dropped 9 (9.E 11 if only exponent -1 is affected / 9.000000001E 11 if crossing zero is the condition)
> (1-1/3*3/10)*1E12
= 9.000000001E 11

A96 read `9.000000001E 11`: the condition is the exponent crossing zero
during alignment, not exponent -1 as such. Section A is closed; the final
rule is in Numeric_Model.md section 5.

---

## B. Power, root and division edges (P1)

Moved here from the former section B; the precedence tests went to
basic/Oracle_Basic.md. What this tells us: how `^` is computed (B07 and B08
already say: through logarithms, a negative base is error 1 whatever the
exponent), its precision (B02 in the basic corpus: `3^4^2` =
`43046720.97`, not 43046721), and the exact overflow, underflow and domain
behaviour of `^`, `√` and `/`. Tests with a second `(X*1E8-INT(X*1E8))*1000`
line ask for the 12-digit value: see the setup at the top of section D.

### B07
> (-2)^3
= |       1................|

### B08
> (-2)^2
= |       1................|

### B10
> 0^0
= 0.

### B11
> 0^2
= 0.

### B12
> 2^0.5
= 1.414213562
> (2^0.5*1E8-INT(2^0.5*1E8))*1000
keys: ( 2^0.5 [SHFT A] 2^0.5 [SHFT S] [ENTER]
= 236.

### B14
> √2
= 1.414213562
> (√2*1E8-INT(√2*1E8))*1000
keys: ( √2 [SHFT A] √2 [SHFT S] [ENTER]
= 237.

### B15
> √2*√2
= 2.
> (√2*√2*1E8-INT(√2*√2*1E8))*1000
keys: ( √2*√2 [SHFT A] √2*√2 [SHFT S] [ENTER]
= 999.

### B17
> 10^-99
= 1.E-99

### B18
> 10^99
= 1.E 99

### B19
> 10^100
= |       1................|

### B20
> 2^10
= 1024.
> (2^10*1E5-INT(2^10*1E5))*1000
= 999.

### B21
> 1.1^100
= 13780.61234
> (1.1^100*1E4-INT(1.1^100*1E4))*1000
= 395.

### B23
> 1/0
= |       1................|

### B27
> 10^2.5
= 316.227766
> (10^2.5*1E6-INT(10^2.5*1E6))*1000
= 12.

### B28 (3^4^2 is 3000 units low: is 4^2 already off? yes, 6 units)
> 4^2
= 16.
> (4^2*1E8-INT(4^2*1E8))*1000
keys: ( 4^2 [SHFT A] 4^2 [SHFT S] [ENTER]
= 940.

### B29 zero base, negative exponent (error 1 as the PC-1500 / 0.)
> 0^-1
= 0.

---

## D. Functions (P1)

Read and closed: decoded in Functions.md, reproduced by pc1500_model.py.
Entries are grouped by function; the last readings are in section E.

Goal: the full 12-digit value of every function at reference points, so
the algorithms can be identified and then reproduced digit for digit. The
display gives 10 rounded digits. The remaining digits come from a second
line that keeps everything inside one expression, because a variable only
holds 10 digits (found when the first guard program printed 0; A85 says how
the 10 are chosen):

    (SIN 1*1E8-INT(SIN 1*1E8))*1000

`X*1E8` moves the point 8 places (exact), INT cuts the integer part, the
difference is the tail of the mantissa beyond the 8th decimal, and `*1000`
makes it readable. All steps are exact under the section A rules (same
exponent, no shift). For SIN 1 it shows `643.72`: digits 8 to 12 of
0.0174524064372. For 2/3 it shows `666.6`, for ATN 1 = 45 exactly it shows
`0.`. Decoding is my job; just write what is displayed. One factor, 1E8,
serves every result between 0.001 and 100; a result outside that range is
first divided by a power of ten (`EXP 10/1E4`), which is exact, so the
reserve keys still apply.

### Setup: two reserve keys, entered once

In RESERVE mode, `NEW` ENTER clears the reserve memory. Then SHFT A, type
the string, ENTER; SHFT S, type the string, ENTER (manual p.41; any two
reservable keys will do, A and S are the manual's example). An `E` inside a
number (`1E8`, `1E11`) is the EXP key. Keystrokes, with spaces only as
separators:

    [MODE] until RESERVE is lit
    N E W [ENTER]
    [SHFT A] * 1 [EXP] 8 - I N T ( [ENTER]          display: A:*1E8-INT(
    [SHFT S] * 1 [EXP] 8 ) ) * 1 0 0 0 [ENTER]      display: S:*1E8))*1000
    [MODE] until RUN is lit

Back in RUN mode, SHFT A and SHFT S insert those strings into the line. Each
function test is then two entries; the `keys:` line under each guard line
gives the keystrokes:

    > SIN 1
    = 1.745240644E-02
    > (SIN 1*1E8-INT(SIN 1*1E8))*1000
    keys: ( SIN 1 [SHFT A] SIN 1 [SHFT S] [ENTER]
    = 643.72

(So SIN 1 is 0.0174524064372 inside the machine: the true value truncated,
where the display rounds the 10th digit up to 4.) B20, B21, B27 and G04,
read before that rule, spell out their own factor.
For a negative result the second line uses ABS, written out in the test.
Guard lines are skipped for errors and exact zeros.

### G01 calibration (expect 999.9)
> (1/3*3*1E8-INT(1/3*3*1E8))*1000
keys: ( 1/3*3 [SHFT A] 1/3*3 [SHFT S] [ENTER]
= 999.9

### G02 calibration (expect 666.6)
> (2/3*1E8-INT(2/3*1E8))*1000
keys: ( 2/3 [SHFT A] 2/3 [SHFT S] [ENTER]
= 666.6

### G03 calibration (expect 91.)
> ((1E11+91)/1E11*1E8-INT((1E11+91)/1E11*1E8))*1000
keys: ( (1E11+91)/1E11 [SHFT A] (1E11+91)/1E11 [SHFT S] [ENTER]
= 91.

### G04 calibration with a custom factor, 1E4 for a result in the thousands (expect 910.)
> (1234.567891*1E4-INT(1234.567891*1E4))*1000
= 910.

Angle mode: D01 records the power-on mode (also needed by the machine
corpus). Section D is all in DEG; RAD and GRAD are in section E.

#### Angle mode

### D01 fresh. Write the lit annunciator (DEG, RAD or GRAD) after NEW, before typing anything
= deg

### D02 before any mode statement
> SIN 30
= 0.5

### D03
> DEGREE
= (nothing, bak to '>' prompt, deg indicator)

#### SIN, COS, TAN in degrees

### D04
> SIN 30
= 0.5
> (SIN 30*1E8-INT(SIN 30*1E8))*1000
keys: ( SIN 30 [SHFT A] SIN 30 [SHFT S] [ENTER]
= 0.1

### D05
> SIN 1
= 1.745240644E-02
> (SIN 1*1E8-INT(SIN 1*1E8))*1000
keys: ( SIN 1 [SHFT A] SIN 1 [SHFT S] [ENTER]
= 643.72

### D06
> COS 60
= 0.5
> (COS 60*1E8-INT(COS 60*1E8))*1000
keys: ( COS 60 [SHFT A] COS 60 [SHFT S] [ENTER]
= 0.1

### D07
> COS 1
= 9.998476952E-01
> (COS 1*1E8-INT(COS 1*1E8))*1000
keys: ( COS 1 [SHFT A] COS 1 [SHFT S] [ENTER]
= 516.

### D08
> TAN 45
= 1.
> (TAN 45*1E8-INT(TAN 45*1E8))*1000
keys: ( TAN 45 [SHFT A] TAN 45 [SHFT S] [ENTER]
= 0.

### D09
> TAN 1
= 1.745506493E-02
> (TAN 1*1E8-INT(TAN 1*1E8))*1000
keys: ( TAN 1 [SHFT A] TAN 1 [SHFT S] [ENTER]
= 492.81

### D10
> TAN 90
= |       1................|

### D11
> SIN 180
= 0.

### D12
> COS 90
= 0.

### D13 (argument reduction with a large angle)
> SIN 720000001
= 1.745240644E-02

### D14 12-digit argument: does the reduction drop its 12th digit like the PC-1500? (25.2 yes / 20.5 no, keeps it)
> SIN (1000/3)
= -4.487991802E-01
> (ABS SIN (1000/3)*1E8-INT(ABS SIN (1000/3)*1E8))*1000
keys: ( ABS SIN (1000/3) [SHFT A] ABS SIN (1000/3) [SHFT S] [ENTER]
= 20.5

### D15 an ordinary cosine (909.7 PC-1500 model / 909.5 exact)
> COS 420.69
= 4.895346491E-01
> (COS 420.69*1E8-INT(COS 420.69*1E8))*1000
keys: ( COS 420.69 [SHFT A] COS 420.69 [SHFT S] [ENTER]
= 909.7

### D16 (110. PC-1500 model / 70. exact)
> TAN 89
= 57.28996163
> (TAN 89*1E8-INT(TAN 89*1E8))*1000
keys: ( TAN 89 [SHFT A] TAN 89 [SHFT S] [ENTER]
= 110.

### D17 small-angle start of the loop (329.2519 both)
> SIN 0.001
= 1.745329252E-05
> (SIN 0.001*1E8-INT(SIN 0.001*1E8))*1000
keys: ( SIN 0.001 [SHFT A] SIN 0.001 [SHFT S] [ENTER]
= 329.2519

#### ASN, ACS, ATN

### D18
> ASN 0.5
= 30.
> (ASN 0.5*1E8-INT(ASN 0.5*1E8))*1000
keys: ( ASN 0.5 [SHFT A] ASN 0.5 [SHFT S] [ENTER]
= 40.

### D19
> ACS 0.5
= 60.
> (ACS 0.5*1E8-INT(ACS 0.5*1E8))*1000
keys: ( ACS 0.5 [SHFT A] ACS 0.5 [SHFT S] [ENTER]
= 960.

### D20
> ATN 1
= 45.
> (ATN 1*1E8-INT(ATN 1*1E8))*1000
keys: ( ATN 1 [SHFT A] ATN 1 [SHFT S] [ENTER]
= 0.

### D21
> ASN 1
= 90.
> (ASN 1*1E8-INT(ASN 1*1E8))*1000
keys: ( ASN 1 [SHFT A] ASN 1 [SHFT S] [ENTER]
= 0.

### D22
> ATN 1E99
= 90.
> (ATN 1E99*1E8-INT(ATN 1E99*1E8))*1000
keys: ( ATN 1E99 [SHFT A] ATN 1E99 [SHFT S] [ENTER]
= 0.

### D23 does 90 - 0.572938697683 inside ATN hit the alignment bug? (240. no / 300. yes) Read 240.: dropped 83, the first digit shifted out is 3
> ATN 100
= 89.4270613
> (ATN 100*1E8-INT(ATN 100*1E8))*1000
keys: ( ATN 100 [SHFT A] ATN 100 [SHFT S] [ENTER]
= 240.

### D24 (490. PC-1500 model) Read 500.: the alignment bug inside ATN's 90 - angle, see D25, D26
> ASN 0.999999999
= 89.99743766
> (ASN 0.999999999*1E8-INT(ASN 0.999999999*1E8))*1000
keys: ( ASN 0.999999999 [SHFT A] ASN 0.999999999 [SHFT S] [ENTER]
= 500.

### D25 D24 without the 90 - angle step: the small angle itself (515.718 PC-1500 model / 515.651 exact; ACS 0.999999999 = 90 - D24)
> ACS 0.999999999
= 2.562345157E-03
> (ACS 0.999999999*1E8-INT(ACS 0.999999999*1E8))*1000
keys: ( ACS 0.999999999 [SHFT A] ACS 0.999999999 [SHFT S] [ENTER]
= 515.718

### D26 D24 through ATN instead of ASN, same small angle (490. PC-1500 model; 500. means the difference is in the shared ATN part)
> ATN 22360.67975
= 89.99743766
> (ATN 22360.67975*1E8-INT(ATN 22360.67975*1E8))*1000
keys: ( ATN 22360.67975 [SHFT A] ATN 22360.67975 [SHFT S] [ENTER]
= 500.

#### LN, LOG, EXP

### D27
> LN 2
= 6.931471806E-01
> (LN 2*1E8-INT(LN 2*1E8))*1000
keys: ( LN 2 [SHFT A] LN 2 [SHFT S] [ENTER]
= 56.

### D28
> LN 10
= 2.302585093
> (LN 10*1E8-INT(LN 10*1E8))*1000
keys: ( LN 10 [SHFT A] LN 10 [SHFT S] [ENTER]
= 299.

### D29
> LN 1.5
= 4.054651081E-01
> (LN 1.5*1E8-INT(LN 1.5*1E8))*1000
keys: ( LN 1.5 [SHFT A] LN 1.5 [SHFT S] [ENTER]
= 810.6

### D30
> LN 9.999999999
= 2.302585093
> (LN 9.999999999*1E8-INT(LN 9.999999999*1E8))*1000
keys: ( LN 9.999999999 [SHFT A] LN 9.999999999 [SHFT S] [ENTER]
= 289.

### D31
> LN 1
= 0.

### D32
> LN 0
= |       1................|

### D33
> LN 1E-99
= -227.9559242

### D34
> LOG 2
= 3.010299957E-01
> (LOG 2*1E8-INT(LOG 2*1E8))*1000
keys: ( LOG 2 [SHFT A] LOG 2 [SHFT S] [ENTER]
= 566.4

### D35
> LOG 1000
= 3.
> (LOG 1000*1E8-INT(LOG 1000*1E8))*1000
keys: ( LOG 1000 [SHFT A] LOG 1000 [SHFT S] [ENTER]
= 0.

### D36
> LOG 1E99
= 99.
> (LOG 1E99*1E8-INT(LOG 1E99*1E8))*1000
keys: ( LOG 1E99 [SHFT A] LOG 1E99 [SHFT S] [ENTER]
= 0.

### D37
> EXP 1
= 2.718281828
> (EXP 1*1E8-INT(EXP 1*1E8))*1000
keys: ( EXP 1 [SHFT A] EXP 1 [SHFT S] [ENTER]
= 844.

### D38
> EXP 0.5
= 1.648721271
> (EXP 0.5*1E8-INT(EXP 0.5*1E8))*1000
keys: ( EXP 0.5 [SHFT A] EXP 0.5 [SHFT S] [ENTER]
= 66.

### D39
> EXP 10
= 22026.46579
> (EXP 10/1E4*1E8-INT(EXP 10/1E4*1E8))*1000
keys: ( EXP 10/1E4 [SHFT A] EXP 10/1E4 [SHFT S] [ENTER]
= 945.

### D40
> EXP 0.001
= 1.0010005
> (EXP 0.001*1E8-INT(EXP 0.001*1E8))*1000
keys: ( EXP 0.001 [SHFT A] EXP 0.001 [SHFT S] [ENTER]
= 16.

### D41
> EXP 230
= 7.722018497E 99

### D42
> EXP 231
= |       1................|

### D43
> EXP LN 10
= 10.
> (EXP LN 10*1E8-INT(EXP LN 10*1E8))*1000
keys: ( EXP LN 10 [SHFT A] EXP LN 10 [SHFT S] [ENTER]
= 984.

### D44
> LN EXP 10
= 10.
> (LN EXP 10*1E8-INT(LN EXP 10*1E8))*1000
keys: ( LN EXP 10 [SHFT A] LN EXP 10 [SHFT S] [ENTER]
= 997.

#### Power

### D45 (979. PC-1500 model / 0. exact)
> 3^16
= 43046721.
> (3^16/1E7*1E8-INT(3^16/1E7*1E8))*1000
keys: ( 3^16/1E7 [SHFT A] 3^16/1E7 [SHFT S] [ENTER]
= 979.

---

## E. Angle modes, DMS and DEG, √ edges, INT and SGN (P1)

Read and closed: decoded in Functions.md, reproduced by pc1500_model.py.

The last readings for the math layer: the RAD and GRAD conversions, the
machine's π, DMS and DEG, √ at its edges, and INT and SGN, which depend on
the 12-digit representation. Same reserve keys as section D. Headers give
the outcomes that decide something; "model" is math/pc1500_model.py with
its PC-1211 switches on. The RAD and GRAD tests run in order and E06 ends
back in DEG.

### E01 π, the stored constant (359. rounded, as the PC-1500 / 358. truncated)
> π
= 3.141592654
> (π*1E8-INT(π*1E8))*1000
keys: ( π [SHFT A] π [SHFT S] [ENTER]
= 359.

### E02 RAD, input conversion (discovery: the PC-1500 rounds after converting). After RADIAN, write the annunciator
> RADIAN
= [RAD INDICATOR]
> SIN 1
=  8.414709848E-01
> (SIN 1*1E8-INT(SIN 1*1E8))*1000
keys: ( SIN 1 [SHFT A] SIN 1 [SHFT S] [ENTER]
= 481.3

### E03 RAD, does π convert to exactly 180 degrees? (0. yes / a tiny number no)
> SIN π
= 0.

### E04 RAD, output conversion (339.7 is the true value truncated)
> ATN 1
= 7.853981634E-01
> (ATN 1*1E8-INT(ATN 1*1E8))*1000
keys: ( ATN 1 [SHFT A] ATN 1 [SHFT S] [ENTER]
= 339.7

### E05 GRAD, input conversion: 50 x 0.9 = 45 (118.8 model of SIN 45 degrees / 118.6 exact)
> GRAD
= [GRAD INDICATOR]
> SIN 50
= 7.071067812E-01
> (SIN 50*1E8-INT(SIN 50*1E8))*1000
keys: ( SIN 50 [SHFT A] SIN 50 [SHFT S] [ENTER]
= 118.8

### E06 GRAD, output conversion (0. model), then back to DEG
> ATN 0.5
= 29.51672353
> (ATN 0.5*1E8-INT(ATN 0.5*1E8))*1000
keys: ( ATN 0.5 [SHFT A] ATN 0.5 [SHFT S] [ENTER]
= 0.
> DEGREE
= [DEG INDICATOR]

### E07 DMS 12.345 is 12°20'42" (0. if exactly 12.2042)
> DMS 12.345
= 12.2042
> (DMS 12.345*1E8-INT(DMS 12.345*1E8))*1000
keys: ( DMS 12.345 [SHFT A] DMS 12.345 [SHFT S] [ENTER]
= 0.

### E08 DMS 0.999999999 is 0°59'59.9999964" (964. exact)
> DMS 0.999999999
= 5.959999996E-01
> (DMS 0.999999999*1E8-INT(DMS 0.999999999*1E8))*1000
keys: ( DMS 0.999999999 [SHFT A] DMS 0.999999999 [SHFT S] [ENTER]
= 964.

### E09 DMS of a negative angle (-1.3 sign kept outside / anything else)
> DMS -1.5
= -1.3

### E10 DEG 12.345678 is 12°34'56.78" (880. truncated / 890. rounded)
> DEG 12.345678
= 12.58243889
> (DEG 12.345678*1E8-INT(DEG 12.345678*1E8))*1000
keys: ( DEG 12.345678 [SHFT A] DEG 12.345678 [SHFT S] [ENTER]
= 880.

### E11 DEG with 60 minutes (2. computed / an error)
> DEG 1.6
= 2.

### E12 √ of a negative number (which error)
> √-1
= |       1................|

### E13 √ with an odd exponent at the top of the range (16. model)
> √1E99
= 3.16227766E 49
> (√1E99/1E49*1E8-INT(√1E99/1E49*1E8))*1000
keys: ( √1E99/1E49 [SHFT A] √1E99/1E49 [SHFT S] [ENTER]
= 16.

### E14 INT of a negative number (-1. floor / 0. truncation)
> INT -0.5
= -1.

### E15 INT sees the 12 digits: 2/3*3 is 1.99999999999 (1. / 2. if it rounds first)
> INT (2/3*3)
= 1.

### E16 SGN of zero and of the smallest negative number (0. and -1.)
> SGN 0
= 0.
> SGN -1E-99
= -1.

---

## F. USING, comparison, number to integer (P1)

The last places where basic hands a number to math: formatting with USING,
comparing, and turning a number into an integer (an index, a line number).
Each depends on the 12-digit value: 2/3*3 is 1.99999999999, which the
display rounds to 2. Every answer is on the display, no guard readings.
The manual says USING truncates and that overflowing a format is error 6;
it does not say whether it truncates the 12 digits or the 10 displayed.

### F01 USING truncates which digits (1.99 the 12 digits / 2.00 rounded to 10 first)
10 USING "##.##"
20 PRINT 2/3*3
30 PRINT 99.996
40 PRINT 0.004
RUN
= 2.00
= |       6................|
= 0.00

### F02 USING and the minus sign. Write all 24 columns between | |.
10 USING "##.##"
20 PRINT 1.5
30 PRINT -1.5
40 PRINT -12.5
50 PRINT 100
RUN
= |                    1.50|
= |                   -1.50|
= |       6................|
= |       6................|

### F03 USING, floating format (1.99E 00 / 2.00E 00)
10 USING "#.##^"
20 PRINT 2/3*3
30 PRINT -1E-99
40 PRINT 9.999E99
RUN
=  2.00E 00
= -1.00E-99
=  9.99E 99

### F04 Comparison sees 12 digits (LESS / EQUAL), and a FOR limit (1. only / 1. and 2.)
10 IF 2/3*3=2 PRINT "EQUAL"
20 IF 2/3*3<2 PRINT "LESS"
30 FOR I=1 TO 2/3*3:PRINT I:NEXT I
40 PRINT "END"
RUN
(write every displayed line, one per = ; add lines if needed)
= LESS
= 1.
= 2.
= END

### F05 Index from a number (5. truncated / 6. rounded), then the edges
(RUN mode does not accept `:`, so one assignment per line)
> A=5
> B=6
> C=7
> A(2/3*3)
= 6.
> A(1.5)
= 5.
> A(2.9)
= 6.
> A(0)
= |       4................|
> A(-1)
= |       4................|

### F06 Line number from a number (9 truncated / 10 rounded)
5 GOTO 2/3*3*5
9 PRINT 9:END
10 PRINT 10:END
RUN
= 10.

### F07 USING rounds or truncates (1.23 truncated / 1.24 rounded; the manual says 123.456 for line 60)
F01 (99.996 is error 6 under ##.##) says fixed formats round, F03 (9.999E99
shows 9.99E 99) says the floating format truncates.
10 USING "##.##"
20 PRINT 1.236
30 USING "#.##^"
40 PRINT 1.236
50 USING "#######.###"
60 PRINT 123.4567891
RUN
= 1.23
= 1.23E 00
= 123.456

### F08 Overflow under ##.## (rounded at the format: 99.99, 99.99, error 6 / one # kept for the sign: error 6 from 10 up)
F01 line 30 (99.996, error 6, confirmed) against F07 (digits truncated). After
an error, type `GOTO` and the next line number.
10 USING "##.##":PRINT 99.991
20 USING "##.##":PRINT 99.994
30 USING "##.##":PRINT 99.995
40 USING "##.##":PRINT 10
RUN
= |       6................|
= |       6................|
= |       6................|
= |       6................|
