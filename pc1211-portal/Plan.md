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
  not assumed. The ROM is 2 KB; it could perhaps be modified to 4 KB, not
  more (checked 2026-12-05), so the interpreter is loaded from floppy.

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
   emulator against the Python reference and the corpus. No sequence
   interpreter (decided 2026-12-05): the interpreter is loaded from floppy
   into 64 KB of RAM, so a few hundred bytes do not matter; plain
   assembly calling the numeric core is simpler to write and to check.
6. **Machine.** Modes, display, keyboard, LIST, MEM, printer as CE-122, the
   loader and the boot ROM, against machine/Oracle_Machine.md and the real
   Portal.

## Where things stand (2026-12-05)

* Steps 1 and 2 are done: math/Oracle_Math.md is read (sections MA to
  ME, 276 readings) and `python3 math/reference.py` matches all of it.
  The add bug is one rule (math/Numbers.md section 5, settled
  2026-11-19 with MA101 to MA115).
* Step 3 is done. asl is built by tools/build-asl.sh; the 8085 emulator
  is a C core driven from Python (machine/emu, `make -C machine/emu
  test`). math/core/ holds the numeric core in assembly, every routine
  the corpus needs, typed numbers included; `python3 math/test_core.py`
  compares it with math/reference.py. Layout, calling convention and
  size (4987 bytes) are in math/Core.md.
* Step 4 is done. basic/reference.py implements basic/Language.md
  on math/reference.py, with the RAM map as bytes and the evaluator's two
  stacks; `python3 basic/reference.py` replays the basic and machine
  corpora and the math corpus's typed lines with no difference, and
  `python3 basic/programs/check.py` runs 121 programs of the book 119
  Practical Programs with their published sizes and sessions. No
  reading is waiting. AREAD,
  CONT, DEBUG, the cassette and the printer are left to step 6.
* Step 5 is done (2026-12-05): basic/core/basic.asm is the language in
  8085 assembly, 5609 bytes on top of the core, called through four
  entry points and three hooks to the machine layer (basic/Core.md).
  `python3 basic/test_basic.py` replays the corpora on it and runs it
  side by side with basic/reference.py on the corpora, the 121 book
  programs and random lines, comparing displays and the RAM image:
  no difference.
* Next (agreed 2026-12-05), in this order:
  1. Cassette tools in Python: WAV to bytes and back, programs loaded
     into the reference and the 8085 build; tapes saved from the real
     PC-1211 check the tokenizer byte for byte. Written 2026-12-05
     (machine/tape.py, machine/Tape.md). Checked on four programs from a
     real tape (basic/programs/tape): every checksum, the timing, the
     tokenizer on 89 lines; they showed the E0H in line numbers and a
     line longer than our typing limit (Language.md section 8). Still to
     do with the cassette interface: CLOAD of our files, a data file.
  2. Step 6, the machine layer, in 8085 assembly above a small hardware
     layer (a key, the 24 cells and annunciators, beep, a timer, tape
     bytes, a printed line). The same binary runs on every host; each
     host implements only the hardware layer. Tested from Python with
     keystroke-to-display readings. Designed in machine/Machine.md; the
     first stage written 2026-12-06 (machine/core/machine.asm, about 2 KB):
     modes, SHFT, the line editor, manual calculation with playback and
     carried results, errors, PRO mode, programs with PRINT, PAUSE, INPUT,
     BREAK and CONT, DEF keys; machine/test_machine.py plays the manual's
     examples. The second stage (the same day): DEBUG, ↑ held, AREAD,
     RESERVE and the reservable keys, held keys running, BEEP; about 3 KB
     in all, 24 tests.
  3. A PC-1211 front end in SDL3 / C++23 around machine/emu's 8085 core:
     done 2026-12-06 (machine/sdl/, Machine.md section 9), the PC-1211
     drawn, its keys clicked or typed, the binary at 2 MHz; in the
     browser through Emscripten, on GitHub Pages.
  4. A Portal emulator that boots the Portal's own ROM and floppies,
     with the ROM read along the way: how to make a bootable floppy, and
     the Portal-side questions (typing π, the mode and DEF keys).
     Started 2026-12-06 (machine/portal/, Portal.md), headless, C++23
     with a C interface for the Python tests: the boot ROM runs,
     Prologue 1.5 boots from disk 0010 and lists it, and the PC-1211
     boots from a disk mkdisk.py makes, over a Portal hardware layer
     (pc1211.asm). Next: a front end (SDL), checks on the real Portal.
  5. The cassette on the Portal's floppy (2026-12-06): basic parses
     CSAVE, CLOAD, CLOAD?, CHAIN, PRINT#, INPUT# and calls the machine
     layer's TAPE (Machine.md section 10), which keeps files through
     three new hardware routines; the Portal keeps them one a track on
     its disk (fdc.asm, a polled driver after the boot ROM's), lists
     them on Ctrl+L, and boots a disk carrying two demo games. The
     floppy's writing is still to check on the real Portal (fdtest.asm).
  The real PC-1211 is about 30 times slower than the 8085 version (UB07):
  matching its speed would be a choice, not a constraint.

## What is kept from the C version

* docs/PC-1211_Manual_Reference.md and reference/ (the manual itself).
* tests/*.bas and samples/*.bas as seed programs; they are converted to the
  display-transcript format once the harness exists. (2026-12-07: samples/
  is gone; fact-orig.bas became basic/programs/misc/factorial.bas, the
  rest was dropped.)
* The C interpreter, its harness and its design documents lived in
  archive/. Nothing new depended on it. (2026-12-07: archive/ and tests/
  are gone, left in pc1211's history.)

## Open hardware questions, parked until step 6

* Serial: UART port numbers and baud clock.
* Beep hardware on the Portal.
* Whether the ROM window can be enlarged.
