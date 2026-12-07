# The 8085 numeric core

How pc1211-portal/math/ holds numbers and how its routines are called. The rules
the routines implement are math/Numbers.md and math/Functions.md;
math/reference.py is the reference they are tested against
(pc1211-portal/math/test_core.py).

## Values, 8 bytes

A value is 8 bytes, typed, and the same layout is used everywhere: in a
memory, on the data stack, in the core's registers. 8 bytes because the
RAM map (docs/PC-1211_Service_Manual_Notes.md) gives every memory 8 bytes
and MEM counts them; the same 8 bytes hold a number or a string.

| Offset | Number | String |
|---|---|---|
| 0 | Type and sign: 00H positive, 80H negative | String type: bits 0-6 not 0 (step 4) |
| 1 | Exponent + 128 (29..227), 0 for zero | Up to 7 characters (step 4) |
| 2-7 | 12 digits, packed BCD, most significant first | |

* A value is a number when bits 0-6 of byte 0 are 0. Basic checks this;
  the math routines assume a number.
* Normalised: the first digit is not 0, so byte 2 is at least 10H. Zero
  is all 8 bytes 0, with no sign (Numbers.md section 1); a number is zero
  exactly when byte 2 is 0. A cleared memory is the number 0.
* A memory holds a number rounded to 10 digits (Numbers.md section 2):
  storing is FMOV then FROUND, which leaves digits 11 and 12 at 0.
  Loading is FMOV. On the data stack all 12 digits are live.
* Every routine takes and returns this canonical form; the test harness
  rejects anything else (bad BCD nibble, unnormalised mantissa, a signed
  zero, type bits set).
* An add that carries out of the 12 digits gets the carry back in CY and
  normalises by one right shift; no overflow digits are stored.
