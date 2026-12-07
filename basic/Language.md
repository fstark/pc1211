# The PC-1211 language: rules

What basic/reference.py implements, and where each rule comes from:
**manual** (instruction manual, page), **oracle** (a reading in
basic/Oracle_Basic.md or machine/Oracle_Machine.md), **PC-1500** (the ROM's
interpreter, docs/pc-1500/PC1500_Interpreter.md, used where the 1211 gives no
reading and nothing contradicts it), **tape dumps** (the codes of PC-1211
programs saved to tape, as docs/wav2bin.c reads them), **book** (the
programs of 119 Practical Programs for the TRS-80 Pocket Computer, in
basic/programs/book: their published step counts and example sessions),
**choice** (not observable; picked for the 8085). Open questions are in section 8.

## 1. Memory

* Main RAM follows the service manual's map (p.7): 48 bytes of reserve
  program, the 1424-byte shared area, W-Z (4 cells), 32 bytes of GOSUB and
  FOR stacks. A-V are 22 cells in a separate 176-byte block. **manual**
* A cell is 8 bytes in math/Cells.md's layout. A number is stored rounded
  to 10 digits. A string cell has byte 0 = 01H (**choice**; Cells.md asks
  only for bits 0-6 not 0) and up to 7 characters, padded with 0. **manual**
* Cell n: 1-22 A-V, 23-26 W-Z, 27-204 flexible, growing down from the top
  of the shared area: A(27) is its last 8 bytes. A flexible cell that would
  reach into the program is error 4. **manual** p.49
* A(1)-A(26) are A-Z and A$(n) is the same cell as A(n). **manual**,
  **oracle** UB02
* Reading a cell as the other type is error 1; an all-zero cell reads as 0
  or "". A string can be stored over a number and back. **manual** p.47,
  **oracle** UB02, UB05
* CLEAR zeroes A-V, W-Z and the free part of the shared area. NEW also
  removes the program. **manual** p.52, **oracle** UB05

## 2. Lines and tokens

* Codes are the PC-1211's own, as its tape files carry them (docs/wav2bin.c,
  table CodeOld, file type 80H, shared with the later "old BASIC" pockets):
  space 11H, `"` 12H, `$` 18H, π 19H, √ 1AH, `,` `;` `:` 1BH-1DH,
  `( ) > < = + - * / ^` 30H-39H, digits 40H-49H, `.` 4AH, the exponent
  marker 4BH, A-Z 51H-6AH. Keywords: TO STEP THEN 90H-92H, the functions
  SIN-DMS A0H-ADH, the commands RUN-CLOAD B0H-B7H, GRAD PRINT INPUT RADIAN
  DEGREE CLEAR C0H-C5H, IF-RETURN D0H-DEH. **tape dumps**
* The cursors are display glyphs, probably never stored: `█` over a
  character, `_` at the end of the line, and for insertion a frame (top
  and bottom rows full, the corner dots of rows 2 and 6). The table's 4CH
  `█` and 4EH `_` match the first two; whether 4DH (`~` in wav2bin) is the
  insertion frame is a guess. **oracle**, observed; for the machine layer.
* A stored line is the line number (2 steps), the body, and an end marker
  (1 step). **oracle** UB03 (no length byte, unlike the PC-1500). The line
  number is E0H plus the hundreds in the first byte, then the tens and
  units in BCD; the end marker is 00H. **tape dumps**: four programs from a
  real tape (basic/programs/tape) and PocketTools' bas2img; wav2bin
  ignores the E.
* The body is one step per keyword and one per character: digits, letters,
  signs, `:`, quotes and string contents. Numbers are kept as typed.
  **oracle** UB03, **manual** p.33. `>=`, `<=` and `<>` are one step each
  (82H-84H), and LIST shows them with no space. **tape dumps**, **oracle**
  UB06
