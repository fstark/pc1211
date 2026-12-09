# PC-1211 Oracle Corpus: machine

Measurements on a real PC-1211 for the machine around the language: state
at power on, the error display, how program and variables occupy memory
(MEM, shared cells), the LIST format, what survives RUN and CLEAR.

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

---

## UA. Power-on state

### UA01 fresh. Write the lit annunciators after switching the machine off and on
= the ones that existed when powering off. at reset: deg run

### UA02 (same reading as MC05 in the math corpus) angle mode after NEW
= NEW does not change angle mode

---

## UB. Memory, display and listing

### UB01 Error display format (P1)
10 PRINT 1/0
RUN
= |10:    1................|
note: if I press up arrow, it shows me the faulty line, when I release the arrow it gets back to >

### UB02 Shared cells
10 A=5:A$="X":PRINT A
RUN
= |10:    1................|
(then NEW and enter:)
10 A(1)=7:PRINT A
20 A$(2)="Q":PRINT B$
RUN
= |                      7.|
= |Q                       |

### UB03 MEM and step counting (P1 for storage layout)
NEW
> MEM
= |1424STEPS 178MEMORIES   |
10 A=1
> MEM
= |1418STEPS 177MEMORIES   |
20 PRINT "AB"
> MEM
= |1410STEPS 176MEMORIES   |
30 A(30)=1
> MEM
= |1400STEPS 175MEMORIES   |
#had to go to run mode
RUN
> MEM
= |1400STEPS 175MEMORIES   |
(then enter this line and MEM again)
40 PRINT 1:PRINT 2
> MEM
= |1392STEPS 174MEMORIES   |

### UB04 LIST format. Write all 24 columns between | |.
10 PRINT "HI":A=1
20 "AB" PRINT 1
30 FOR I=1 TO 2:NEXT I
LIST
= |10:PRINT "HI":A=1       |
= |20:"AB"PRINT 1          |
= |30:FOR I=1TO 2:NEXT I   |

### UB05 Variables after RUN and CLEAR
10 A=1:B$="X"
RUN
> A
= |                      1.|
> B$
= |X                       |
> CLEAR
> A
= |                      0.|
> B$
= |                        |


### UB06 Steps taken by <> and <=. Write all 24 columns between | |.
NEW
10 A=1<>2
> MEM
= |1416STEPS 177MEMORIES   |
20 B=1<=2
> MEM
= |1408STEPS 176MEMORIES   |
LIST
= 10:A=1<>2
= 20:B=1<=2

### UB07 Speed: an empty loop of 100 passes
10 FOR I=1 TO 100:NEXT I
RUN
#24 seconds from ENTER until the prompt comes back (2026-12-05). The 8085
#version at 2 MHz takes about 0.9 s (17868 T-states a pass, untuned).

### UB08 The longest line, typed and edited (2026-12-06)
#Typed in PRO mode, 80 keystrokes:
#  5"N"U=18:I."COURSE? ";Q$,"HOLES? ";U,"RATNG? ";A(112),"GAME ID? ";S$,"DATE? ";R$
#The $ cannot be typed. The R shows under the cursor but is not stored:
#78 keystrokes go in (5 and a body of 76 steps, I. being INPUT).
#Recalled for editing, one more character goes in at the end ($ after the
#last ;): a body of 77 steps, then the editor refuses more.
#With 10 PRINT typed, the left arrow lands on the T: a keyword is letters
#while typing, one step only once stored.
#INS inside the line at that length: the character goes in and the last
#one is lost; the body stays at 77.
#The real tape (basic/programs/tape, PLAY) holds this line with R$: a body
#of 78, which no typing or editing gives on this machine. Unexplained: a
#TRS-80 PC-1 ROM that differs, or a master not typed on a pocket. CLOAD of
#that tape, then LIST and an edit of line 5, would tell more.

