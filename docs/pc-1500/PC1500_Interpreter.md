# The PC-1500 BASIC interpreter, as a model for the PC-1211

A survey of the BASIC interpreter in docs/pc-1500/PC-1500_ROM-A0x.lh5801.asm,
read for what the PC-1211 may share with it. Addresses are ROM addresses as
labelled in the disassembly. Each finding is marked **[code]** (read in the
code) or **[inferred]** (deduced from context, naming or arithmetic, not
traced instruction by instruction). Nothing here is a PC-1211 reading; where
a finding meets the PC-1211 manual (docs/PC-1211_Manual_Reference.md) it is
marked *match* or *differs*.

## Summary

Likely carried over (the PC-1500 matches the PC-1211 manual):

* The priority order of the evaluator: functions > `^` > unary sign > `*` `/`
  > `+` `-` > relations. `^` is right-associative, compound functions apply
  right to left, and a function without parentheses takes exactly one
  operand. The two-stack scheme (left operands on a data stack, operators,
  functions, unary signs and `(` on an operator stack) is the one the
  PC-1211 manual traces on p.28.
* The keyword table order: a period abbreviation takes the first keyword in
  the table that starts with the typed letters, and the table order gives
  the PC-1211 abbreviations (P. PRINT, I. INPUT, G. GOTO, GOS. GOSUB,
  RE. RETURN, PA. PAUSE, CL. CLEAR, ST. STOP, STE. STEP, LE. LET, SI. SIN,
  LO. LOG ...). Three differ (D., DE., RA.), because of PC-1500 keywords.
