# PC-1211 cassette files

How a PC-1211 file sounds on tape, and what machine/tape.py does with it.
Sources are marked:

- **real tapes**: 19 programs from four Tandy tapes (Golf, Calendars,
  Engineering Math II, Business Statistics), recorded, with their decoded
  streams and listings, in basic/programs/tape
- **service manual**: manuals/, the PC-1211 service manual, p.18
- **PocketTools**: bin2wav and bas2img 2.09 by Torsten Mücker et al.,
  read 2026-12-05. They are GPL and nothing is copied here.
- **wav2bin**: docs/wav2bin.c, the reader

## Signal

* A bit lasts 2 ms. A 0 is 4 cycles of 2 kHz, a 1 is 8 cycles of 4 kHz.
  **service manual**, **real tapes**
* A nibble is a 0 start bit, then 4 data bits lowest first, then 4 kHz
  until the next start bit. Those stop "bits" are not whole bits: the
  PC-1211 makes the signal in software, so the gap is however long its
  code takes. Measured in half cycles of 4 kHz (125 µs; a bit is 16):
  * 74 after a byte's first nibble, 92 after its second (82 for about
    one byte in eight, with no pattern in the byte's value);
  * 76 after each nibble of the name;
  * now and then almost none: about one bit, or the next start bit
    straight after the data. The PC-1211's reader takes all of these,
    and so does ours.

  **real tapes**. PocketTools writes 5 whole bits (80) after every
  nibble.
* A byte is two nibbles, high first. In the name, each byte is sent low
  nibble first.

## A program file

| Part | Contents | Real tapes (half cycles of 4 kHz) |
|---|---|---|
| lead-in | 1s | 39,296 (4.9 s; the service manual says about 6 s) |
| identifier | 80H for a program, 8FH for data (**PocketTools**, data untested) | |
| name | 7 codes, last character first, zeros in front; then 5FH; then a checksum | 15 between the checksum's two nibbles |
| sync | 1s | 3,510 (0.44 s) |
| body | the program area, a checksum byte after every 8 bytes | |
| gap | after the checksum of every 80 bytes, while the PC-1211 refills its 80-step buffer (**service manual**) | about 29,600 (3.7 s) |
| end | F0H; then F0H again with a long gap between its nibbles: F, 609, then 0, then the signal stops | |

* **Checksum.** Each byte goes into a running sum: first its high nibble,
  adding the carry out of 8 bits back in, then its low nibble, all
  modulo 256. The sum is written after every 8 bytes, but it only starts
  again from 0 every 80 bytes. The name block has its own checksum.
  **PocketTools**, confirmed by **real tapes** (every checksum of the four
  files, and the .tap byte streams).
* **No checksum before F0H** when the file doesn't end on a multiple of 8
  bytes. **real tapes**
* **The body** is the program area as basic/reference.py stores it, so
  CLOAD is a copy. A line is its number, then the body, then 00H. The
  number is E0H plus the hundreds in the first byte, then the tens and
  units in BCD: line 400 is E4H 00H. **real tapes** and **PocketTools**
  bas2img (`n / 100 | 0xE0`). wav2bin ignores the E.
* **A last line with no 00H.** On one tape (SV, Business Statistics) the
  end mark comes straight after the last line's body. The PC-1211 wrote
  it so; what its CLOAD makes of it is unknown. tape.py's loader adds the
  00H (a choice). The .bin made by a third-party tool stops before that
  line.
* **Listings.** Each program's .bas is written from the tape's bytes by
  tape.listing (UTF-8: π, √, E for the exponent marker after digits),
  and each of its 669 lines tokenizes back to exactly the tape's bytes
  (machine/test_tape.py). The .tap is the stream with its checksums, the
  .bin the body. The recordings (.wav, 147 MB) stay out of git. The
  listings that came with them (.txt, from another tool) drew the
  exponent marker as € and π as Π.
* **A longer line than the machine lets you type.** PLAY's line 5 is 81
  steps, a 78-step body. On the user's PC-1211, typing or editing at the
  end of a line stops at a body of 77 (UB08), as our rule does. How the
  tape's line was made is open (basic/Language.md section 8).
* **Data files.** A PRINT# file has the data identifier, the name, then
  one memory (8 bytes) and a checksum at a time. **service manual** How
  the PC-1211 lays out a number in those 8 bytes is unknown: our layout
  (math/Cells.md) is our own, and a data tape would show the real one.

On the Portal the cassette is the floppy (machine/Machine.md section 10,
pc1211-portal's portal/Portal.md section 3): a program's file keeps the bytes
the tape carries between its name and its end mark, without the
checksums (`tape.program_of` gives a .bas file's); a data file, the
memories as they are in memory.

## tape.py

* `read file.wav` shows the identifier and name, checks every checksum,
  and prints the listing. It reads any PCM WAV: 8 or 16 bits, mono or
  stereo, any rate.
  1. It smooths the signal and measures the tape speed from the lead-in.
     Nothing counts before 400 half cycles of 4 kHz: a click as the
     tone starts is not a start bit (it shifted a whole file by a nibble
     on five recordings).
  2. It finds each start bit, accepting one only if its whole 2 ms is
     2 kHz.
  3. It reads the 4 data bits in 2 ms windows from that start bit.

  So a tape a few per cent fast or slow reads, and so does any stop
  length.
* `write prog.bas out.wav [--name=N] [--rate=R]` writes the file with the
  real machine's timings above, including the double end mark. The output
  is square waves, 8-bit mono, 16 kHz by default. Each of our files is
  within 0.5% of the real recording's length for the same program.
* `run file.wav [typed ...]` loads the program into the 8085 build and
  RUNs it.
* `python3 machine/test_tape.py` runs these checks:
  * the real tapes read with every checksum correct, and our checksums
    and name block give their .tap streams byte for byte
  * the listings tokenize to the tape bytes
  * the 121 book programs are written and read back byte for byte
  * docs/wav2bin.c reads our files too
  * simulated recordings read: sine waves, the tape 5% fast or slow, DC
    offset, inverted polarity, noise
  * beyond the noise it can handle, a wrong program always comes with an
    error
  * a single flipped bit is caught
  * a program loaded from tape runs the same as when typed

## To check, with the real machine

1. Does CLOAD accept a file written by tape.py? Then CLOAD? on it.
2. A data file (PRINT#) of a few known values, numbers and strings,
   shows the PC-1211's own layout of a memory.
3. A program with line numbers of 100 and above: E1H, E2H…
