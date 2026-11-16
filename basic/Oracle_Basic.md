# PC-1211 Oracle Corpus: BASIC

Measurements on a real PC-1211 for the language itself: how expressions are
parsed (precedence, implicit multiplication, functions without
parentheses), and what statements do (PRINT layout, USING, FOR, IF, GOSUB,
strings, INPUT). The number values themselves are the math corpus's
business (math/Oracle_Math.md); here the point is which operation is
applied to what.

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

From the instruction manual, settled without measurement: USING truncates
(`123.4567891` under `#######.###` shows `123.456`); a floating format
always shows a 2-digit exponent; overflowing a format is error 6. PRINT with
a comma splits the display into two 12-column halves; a number that does
not fit loses its least significant decimals, a string its tail. Page 9:
`2(π+4)` is an error, a `*` is required before a parenthesis (C08 checks).

---

## B. Operator precedence and unary signs (P1)

What this tells us: associativity of `^`, where unary minus binds relative
to `^` and `*`, and how a sign directly after an operator is parsed. The
value tests of the former section B are in math/Oracle_Math.md.

### B01
> 2^3^2
= 512

### B02
> 3^4^2
= 43046720.97

### B03
> -2^2
= -4

### B04
> 2^-2
= 0.25

### B05
> 2*-3
= -6.

### B06
> 2--3
= 5.

### B25
> -2^0.5
=

### B26
> 2^3*2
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

## E. Statements (P2 unless marked P1)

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

