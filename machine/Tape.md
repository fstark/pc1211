# PC-1211 cassette files

How a PC-1211 file sounds on tape, and what machine/tape.py does with it.
Sources are marked: **service manual** (reference/, PC-1211 service
manual p.18), **PocketTools** (bin2wav 2.09 by Torsten Mücker et al.,
the PC-1211 branch, read 2026-12-05; GPL, not copied here), **wav2bin**
(docs/wav2bin.c, the reader). Nothing here has been checked against a
recording from a real PC-1211 yet: see "To check".

## Signal

* A bit lasts 2 ms. A 0 is 4 cycles of 2 kHz, a 1 is 8 cycles of 4 kHz.
  **service manual**
* A nibble is a 0 start bit, 4 data bits lowest first, then 1 stop bits:
  5 after each nibble for the PC-1211. **PocketTools** (mode B20); the
  reader skips any number of 1 bits, so it does not depend on it.
* A byte is two nibbles, high first, except in the name (below).

## A program file

| Part | Contents |
|---|---|
| lead-in | 1 bits, about 6 s (**service manual**; PocketTools writes 3.6 s) |
| identifier | 80H for a program, 8FH for data (**PocketTools**, data "not tested" there) |
| name | 7 codes, last character first, zeros in front, each byte low nibble first; then 5FH; then a checksum |
| sync | 151 bits of 1 |
| body | the program area as stored: per line the line number (2 bytes), the body, 00H. A checksum byte after every 8 bytes. |
| gap | after every 80 bytes, 1 bits (1803 in PocketTools) while the PC-1211 refills its 80-step buffer (**service manual**) |
| end | F0H, then a few 1 bits |

* The checksum adds each byte to a running sum: the high nibble, with the
  carry out of 8 bits added back in, then the low nibble, modulo 256. It
  is written after every 8 bytes, but the sum restarts only every 80
  bytes (**PocketTools**). The name block has its own.
* No checksum before F0H when the program does not end on a multiple of 8
  (**PocketTools**). The service manual's drawing shows one; a recording
  will tell.
* The body is byte for byte the program area of basic/reference.py
  (the codes are the tape's, Language.md section 2), so CLOAD is a copy.
* A data file (PRINT#) has the data identifier, the name, then one memory
  (8 bytes) and a checksum at a time (**service manual**). How the
  PC-1211 lays out a number in those 8 bytes is unknown: our layout
  (math/Core.md) is our own. A data tape will show the real one.

## tape.py

* `read file.wav`: identifier, name, every checksum checked, the listing.
  Any PCM WAV (8 or 16 bits, mono or stereo, any rate). It measures the
  tape speed from the lead-in, finds each start bit (accepted only if its
  2 ms are 2 kHz) and reads the four data bits in 2 ms windows from it,
  so a tape a few per cent fast or slow reads.
* `write prog.bas out.wav [--name=N] [--rate=R]`: square waves, 8-bit
  mono (16 kHz by default), the format above.
* `run file.wav [typed ...]`: load into the 8085 build and RUN.
* `python3 machine/test_tape.py`: the 121 book programs written and
  read back byte for byte; read by docs/wav2bin.c too (compiled with a
  small shim for `strupr`); sine waves at 44.1 and 22.05 kHz, the tape
  5% slow or fast, a DC offset, inverted, noisy; past the noise it can
  read, a wrong program always comes with a checksum error; a bit
  flipped is caught; a program loaded from tape runs as the typed one.

## To check, with the real machine

1. A program saved by CSAVE, whose listing we have (a corpus entry):
   identifier, name block, the checksums, the end, the lengths of the
   lead-in and the gaps; the body against our tokenizer byte for byte.
2. The same with more than 80 steps (the gap and the checksum restart).
3. A file written by tape.py played into CLOAD (and CLOAD?): the PC-1211
   accepts our writer.
4. A data file (PRINT#) of a few known values, numbers and strings: the
   PC-1211's own layout of a memory.

Record as WAV, mono, 44.1 kHz, 16 bits is fine; from the CE-121/CE-122's
MIC output (what the recorder would get).
