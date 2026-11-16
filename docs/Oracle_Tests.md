# PC-1211 Oracle Corpus

Measurements taken on a real PC-1211. These are the ground truth for the 8085
reimplementation. Nothing in this file is guessed: every `=` line is filled in
by reading the real machine's display.

## How to record

* Immediate tests (sections A to D): in RUN mode type the line after `>`,
  press ENTER, write what the display shows after `=`. Numbers are
  right-justified on the display; just write the characters, leading spaces
  are not needed. If the machine shows an error, write exactly what it shows
  (for example `ERROR 1`).
* Program tests (section E): in PRO mode enter the numbered lines, switch to
  RUN, type `RUN`, ENTER. Each `=` line is one display content. Press ENTER
  after each PRINT to continue. When the layout matters the test says so:
  then write the full 24 columns between two `|` characters, counting spaces.
* Also note the annunciators when a test asks for them (DEG, RAD, GRAD, E).
* Before section A, and whenever a test says "fresh", do `NEW` then `CLEAR`.
* `π` and `√` are the machine's own keys. Variables A and B are set once in
  C01 and C02 and reused below them.
* Do not fix what looks like a typo in a test. If a line does not enter, or
  the machine refuses it, write `REFUSED` and what the display shows.

Priority: P1 lines are needed for the numeric core. P2 can wait.

---

## What the manual already settles (no measurement needed)

From the instruction manual, pages 13 to 15 and 60:

* Storage form is `A x 10^B` with `1 <= |A| <= 9.999999999`, `-99 <= B <= 99`, or 0.
* Input is truncated to its upper 10 digits, not rounded: `9.87654321234` is
  stored as `9.876543212`; `1234567898765` as `1.234567898 x 10^12`.
  Only the last 2 digits of a typed exponent count.
* Overflow (|x| > 9.999999999 x 10^99) is error 1. Underflow (|x| < 1 x 10^-99)
  becomes 0.
* Manual-calculation display is fixed point for `1E-9 <= |x| <= 9999999999`
  and 0, floating point otherwise.
* USING truncates, it does not round: `123.4567891` under `#######.###` shows
  `123.456`, under `##.###^` shows `1.234E 02`. A floating format always
  shows a 2-digit exponent. Overflowing a format is error 6.
* PRINT with a comma splits the display into two 12-column halves; a number
  that does not fit loses its least significant decimals, a string that does
  not fit loses its tail.

From the service manual (docs/PC-1211_Service_Manual_Notes.md):

* Arithmetic is done on 12 mantissa digits; 10 are displayed. So there are
  two guard digits. Sections A and B now mostly measure how the 12 digits
  are reduced to 10 (truncation, per the check chart) and how the guard
  digits behave across operations.
* The check chart shows DEG lit after power on, and `5/9` displayed as
  `5.555555555E-01`.

Still unknown, and what sections A to D measure: whether arithmetic results
are rounded or truncated at the 10th digit, whether there are guard digits,
how `^` treats negative bases and fractional exponents, the exact exponent
display (`1E 10` or `1.E 10`), the power-on angle mode, and the 10-digit
value of every function at reference points.

---

## A. Number display and precision (P1)

What this tells us: whether the machine truncates or rounds at the 10th
digit, whether it keeps guard digits internally, and the exact display
format at every boundary of the manual's display rules (page 15).

### A01 fresh
> 1/3
=

### A02
> 2/3
=

### A03
> 1/3*3
=

### A04
> 1/3*3-1
=

### A05
> 2/3*3-2
=

### A06
> 1/7
=

### A07
> 1/7*7-1
=

### A08
> 0.1+0.2
=

### A09
> 0.1+0.2-0.3
=

### A10
> 9999999999
=

### A11
> 9999999999+1
=

### A12 (P2, manual already says; confirms display text only)
> 1E10
=

### A13
> 123456.789*1000
=

### A14
> 100000*100000
=

### A15 (P2, manual already says; confirms display text only)
> 0.000000001
=

### A16 (P2, manual already says; confirms display text only)
> 0.0000000001
=

### A17
> -0.000001
=

### A18
> 1E-5
=

### A19
> 5E-3
=

### A20
> 1E10+1-1E10
=

### A21
> 1E10+1
=

### A22 (P2, manual already says; confirms display text only)
> 12345678901
=

### A23 (P2, manual already says; confirms display text only)
> 1.23456789012
=

### A24
> 1.5E-99*2
=

### A25
> 0*-1
=

### A26
> -1E-99
=

### A27
> 1E99*9.999999999
=

### A28 (P2, manual already says; confirms display text only)
> 1E99*10
=

### A29 (P2, manual already says; confirms display text only)
> -1E99*10
=

### A30 (P2, manual already says; confirms display text only)
> 1E-99/10
=