* π, √ and the exponent marker are characters of their own. In text, an
  `E` right after digits, followed by a digit or a sign, is the exponent
  marker; any other `E` is the letter. The EXP key pressed with no
  mantissa is written `ᴇ`: `ᴇ-9` is a number, 1E-9, one step for the
  marker (the book's Bessel, Black Holes, Huh?, Derivatives, MPH, whose
  step counts and results confirm it). **manual**, **tape dumps**, **book**
* A string in a cell is kept in the same codes.
* Lines are kept in line number order; entering a line moves the lines
  after it, a line with no body deletes. Lines 1-999. Program larger than
  the shared area: error 4. **manual** pp.32-33
* Spaces outside strings are not stored, inside keywords included: `A B`
  is `AB`, `P RINT` is PRINT. **oracle** BB11, BD07
* A keyword is recognised wherever its letters appear, the longest first;
  there is no word boundary. **PC-1500**
* Letters ending in a period are an abbreviation: the first keyword in
  table order that starts with those letters. Any prefix works (`P.`,
  `PR.`, `PRI.` are PRINT); the order decides only between keywords that
  share it. The order in reference.py (KEYWORDS) gives every abbreviation
  in the manual's table (pp.98-102): `D.` and `DE.` DEBUG, `DEG.` DEGREE,
  `IN.` INPUT, `CO.` CONT, `T.` THEN, `S.` STOP, `PA.` PAUSE. **manual**,
  mechanism **PC-1500**. The abbreviation is resolved when the line is typed and stored as
  the keyword's token: LIST shows `P.` as PRINT. **oracle**, observed;
  **tape dumps** (no code for an abbreviation)
* After REM the rest of the line is stored as typed.

## 3. Expressions

Priorities, highest first (**manual** p.27):

| Level | | |
|---|---|---|
| 7 | `^` right after an implicit multiplication | `AB^2` = A*(B^2), **oracle** BB06 |
| 6 | implicit multiplication | `INT 2.5A` = INT(5), **oracle** BB28 |
| 5 | functions | `INT 2.5^2` = 4, **oracle** BB16 |
| 4 | `^`, right to left | **oracle** BA01, BA02 |
| 3 | unary minus | `-2^2` = -4, `2^-2` = 0.25, **oracle** BA03-06 |
| 2 | `*` `/` | |
| 1 | `+` `-` | |
| 0 | `=` `<>` `<` `>` `<=` `>=`, giving 1 or 0 | |

* Evaluation uses two stacks, as the manual's trace (p.28): values, and
  operators, functions, unary signs and parentheses. An incoming operator
  first applies the stacked ones with higher priority (equal too, except
  for `^`). **manual**, **PC-1500**
* Implicit multiplication happens only when an operand is followed by a
  variable or π. An operand followed by a number, `(`, a function or √ is
  error 1: `2(A+B)`, `(A+B)2`, `2√9`, `√9√4`. **oracle** BB08, BB09, BB18,
  BB19
* A function takes one operand: a number, variable, π, parenthesis, or
  another function (right to left), with implicit multiplications inside
  it. A sign right after a function belongs to its operand: `INT -2.5` =
  -3. **oracle** BB22, **manual** p.19
