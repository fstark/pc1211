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
`2(π+4)` is an error, a `*` is required before a parenthesis (BB08 checks).

---

## BA. Operator precedence and unary signs (P1)

What this tells us: associativity of `^`, where unary minus binds relative
to `^` and `*`, and how a sign directly after an operator is parsed. The
values of `^` itself are in math section MB.

### BA01
> 2^3^2
= 512.

### BA02
> 3^4^2
= 43046720.97

### BA03
> -2^2
= -4.

### BA04
> 2^-2
= 0.25

### BA05
> 2*-3
= -6.

### BA06
> 2--3
= 5.

---

## BB. Implicit multiplication and function precedence (P1)

Enter BB01 and BB02 first; later tests reuse A=2 and B=3.
What this tells us: the exact precedence rules from manual page 27, including
the power-first rule (`AB^2`), functions applied without parentheses, and what happens when a sign
follows a function.

### BB01
> A=2
= 2.

### BB02
> B=3
= 3.

### BB06
> AB^2
= 18.

### BB08
> 2(A+B)
= |       1................|

### BB09
> (A+B)2
= |       1................|

### BB11
> A B
= 6.

### BB16
> INT 2.5^2
= 4.

### BB18
> 2√9
= |       1................|

### BB19
> √9√4
= |       1................|

### BB22
> INT -2.5
= -3.

### BB28
> INT 2.5A
= 5.

---

## BD. Expression limits and spaces (P1)

What this tells us: how deep an expression may go (the service manual gives
a data stack of 8 stages and a function stack of 16, 15 for parentheses),
which error an overflow gives, whether a missing `)` is closed for you, and
whether a keyword may contain a space. BD01, BD05 and BD07 were reported in
chat on 2026-11-17 and written down here.

### BD01 9 values
> 1^1^1^1^1^1^1^1^1
= 1.

### BD02 10 values. Write the error code.
> 1^1^1^1^1^1^1^1^1^1
= |       1................|

### BD03 15 pairs of parentheses
> (((((((((((((((1)))))))))))))))
= 1.

### BD04 16 pairs of parentheses
> ((((((((((((((((1))))))))))))))))
= |       1................|

