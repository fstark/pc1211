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

* The deliverable is 8085 assembly, written directly. No C twin to keep in
  sync. The one exception is the numeric core, whose rules and algorithms
  are first pinned in a Python model (math/numeric_model.py) against the
  oracle readings, then transcribed.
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
  the service manual states and oracle tests A01-A68 confirm. Rules:
  math/Numeric_Model.md.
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
  conversion, and the mathematical functions. Its corpus is
  math/Oracle_Math.md, its rules math/Numeric_Model.md and math/Functions.md,
  its executable model math/numeric_model.py. Its code will be the numeric
  core, with no knowledge of BASIC. Guiding principle: the original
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

1. **Math, representation and operations.** Done: math/numeric_model.py
   reproduces all 96 section A readings (2026-11-16). Rules in
   math/Numeric_Model.md, including one firmware accident in the alignment
   of add and subtract that has to be copied.
2. **Math, functions.** Section D of the math corpus, with guard-digit
   lines that expose all 12 digits. Then identify the algorithms: candidates
   are tested in Python against the 12-digit values before any assembly.
   Cross-checks: the same points on the Sharp EL-5100, and the PC-1500 ROM
   (available, disassembled) if the PC-1500 gives the same digits, since a
   shared lineage would hand us the algorithms. Output: math/Functions.md
   with the algorithm of each function, and the Python model extended.
3. **Math in 8085.** The numeric core in assembly, tested in the emulator
   against the Python model and the corpus. Needs the emulator and the
   assembler, which are built at this point (machine/ side, but no PC-1211
   behaviour involved yet).
4. **Basic.** Tokenizer, evaluator, statements, storage, against
   basic/Oracle_Basic.md.
5. **Machine.** Modes, display, keyboard, LIST, MEM, printer as CE-122, the
   loader and the boot ROM, against machine/Oracle_Machine.md and the real
   Portal.

## Where things stand (2026-11-16)

* Math section A: complete, model agrees with every reading.
* Math sections B and D: B read, D read to D20, all decoded in
  math/Functions.md. Found so far: √ is a separate routine and exact
  (truncated); `^` is not, every power reads 1 to 6 units low, best
  explained as EXP(y*LN x) with truncation at each step; ACS = 90 - ASN
  digit for digit; quadrant points give exact zeros; ATN 1 and ATN 1E99
  exact, ASN 0.5 four units high. The method: two reserve keys hold the
  guard string (setup at the top of section D in math/Oracle_Math.md).
  Variables hold only 10 digits, so nothing can go through a variable or
  a program.
* LN, LOG, EXP read. The PC-1500 ROM's function routines, emulated digit
  for digit in math/pc1500_model.py, reproduce 38 of 40 PC-1211 function
  readings untuned; the two misses are `^` input checks (0^0, negative
  base). Plan: port the PC-1500 algorithms to the 8085, with the PC-1211's
  own `^` front-end. Remaining readings only confirm untested paths (RAD,
  GRAD, angles >= 10, DMS/DEG, π) and the model predicts them.
* Basic and machine corpora exist (basic/Oracle_Basic.md with B01 to B08
  read, machine/Oracle_Machine.md) and wait their turn.
* No emulator, assembler or 8085 code yet; that is step 3.

## What is kept from the C version

* docs/PC-1211_Manual_Reference.md and reference/ (the manual itself).
* tests/*.bas and samples/*.bas as seed programs; they are converted to the
  display-transcript format once the harness exists.
* The C interpreter, its harness and its design documents live in archive/.
  It still builds and runs its tests from archive/c-interpreter. Nothing new
  depends on it.

## Open hardware questions, parked until step 5

* Serial: UART port numbers and baud clock.
* Beep hardware on the Portal.
* Whether the ROM window can be enlarged.
