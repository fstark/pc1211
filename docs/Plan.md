# Plan: a PC-1211 on the Micral Portal

Agreed 2026-11-16. Supersedes the v0.5 token-interpreter spec, the phase
summaries and the implementation plan in this folder, which described the
earlier C-reference approach.

## Goal

A faithful Sharp PC-1211 running on the R2E/CCMC Portal (8085 at 2 MHz,
64 KB RAM, 32-cell DL1416T display on ports 80H-9FH, polled keyboard on
ports 10H/11H, 48-column thermal printer). No ROM dump of the PC-1211 exists;
behavior comes from the instruction manual and from measurements on a real
PC-1211 (docs/Oracle_Tests.md). The Portal printer plays the CE-122.

## Decisions

* The deliverable is 8085 assembly, written directly. No C twin to keep in
  sync. The one exception is the BCD numeric core, which is prototyped in C
  to get the algorithms right and to generate test vectors, then transcribed.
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
* Numbers carry 12 mantissa digits internally and display 10, as the service
  manual states.
* Display: 24 cells for the LCD, the remaining 8 for the annunciators
  (DEF RUN PRO RESERVE, DEG RAD GRAD, SHIFT, BUSY, E). Characters outside
  20H-5FH (π, √, exponent marker) get fixed substitutes.
* Deployment: a 2 KB boot ROM (the socket decodes 2 KB) that loads the
  interpreter from floppy or serial into RAM. A larger EPROM is possible but
  not assumed. Decided when the interpreter runs in the emulator.

## Phases

1. Portal emulator and harness. Validated by running the existing debug ROM
   and the original boot ROM dump. Headless mode drives the test corpus.
2. Oracle corpus measured on the real PC-1211 (docs/Oracle_Tests.md).
   Runs in parallel with phase 1; needs only the owner and the machine.
3. Numeric core. BCD float in 8 bytes (sign, 2-digit exponent, 10-digit
   mantissa, matching one flexible memory): add, subtract, multiply, divide,
   compare, INT, text in and out per the manual's display rules; then square
   root, EXP, LN, LOG, SIN, COS, TAN, ATN with ASN/ACS derived, DMS/DEG, and
   power. Prototyped in C against the oracle values and host doubles, then
   in assembly against the same vectors in the emulator. Digit loops are
   designed around DAA.
4. Storage, tokenizer, evaluator, statements in assembly. Line insert and
   delete in place, LIST as detokenization. Shunting-yard evaluator with the
   machine's 8-entry data stack and 16-entry function stack and the
   precedence table of manual page 27 (implicit multiplication, functions
   without parentheses, right-to-left chains). Statements per manual section
   8, error codes 1 to 6, GOSUB and FOR depth 4.
5. Machine layer. Modes RUN/PRO/DEF/RESERVE, manual calculation, RUN, DEBUG,
   CONT, LIST, NEW, MEM, STOP/BREAK state, line editing keys, keymap from the
   Portal keyboard to PC-1211 keys, reserve programs, printer as CE-122.
6. Loader and hardware. Serial or floppy loader in the 2 KB boot ROM, then
   the corpus on the real Portal for a hand-checked subset.

## What is kept from the C version

* docs/PC-1211_Manual_Reference.md and reference/ (the manual itself).
* tests/*.bas and samples/*.bas as seed programs; they are converted to the
  display-transcript format once the harness exists.
* The C interpreter, its harness and its design documents live in archive/.
  It still builds and runs its tests from archive/c-interpreter. Nothing new
  depends on it.

## Open hardware questions, parked until phase 6

* Serial: UART port numbers and baud clock.
* Beep hardware on the Portal.
* Whether the ROM window can be enlarged.
