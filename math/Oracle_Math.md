# PC-1211 Oracle Corpus: math

Measurements on a real PC-1211 that pin down the number representation,
the four operations, the display, the mathematical functions, USING,
comparison and number to integer. Every `=` line was read on the machine's
display.

All sections are read. `python3 math/reference.py` replays every line
of this file and compares the result with the reading; it matches them
all. The rules are in Numbers.md (numbers, arithmetic, display,
USING, comparison, number to integer) and Functions.md (functions). The
companion corpora are basic/Oracle_Basic.md (expressions, statements) and
machine/Oracle_Machine.md (modes, memory, listing).

| section | content |
|---|---|
| MA | number display and precision, the four operations |
| MB | `^`, `√` and `/` at their edges |
| MC | functions in DEG mode, with 12-digit guard readings |
| MD | angle modes, π, DMS and DEG, √ edges, INT and SGN |
| ME | USING, comparison, number to integer (short programs) |

Test IDs carry the corpus: M for math, B for basic, U for the machine
corpus (MC18, BA02, UA01). Each header states the question and the
outcomes that decide it.

## How to record

* Immediate tests: in RUN mode type the line after `>`, press ENTER, write
  what the display shows after `=`. Numbers are right-justified; leading
  spaces and `|` bars are not needed. Write the number exactly, including
  the trailing point (`512.`, `-4.`, `0.25`). An error shows as the code
  followed by dots: write `1....` for error 1. RUN mode takes one
  statement per line (no `:`).
* Program tests: in PRO mode enter the numbered lines, switch to RUN, type
  `RUN`, ENTER. Each `=` line is one display content. Press ENTER after each
  PRINT to continue. When the layout matters the test says so: then write
  the full 24 columns between two `|` characters, counting spaces.
* Also note the annunciators when a test asks for them (DEG, RAD, GRAD, E).
* "fresh" means `NEW` then `CLEAR` first.
* `π` and `√` are the machine's own keys.
* Do not fix what looks like a typo in a test. If a line does not enter, or
  the machine refuses it, write `REFUSED` and what the display shows.

### Guard readings: the 12 digits

The display gives 10 rounded digits. The remaining digits come from a
second line that keeps everything inside one expression, because a
variable only holds 10 digits (MA85):

    (SIN 1*1E8-INT(SIN 1*1E8))*1000

`X*1E8` moves the point 8 places (exact), INT cuts the integer part, the
difference is the tail of the mantissa beyond the 8th decimal, and `*1000`
makes it readable. All steps are exact under the section MA rules (same
exponent, no shift). For SIN 1 it shows `643.72`: digits 8 to 12 of
0.0174524064372. One factor, 1E8, serves every result between 0.001 and
100; a result outside that range is first divided by a power of ten
(`EXP 10/1E4`), which is exact. For a negative result the line uses ABS.
Guard lines are skipped for errors and exact zeros. MB11, MB12, MB14 and MC04,
read before this rule, spell out their own factor.

### Setup: two reserve keys, entered once

In RESERVE mode, `NEW` ENTER clears the reserve memory. Then SHFT A, type
the string, ENTER; SHFT S, type the string, ENTER (manual p.41; any two
reservable keys will do, A and S are the manual's example). An `E` inside a
number (`1E8`, `1E11`) is the EXP key; `ᴇ` is the EXP key where no digit
follows it (`1ᴇ`). Keystrokes, with spaces only as
separators:

    [MODE] until RESERVE is lit
    N E W [ENTER]
    [SHFT A] * 1 [EXP] 8 - I N T ( [ENTER]          display: A:*1E8-INT(
    [SHFT S] * 1 [EXP] 8 ) ) * 1 0 0 0 [ENTER]      display: S:*1E8))*1000
    [MODE] until RUN is lit

