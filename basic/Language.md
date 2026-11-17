# The PC-1211 language: rules

What basic/reference.py implements, and where each rule comes from:
**manual** (instruction manual, page), **oracle** (a reading in
basic/Oracle_Basic.md or machine/Oracle_Machine.md), **PC-1500** (the ROM's
interpreter, basic/PC1500_Interpreter.md, used where the 1211 gives no
reading and nothing contradicts it), **choice** (not observable; picked for
the 8085). Open questions are in section 8.

## 1. Memory

* Main RAM follows the service manual's map (p.7): 48 bytes of reserve
  program, the 1424-byte shared area, W-Z (4 cells), 32 bytes of GOSUB and
  FOR stacks. A-V are 22 cells in a separate 176-byte block. **manual**
* A cell is 8 bytes in math/Core.md's layout. A number is stored rounded
  to 10 digits. A string cell has byte 0 = 01H (**choice**; Core.md asks only
  for bits 0-6 not 0) and up to 7 characters, padded with 0. **manual**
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

* A stored line is the line number (2 steps), the body, and an end marker
  (1 step). **oracle** UB03 (no length byte, unlike the PC-1500). Line
  number as binary, high byte first, end marker 0DH: **choice**, after
  the PC-1500.
* The body is one step per keyword and one per character: digits, letters,
  signs, `:`, quotes and string contents. Numbers are kept as typed.
  **oracle** UB03, **manual** p.33
* π, √ and the exponent marker are single characters of their own. In the
  replay, an `E` right after digits, followed by a digit or a sign, is the
  exponent marker; any other `E` is the letter. **manual**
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
  mechanism **PC-1500**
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
* Strings: a literal or a string variable. `=` and `<>` compare two strings;
  any other operation with a string is error 1. **choice**, BC09 pending.
* At most 10 values at once, the one being built included: ten `1^`
  terms work, eleven fail. **oracle** BD01, BD02. The service manual's 8
  stages plus, presumably, two working registers. Function stack 16 stages
  (15 for parentheses), **manual** (service manual p.2); BD03 and BD04 will
  say how it counts. Overflow is error 1 until BD02 gives the code.
* The end of the expression closes any open parenthesis: `SIN(30` is 0.5.
  **oracle** BD05. Whether `:` does too is BD06.

## 4. Statements

Written so far: LET (and the assignment without it), PRINT, GOTO (line or
label), END, STOP, REM, CLEAR, DEGREE, RADIAN, GRAD. The others raise
"not yet" in the replay.

* Assigning a number to a string variable or a string to a number variable
  is error 1. A string is cut to 7 characters. **manual** p.47
* PRINT: one item right-justified (number) or left-justified (string);
  `,` puts two items in 12-column halves; `;` joins. **manual**, layout to
  be checked by BC01 and BC02.
* A label is a string at the start of a line; GOTO with a string goes to
  the first line with that label. Error 2 if none. **manual** p.33

## 5. RUN mode

A line typed after `>` is a command (RUN, NEW, CLEAR, MEM, LIST, DEGREE,
RADIAN, GRAD) or an expression or assignment, whose value is displayed.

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

## 8. Open

Waiting for readings in basic/Oracle_Basic.md:

* BD02: the error code of a stack overflow.
* BD03, BD04: the parenthesis limit.
* BD06: whether `:` closes an open parenthesis.
* BC01-BC10: the statements.
