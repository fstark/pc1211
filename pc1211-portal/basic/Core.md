# The 8085 basic layer

How basic.asm is built, called and tested. The rules it
implements are basic/Language.md. It is a transcription of
basic/reference.py: the same RAM image, the same order of checks, the
same errors. Numbers go to the numeric core (math/Core.md), and basic
only tests a number's sign or whether it is zero.

## What the including file provides

| Symbol | |
|---|---|
| IMG | page-aligned, 1792 bytes: the PC-1211 RAM image at reference.py's offsets (reserve 0, program 48, TOP 1472, W-Z, stacks 1504, input buffer 1536, A-V 1616) |
| BAS_RAM | page-aligned, 1024 bytes of scratch (value stack, operator stack, PRINT items, text buffers, TEXT) |
| CORE_RAM | the core's scratch (math/Core.md) |
| DISP | show the 24 codes at HL. A gives the kind: 0 a result, an error or MEM; 1 PRINT; 2 PAUSE; 3 a LIST line; 4 BREAK AT |
| GETLN | read a line typed at INPUT into TEXT (codes, 0-terminated). DE points to the prompt's characters (0 if none), C is its length. Returns A = 0 for a line, 1 for ENTER alone, 2 to stop the run |
| BRKCHK | called before each statement of a run; CY set stops it |
| TAPE | a cassette statement, parsed: A = the operation (1 CSAVE, 2 CLOAD, 3 CLOAD?, 4 CHAIN, 5 PRINT#, 6 INPUT#), DE = the name (7 codes, 0-padded), HL = the first memory for PRINT# and INPUT#. CY set with A = an error code shows it; K_NI (FFH): not written, as BSTAT 1 below. After CHAIN, basic runs the program loaded (machine/Machine.md section 10) |

Since IMG is page-aligned, every memory is 8-byte aligned, so no value
crosses a page, as the core requires.

## Entry points

| Name | Does |
|---|---|
| BINIT | power on: the image cleared, DEG, no USING |
| BNEW | NEW |
| BENTER | TEXT holds a line typed in PRO mode: insert, replace or delete it. Returns CY set with A = the error code if the line is refused |
| BCMD | TEXT holds a line typed in RUN mode: run it, showing everything through DISP. Afterwards BSTAT is 0; 1 if a statement not written yet was reached (a cassette statement whose TAPE answers K_NI); 2 if BRKCHK stopped the run |

TEXT holds key codes, not text. The machine layer sends the PC-1211's
codes: letters one by one (keywords are recognised by the tokenizer),
the EXP key as the exponent marker 4BH, π 19H, √ 1AH.

## Inside

* **Errors.** CATCH calls a routine and returns CY set, with A = the
  code, if anything below it raised an error (THROW restores the stack
  saved by the innermost CATCH). Three places catch errors: BCMD (shown
  with no line), the run (shown with the line of the statement), and
  INPUT's typed expression (shown with no line, then the value is typed
  again).
* **Values on the evaluator's stack** are 8 bytes, as in memory. A
  string from a memory is 01H followed by up to 7 codes, as it is
  stored. A string literal is 02H, the address of its first character
  and its length, so a literal longer than 7 characters still prints in
  full and compares on its first 7.
* **The evaluator** is reference.expr step by step: a 9-value stack and a
  15-entry operator stack of (kind, priority). An operator's kind is its
  own code (or a function's token); unary minus, `(`, `A(`, `A$(` and
  the implicit multiplication have kinds of their own.
* **The stacks in the image.** The GOSUB stack holds 2-byte 8085
  addresses. A FOR entry is the address to loop back to, the memory, and
  the limit and step packed as two 12-bit numbers in 3 bytes, 6 bytes in
  all. That is the 32 bytes of the service manual's map.
* **Numbers as text.** FVAL reads ASCII, so a literal's codes are copied
  to ASCII first. FDISP and FUSING write ASCII, which is turned into
  codes for the display.

## Size

5609 bytes, of which 319 are tables (the 46 keywords, the function
addresses, the MEM and BREAK texts). Nothing has been optimised. With
the core (4987 bytes) the interpreter is about 10.6 KB, loaded from
floppy into RAM (docs/Plan.md).

## Tests

`python3 pc1211-portal/basic/test_basic.py` runs four checks:

1. The replay of the three corpora (reference.replay) with the 8085
   build in place of the reference. Every reading matches.
2. Side by side: every line of the three corpora typed into both. After
   each line, the displays, the errors and the RAM image are compared
   byte for byte: program, memories, W-Z, A-V. The stacks are not
   compared (8085 addresses there) and neither is the input buffer.
3. The same for the 121 programs of basic/programs, run as check.py runs
   them.
4. Random lines and programs (expressions well and badly formed, every
   statement, INPUT with typed answers, USING), and random editing: lines
   replaced and deleted, spaces inside keywords, lines at the 80-step
   limit, the program area filled to error 4, every abbreviation of every
   keyword.

All four show no difference (2026-12-05; random checks also run on six
more seeds, 6000 lines and 1800 programs).