### UB09 Speed: what a statement, an operator, a function cost. Seconds for each, about 24 if only the loop counts, more per statement, operator or function
#Each is a fresh program (NEW), then RUN: the seconds from ENTER until the
#prompt comes back, as UB07 (2026-12-08). They set the C version's
#plausible speed (c/Design.md section 6). Each program had one more line,
#30 BEEP 3, to hear its end: its beeps are in the times.
#  a  10 FOR I=1 TO 100:A=1:NEXT I              32 s
#  b  10 FOR I=1 TO 100:A=1+1+1+1+1:NEXT I      44 s
#  c  10 FOR I=1 TO 100:A=SIN 30:NEXT I         91 s (in GRAD, by mistake: UB10 a, b)
#  d  10 FOR I=1 TO 100:A=LOG 2:NEXT I          43 s
#  e  10 FOR I=1 TO 100:A=√2:NEXT I             41 s
#  f  10 I=0
#     20 I=I+1:IF I<100 THEN 20                 27 s
#  g  10 FOR I=1 TO 20:PAUSE I:NEXT I           27 s

### UB10 Speed: what UB09 left open. Seconds for each, as the model predicts (in brackets) or not
#As UB09: each a fresh program (NEW), then RUN; the seconds from ENTER
#until the prompt comes back (a last line BEEP 3 to hear the end, as in
#UB09). The angle mode is the program's first line. For the record only:
#the model stays roughly right whatever they show (c/Design.md section 6).
#  a  5 DEGREE
#     10 FOR I=1 TO 100:A=SIN 30:NEXT I         (91: as in GRAD) 84 s
#  b  5 RADIAN
#     10 FOR I=1 TO 100:A=SIN 30:NEXT I         (91: as in GRAD) 87 s
#     UB09 c taken again in GRAD: 91 s. The mode matters a little.
#  c  10 FOR I=1 TO 100:A=1*1*1*1*1:NEXT I      (44: * as +)
48 s

#  d  10 FOR I=1 TO 100:A=1/1/1/1/1:NEXT I      (44: / as +)
56 s

#  e  10 FOR I=1 TO 100:A=2^.5:NEXT I           (57)
#  f  10 FOR I=1 TO 100:A=123456789:NEXT I      (32: digits cost nothing)
#  g  10 FOR I=1 TO 100:GOTO 20
#     20 NEXT I                                 (32)
#  h  10 FOR I=1 TO 100:GOTO 90
#     20 REM
#     30 REM
#     40 REM
#     50 REM
#     60 REM
#     70 REM
#     80 REM
#     90 NEXT I                                 (32: the lines passed cost nothing)

---

## UC. Keys and the line editor

### UC01 Keys, the 24th and 79th key, a recalled line, BREAK (2026-12-06)
#SHFT over Q W E R T Y U I O P gives ! " # $ % ¥ ? : , ; and the top row
#is ↓ ↑ √ ( ) SHFT with π ^ < > over ↑ √ ( ).
#RUN mode: typing stops at the 79th key as in PRO (the cursor stays on it).
#Typing the 24th character scrolls the display left.
#A program line shows as 20:C=... ; recalled to edit, as 20 C=... (the
#colon is never typed).
#ON during a run shows BREAK AT 20, also during an INPUT or a PRINT.

### UC02 Which held keys repeat. Held 2 s, a key repeats or does nothing more (◀ ▶ repeat while editing)
In PRO, with 10 A=1, 20 A=2 and 30 A=3 stored: hold ↓, then ↑.
In RUN, type 12345 and ◀ back to the 1: hold DEL, then INS, then a digit, then SPC.
#For each: repeats or not.
=

### UC03 The display while a program runs. The typed RUN stays, or the cells go blank (the RUN annunciator on or off)
10 GOTO 10
RUN
#The 24 columns between | | and the annunciators lit, then ON to stop.
=

### UC04 A key at a PRINT: the run stops and the key starts a line (2026-12-09). CONT then shows WORLD, or nothing (the prompt)
10 PRINT "HELLO"
20 PRINT "WORLD"
RUN
#At HELLO, type 1+2 and ENTER: 3. (the user's reading). Then:
CONT
= WORLD