### A31
> 1E-99/2
=

### A32
> 1E50*1E49
=

### A33
> 1E50*1E50
=

### A34
> 1234567890.5
=

### A35
> 1234567890.5+0
=

### A36 (P2, manual already says; confirms display text only)
> 1E99
=

### A37
> 1.5E-10
=

### A38
> 123456789.123
=

### A39
> 0.5-0.5
=

### A40 (service manual check chart says 5.555555555E-01; confirm on this machine)
> 5/9
=

### A41
> 5/9*9
=

### A42
> 5/9*9-5
=

---

## B. Arithmetic semantics (P1)

What this tells us: associativity of `^`, where unary minus binds relative
to `^`, how power behaves on negative bases and fractional exponents (this
decides whether power can be EXP(y*LN x) or needs an integer path), and the
precision of square root and power round trips.

### B01
> 2^3^2
=

### B02
> 3^4^2
=

### B03
> -2^2
=

### B04
> 2^-2
=

### B05
> 2*-3
=

### B06
> 2--3
=

### B07
> (-2)^3
=

### B08
> (-2)^2
=

### B09
> (-8)^(1/3)
=

### B10
> 0^0
=

### B11
> 0^2
=

### B12
> 2^0.5
=

### B13
> 2^0.5*2^0.5
=

### B14
> √2
=

### B15
> √2*√2
=

### B16
> √2*√2-2
=

### B17
> 10^-99
=

### B18
> 10^99
=

### B19
> 10^100
=

### B20
> 2^10
=

### B21
> 1.1^100
=

### B22
> 7/2*2
=

### B23
> 1/0
=

### B24
> 0/0
=

### B25
> -2^0.5
=

### B26
> 2^3*2
=

### B27
> 10^2.5
=

---

## C. Implicit multiplication and function precedence (P1)

Enter C01 and C02 first; later tests reuse A=2 and B=3.
What this tells us: the exact precedence rules from manual page 27, including
`2A^3`, functions applied without parentheses, and what happens when a sign
follows a function.

### C01
> A=2
=

### C02
> B=3
=

### C03
> 2A
=

### C04
> 2A^3
=

### C05
> 2AB
=

### C06
> AB^2
=

### C07
> A^B^2
=

### C08
> 2(A+B)
=

### C09
> (A+B)2
=

### C10
> A(2)
=

### C11
> A B
=

### C12
> 2π
=

### C13
> π
=

### C14
> π-3.141592654
=

### C15
> πA^2
=

### C16
> INT 2.5^2
=

### C17
> INT(2.5)^2
=

### C18
> 2√9
=

### C19
> √9√4
=

### C20
> √9+16
=

### C21
> √(9+16)
=

### C22
> INT -2.5
=

### C23
> INT(-2.5)
=

### C24
> ABS -2
=

### C25
> ABS(-2)
=

### C26
> LN ABS A
=

### C27
> INT 2A
=

### C28
> INT 2.5A
=

### C29
> INT 2.5*A
=

### C30
> 2^INT 2.5
=

### C31
> -INT 2.5
=

### C32
> INT INT 2.5
=

### C33
> SGN -A
=

---

## D. Functions (P1)

What this tells us: the angle mode at power-on, 10-digit values of every
function at a reference point, exactness at points with exact answers
(TAN 45, LOG 1000, SIN 180), and the exact overflow and domain boundaries.

### D01 fresh. Write the lit annunciator (DEG, RAD or GRAD) after NEW, before typing anything
=

### D02
> SIN 30
=

### D03
> DEGREE
=

### D04
> SIN 30
=

### D05
> SIN 1
=

### D06
> COS 60
=

### D07
> COS 1
=

### D08
> TAN 45
=

### D09
> TAN 1
=

### D10
> TAN 90
=

### D11
> SIN 180
=

### D12
> COS 90
=

### D13
> SIN 360
=

### D14
> SIN 720000001
=

### D15
> ASN 0.5
=

### D16
> ACS 0.5
=

### D17
> ATN 1
=

### D18
> ASN 2
=

### D19
> ASN 1
=

### D20
> ATN 1E99
=

### D21
> SIN -30
=

### D22
> RADIAN
=

### D23
> SIN 1
=

### D24
> COS 1
=

### D25
> TAN 1
=

### D26
> ATN 1
=

### D27
> SIN π
=

### D28
> COS π
=

### D29
> ASN 1
=

### D30
> ATN 1E10
=

### D31
> GRAD
=

### D32
> SIN 100
=

### D33
> SIN 50
=

### D34
> ATN 1
=

### D35
> DEGREE
=

### D36
> LN 2
=

### D37
> LOG 2
=

### D38
> LOG 1000
=

### D39
> LN 1
=

### D40
> EXP 1
=

### D41
> EXP 230
=

