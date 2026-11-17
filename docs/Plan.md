# Plan: a PC-1211 on the Micral Portal

Agreed 2026-11-16. Supersedes the v0.5 token-interpreter spec, the phase
summaries and the implementation plan in this folder, which described the
earlier C-reference approach.

## Goal

A faithful Sharp PC-1211 running on the R2E/CCMC Portal (8085 at 2 MHz,
64 KB RAM, 32-cell DL1416T display on ports 80H-9FH, polled keyboard on
ports 10H/11H, 48-column thermal printer). No ROM dump of the PC-1211 exists;
behavior comes from the instruction manual and from measurements on a real
PC-1211 (the Oracle corpora in math/, basic/ and machine/). The Portal
printer plays the CE-122.

## Decisions

* The deliverable is 8085 assembly. Each layer is first pinned in a Python
  reference implementation against the oracle readings, then transcribed
  in one pass and tested against that reference: math/reference.py for
  the numeric core, a basic reference for the language (revised
  2026-11-17; originally only math had one). No C twin.
* Assembler: the Macroassembler AS (asl), built from source. Macros, includes,
  structured directives, 8085 undocumented instructions.
* Test bed: a purpose-built headless Portal emulator on the Mac, with a
  terminal front end for interactive use and a scripted mode for the harness
  (load binary, feed keystrokes, capture the 32-cell display over time).
* Authority: the instruction manual. Oracle: the real PC-1211. Test
  expectations are changed only by a human.
* The PC-1211 memory image follows the service manual's RAM map
  (docs/PC-1211_Service_Manual_Notes.md): 48 bytes of reserve program, a
  1424-byte area shared by the program growing up and flexible memories
  A(27)-A(204) growing down at 8 bytes each, W-Z, then the GOSUB and FOR
  stacks; A-V in a separate 176-byte block; an 80-step input buffer. One
  step is one byte, keywords are one-byte tokens, so MEM reports the real
  figures.
* Numbers carry 12 mantissa digits internally and display 10 (rounded), as
  the service manual states and math section MA confirms. Rules:
  math/Numbers.md and math/Functions.md.
* Display: 24 cells for the LCD, the remaining 8 for the annunciators
  (DEF RUN PRO RESERVE, DEG RAD GRAD, SHIFT, BUSY, E). Characters outside
  20H-5FH (π, √, exponent marker) get fixed substitutes.
* Deployment: a 2 KB boot ROM (the socket decodes 2 KB) that loads the
  interpreter from floppy or serial into RAM. A larger EPROM is possible but
  not assumed. Decided when the interpreter runs in the emulator.

## Structure: math, basic, machine

The work, the corpus and the code are split three ways, and the split is
kept hard: a file belongs to one of the three.

* **math/**: number representation, the four operations, display
  conversion, the mathematical functions, USING formatting, comparison and
  number to integer. Its corpus is math/Oracle_Math.md, its rules
  math/Numbers.md and math/Functions.md, its reference implementation
  math/reference.py. Its code will be the numeric core, with no
  knowledge of BASIC; basic never looks inside a number. Guiding principle: the original
  designers chose what was easiest to code on a 4-bit digit-serial BCD CPU,
  so when two rules fit the readings, the simpler one is right. This also
  shows where an 8085 would fit badly.
* **basic/**: the language. Expression parsing (precedence, implicit
  multiplication, functions without parentheses), statements, PRINT and
  USING layout, strings, program storage. Corpus basic/Oracle_Basic.md.
* **machine/**: everything around the language. Power-on state, modes,
  annunciators, error display, MEM and the memory map, LIST, keyboard,
  printer, and on the Portal side the emulator, the HAL and the loader.
  Corpus machine/Oracle_Machine.md.

## Order of work

1. **Math, representation and operations.** Done (2026-11-16): rules in
   math/Numbers.md, including one firmware accident in the alignment
   of add and subtract that has to be copied.
2. **Math, functions, USING and conversions.** Done (2026-11-17): the
   PC-1211 runs the PC-1500 ROM's function algorithms with three
   differences (math/Functions.md); USING, comparison and number to
   integer are in math/Numbers.md. math/reference.py implements
   all of it and reproduces every reading of math/Oracle_Math.md.
3. **Math in 8085.** The numeric core in assembly, tested in the emulator
   against the Python reference implementation and the corpus. Needs the emulator and the
   assembler, which are built at this point (machine/ side, but no PC-1211
   behaviour involved yet).
4. **Basic, in Python.** Tokenizer, evaluator, statements, storage,
   specified and implemented as a Python reference on top of
   math/reference.py, against basic/Oracle_Basic.md and the manual.
   It models the real machine's structures (the RAM map, one-byte
   tokens, the data and function stacks) so MEM, depth limits and errors
   come out right, and so the 8085 version is a transcription.
5. **Basic in 8085.** The language in assembly in one pass, tested in the
   emulator against the Python reference and the corpus. Decision to take
   at the start of this step: a sequence interpreter shared by basic and
   math (math/Core.md, Size).
6. **Machine.** Modes, display, keyboard, LIST, MEM, printer as CE-122, the
   loader and the boot ROM, against machine/Oracle_Machine.md and the real
   Portal.

## Where things stand (2026-11-17)

* The math layer is specified: math/Oracle_Math.md (sections MA to ME, all
  read), math/Numbers.md, math/Functions.md. `python3
  math/reference.py` replays the whole corpus and matches every reading;
  it is the reference for the 8085 code.
* Step 3 is done. The test bed exists: asl built by
  tools/build-asl.sh, an 8085 core in C driven from Python
  (machine/emu, `make -C machine/emu test`). The number layout and
  calling convention of the 8085 core are in math/Core.md: one typed
  8-byte value layout everywhere (type and sign, exponent, 12 BCD
  digits; a memory holds it rounded to 10). math/core/ holds the
  assembly and `python3 math/test_core.py` compares it with
  math/reference.py. Written so far: move, negate, absolute value,
  rounding to 10 digits, store, the four operations (add with the
  add bug), display conversion, compare, INT, SGN, number to integer,
  USING, and of the functions so far the window toolkit, √, 10^x, EXP,
  LOG, LN, ^, SIN, COS, TAN, ATN, ASN and ACS with the angle modes,
  DEG, DMS, π, number input. The whole math corpus replays with every
  numeric routine on the 8085, typed numbers included. Size 4941 bytes
  (math/Core.md, Size); a sequence interpreter for the function glue is
  kept in reserve.
* Step 4 has started: basic/Language.md holds the rules
  so far (storage, tokens, expressions, displays) and basic/reference.py
  implements them on math/reference.py, with the RAM map as bytes and the
  evaluator's two stacks. It replays the BA, BB and UB readings and the
  math corpus's typed lines. The statements (BC) are unread; FOR, IF,
  GOSUB, INPUT, USING are not written yet.

## What is kept from the C version

* docs/PC-1211_Manual_Reference.md and reference/ (the manual itself).
* tests/*.bas and samples/*.bas as seed programs; they are converted to the
  display-transcript format once the harness exists.
* The C interpreter, its harness and its design documents live in archive/.
  It still builds and runs its tests from archive/c-interpreter. Nothing new
  depends on it.

## Open hardware questions, parked until step 6

* Serial: UART port numbers and baud clock.
* Beep hardware on the Portal.
* Whether the ROM window can be enlarged.