* A 2-byte line number at the start of each stored line, the 80-byte input
  buffer, 8-byte variable cells, fixed numeric variables A-Z at consecutive
  cells, indexed through `@(1)`..`@(26)` (the PC-1211's A(1)..A(26)).
* The single characters π and √ in the operator table, mapped to PI and SQR.
* FOR keeps TO and STEP as integers, not as numbers.
* Linear line search, label search by comparing a quoted string at the
  start of a line.

Does not carry over (the PC-1500 differs from the PC-1211 manual):

* **No implicit multiplication.** `2A`, `2(A+B)`, `2π` are syntax errors. The
  PC-1211's rules 3 and 4 (p.27) must be designed from the manual and the
  oracle; there is no ROM model for them.
* **No fixed stack depths.** Data stack, operator stack, FOR and GOSUB stacks
  share one 200-byte region and fail only when they meet. The PC-1211's
  8 / 16 (15) / 4 / 4 stages are fixed counts.
* Keywords are 2-byte tokens (PC-1211: 1 step); every line has a length byte
  (PC-1211: unknown); line numbers go to 65279 (PC-1211: 999).
* NEXT finds its FOR by searching the FOR stack and silently drops inner
  loops; the PC-1211 raises error 4 for crossed loops.
* Error numbers are unrelated (PC-1500 has ~30 codes, PC-1211 six), though
  the conditions behind them are mostly the same set.
* String variables are separate 16-byte cells; the PC-1211's A and A$ share
  one 8-byte cell with 7 characters. `@()` stops at 26; there are no
  flexible memories, DIM arrays instead.

## 1. Expression evaluator

Entry `CALC_EXPR_3` $D6DF (vector DE): evaluates from Y to AR-X ($7A00).
Main loop $D6FA..$D909.

**Stacks** [code, with the pointer names inferred]. Everything lives in RAM
page $7A. `INIT_SYS_ADDR_5` $CFFB sets the FOR pointer to $38 and the GOSUB
pointer to $FF: the FOR stack grows up from $7A38, the GOSUB stack down from
$7AFF. At entry the evaluator copies the two pointers ($7890, $7891) into its
own pair ($7892 data stack, $7893 operator stack), the data pointer plus 4
($D6E5..$D6F2) [inferred: that $7890/$7891 are the FOR and GOSUB pointers;
it fits $D83A, which tests "operator stack empty" by comparing $7893 with
the GOSUB pointer]. So the data stack grows up above the FOR stack and the
operator stack grows down below the GOSUB stack.

* Data stack: 8-byte entries, a copy of AR-X (`ARX_2_BSTK` $DBF5, pop $DC16).
* Operator stack: 2-byte entries, high byte = priority or class, low byte =
  character or token low byte (`UREG_2_BSTK` $DBE0, pop $DBD3).
* AR-X holds the current operand; a value goes to the data stack only when
  a binary operator is pushed ($D893: operator, then AR-X). Unary signs,
  functions and `(` push only an operator entry ($D75F). So the data stack
  depth is the number of pending binary operators.

**Overflow** [code]. `UREG_2_BSTK` fails when the operator pointer would
cross the data pointer, `ARX_2_BSTK` when data pointer + 6 reaches the
operator pointer (or is below $38). Both load UH = $0E and return carry
($DC2F), and the evaluator branches to the error exit (`VCS ($48)` after
each push, e.g. $D723, $D764, $D896). Error 14. No count is kept: depth
depends on how much FOR/GOSUB space is in use. *Differs* from the PC-1211's
fixed 8 / 16 stages; which error the PC-1211 gives is an oracle question.

**Operator table** `FVAL_TBLE`, 17 entries of 5 bytes, searched by
`SEARCH_OP_TBL` $DA98. [code] The header says $C3A8; counting bytes from
$C36B and the search start ($C3A7 + 4) put it at **$C3AB**, ending at
$C3FF just before the interpreter at $C400 [inferred, arithmetic].
Bytes: character, priority, allowed-state mask, next state, handler offset
from $D755. An unknown character resolves to the CR entry ($DAA5, XL=$D4),
so it ends the expression.

| char | prio | mask | meaning |
|---|---|---|---|
| `+` `-` | $81 | $3F | binary, or unary when an operand is expected |
| `*` `/` | $82 | $22 | binary |
| `^` | $84 | $22 | binary, right-associative |
| `=` `<` `>` | $80 | $22 | relations; `<=` `>=` `<>` combined at $D76A..$D786 |
| CR | $00 | $22 | end |
| `,` | $60 | $22 | argument separator / end of expression |
| `(` | $20 | $1D | |
| `)` | $10 | $22 | |
| `.` `"` `&` | $00 | $1D | number, string, hex constant |
| π ($5D) | $F1 | $1D | PI |
| √ ($5B) | $F1 | $1D | pushed as SQR token $F16B ($D7B9) |

Other priorities, from the code: unary `+` `-` $83 ($D758), functions $F1
(the token's high byte, pushed at $D8CC), AND and OR $70 ($D8B9..$D8BD).
Full order: function $F1 > `^` $84 > unary $83 > `*` `/` $82 > `+` `-` $81
> relations $80 > AND OR $70 > `,` $60 > `(` $20 > `)` $10 > CR $00.
*Match* with PC-1211 rules 5 to 10 (p.27). AND/OR do not exist on the
PC-1211.

**State** [code]. $7881 holds a one-hot state; the mask byte says in which
states a symbol is legal, the fourth byte gives the next state. Operand
expected = $1D (start 1, after a binary operator 4, after a sign 8, after a
function $10); operator expected = $22 (after an operand 2, after `)` $20).
Digits ($D6FA) and letters ($D70E) test `BII ($7881),$1D` and give error 1
otherwise ($D6F7 -> $DA25, UH=1).

**Reduction** $D83A..$D893 [code]. On a binary operator: compare its
priority with the top of the operator stack. Top lower: push. Top higher:
pop and apply ($D86E), repeat. Equal: push if `,` or `^` ($D88B..$D891),
else pop (left-associative). Prefix items (`(`, unary sign, function) are
pushed without comparing, so `LN ABS A` applies right to left. *Match*.

**Unary minus** [code]. `+` or `-` in an operand-expected state is pushed
as $83/char ($D752..$D764). Applied at $D8D7..$D8EF: for `-`, flip the sign
bit of AR-X ($7A02) unless the value is zero; `+` does nothing. So `-2^2` =
-4 and `2^-3` works. *Match* (PC-1211: power above sign above `*`).

**Functions without parentheses** [code + inferred]. A function token
(low byte $60..$7F) is pushed with priority $F1 ($D8C6). Every binary
operator has lower priority, so the next operator of any kind pops it: the
argument is one operand (number, variable, parenthesized group, π, or
another prefix chain). `SIN 30+1` = (SIN 30)+1, `SIN 2^2` = (SIN 2)^2.
Functions with parentheses go through the same path: `(` sits above the
function, `)` pops to it ($D7BD..$D805), commas count arguments in
`NUMARGS`. Tokens $50..$5F without argument (PI, MEM, TIME, INKEY$) are
evaluated at once ($D8CF). A statement token (low byte >= $80) ends the
expression ($D8A3).

**Implicit multiplication: absent** [code]. After an operand the state is 2;
a digit, letter, `(`, π or √ there is error 1. *Differs*: the PC-1211's
`2A`, `πB`, `SIN 2A` = SIN(2*A), `2A^3` = 2*(A^3) have no counterpart.

## 2. Tokens and program storage

**Tokens** [code]. Two bytes, high byte >= $E0. `LOAD_NEXT` $DD08 reads a
byte; >= $E0 means it is the first of a token pair. The built-in table uses
$F0xx and $F1xx; $E0..$EF and other $Fx values belong to extension
modules (CE-150 etc., searched by bank at $FA44). Low byte < $80 is a
function or operator, >= $80 a statement (comment at $C054; dispatch test
$C44F). Examples: functions $F150..$F17F (AND $F150, OR $F151, ABS $F170,
SIN $F17D), statements $F180..$F1B6 (GOTO $F192, GOSUB $F194, NEXT $F19A,
REM $F1AB, STEP $F1AD, TO $F1B1) and $F084..$F09F (USING $F085, LIST $F090,
INPUT $F091, PRINT $F097). *Differs* (PC-1211: 1 step per keyword).

**Keyword table** $C054..$C34E, pointer table $C020..$C053 [code]. Per entry:
a control byte, the name in ASCII, the token (2 bytes), the handler (2 bytes).
The pointer table has one word per initial letter A..Z ($0000 if none) and
points at the *second* letter of the first keyword with that initial; the
first letter is never compared. Grouped by initial; within a group longer
names come before their prefixes (DEGREE before DEG, PEEK# before PEEK).
The control nibble's low 4 bits are the name length; bit $10 marks the last
keyword of a group (EQU values in the table; tested at $FA3B). The other
bits are not decoded here; the stored byte is built by a macro `CNIB` whose
definition is not in the repository.

**Stored line** [code, length semantics inferred]. Line number, 2 bytes,
high byte first ($CFA6..$CFAA); a length byte; the tokenized body ending in
$0D. The line skip is "body start + length" ($D35C..$D360), and execution
ends a line at $0D ($C404), so the length covers the body including $0D
[inferred; the off-by-one in $CF34..$CFAE was not traced]. A line number
>= $FF in the high byte marks the end of the program ($D302). Line numbers
1..65279 (`DEC_2_HEX` $D3D5 rejects $FFxx, error 30; GOTO uses range class
$82 of `ARX_2_INT`, table $D6AD). *Match*: 2-step line number. *Differs*:
range 999, and whether the PC-1211 stores a length byte is unknown (MEM
after `10 A=1` would tell).

**Insert, replace, delete** `PRGLINE_TDI` $CF27 [code]. Parse the line
number from the input buffer ($7BB0, `LDI YL,$B0`); search it ($D2E0); if
present, delete it by moving the rest of the program down ($CF5D); if the
new body is empty, stop there (deletion); else check room against RAM end
($CF7F, error 13), move the tail up ($CF93), write number, length and body
($CFA0..$CFB3). Lines are kept sorted.

## 3. Keyword recognition

Tokenizer `TOK_INBUF` $F957..$FA57, run over the input buffer at ENTER
[code].

* Spaces outside strings are dropped ($F9AB), so `1 0` is `10` and
  `A B` is `AB`. Spaces (and the insert code $27) are also skipped while
  matching a keyword ($F9E0..$F9E7), so `PR INT` tokenizes as PRINT.
* Only `A`..`Z` ($41..$5A) start a keyword search; lowercase and other bytes
  are copied ($F9AF..$F9B5). No case folding.
* No word boundary: the first table entry whose letters match wins, the next
  character is not checked. `PRINTA` = PRINT A, `FORI=1TOB` works.
* Period: once the typed letters match so far, `.` skips the rest of the
  table name and takes that entry's token ($F9EB..$F9F3). So `X.` is the
  first keyword in table order beginning with X. Table order gives:
  P. PRINT, I. INPUT, G. GOTO, GO. GOTO, GOS. GOSUB, C. CONT, CL. CLEAR,
  R. RUN, RE. RETURN, S. STOP, ST. STOP, STE. STEP, A. AREAD, AS. ASN,
  L. LIST, LE. LET, LO. LOG, N. NEXT, T. THEN, TA. TAN, E. END, EX. EXP,
  F. FOR, B. BEEP, M. MEM, U. USING, PA. PAUSE, SI. SIN, DEG. DEGREE,
  GR. GRAD. All *match* the PC-1211 table (section 13). *Differ*: D. and
  DE. (PC-1500 DIM and DEGREE; PC-1211 DEBUG, which the PC-1500 lacks),
  RA. (PC-1500 RANDOM; PC-1211 RADIAN).
* Inside `"..."` nothing is tokenized ($F96E toggles a flag); after REM
  ($F1AB) the rest of the line is copied ($FA0F..$FA1D).

The table order looks chosen to keep the PC-1211 abbreviations [inferred].

## 4. Errors raised by the interpreter

Error number in UH, shown in decimal by `ERRN` $CD8B ($CDC0 converts with
`VMJ ($10)`, data $40). `ERR1` $CD89 is error 1. [code for the location,
conditions from context]

| code | where | condition |
|---|---|---|
| 1 | $CD89, $DA25 | syntax; symbol illegal in the evaluator state; AND, OR, THEN, TO, STEP executed as statements (their table vector is $CD89) |
| 2 | $C70D | RETURN with empty GOSUB stack ($C6B5); NEXT whose variable is not on the FOR stack ($C70A) |
| 7 | $D50C | variable name or type not allowed here |
| 9 | $D5A1 | array subscript beyond its DIM |
| 11 | $D31E | line or label not found |
| 13 | $CFC2 | no room for a program line |
| 14 | $DC2F, $C774 | basic stack full: evaluator stacks meet, or a FOR frame does not fit |
| 15 | $C673 | a GOSUB frame does not fit |
| 19 | $D6A9, $C75E | integer argument out of its range class; STEP 0 |
| 26 | $C904, $C518 | INPUT in calculator mode; GOTO under a display flag (not decoded) |
| 28 | $F957 header | token inside a string while tokenizing |
| 30 | $D3F1 | decimal integer too large ($FF00 or more) |

PC-1211 mapping by kind: line not found (11) is PC-1211 error 2; nesting
overflow (14, 15) and RETURN/NEXT without partner (2) are PC-1211 error 3;
no room (13) and subscript range (9) are PC-1211 error 4. The numbers are
not inherited; the set of conditions largely is [inferred].

## 5. Control flow

**GOSUB** $C64E [code]. Frame of 6 bytes, pushed downward from $7AFF:
program pointer within the line (2), current line number (2, from $789C),
line start address (2, from $789E) (`INST_2_BSTK` $DEFC,
`PROC_STAT_2_MEM` $DEE3). Overflow when the new frame would reach the FOR
pointer ($C65E), error 15. RETURN $C6AC: GOSUB pointer $FF means empty,
error 2; else restore the 3 words ($DEC7) and pop 6.

**FOR** $C711 [code]. Frame of 12 bytes, pushed upward from $7A38:
variable address (2), TO (2), STEP (2), then the same 6-byte program
pointer as GOSUB, pointing after the FOR statement. TO and STEP are
converted to signed 16-bit integers (`ARX_2_INT` class $04, $C749 and
$C759, range -32768..32767, else error 19); STEP defaults to 1 ($C761),
STEP 0 is error 19. Overflow when the frame would reach the GOSUB pointer
($C71F..$C726), error 14. There is no test before the first pass: FOR
pushes and continues ($C766..$C773) [inferred from the absence of a
comparison there]. If the variable already has a frame (`VAR_ON_BSTK`
$D04C, called at $C716), that frame is reused: the pushes restart at it and
the FOR pointer is set after it, dropping the frames above.
*Match*: TO and STEP integer-only (PC-1211 p.66). *Unknown*: the PC-1211
range ("< 3 digits" in the manual notes).

**NEXT** $C704 [code]. Searches the FOR stack top down for a frame with
the same variable address ($D04C..$D063); none is error 2. Found: the FOR
pointer is cut to that frame ($C6C3), so inner loops are dropped silently.
Adds STEP, compares with TO by subtraction and sign ($C6D5..$C6F3), loops
by restoring the frame's program pointer ($C6BC), else pops 12 bytes
($C6FF). *Differs*: PC-1211 gives error 4 for crossed loops and error 3 for
NEXT without FOR.

Both stacks share $7A38..$7AFF (200 bytes) with the evaluator stacks, so
depth limits depend on use: about 33 GOSUBs or 16 FORs alone [inferred,
arithmetic]. *Differs* from the PC-1211's 4 and 4.

**GOTO and line search** `FIND_LINE` $CC86, `LINE_SEARCH` $D2E0..$D370
[code]. Linear walk with the length byte. A numeric target at or after the
current line is searched from the current line ($D327..$D340), otherwise
from the program start [inferred: reading of the compare at $D32A]. A label
target (UH=$FF) matches only lines whose body starts with `"`, compared as
strings with `COMPARE_STR` $D0F9, equality ($D341..$D359). Not found:
error 11.

**Statement dispatch** $C401..$C457 [code]. A statement token jumps to its
table vector (`VMJ ($1C)`); anything else falls into LET ($C458), so LET is
optional. `:` and $0D end a statement (`CHECK_AT_END` $DCC5).

## 6. Traces of a simpler machine

* **A..Z as an array** [code]. `@(n)` ($D510, `DEFAULT_VAR` $D52A)
  indexes the fixed numeric variables, n from 1 to 26 (range class $0F:
  table entry $FFE5 at $D6AD+14 gives n < 27, bit 0 forbids 0). The cell
  of variable n is $78F8 + 8n ($D485..$D4A6): A at $7900, Z at $79C8, 8
  bytes each, consecutive. This is the PC-1211's A(1)=A..A(26)=Z with
  the flexible part cut off. *Differs*: no A(27) and above.
* **8-byte cells** [code]. Numbers are 8 bytes (AR-X $7A00, variables,
  data stack entries, `ARX_FRM_BSTK` copies 8). *Match*.
* **Strings** [code]. Fixed string variables are separate 16-byte cells:
  A$..D$ at $78C0, E$..O$ at $7650, P$..Z$ at $7750 ($D490..$D4A2, index
  times 16 modulo 256). *Differs*: PC-1211 shares the 8-byte cell between
  A and A$, 7 characters.
* **π and √ as single characters** [code]. Entries $5D and $5B in the
  operator table, besides the PI and SQR keywords. They look like the
  PC-1211 keys carried along [inferred].
* **80-byte input buffer** [code]: $7BB0..$7BFF ($CF29, tokenizer at
  $F95D). *Match* (PC-1211: 80 steps).
* **DEF keys and labels** [code]. DEF + letter runs the line labelled with
  that letter ($C529, table $C36B). The PC-1211 has the same DEF-key label
  mechanism; the PC-1500 adds reserve-key text.
* **Integer FOR limits** (section 5) and **2-byte line numbers** (section 2).

## Not determined

* The exact stored-line length (whether it includes $0D) beyond the skip
  arithmetic; the meaning of the upper control-nibble bits.
* The purpose of the +4 between the FOR pointer and the data stack base
  ($D6EC), and the byte $10 written at $7894 on evaluator entry.
* What the condition behind error 26 in GOTO ($C518) is.
* The NEXT arithmetic in detail (A01/A03 and A04 versions differ,
  $C6C2..$C702).