* The 14-digit windows of Numbers.md section 11 (two overflow digits
  above the 12, the PC-1500 ROM's bytes 1 to 7) are scratch registers
  inside the routines that need them (the function loops, maybe multiply
  and divide), 7 bytes each. They are not values.

Why binary and biased for the exponent: comparing two exponents is an
unsigned compare, the difference of two exponents (up to 198) fits in a
byte, and the conditions of the add bug (Numbers.md section 5: which
exponent is the smaller, and whether the two have the same sign) are that
subtraction's carry and the top bit of an exclusive or. Display
conversion turns the exponent into two digits once. The sign shares byte
0 with the type because the exponent's 199 values fill byte 1.

Why packed BCD: adding is the inner loop of multiply, divide and every
function, and packed BCD adds two digits per DAA. Its cost on the 8085 is
the one-digit shift (there is no RLD); multiply and divide can avoid most
of them by working a byte, two digits, at a time.

## Placement

No value crosses a 256-byte boundary. Routines step through a value with
INR L / DCR L and INR E / DCR E (4 T-states) instead of INX / DCX (6).
This holds for constants in ROM too: the number constants and the table
share one page behind an assembly-time guard, and a test checks it (a
constant across a boundary is read wrapped, which happened once).
Memories are 8-byte aligned, so they qualify; the data stack and the
core's scratch registers are placed to. The core's scratch is 202 bytes at
CORE_RAM, an address the including file defines, within one page.

## Calling convention

* HL points to the destination, DE to the source. A binary operation
  computes X op Y into X (HL), Y (DE) is read only and may be in ROM. A
  unary operation works on X in place. The four operations read both
  operands before writing X, so HL = DE (X op X) is allowed.
* Return: CY clear on success. CY set on error, with A holding the
  error code the display shows (1 for overflow and divide by zero).
* Registers are not preserved unless the routine says so.

## Routines

| Name | Does |
|---|---|
| FMOV | X = Y, any value; also load and plain copy |
| FNEG | X = -X; zero stays unsigned |
| FABS | X = \|X\| |
| FROUND | X = X rounded to 10 digits, half away from zero; error 1 if that carries the exponent to 100, X unchanged |
| FST | X = Y rounded to 10 digits: a store into a memory; on error 1 the memory keeps its old value (MA99) |
| FADD, FSUB | X = X + Y, X = X - Y, with the alignment bug (Numbers.md section 5); error 1 at exponent 100, X unchanged; below 1E-99 the result is 0 |
| FMUL | X = X * Y, the exact product truncated to 12 digits; error 1 at exponent 100; below 1E-99, 0 |
| FDIV | X = X / Y, the exact quotient truncated to 12 digits; divide by 0 is error 1 |
| FCMP | A = 0, 1 or FFh for X = Y, X > Y, X < Y on all 12 digits, Z and S to match; neither changes. By the sign of X - Y, as the PC-1211 does: X - Y overflowing is error 1 (ME09) |
| FINT | X = INT X, the floor on all 12 digits: truncated by shifting, then 1 subtracted (exactly, through FSUB) from a negative number with a fraction |
| FSGN | X = SGN X: -1, 0 or 1 |
| FTOI | HL = the number at DE as an index or line number: rounded to 10 digits, truncated; magnitudes above 9999 give +-10000, outside every range basic checks |
| FUSING | Text at HL = the number at DE under a USING mask; basic passes B = # before the point, C = # after, A bit 0 = point, bit 1 = floating; error 6 if it does not fit, error 1 if the rounding overflows; text as FDISP |
| FSQR | X = square root of X, the exact root truncated; negative is error 1, X unchanged |
| F10X | X = 10^X; \|X\| >= 100 gives 0 (negative) or error 1 |
| FEXP | X = EXP X = 10^(X * 0.434294481903) |
| FLOG, FLN | X = LOG X, LN X; zero or negative is error 1 |
| FPWR | X = X ^ Y with the PC-1211's checks: 0 ^ Y = 0, negative base error 1, X ^ 0 = 1 |
| FSIN, FCOS, FTAN | X = SIN X, COS X, TAN X; B = angle mode (0 DEG, 1 RAD, 2 GRAD); \|X\| >= 1E10 degrees and TAN 90 are error 1 |
| FATN, FASN, FACS | X = ATN X, ASN X, ACS X; B = angle mode; \|X\| > 1 is error 1 for ASN and ACS |
| FDEG, FDMS | X = DEG X (dd.mmss to degrees), DMS X (degrees to dd.mmss); the integer part added last as the second operand (MD10) |
| FPI | X = pi, 3.14159265359 (rounded, MD01) |
| FVAL | X (HL) = the number typed at DE: 10 significant digits kept, the weight of the whole input retained, the last 2 exponent digits; DE returned just past the number; error 1 at exponent 100 |
| FDISP | Text at HL = the number at DE as the display shows it; ASCII, 0-terminated, at most 16 characters, length in B; error 1 if the rounding overflows (MA98); the number is not changed |

Inside the core, mantissas are worked on in **windows**: 7-byte scratch
registers holding two overflow digits above the 12 (Numbers.md section
11). The digit helpers (add, nine's and ten's complement, shift left and
right by one or more digits) take the length in bytes, so the same code
serves 6-byte mantissas and 7-byte windows. **NORM** is the one place a
window becomes a number: it is reference.normalize (shift right,
truncating, while the overflow digits are not 0; left over leading
zeros; exponent 100 or more is error 1, -100 or less is 0) and writes X.
Add, multiply, divide and the functions all end in NORM.

Add and subtract put both mantissas in windows, shift the one with the
smaller exponent right (whole bytes, then one nibble), and for different
signs compute X + (10^14 - 1 - Y) + 1 over the 7 bytes: a carry out
means |X| >= |Y|, otherwise the ten's complement of the sum is the
result. This needs no magnitude compare and no BCD subtract (DAA only
works after an addition). At most about 4900 T-states, 2.5 ms at 2 MHz.

Multiply builds the exact 24-digit product. It keeps X and 10 X in
scratch, and for each byte of Y (two digits, last byte first) adds X as
many times as the low digit and 10 X as many times as the high digit
into the top of a 13-byte accumulator, then shifts the accumulator one
whole byte: no digit shifts in the loop; NORM keeps the top 12 digits.
Divide computes q = floor(X * 10^12 / Y), 12 or 13 digits, by restoring
division one digit at a time (subtracting by adding the ten's
complement of Y), and NORM truncates it, as the reference does.
Measured worst cases so far: about 60000 T-states for FMUL (30 ms) and
87000 for FDIV (44 ms); not optimised yet.

FDISP writes the exponent marker as a plain `E` and a positive exponent
with a space in the sign position (`1.E 10`), as the corpus records it;
the Portal's display maps `E` to its own character (pc1211-portal/Plan.md).

## Function toolkit

The loops under the functions (Functions.md, "Shared loops", LOG, ATN)
work on windows:

* `wcmp` compares two windows; `bcd_subn` subtracts with the 8080
  manual's decimal subtraction (99h + carry - subtrahend + minuend, DAA:
  the carry means no borrow), so the loops compare first and then
  subtract, with no complement to build.
* TABLE is the PC-1500's constant table ($FBE9) as 20 windows, placed so
  it does not cross a page; `table_ptr` picks T(k) for the logarithm or
  arctangent levels, `live` says whether a level still grows P.