* Unary plus is ignored. Only A( and A$( take an index; `B(2)` is error 1.
* Strings: a literal or a string variable. Two strings compare only with
  `=` and only as an IF condition, either side first: `IF "AB"=A$` works;
  `PRINT A$="X"`, `PRINT "AB"="AB"`, `IF "AB"<>"AC"` and `IF A$<>"AC"`
  are error 1, at the operator. Any other operation with a string is
  error 1, at the string (`B=A$`). Numbers compare anywhere: `PRINT A=1`
  prints 1. **oracle** BC09, BC12, BC13, BC17-BC19
* At most 9 values at once, the one being built included: nine `1^`
  terms work, ten fail. **oracle** BD01, BD02. That is the service
  manual's 8 stages plus the current value. At most 15 open parentheses:
  15 nested pairs work, 16 fail. **oracle** BD03, BD04. The function
  stack's 16 stages (service manual p.2) are 15 plus a bottom entry, and
  unary signs share them with parentheses: `-(` seven times and `-1` (15
  entries) works, eight times (17) fails. **oracle** BD08. Either overflow
  is error 1. **oracle** BD02, BD04
* The end of the expression, end of line or `:`, closes any open
  parenthesis: `SIN(30` is 0.5, `A=(1+2:PRINT A` prints 3. **oracle** BD05,
  BD06

## 4. Statements

All the statements of the manual except AREAD, CONT, DEBUG and the
printer's, which belong to the machine layer; the cassette's are parsed
here and done by the machine layer (machine/Machine.md section 10).

* Assignment, with or without LET, several separated by commas. A number
  into a string variable or a string into a number variable is error 1; a
  string is cut to 7 characters. **manual** p.53, p.47. A target must be
  followed by `=`: `PC=5` is error 1 at the C. A comma must be followed by
  another assignment: `S=5,:` is error 1 at the `:`. **oracle** BC29, BC30
* PRINT and PAUSE: one item, a number right-justified or a string
  left-justified; `,` puts two items in 12-column halves (numbers right,
  losing decimals, after a sign column; strings left, losing their tail);
  a further separator after `,` is error 1 at it (`PRINT 1,2,3`, BC24;
  `PRINT A$," OF ";B$`, BC28);
  `;` joins from the left. After `;` an item must be a variable or a string
  literal: `PRINT 1;2` and `PRINT "A";1` are error 1 at the second item;
  after `,` a number is fine (`PRINT 1/3,-1/3`). `PRINT A;B$;"X"` shows
  `1.5ABX`. `PRINT USING "m";` sets the format first. **manual** pp.56-58, **oracle** BC01, BC02, BC14,
  BC22, BC23
* USING "mask" formats every number printed until the next USING; USING
  alone cancels it. **oracle** BC03. RUN keeps it, and it does not
  format a result typed in RUN mode. **oracle** BC33
* A label heads a line: `10 "A" PRINT 1`, `10 "A":PRINT 1`, or `10 "A"`
  alone. **manual** p.33, **oracle** BC25
* GOTO, GOSUB, THEN, RUN and LIST take a line number 1-999 or a string:
  the line headed by that label, first 7 characters. Error 2 if none.
  **manual** pp.61-64
* IF: a number is true when > 0, a string when not empty. True runs the
  rest of the line, false goes to the next line. `THEN n` is `GOTO n`. The
  statements after the condition need LET: `IF A B=1` reads `AB=1` as the
  condition. **manual** pp.62-63, **oracle** BC06, BC26
* String comparison looks at the first 7 characters: a 10-character
  string stored (7 kept) equals `"ABCDEFGX"`. **manual** p.63, **oracle**
  BC12
* GOSUB and RETURN: 4 levels, a fifth GOSUB or a RETURN without one is
  error 3, shown with the line of that GOSUB. RETURN goes on after the
  GOSUB statement. **manual** p.64, **oracle** BC15, BC15b
* FOR v = a TO b STEP c: the limit and the step are integer parts (`TO
  2.9` is `TO 2`, `STEP 1.5` is `STEP 1`), at most 3 digits, else error 1
  (`TO 1000`, BC31);
  step 0 is error 1. The body runs at least once (`FOR I=1 TO 0` runs it
  once). NEXT tests before it steps: if the variable has reached the
  limit the loop ends, else the step is added and the body runs again,
  even past the limit. `FOR I=1 TO 3` leaves 3, `FOR I=1 TO 4 STEP 2` runs
  with 1, 3 and 5 and leaves 5. **manual** p.66, **oracle** BC04, BC05,
  BC11
* NEXT must name the innermost loop, else error 4; NEXT with no loop is
  error 3; a fifth FOR is error 3, even on a variable whose loop is
  still open: jumping back to a FOR line stacks a new loop each time.
  **manual** pp.66-68, **oracle** BC32
* INPUT: each typed line is evaluated as an expression (`1+2` gives 3);
  a string variable takes the text as typed unless it starts with a
  quote; `"X"` into a number variable is error 1. An error in the typed
  line shows with no line number and does not end the run: after CL
  the value is typed again. ENTER alone ends the line with no
  display. **manual** pp.54-56, **oracle** BC10
* STOP shows `BREAK AT n` and breaks the run; CONT goes on after it. A
  run is also broken by the machine (BREAK key, a PRINT or INPUT broken,
  machine/Machine.md); CONT with nothing broken does nothing. END ends
  the run. BEEP evaluates its count; the sound is the machine's.
  **manual** pp.69, 72
* The cassette: CSAVE, CLOAD, CLOAD? `"name"`; CHAIN `"name"` [, line
  or label]; PRINT#, INPUT# `"name"` [; v]. The name is a string (a
  literal or a string memory), its first 7 characters kept; anything
  else is error 1. v is a letter or A(n), $ or not, the first memory,
  error 4 past the memories (A by default). After the statement, `:` or
  the end of the line, else error 1. CSAVE, CLOAD and CLOAD? in a
  program are error 1: the manual says they are typed only. CHAIN
  evaluates its line or label before the program is loaded, then runs
  the new one from there, the stacks emptied as RUN does. **manual**
  pp.77-83; the rest is **choice**
* The GOSUB stack holds 4 return addresses of 2 bytes, the FOR stack 4
  entries of 6 bytes (where to loop back, the cell, the limit and the step
  as two 12-bit numbers): the 32 bytes of the service manual's map.
  **choice**

## 5. RUN mode

A line typed after `>` goes to the 80-step input buffer and is a command
(RUN [n], NEW, CLEAR, MEM, LIST [n], DEGREE, RADIAN, GRAD, the
cassette's statements) or an
expression or assignment, whose value is displayed. RUN keeps the
variables and empties the GOSUB and FOR stacks.

## 6. Displays

All 24 columns:

* A number right-justified, a string left-justified. **oracle** UB02, UB05
* An error: the code in column 8 followed by 16 dots; in a program the line
  number and `:` first, left-justified. `|10:    1................|`
  **oracle** UB01, BB08
* MEM: `1424STEPS 178MEMORIES`, left-justified. Steps are 1424 minus the
  program, memories the steps divided by 8, rounded down. Cells in use do
  not count: a value stored in A(30) leaves MEM unchanged (the flexible
  memories are the space the program has not taken). **oracle** UB03
* LIST: `10:` then the body, each keyword followed by one space and never
  preceded by one: `20:"AB"PRINT 1`, `30:FOR I=1TO 2:NEXT I`. **oracle**
  UB04

## 7. What the replay covers

`python3 basic/reference.py` replays basic/Oracle_Basic.md and
machine/Oracle_Machine.md (programs entered after NEW), and the typed lines
of math/Oracle_Math.md through the tokenizer and the evaluator.
pc1211-portal's basic/test_basic.py does the same with the 8085 version
(its basic/Core.md) and compares the two line by line; any implementation
named by `PC1211_IMPL` (basic/impl.py) can be replayed so.

## 8. Open

* The longest line. Typing or editing at the end of a line stops at a
  body of 77 steps (UB08, line number 5), which is the reference's rule
  (line number, body and end marker in 80 steps). A real tape
  (basic/programs/tape, PLAY line 5) holds the same line with a body of
  78. INS inside a line at the limit loses the line's last character
  (UB08), so no typing or editing makes it here; unexplained (another ROM
  in the TRS-80 PC-1, or a master not typed on a pocket). CLOAD copies, so
  it loads either way. For the line editor (machine layer): stop at 77,
  INS at the limit drops the last character.

## 9. The book programs

`python3 basic/programs/check.py` loads each program of basic/programs/
and checks its length against the published one and its example session
against the reference. 121 programs: 95 match fully, 26 differ only in
how the book writes numbers (the author retyped `9.999977889E-01` as
`.9999977889`; the oracle corpora decide formats).
Book mistakes are kept in the files as `# erratum:` lines, step counts
the transcription could not reach as `# steps N, M here`.
