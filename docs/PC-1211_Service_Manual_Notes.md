# Sharp PC-1211 Service Manual, extracted notes

> Source: `reference/Sharp PC-1211 - Service Manual.pdf` (43 pages, scan with OCR
> layer). Page numbers are the printed ones.

## Specifications [p.2]

* Computational capacity: **12 digits of mantissa** and 2 digits of exponent.
  The instruction manual's "10 digits" is the displayed precision; there are
  two guard digits internally.
* Program memory 1424 steps. Fixed memory 26. Flexible memory 178 max.
  Reserve program 18 kinds, 48 steps. Input buffer 80 steps.
* Buffers: data 8 stages; functional 16 stages (15 for parentheses);
  subroutine 4 stages; FOR NEXT 4 stages.

## Chips [p.4]

CPU I SC43157 (key input, interpreter, syntax, sequencing) and CPU II
SC43178 (display, arithmetic, character generator, cassette, printer,
buzzer); three TC5514P 4-kbit RAMs; three SC43125 display chips, each with
128 bytes of RAM; LCD 24 columns of 5x7 dots. CPU I drives CPU II through an
8-byte transfer buffer. Both CPUs have internal ROM, which is why no dump
exists.

## Main RAM map, 1536 bytes [p.7]

| Offset | Size | Contents |
|---|---|---|
| 1 to 48 | 48 | Reserve program |
| 48 to 1472 | 1424 | Program, growing upward from 48, and flexible memories A(27) onward, growing downward from 1472, 8 bytes each |
| 1472 to 1504 | 32 | Fixed memories W, X, Y, Z |
| 1504 to 1536 | 32 | Subroutine stack and FOR NEXT stack |

1424 steps is the whole shared area; 178 flexible memories times 8 bytes is
the same 1424 bytes. MEM reports both views of the same free space.

## Display-chip RAM, 3 x 128 bytes [p.8]

| Chip | 0 to 40 | 40 to 48 | 48 to 128 |
|---|---|---|---|
| 1 | 8-digit display buffer | transfer buffer | 80-step input buffer |
| 2 | 8-digit display buffer | fixed memories A to K (11 x 8 bytes) | |
| 3 | 8-digit display buffer | fixed memories L to V (11 x 8 bytes) | |

* The three 40-byte display buffers hold the 24 displayed characters and
  double as scratch for arithmetic results.
* One memory is 8 bytes, drawn as 4 rows of 16 bits, i.e. 16 nibbles. The
  manual does not give the field layout of a number.
* The 80-step input buffer holds keyboard input, the display contents, the
  procedure of an arithmetic instruction being evaluated, and cassette
  transfers.

## Check program [p.25]

Observations from the expected-display chart:

* After ON, the DEG and RUN annunciators are lit: power-on angle mode is
  degrees.
* `5/9` ENTER displays `5.555555555E-01` in the chart. The production
  machine shows `5.555555556E-01` (oracle test MA40, read twice): the display
  rounds the 12-digit result to 10 digits, and the chart's last digit is
  wrong. The negative exponent is printed as `E-01` with no space. It is
  shown in floating point because 0.5555555556 needs 11 digit positions in
  fixed point (math/Numeric_Model.md, section 6).
* Keystroke sequences show the input buffer prefix `n:` for program lines
  and the `>` prompt for manual mode.