* PDIV is pseudo_divide: the counts q[0..12] of the 13 levels. It runs
  VEC's loop with T(k) as the divisor and no growth.
* `wshr` (WZ = a window >> k), `wz_add`, `wz_sub`: the shifted copy that
  VEC, rotate and 10^x add or subtract.
* ENGINE (VEC then QSUM) is the one loop under LOG and ATN
  (reference.engine): pseudo-division by a growing P, then the result
  summed from the table. Mode 0 uses the logarithm tables and grows P by
  P >> k; mode 1 uses the arctangent tables and grows P by the remainder
  >> 2k.

FSQR is the first function on the toolkit: the remainder, the odd
number and the root are three windows; `adddig` adds 2 into digit p of
the odd number, `setdig` places a root digit, and between digits the odd
number is rebuilt as 2 z + 10^(p-1). Up to about 127000 T-states.

10^x, EXP, LOG, LN and ^ chain several operations; they work on copies
in five 8-byte temporaries (N1..N5) and write X at the end, so an error
leaves X unchanged. 10^x is PDIV on the logarithm tables followed by the
pseudo-multiplication P += P >> k; LOG is ENGINE on the logarithm tables
with the exponent added as an exact integer, first operand of the public
add (the add bug decides the order). Not optimised: ^ takes up to about
570000 T-states (285 ms), LOG about 310000, EXP about 270000.

The six angle functions take the angle mode in B: RAD multiplies the
angle by 180/pi (57.2957795131) before SIN, COS, TAN and divides the
result of ATN, ASN, ACS by it, GRAD uses 0.9 (reference.to_degrees,
from_degrees). The mode is machine state; math only reads it.

SIN, COS and TAN follow reference.trig: x mod 360 in an 8-byte register
(a * 10 reaches 15 digits), keeping all 12 digits of the angle (MC18);
quadrant and octant byte; then rotate, PDIV on the arctangent tables
followed by X = 1, Y = 0, Y += X, X -= Z >> 2k; t = Y / X; TAN takes 1/t
in odd octants, SIN and COS divide 1 or |t| by sqrt(t^2 + 1). Up to about
500000 T-states (250 ms) for SIN and COS.

ATN, ASN and ACS follow reference.arc: c = sqrt(1 - x^2), t = |x| / c or c / |x|, atan by ENGINE
on the arctangent tables, and for t >= 1 the public subtract 90 -
atan(1/t), which is where the add bug shows in MC28 and MC30. ACS of a
negative number is 180 + (-angle), 180 first. Up to about 500000
T-states (250 ms) for ASN.

Each is tested against the reference on its own (random windows, every
k0 from 0 to 20 and a few far levels). Not optimised: ENGINE takes up to
about 245000 T-states (120 ms), mostly copying and comparing windows
through the general helpers.

python3 pc1211-portal/math/test_core.py also replays math/Oracle_Math.md with every
numeric routine running on the 8085: the four operations, rounding,
display, USING, compare, INT, SGN, number to integer, and all the
functions (√, ^, EXP, LN, LOG, SIN, COS, TAN, ASN, ACS, ATN, DEG, DMS,
π) in each reading's angle mode, and every typed number converted by
FVAL. Every reading matches. Only parsing the expressions is still
Python.

## Size

4987 bytes of code and constants (the table and the number constants
234 of them), 205 bytes of RAM scratch. About a third of the function
code (from 10^x on) is glue, pointer loads and calls to the operations
(80 calls, about 9-10 bytes each).

A sequence interpreter was considered, and not adopted for step 5 (2026-12-05: the
interpreter is loaded into 64 KB of RAM, so space is not tight):

* `call fseq`, then 2 bytes per operation (opcode; destination and
  source as two 4-bit numbers: the temporaries, the constants, the
  caller's X and Y), then END. Relocatable: no RST.
* An operation that sets CY ends the sequence and returns straight to
  the function's caller with the error, so the `rc` after every call
  goes away.
* asl macros keep the source readable (`op MUL, N2, N1`).
* About 70 to 90 bytes for the interpreter, under 1% slower; saves
  about 250 to 330 bytes in the math alone (the 80 calls fall into about
  70 short runs between control code, each paying `call fseq` and END).
* Worth more if basic's expression evaluator uses the same mechanism,
  hence the decision in step 5. Choices so far favour size, then speed: FDIV keeps its
complement-and-add-back loop because the 8080's decimal subtraction is
about 50% slower per byte than an add, which made the compare-first
version 27 bytes smaller but 27% slower.