Back in RUN mode, SHFT A and SHFT S insert those strings into the line. The
`keys:` line under each guard line gives the keystrokes:

    > SIN 1
    = 1.745240644E-02
    > (SIN 1*1E8-INT(SIN 1*1E8))*1000
    keys: ( SIN 1 [SHFT A] SIN 1 [SHFT S] [ENTER]
    = 643.72

---

## MA. Number display and precision

Whether the machine truncates or rounds at the 10th digit, whether it keeps
guard digits internally, and the display format at every boundary of the
manual's display rules (page 15). MA43 to MA96 and MA101 to MA115 narrowed
down the add bug step by step; the rule, and which readings decided it, are in
Numbers.md section 5.

### MA01 fresh
> 1/3
= |         3.333333333E-01|

### MA02
> 2/3
= 6.666666667E-01

### MA03
> 1/3*3
= 1.

### MA04
> 1/3*3-1
= -1.E-11

### MA05
> 2/3*3-2
= -1.E-11

### MA06
> 1/7
= 1.428571429E-01

### MA07
> 1/7*7-1
= -1.E-11

### MA08
> 0.1+0.2
= 0.3

### MA09
> 0.1+0.2-0.3
= 0.

### MA10
> 9999999999
= 9999999999.

### MA11
> 9999999999+1
= 1.E 10

### MA12 (display format, as the manual says)
> 1E10
= 1.E 10

### MA13
> 123456.789*1000
= 123456789.

### MA14
> 100000*100000
= 1.E 10

### MA15 (display format, as the manual says)
> 0.000000001
= 0.000000001

### MA16 (display format, as the manual says)
> 0.0000000001
= 1.E-10

### MA17
> -0.000001
= -0.000001

### MA18
> 1E-5
= 0.00001

### MA19
> 5E-3
= 0.005

### MA20
> 1E10+1-1E10
= 1.

### MA21
> 1E10+1
= 1.E 10

### MA22 (display format, as the manual says)
> 12345678901
= 1.23456789E 10

### MA23 (display format, as the manual says)
> 1.23456789012
= 1.23456789

### MA24
> 1.5E-99*2
= 3.E-99

### MA25
> 0*-1
= 0.

### MA26
> -1E-99
= -1.E-99

### MA27
> 1E99*9.999999999
= 9.999999999E 99

### MA28 (display format, as the manual says)
> 1E99*10
= |       1................|
note: no error indicator

### MA29 (display format, as the manual says)
> -1E99*10
= |       1................|

### MA30 (display format, as the manual says)
> 1E-99/10
= 0.

### MA31
> 1E-99/2
= 0.

### MA32
> 1E50*1E49
= 1.E 99

### MA33
> 1E50*1E50
= |       1................|

### MA34
> 1234567890.5
= 1234567890.

### MA35
> 1234567890.5+0
= 1234567890.

### MA36 (display format, as the manual says)
> 1E99
= 1.E 99

### MA37
> 1.5E-10
= 1.5E-10

### MA38
> 123456789.123
= 123456789.1

### MA39
> 0.5-0.5
= 0.

### MA40 (service manual check chart says 5.555555555E-01; confirm on this machine)
> 5/9
= 5.555555556E-01

### MA41
> 5/9*9
= 5.

### MA42
> 5/9*9-5
= -1.E-11

### MA43 mantissa has at least 12 digits (expect 1.)
> 1E11+1-1E11
= 1.

### MA44 mantissa has no 13th digit (expect 0.)
> 1E12+1-1E12
= 0.

### MA45 digits shifted out on add are dropped, not rounded (expect 0.; 1. means rounding)
> 1E11+0.5-1E11
= 0.

### MA46 no guard digit below the 12th on subtract (expected 1.E-11; read 1.E-10, see MA55 onwards)
> 1-1/3*3
= 1.E-10

### MA47 same-exponent subtract keeps all 12 nines of 1/3*3 (expect -1.; -10. means an 11-digit quotient)
> (1/3*3-0.5-0.5)*1E12
= -1.

### MA48 division truncates at the 12th digit (expect 0.66; 0.67 means rounding)
> (2/3-0.6666666666)*1E10
= 0.66

### MA49 same, other value (expect 0.55; 0.56 means rounding)
> (5/9-0.5555555555)*1E10
= 0.55

### MA50 multiplication truncates at the 12th digit (expect -1.; 0. means rounding)
> (2/3*3-2)*1E11
= -1.

### MA51 display rounding of an exact half (1.000000001 means half rounds up; 1. means half rounds down)
> 1+5E-10
= 1.000000001

### MA52 same for a negative value (-1.000000001 means rounding is on the magnitude)
> -1-5E-10
= -1.000000001

### MA53 display rounding carries into a new digit (expect 10.)
> 9.999999999+9E-10
= 10.

### MA54 display rounding pushes a 10-digit integer into floating point (expect 1.E 10)
> 9999999999+0.9
= 1.E 10

### MA55 second operand, no shift (1. means Y keeps 12 digits, M2; 10. means Y has 11 digits, M1)
> (0.5-1/3*3+0.5)*1E12
= 1.

### MA56 same, other value (-0.66 means 12 digits, M2; -0.6 means 11, M1)
> (0.6666666666-2/3)*1E10
= -0.66

### MA57 second operand shifted by two (100. means M1 or a plain shift; 1000. means one extra digit per shift, M2)
> (10-1/3*3-9)*1E12
= 1000.

### MA58 first operand shifted by two (expect -100.; -1000. means X also loses an extra digit)
> (1/3*3-10+9)*1E12
= -100.

### MA59 multiply with two 12-digit operands (-2. means both operands have 12 digits; -11. means the second has 11)
> ((1/3*3)*(1/3*3)-0.5-0.5)*1E12
= -2.

### MA60 divide by a 12-digit divisor (0. means 12-digit divisor; 10. means 11)
> (1/(1/3*3)-0.5-0.5)*1E12
= 0.

### MA61 subtraction, X shifted, Y has 12 digits (M8: 1.; 10. means Y lost a digit although it was not shifted)
> (0.05-1/3*3+0.95)*1E12
= 1.

### MA62 addition, Y 12 digits shifted by one (M8: -1.; -10. means addition zeroes the 12th digit too)
> (1+1/3*3-2)*1E11
= -10.

### MA63 addition, X 12 digits shifted by one (M8: -1.)
> (1/3*3+1-2)*1E11
= -1.

### MA64 addition, Y shifted by eleven (M8: 9.E 11, the leading 9 lands in the 12th position and stays; 0. means it is zeroed)
> (1E10+1/3*3-1E10)*1E12
= 0.

### MA65 subtraction, Y shifted by three (M8: 10000.; 1000. means nothing beyond the shift was lost)
> (100-1/3*3-99)*1E12
= 10000.

### MA66 subtraction, Y shifted by one, the digit shifted out is 0 (M8: 0.; -100. means the 12th digit is zeroed only when a non-zero digit fell off)
> (10-(1E10+1)/1E10-9)*1E12
= -100.

### MA67 subtraction, Y shifted by eleven (M8: 0.; -9.E 11 means the 12th digit survived as in MA64)
> (1E10-1/3*3-1E10)*1E12
= 0.

### MA68 subtraction with sixes instead of nines (M8: 100.; 40. means a plain shift)
> (1-2/3-0.3333333333)*1E12
= 40.

### MA69 MA68 again (plain 40. / rounding 30.)
> (1-2/3-0.3333333333)*1E12
= 40.

### MA70 sixes shifted by two (plain 3.333333334E 11 / rounding 3.333333333E 11)
> (10-2/3-9)*1E12
= 3.333333334E 11

### MA71 last kept digit 0, dropped 9 (plain 0. / rounding -100.)
> (10-(1E11+9)/1E11-9)*1E12
= 0.

### MA72 last kept 9, dropped 1 (both -900.; 0. would mean any dropped digit kills a 9)
> (10-(1E11+91)/1E11-9)*1E12
= -900.

### MA73 last kept 9, dropped 5 (plain -900. / rounding without carry 0. / rounding with carry -1000.)
> (10-(1E11+95)/1E11-9)*1E12
= -900.

### MA74 last kept 4, dropped 5 (plain -400. / rounding -500.)
> (10-(1E11+45)/1E11-9)*1E12
= -400.

### MA75 last kept 4, dropped 4 (control, -400. either way)
> (10-(1E11+44)/1E11-9)*1E12
= -400.

### MA76 last kept 4, dropped 9 (plain -400. / rounding -500.)
> (10-(1E11+49)/1E11-9)*1E12
= -400.

### MA77 last kept 4, dropped 7 (plain -400. / rounding -500.)
> (10-(1E11+47)/1E11-9)*1E12
= -400.

### MA78 all nines from a different multiplication (1.E-11 / 1.E-10)
> 1-2/3*1.5
= 1.E-10

### MA79 all nines built without any multiplication (1.E-11 / 1.E-10)
> 1-((1E11-1)/1E11+9E-12)
= 1.E-10

### MA80 the 1/3*3 value passed through a division by 1 (1.E-11 / 1.E-10)
> 1-(1/3*3)/1
= 1.E-10

### MA81 a product that is not all nines (70. / 100.)
> (1-2/3*1.4-0.0666666666)*1E12
= 70.

### MA82 MA72's value passed through a multiplication by 1 (-900. / 0.)
> (10-(1E11+91)/1E11*1-9)*1E12
= -900.

### MA83 a 13-digit product truncated to 12, then shifted (-100. / -1000.)
> (10+2/3*3-12)*1E12
= -100.

### MA84 eleven nines then a 0, passed through a multiplication by 1 (0. / 9.E-11)
> 1-(1E11-1)/1E11*1-1E-11
= 0.

### MA85 a variable holds 10 digits (the guard program printed 0): are they truncated or rounded? (-100. truncated / 0. rounded; -1. would mean 12 after all)
> A=1/3*3
= 1.
> (A-0.5-0.5)*1E12
= 0.

### MA86 1-A with A from MA85 (1.E-10 if A is 0.9999999999; 0. if A is 1)
> 1-A
= 0.

### MA87 ends in 99 but is not all nines; kept 9, dropped 9 (-900. / 0.)
> (10-(1E11+99)/1E11-9)*1E12
= -900.

### MA88 eleven nines then an 8 (1.E-11 / 1.E-10)
> 1-((1E11-1)/1E11+8E-12)
= 1.E-10

### MA89 all nines at exponent 0 instead of -1 (10. / 100.)
> (10-1/3*3*10)*1E11
= 10.

### MA90 all nines, negative (-1. / -10.)
> (1-(-1/3*3)-2)*1E11
= -10.

### MA91 all nines, X not a power of ten (10. / 100.)
> (1.5-1/3*3-0.5)*1E12
= 100.

### MA92 all nines at exponent -2 (1. / 10.)
> (0.1-1/3*3/10)*1E12
= 1.

### MA93 exponent -1, mantissa 999999999995 (1.E-11 / 1.E-10)
> 1-((1E11-1)/1E11+5E-12)
= 1.E-11

### MA94 exponent -1, mantissa 999999999997 (1.E-11 / 1.E-10)
> 1-((1E11-1)/1E11+7E-12)
= 1.E-11

### MA95 exponent -1, mantissa 666666666669: dropped 9, kept 6 (40. untouched / 30. incremented / 100. zeroed)
> (1-(2/3+3E-12)-0.3333333333)*1E12
= 100.

### MA96 Y at exponent -2, X at exponent 0, dropped 9 (9.E 11 if only exponent -1 is affected / 9.000000001E 11 if crossing zero is the condition)
> (1-1/3*3/10)*1E12
= 9.000000001E 11

### MA97 overflow threshold: a 12-digit value above 9.999999999E99 inside an expression (9.E 99 if only exponent 100 is an error / error 1 if the 10-digit maximum is the limit)
> 9.999999999E99+9E89-1E99
= 9.E 99

### MA98 the same 12-digit value shown directly: rounding to 10 digits carries into exponent 100 (error 1 if rounding can overflow / 9.999999999E 99 if the display clamps)
> 9.999999999E99+9E89
= |       1................|

### MA99 the MA98 value stored in a memory: does the store overflow, and what does A hold afterwards? (error 1, then 5. if the store is abandoned / error 1, then something else if A was written / no error if the store clamps or truncates)
> A=5
= 5.
> A=9.999999999E99+9E89
= |       1................|
> A
= 5.

### MA100 a 3-digit exponent typed (1.E 99: only the last 2 exponent digits count, as the manual says / error 1: the whole exponent counts)
> 1E199
= 1.E 99

#### The second half of the add bug (found through BC27 of the basic corpus)

Every line below is exact in 12 digits, so the first value in a header is
the true result and any other value means the machine dropped a digit.
Operands are typed directly: `1+4E-10` is 1.0000000004 (eleven digits),
`700/9` is 77.7777777777 (twelve digits ending in 7).

What the readings closed. When the first operand is the smaller one and
both are on the same side of 1, each operand loses its 12th aligned digit:
`1.0000000004 + 30` gives 31 (MA101), and the second operand loses its own
last digit too (MA107, MA113). The sign and the operation do not matter
(MA102, MA103), nor the shift distance (MA104, MA110), nor the side of 1
(MA105), nor the digit shifted out (MA109), nor the 11th digit of the second
operand (MA114). Only the second operand's last digit does: ending in 0, 1
or 7 the digits are lost, ending in 8 or 9 they are kept (MA106, MA108,
MA112). The second operand loses its digit even when the first one is too
small to count (MA115). MA111: the first half of the bug (MA46 to MA96)
costs both operands their 12th digit as well, so the two halves are one
rule (Numbers.md section 5).

### MA101 -1.0000000004 + 30, the add inside BC27 with simple operands (exact 9.999999996E-01 / dropped 1.)
> -1-4E-10+30-28
= 1.

### MA102 positive first operand, 30 subtracted (exact -9.999999996E-01 / dropped -1.)
> 1+4E-10-30+28
= -1.

### MA103 positive first operand, 30 added (exact -9.999999996E-01 / dropped -1.)
> 1+4E-10+30-32
= -1.

### MA104 first operand shifted by two places, 1.234567891 + 100 (exact 0.234567891 / dropped 0.23456789)
> 1.234567891+100-101
= 0.23456789

### MA105 both operands below 1, -0.010000000004 + 0.3 (exact 9.999999996E-03 / dropped 0.01)
> -0.01-4E-12+0.3-0.28
= 0.01

### MA106 second operand ends in 8, -1.0000000009 + 88.8888888888 (exact 8.888888879E-01 / dropped 8.888888888E-01)
> -1-9E-10+800/9-87
= 8.888888879E-01

### MA107 second operand ends in 7, -1.0000000004 + 77.7777777777 (exact 7.777777773E-01 / dropped 7.777777777E-01 / 0.777777777 if the second operand loses its 12th digit too)
> -1-4E-10+700/9-76
=  0.777777777

### MA108 second operand ends in 9, -1.0000000004 + 99.9999999999 (exact 9.999999995E-01 / dropped 9.999999999E-01)
> -1-4E-10+100/3*3-98
= 9.999999995E-01

### MA109 first operand -1.71428571428: an 8 is shifted out, the 2 before it should stay (exact 2.857142858E-01 / dropped 0.285714286 / 2.857142852E-01 if the 8 stays in the last place)
> -12/7+30-28
= 0.285714286

### MA110 first operand shifted by eleven places, 1 + 1E11: the mirror of MA43 (exact 1. / dropped 0.)
> 1+1E11-1E11
= 0.

### MA111 the first quirk (Numbers.md section 5) with a first operand whose 12th digit is not 0, 11.1111111111 - 0.999999999999 (1.111111121E-01 as section 5 says / 0.111111112 if the first operand loses its 12th digit too / 1.111111112E-01 if the quirk does not fire)
> 100/9-1/3*3-10
= 0.111111112

### MA112 both operands below 1 and the second ends in 8, -0.010000000004 + 0.888888888888 (exact 8.888888884E-03 / dropped 8.888888888E-03)
> -0.01-4E-12+8/9-0.87
= 8.888888884E-03

### MA113 second operand ends in 1, -1.0000000004 + 11.1111111111 (exact 1.111111107E-01 / dropped 1.111111111E-01 / 0.111111111 if the second operand loses its 12th digit too)
> -1-4E-10+100/9-10
= 0.111111111

### MA114 second operand 30.000000001, 12th digit 0 and 11th digit 1 (exact 6.E-10 / dropped 0.000000001)
> -1-4E-10+(30+1E-9)-29
= 0.000000001

### MA115 a first operand so small that it vanishes, 1E-20 + 0.666666666666: does the second operand still lose its 12th digit? (kept 6.6E-11 / dropped 6.E-11)
> 1E-20+2/3-0.6666666666
= 6.E-11

### MA116 a second point in a number (1.2: ignored / an error)
> 1..2
= 1.2

### MA117 EXP with no exponent digits (1.: the exponent 0 / an error)
> 1ᴇ
= 1.

### MA118 a third point (1.23: every point after the first ignored / 1.2: only a doubled point merges)
> 1.2.3
= 1.23

### MA119 EXP and a sign with no digits (1.: the exponent 0 / an error)
> 1ᴇ-
= 1.

---

## MB. Power, root and division edges

How `^` is computed, its precision (basic corpus BA02: `3^4^2` =
`43046720.97`, not 43046721), and the overflow, underflow and domain
behaviour of `^`, `√` and `/`.

### MB01
> (-2)^3
= |       1................|

### MB02
> (-2)^2
= |       1................|

### MB03
> 0^0
= 0.

### MB04
> 0^2
= 0.

### MB05
> 2^0.5
= 1.414213562
> (2^0.5*1E8-INT(2^0.5*1E8))*1000
keys: ( 2^0.5 [SHFT A] 2^0.5 [SHFT S] [ENTER]
= 236.

### MB06
> √2
= 1.414213562
> (√2*1E8-INT(√2*1E8))*1000
keys: ( √2 [SHFT A] √2 [SHFT S] [ENTER]
= 237.

### MB07
> √2*√2
= 2.
> (√2*√2*1E8-INT(√2*√2*1E8))*1000
keys: ( √2*√2 [SHFT A] √2*√2 [SHFT S] [ENTER]
= 999.

### MB08
> 10^-99
= 1.E-99

### MB09
> 10^99
= 1.E 99

### MB10
> 10^100
= |       1................|

### MB11
> 2^10
= 1024.
> (2^10*1E5-INT(2^10*1E5))*1000
= 999.

### MB12
> 1.1^100
= 13780.61234
> (1.1^100*1E4-INT(1.1^100*1E4))*1000
= 395.

### MB13
> 1/0
= |       1................|

### MB14
> 10^2.5
= 316.227766
> (10^2.5*1E6-INT(10^2.5*1E6))*1000
= 12.

### MB15 (3^4^2 is 3000 units low: is 4^2 already off? yes, 6 units)
> 4^2
= 16.
> (4^2*1E8-INT(4^2*1E8))*1000
keys: ( 4^2 [SHFT A] 4^2 [SHFT S] [ENTER]
= 940.

### MB16 zero base, negative exponent (error 1 as the PC-1500 / 0.)
> 0^-1
= 0.

---

## MC. Functions

The full 12-digit value of every function at reference points, in DEG
mode, so that the algorithms could be identified and reproduced digit for
digit. Each point has a display reading and a guard reading. MC01 to MC04
calibrate the guard line itself.

#### Calibration

### MC01 calibration (expect 999.9)
> (1/3*3*1E8-INT(1/3*3*1E8))*1000
keys: ( 1/3*3 [SHFT A] 1/3*3 [SHFT S] [ENTER]
= 999.9

### MC02 calibration (expect 666.6)
> (2/3*1E8-INT(2/3*1E8))*1000
keys: ( 2/3 [SHFT A] 2/3 [SHFT S] [ENTER]
= 666.6

### MC03 calibration (expect 91.)
> ((1E11+91)/1E11*1E8-INT((1E11+91)/1E11*1E8))*1000
keys: ( (1E11+91)/1E11 [SHFT A] (1E11+91)/1E11 [SHFT S] [ENTER]
= 91.

### MC04 calibration with a custom factor, 1E4 for a result in the thousands (expect 910.)
> (1234.567891*1E4-INT(1234.567891*1E4))*1000
= 910.

#### Angle mode

### MC05 fresh. Write the lit annunciator (DEG, RAD or GRAD) after NEW, before typing anything
= deg

### MC06 before any mode statement
> SIN 30
= 0.5

### MC07
> DEGREE
= (nothing, bak to '>' prompt, deg indicator)

#### SIN, COS, TAN in degrees

### MC08
> SIN 30
= 0.5
> (SIN 30*1E8-INT(SIN 30*1E8))*1000
keys: ( SIN 30 [SHFT A] SIN 30 [SHFT S] [ENTER]
= 0.1

### MC09
> SIN 1
= 1.745240644E-02
> (SIN 1*1E8-INT(SIN 1*1E8))*1000
keys: ( SIN 1 [SHFT A] SIN 1 [SHFT S] [ENTER]
= 643.72

### MC10
> COS 60
= 0.5
> (COS 60*1E8-INT(COS 60*1E8))*1000
keys: ( COS 60 [SHFT A] COS 60 [SHFT S] [ENTER]
= 0.1

### MC11
> COS 1
= 9.998476952E-01
> (COS 1*1E8-INT(COS 1*1E8))*1000
keys: ( COS 1 [SHFT A] COS 1 [SHFT S] [ENTER]
= 516.

### MC12
> TAN 45
= 1.
> (TAN 45*1E8-INT(TAN 45*1E8))*1000
keys: ( TAN 45 [SHFT A] TAN 45 [SHFT S] [ENTER]
= 0.

### MC13
> TAN 1
= 1.745506493E-02
> (TAN 1*1E8-INT(TAN 1*1E8))*1000
keys: ( TAN 1 [SHFT A] TAN 1 [SHFT S] [ENTER]
= 492.81

### MC14
> TAN 90
= |       1................|

### MC15
> SIN 180
= 0.

### MC16
> COS 90
= 0.

### MC17 (argument reduction with a large angle)
> SIN 720000001
= 1.745240644E-02

### MC18 12-digit argument: does the reduction drop its 12th digit like the PC-1500? (25.2 yes / 20.5 no, keeps it)
> SIN (1000/3)
= -4.487991802E-01
> (ABS SIN (1000/3)*1E8-INT(ABS SIN (1000/3)*1E8))*1000
keys: ( ABS SIN (1000/3) [SHFT A] ABS SIN (1000/3) [SHFT S] [ENTER]
= 20.5

### MC19 an ordinary cosine (909.7 PC-1500 model / 909.5 exact)
> COS 420.69
= 4.895346491E-01
> (COS 420.69*1E8-INT(COS 420.69*1E8))*1000
keys: ( COS 420.69 [SHFT A] COS 420.69 [SHFT S] [ENTER]
= 909.7

### MC20 (110. PC-1500 model / 70. exact)
> TAN 89
= 57.28996163
> (TAN 89*1E8-INT(TAN 89*1E8))*1000
keys: ( TAN 89 [SHFT A] TAN 89 [SHFT S] [ENTER]
= 110.

### MC21 small-angle start of the loop (329.2519 both)
> SIN 0.001
= 1.745329252E-05
> (SIN 0.001*1E8-INT(SIN 0.001*1E8))*1000
keys: ( SIN 0.001 [SHFT A] SIN 0.001 [SHFT S] [ENTER]
= 329.2519

#### ASN, ACS, ATN

### MC22
> ASN 0.5
= 30.
> (ASN 0.5*1E8-INT(ASN 0.5*1E8))*1000
keys: ( ASN 0.5 [SHFT A] ASN 0.5 [SHFT S] [ENTER]
= 40.

### MC23
> ACS 0.5
= 60.
> (ACS 0.5*1E8-INT(ACS 0.5*1E8))*1000
keys: ( ACS 0.5 [SHFT A] ACS 0.5 [SHFT S] [ENTER]
= 960.

### MC24
> ATN 1
= 45.
> (ATN 1*1E8-INT(ATN 1*1E8))*1000
keys: ( ATN 1 [SHFT A] ATN 1 [SHFT S] [ENTER]
= 0.

### MC25
> ASN 1
= 90.
> (ASN 1*1E8-INT(ASN 1*1E8))*1000
keys: ( ASN 1 [SHFT A] ASN 1 [SHFT S] [ENTER]
= 0.

### MC26
> ATN 1E99
= 90.
> (ATN 1E99*1E8-INT(ATN 1E99*1E8))*1000
keys: ( ATN 1E99 [SHFT A] ATN 1E99 [SHFT S] [ENTER]
= 0.

### MC27 does 90 - 0.572938697683 inside ATN hit the alignment bug? (240. no / 300. yes) Read 240.: dropped 83, the first digit shifted out is 3
> ATN 100
= 89.4270613
> (ATN 100*1E8-INT(ATN 100*1E8))*1000
keys: ( ATN 100 [SHFT A] ATN 100 [SHFT S] [ENTER]
= 240.

### MC28 (490. PC-1500 model) Read 500.: the alignment bug inside ATN's 90 - angle, see MC29, MC30
> ASN 0.999999999
= 89.99743766
> (ASN 0.999999999*1E8-INT(ASN 0.999999999*1E8))*1000
keys: ( ASN 0.999999999 [SHFT A] ASN 0.999999999 [SHFT S] [ENTER]
= 500.

### MC29 MC28 without the 90 - angle step: the small angle itself (515.718 PC-1500 model / 515.651 exact; ACS 0.999999999 = 90 - MC28)
> ACS 0.999999999
= 2.562345157E-03
> (ACS 0.999999999*1E8-INT(ACS 0.999999999*1E8))*1000
keys: ( ACS 0.999999999 [SHFT A] ACS 0.999999999 [SHFT S] [ENTER]
= 515.718

### MC30 MC28 through ATN instead of ASN, same small angle (490. PC-1500 model; 500. means the difference is in the shared ATN part)
> ATN 22360.67975
= 89.99743766
> (ATN 22360.67975*1E8-INT(ATN 22360.67975*1E8))*1000
keys: ( ATN 22360.67975 [SHFT A] ATN 22360.67975 [SHFT S] [ENTER]
= 500.

#### LN, LOG, EXP

### MC31
> LN 2
= 6.931471806E-01
> (LN 2*1E8-INT(LN 2*1E8))*1000
keys: ( LN 2 [SHFT A] LN 2 [SHFT S] [ENTER]
= 56.

### MC32
> LN 10
= 2.302585093
> (LN 10*1E8-INT(LN 10*1E8))*1000
keys: ( LN 10 [SHFT A] LN 10 [SHFT S] [ENTER]
= 299.

### MC33
> LN 1.5
= 4.054651081E-01
> (LN 1.5*1E8-INT(LN 1.5*1E8))*1000
keys: ( LN 1.5 [SHFT A] LN 1.5 [SHFT S] [ENTER]
= 810.6

### MC34
> LN 9.999999999
= 2.302585093
> (LN 9.999999999*1E8-INT(LN 9.999999999*1E8))*1000
keys: ( LN 9.999999999 [SHFT A] LN 9.999999999 [SHFT S] [ENTER]
= 289.

### MC35
> LN 1
= 0.

### MC36
> LN 0
= |       1................|

### MC37
> LN 1E-99
= -227.9559242

### MC38
> LOG 2
= 3.010299957E-01
> (LOG 2*1E8-INT(LOG 2*1E8))*1000
keys: ( LOG 2 [SHFT A] LOG 2 [SHFT S] [ENTER]
= 566.4

### MC39
> LOG 1000
= 3.
> (LOG 1000*1E8-INT(LOG 1000*1E8))*1000
keys: ( LOG 1000 [SHFT A] LOG 1000 [SHFT S] [ENTER]
= 0.

### MC40
> LOG 1E99
= 99.
> (LOG 1E99*1E8-INT(LOG 1E99*1E8))*1000
keys: ( LOG 1E99 [SHFT A] LOG 1E99 [SHFT S] [ENTER]
= 0.

### MC41
> EXP 1
= 2.718281828
> (EXP 1*1E8-INT(EXP 1*1E8))*1000
keys: ( EXP 1 [SHFT A] EXP 1 [SHFT S] [ENTER]
= 844.

### MC42
> EXP 0.5
= 1.648721271
> (EXP 0.5*1E8-INT(EXP 0.5*1E8))*1000
keys: ( EXP 0.5 [SHFT A] EXP 0.5 [SHFT S] [ENTER]
= 66.

### MC43
> EXP 10
= 22026.46579
> (EXP 10/1E4*1E8-INT(EXP 10/1E4*1E8))*1000
keys: ( EXP 10/1E4 [SHFT A] EXP 10/1E4 [SHFT S] [ENTER]
= 945.

### MC44
> EXP 0.001
= 1.0010005
> (EXP 0.001*1E8-INT(EXP 0.001*1E8))*1000
keys: ( EXP 0.001 [SHFT A] EXP 0.001 [SHFT S] [ENTER]
= 16.

### MC45
> EXP 230
= 7.722018497E 99

### MC46
> EXP 231
= |       1................|

### MC47
> EXP LN 10
= 10.
> (EXP LN 10*1E8-INT(EXP LN 10*1E8))*1000
keys: ( EXP LN 10 [SHFT A] EXP LN 10 [SHFT S] [ENTER]
= 984.

### MC48
> LN EXP 10
= 10.
> (LN EXP 10*1E8-INT(LN EXP 10*1E8))*1000
keys: ( LN EXP 10 [SHFT A] LN EXP 10 [SHFT S] [ENTER]
= 997.

#### Power

### MC49 (979. PC-1500 model / 0. exact)
> 3^16
= 43046721.
> (3^16/1E7*1E8-INT(3^16/1E7*1E8))*1000
keys: ( 3^16/1E7 [SHFT A] 3^16/1E7 [SHFT S] [ENTER]
= 979.

---

## MD. Angle modes, DMS and DEG, √ edges, INT and SGN

The RAD and GRAD conversions, the machine's π, DMS and DEG, √ at its edges,
and INT and SGN, which see the 12 digits. The RAD and GRAD tests run in
order and MD06 ends back in DEG. "Model" in a header is the PC-1500
algorithm the reading was compared with.

### MD01 π, the stored constant (359. rounded, as the PC-1500 / 358. truncated)
> π
= 3.141592654
> (π*1E8-INT(π*1E8))*1000
keys: ( π [SHFT A] π [SHFT S] [ENTER]
= 359.

### MD02 RAD, input conversion (discovery: the PC-1500 rounds after converting). After RADIAN, write the annunciator
> RADIAN
= [RAD INDICATOR]
> SIN 1
=  8.414709848E-01
> (SIN 1*1E8-INT(SIN 1*1E8))*1000
keys: ( SIN 1 [SHFT A] SIN 1 [SHFT S] [ENTER]
= 481.3

### MD03 RAD, does π convert to exactly 180 degrees? (0. yes / a tiny number no)
> SIN π
= 0.

### MD04 RAD, output conversion (339.7 is the true value truncated)
> ATN 1
= 7.853981634E-01
> (ATN 1*1E8-INT(ATN 1*1E8))*1000
keys: ( ATN 1 [SHFT A] ATN 1 [SHFT S] [ENTER]
= 339.7

### MD05 GRAD, input conversion: 50 x 0.9 = 45 (118.8 model of SIN 45 degrees / 118.6 exact)
> GRAD
= [GRAD INDICATOR]
> SIN 50
= 7.071067812E-01
> (SIN 50*1E8-INT(SIN 50*1E8))*1000
keys: ( SIN 50 [SHFT A] SIN 50 [SHFT S] [ENTER]
= 118.8

### MD06 GRAD, output conversion (0. model), then back to DEG
> ATN 0.5
= 29.51672353
> (ATN 0.5*1E8-INT(ATN 0.5*1E8))*1000
keys: ( ATN 0.5 [SHFT A] ATN 0.5 [SHFT S] [ENTER]
= 0.
> DEGREE
= [DEG INDICATOR]

### MD07 DMS 12.345 is 12°20'42" (0. if exactly 12.2042)
> DMS 12.345
= 12.2042
> (DMS 12.345*1E8-INT(DMS 12.345*1E8))*1000
keys: ( DMS 12.345 [SHFT A] DMS 12.345 [SHFT S] [ENTER]
= 0.

### MD08 DMS 0.999999999 is 0°59'59.9999964" (964. exact)
> DMS 0.999999999
= 5.959999996E-01
> (DMS 0.999999999*1E8-INT(DMS 0.999999999*1E8))*1000
keys: ( DMS 0.999999999 [SHFT A] DMS 0.999999999 [SHFT S] [ENTER]
= 964.

### MD09 DMS of a negative angle (-1.3 sign kept outside / anything else)
> DMS -1.5
= -1.3

### MD10 DEG 12.345678 is 12°34'56.78" (880. truncated / 890. rounded)
> DEG 12.345678
= 12.58243889
> (DEG 12.345678*1E8-INT(DEG 12.345678*1E8))*1000
keys: ( DEG 12.345678 [SHFT A] DEG 12.345678 [SHFT S] [ENTER]
= 880.

### MD11 DEG with 60 minutes (2. computed / an error)
> DEG 1.6
= 2.

### MD12 √ of a negative number (which error)
> √-1
= |       1................|

### MD13 √ with an odd exponent at the top of the range (16. model)
> √1E99
= 3.16227766E 49
> (√1E99/1E49*1E8-INT(√1E99/1E49*1E8))*1000
keys: ( √1E99/1E49 [SHFT A] √1E99/1E49 [SHFT S] [ENTER]
= 16.

### MD14 INT of a negative number (-1. floor / 0. truncation)
> INT -0.5
= -1.

### MD15 INT sees the 12 digits: 2/3*3 is 1.99999999999 (1. / 2. if it rounds first)
> INT (2/3*3)
= 1.

### MD16 SGN of zero and of the smallest negative number (0. and -1.)
> SGN 0
= 0.
> SGN -1E-99
= -1.

---

## ME. USING, comparison, number to integer

The last places where basic hands a number to math: formatting with USING,
comparing, and turning a number into an integer (an index, a line number).
Each depends on the 12-digit value: 2/3*3 is 1.99999999999, which the
display rounds to 2. Every answer is on the display, no guard readings.
The manual says USING truncates and that overflowing a format is error 6;
it does not say whether it truncates the 12 digits or the 10 displayed.

### ME01 USING truncates which digits (1.99 the 12 digits / 2.00 rounded to 10 first)
10 USING "##.##"
20 PRINT 2/3*3
30 PRINT 99.996
40 PRINT 0.004
RUN
= 2.00
= |       6................|
= 0.00

### ME02 USING and the minus sign. Write all 24 columns between | |.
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

### ME03 USING, floating format (1.99E 00 / 2.00E 00)
10 USING "#.##^"
20 PRINT 2/3*3
30 PRINT -1E-99
40 PRINT 9.999E99
RUN
=  2.00E 00
= -1.00E-99
=  9.99E 99

### ME04 Comparison sees 12 digits (LESS / EQUAL), and a FOR limit (1. only / 1. and 2.)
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

### ME05 Index from a number (5. truncated / 6. rounded), then the edges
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

### ME06 Line number from a number (9 truncated / 10 rounded)
5 GOTO 2/3*3*5
9 PRINT 9:END
10 PRINT 10:END
RUN
= 10.

### ME07 USING rounds or truncates (1.23 truncated / 1.24 rounded; the manual says 123.456 for line 60)
ME01 (99.996 is error 6 under ##.##) says fixed formats round, ME03 (9.999E99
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

### ME08 Overflow under ##.## (rounded at the format: 99.99, 99.99, error 6 / one # kept for the sign: error 6 from 10 up)
ME01 line 30 (99.996, error 6, confirmed) against ME07 (digits truncated). After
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

### ME09 Comparing two huge numbers of opposite sign (GREATER then END: signs compared first / error 1: compared by subtracting, 9E99 + 9E99 overflows)
10 IF 9E99>-9E99 PRINT "GREATER"
20 PRINT "END"
RUN
(write every displayed line, one per = ; add lines if needed)
= |10:    1................|

### ME10 USING with 10 decimals (0.500000000: at most 9 decimals, like the manual's two rows with 10 # after the point / 0.5000000000: up to 12 digits, the manual's 123.456789100 being 3 + 9)
10 USING "##.##########"
20 PRINT 0.5
RUN
= 0.500000000