### D42
> EXP 231
=

### D43
> EXP -230
=

### D44
> EXP LN 10
=

### D45
> LN EXP 10
=

### D46
> LN 0
=

### D47
> LN -1
=

### D48
> LOG 1E99
=

### D49
> LN 1E-99
=

### D50
> √0
=

### D51
> √-1
=

### D52
> √1E99
=

### D53
> √1E-99
=

### D54
> √1E-98
=

### D55
> √123456789
=

### D56
> DMS 1.5
=

### D57
> DMS 12.345
=

### D58
> DMS -1.5
=

### D59
> DMS 0.999999999
=

### D60
> DEG 1.3
=

### D61
> DEG 12.3456
=

### D62
> DEG 1.6
=

### D63
> DEG -1.3
=

### D64
> DEG 1.30305
=

### D65
> SGN -0.5
=

### D66
> SGN 0
=

### D67
> ABS -1E-99
=

### D68
> INT -0.5
=

### D69
> INT 9999999999.5
=

### D70
> INT 1E12
=

### D71
> INT -1E-99
=

### D72
> 1E99^1
=

### D73
> ATN -1
=

### D74
> ACS -1
=

---

## E. Programs (P2 unless marked P1)

### E01 PRINT layouts. Write all 24 columns between | |. (P1 for the number formatter)
10 A=1.5:B$="AB"
20 PRINT A,B$
30 PRINT A;B$;"X"
40 PRINT A
50 PRINT B$
RUN
= |                        |
= |                        |
= |                        |
= |                        |

### E02 PRINT form 4 with numbers. 24 columns between | |.
10 PRINT 1/3,-1/3
20 PRINT 1E10,1
30 PRINT 123456789012,1
40 PRINT "ABCDEFGHIJKLMNOP","X"
RUN
= |                        |
= |                        |
= |                        |
= |                        |

### E03 USING (P1 for the formatter)
10 USING "###.##":PRINT 1/3
20 PRINT 1234.5
RUN
=
=

### E04 USING
10 USING "####.#":PRINT -3.14159
20 PRINT 0.05
30 PRINT 99.96
40 USING "##.###^":PRINT 1/3
50 USING:PRINT 1/3
RUN
=
=
=
=
=

### E05 FOR limits
10 FOR I=1 TO 2.9:PRINT I:NEXT I
20 FOR I=1 TO 3 STEP 1.5:PRINT I:NEXT I
30 FOR I=1 TO 0:PRINT I:NEXT I
40 PRINT "END"
RUN
(write every displayed line, one per = ; add lines if needed)
=
=
=
=
=
=
=

### E06 FOR variable after the loop
10 FOR I=1 TO 3:NEXT I:PRINT I
20 FOR I=3 TO 1 STEP -1:NEXT I:PRINT I
RUN
=
=

### E07 IF forms
10 A=0.5:IF A PRINT "T"
20 A=0:IF A PRINT "F"
30 A=-1:IF A PRINT "N"
40 IF 2>1 PRINT 2>1
50 PRINT (1<2)+(2<3)
RUN
=
=
=

### E08 Error display format (P1)
10 PRINT 1/0
RUN
=

### E09 Errors inside expressions
10 A=1E99:PRINT A*10/10
20 PRINT "NEVER"
RUN
=

### E10 Depth
10 GOSUB 20
20 GOSUB 30
30 GOSUB 40
40 GOSUB 50
50 GOSUB 60
60 RETURN
RUN
=

### E11 Strings
10 A$="ABCDEFGHIJ":PRINT A$
20 PRINT A$="ABCDEFGX"
30 B=A$
RUN
=
=
=

### E12 Shared cells
10 A=5:A$="X":PRINT A
RUN
=
(then NEW and enter:)
10 A(1)=7:PRINT A
20 A$(2)="Q":PRINT B$
RUN
=
=

### E13 INPUT as expression
10 INPUT A:PRINT A*2
RUN
(type 1+2 ENTER)
=
RUN
(type "X" with the quotes, ENTER)
=
RUN
(press ENTER alone)
=

### E14 MEM and step counting (P1 for storage layout)
NEW
> MEM
=
10 A=1
> MEM
=
20 PRINT "AB"
> MEM
=
30 A(30)=1
> MEM
=
RUN
> MEM
=
(then enter this line and MEM again)
40 PRINT 1:PRINT 2
> MEM
=

### E15 LIST format. Write all 24 columns between | |.
10 PRINT "HI":A=1
20 "AB" PRINT 1
30 FOR I=1 TO 2:NEXT I
LIST
= |                        |
(press the down arrow)
= |                        |
= |                        |

### E16 Variables after RUN and CLEAR
10 A=1:B$="X"
RUN
> A
=
> B$
=
> CLEAR
> A
=
> B$
=