### BD05 a missing parenthesis at the end of the line (DEG)
> SIN(30
= 0.5

### BD06 a missing parenthesis before a colon
10 A=(1+2:PRINT A
RUN
= 3.

### BD07 a space inside a keyword
10 P RINT 1
RUN
= 1.

### BD08 parentheses and signs on one stack? 7 `-(` and `-1` is 15 entries, 8 is 17
> -(-(-(-(-(-(-(-1
= 1.
> -(-(-(-(-(-(-(-(-1
= |       1................|

---

## BC. Statements (P2 unless marked P1)

### BC01 PRINT layouts. Write all 24 columns between | |. (P1 for the number formatter)
10 A=1.5:B$="AB"
20 PRINT A,B$
30 PRINT A;B$;"X"
40 PRINT A
50 PRINT B$
RUN
= |         1.5AB          |
= |1.5ABX                  |
= |                     1.5|
= |AB                      |

### BC02 PRINT form 4 with numbers. 24 columns between | |.
10 PRINT 1/3,-1/3
20 PRINT 1E10,1
30 PRINT 123456789012,1
40 PRINT "ABCDEFGHIJKLMNOP","X"
RUN
= | 3.33333E-01-3.33333E-01|
= |      1.E 10          1.|
= | 1.23456E 11          1.|
= |ABCDEFGHIJKLX           |

### BC03 USING stays in effect until the next USING (the formatter itself is math section ME)
10 USING "###.##":PRINT 1/3
20 PRINT 2.5
30 USING:PRINT 1/3
RUN
= 0.33
= 2.50
= 3.333333333E-01

### BC04 FOR limits
10 FOR I=1 TO 2.9:PRINT I:NEXT I
20 FOR I=1 TO 3 STEP 1.5:PRINT I:NEXT I
30 FOR I=1 TO 0:PRINT I:NEXT I
40 PRINT "END"
RUN
(write every displayed line, one per = ; add lines if needed)
= 1.
= 2.
= 1.
= 2.
= 3.
= 1.
= END

### BC05 FOR variable after the loop
10 FOR I=1 TO 3:NEXT I:PRINT I
20 FOR I=3 TO 1 STEP -1:NEXT I:PRINT I
RUN
= 3.
= 1.

### BC06 IF forms
10 A=0.5:IF A PRINT "T"
20 A=0:IF A PRINT "F"
30 A=-1:IF A PRINT "N"
40 IF 2>1 PRINT 2>1
50 PRINT (1<2)+(2<3)
RUN
= T
= 1.
= 2.

### BC07 Errors inside expressions
10 A=1E99:PRINT A*10/10
20 PRINT "NEVER"
RUN
= |10:    1................|

### BC09 Strings
10 A$="ABCDEFGHIJ":PRINT A$
20 PRINT A$="ABCDEFGX"
RUN
= |ABCDEFG                 |
= |20:    1................|
#cursor up after the error: the cursor is on the `=`

### BC10 INPUT as expression
10 INPUT A:PRINT A*2
RUN
(type 1+2 ENTER)
= 6.
RUN
(type "X" with the quotes, ENTER)
= |       1................|
#cursor up after the error: the cursor is on the `A` of `INPUT A`
RUN
(press ENTER alone)
=
#program stops, no output

### BC11 FOR variable when the step overshoots the limit
10 FOR I=1 TO 4 STEP 2:NEXT I:PRINT I
RUN
= 5.
#re-checked with PAUSE I in the loop: the body runs with 1, 3 and 5

### BC12 Comparing strings: in IF, in PRINT, 7 characters
10 A$="ABCDEFGHIJ":IF A$="ABCDEFGX" PRINT 1
20 IF "AB"<>"AC" PRINT 2
30 PRINT "AB"="AB"
RUN
= 1.
= |20:    1................|
#cursor up after the error: the cursor is on the `<`
RUN 30
= |30:    1................|
#cursor up after the error: the cursor is on the `=`

### BC13 A string into a number variable
10 A$="X":B=A$
RUN
= |10:    1................|
#cursor up after the error: the cursor is on the `A` of `B=A$`

### BC14 PRINT with three items
10 PRINT "A";"B";"C"
20 PRINT 1;2;3
RUN
= |ABC                     |
= |20:    1................|
#cursor up after the error: the cursor is on the `2` of `;2;`

### BC15 GOSUB, four levels
10 GOSUB 100:PRINT 1:END
100 GOSUB 200:RETURN
200 GOSUB 300:RETURN
300 GOSUB 400:RETURN
400 RETURN
RUN
= 1.

### BC15b GOSUB, a fifth level
10 GOSUB 100:PRINT 1:END
100 GOSUB 200:RETURN
200 GOSUB 300:RETURN
300 GOSUB 400:RETURN
400 GOSUB 500:RETURN
500 RETURN
RUN
= |400:   3................|

### BC17 `=` after a variable outside IF: assignment or comparison?
10 A=1:PRINT 1=A
20 PRINT A=1
RUN
= 1.
= 1.

### BC18 String IF with the literal first
10 A$="AB":IF "AB"=A$ PRINT 1
RUN
= 1.

### BC19 String IF with <>
10 A$="AB":IF A$<>"AC" PRINT 2
RUN
= |10:    1................|
#cursor up after the error: the cursor is on the `<`

### BC22 PRINT with `;`: which pairs work (each line alone)
10 PRINT 1;2:END
20 PRINT "A";1:END
30 PRINT 1;"A";"B":END
RUN
= |10:    1................|
#cursor up after the error: the cursor is on the `2`
RUN 20
= |20:    1................|
#cursor up after the error: the cursor is on the `1`
RUN 30
= 1.AB

### BC24 PRINT with `,` takes two items
10 PRINT 1,2,3
RUN
= |10:    1................|
#cursor up after the error: the cursor is on the second `,`

### BC23 PRINT with `;`: the last item at the end of the line
10 B$="B":PRINT "A";B$
20 PRINT "A";"B"
30 PRINT "A";"B";"C":END
RUN
= AB
= AB
= ABC

### BC25 A label followed by `:`, and a label alone on its line
10 "A":PRINT 1
20 "B"
30 PRINT 2
RUN
= 1.
= 2.
RUN 20
= 2.
# and in def mode, shift-A and shift-B behaved as expected
# and also RUN "A" and RUN "B"

### BC26 IF on a positive fraction, then LET a string (the book's Moon program says NEW)
10 M=0.27616:Z$="NEW":IF M LET Z$="FULL"
20 PRINT Z$
RUN
= FULL

### BC27 A line of the book's Coordinate Translation: 7.600457683 as the book shows, not the exact ...682 (the add rule, math/Numbers.md section 5, MA101 to MA115)
10 DEGREE:S=SIN 20:K=COS 20:PRINT 9S-17S+25K-14K
RUN
= 7.600457683

### BC28 `,` then `;` in one PRINT (the book's Deal 'Em). Write all 24 columns between | |.
10 A$="8":B$="CLUBS":PRINT A$," OF ";B$
RUN
= |10:    1................|
#cursor up after the error: the cursor is on the `;`

### BC29 An assignment ending with a comma (the book's Quadratic Equations)
10 S=5,:PRINT S
RUN
= |10:    1................|
#cursor up after the error: the cursor is on the `:`

### BC30 `PC=` (the book's Triangles in Space)
10 PC=5:PRINT P;C
RUN
= |10:    1................|
#cursor up after the error: the cursor is on the `C` of `PC`

### BC31 FOR limits of 3 and 4 digits (the manual: "limited to less than three digits"). 2 digits: `10:` error 1. 3 digits (the reference): 100. then `20:` error 1. More: 100. then 1000.
10 FOR I=99 TO 100:NEXT I:PRINT I
20 FOR I=999 TO 1000:NEXT I:PRINT I
RUN
(write every displayed line, one per = ; add lines if needed)
= 100.
= |20:    1................|
(error is on the third '0' of '1000')

### BC32 FOR again on a variable whose loop is still open. 6. if the new FOR replaces the old loop; `20:` error 3 if it stacks a fifth loop (the reference)
10 J=0
20 J=J+1:FOR I=1 TO 2:IF J<6 GOTO 20
30 PRINT J
RUN
= |20:    3................|
(Error is on the 'I' of the 'FOR I'. J is 5)

### BC33 Does RUN cancel USING (the reference: yes), and does USING format a RUN-mode result (the reference: no)? Second RUN: 3.333333333E-01 if RUN cancels it, 0.33 if not. `> 1/3`: 0.33 if USING formats it, 3.333333333E-01 if not
10 PRINT 1/3
20 USING "###.##"
RUN
= 3.333333333E-01
RUN
= 0.33
> 1/3
= 3.333333333E-01
