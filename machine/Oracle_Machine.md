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
=

### UA02 (same reading as MC05 in the math corpus) angle mode after NEW
=

---

## UB. Memory, display and listing

### UB01 Error display format (P1)
10 PRINT 1/0
RUN
=

### UB02 Shared cells
10 A=5:A$="X":PRINT A
RUN
=
(then NEW and enter:)
10 A(1)=7:PRINT A
20 A$(2)="Q":PRINT B$
RUN
=
=

### UB03 MEM and step counting (P1 for storage layout)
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

### UB04 LIST format. Write all 24 columns between | |.
10 PRINT "HI":A=1
20 "AB" PRINT 1
30 FOR I=1 TO 2:NEXT I
LIST
= |                        |
(press the down arrow)
= |                        |
= |                        |

### UB05 Variables after RUN and CLEAR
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

