# The PC-1211 in C: design

The C version's design, written before it (it was step 2 of the plan
that split this repository in three, 2026-12). Each choice says why;
section 9 records what the user decided; section 8's steps are done.

## 1. Goals and constraints

* **Reusable outside this repository, on a microcontroller.** C99,
  freestanding: `<stdint.h>`, `<stdbool.h>`, `<stddef.h>` only. No
  floating point, no recursion, no global variables, no allocation: the
  whole machine is one struct the caller owns, so a program can hold
  several (the tests do). RAM is not a concern (the PC-1211 has about
  2 KB); code size is kept in mind, not optimised. The library may need
  from its platform only the compiler's runtime for arithmetic the chip
  lacks (libgcc, compiler-rt: on a Cortex-M0, 64-bit multiply and
  divide, 32-bit divide), which every toolchain ships with its compiler,
  and `memcpy`, `memmove`, `memset`, `memcmp`, which compilers emit
  calls to even freestanding. No libc (section 7 checks it).
* **Ported from the Python reference**, math/reference.py and
  basic/reference.py: same structure, same names where C allows, same
  results bit for bit. The reference stays the specification: a rule
  changes there first, then here.
* **The machine layer has no Python reference.** It exists as
  machine/Machine.md, machine/test_machine.py and the 8085 version's
  machine.asm. It is written from Machine.md, its details checked
  against machine.asm, and tested by test_machine.py, test_tape.py, the
  machine test list, and side by side with the 8085 version (section
  7). This is the part most likely to differ; the tests decide.
* **The caller keeps control.** Nothing waits inside the core: the host
  calls it with a slice of work, and it returns when the slice is spent
  or when it waits (for a key, for time).
* **As fast as possible**, with a plausible PC-1211 speed as a host's
  option (section 6).

## 2. Values

A number in work is `{ bool neg; int16_t exp; uint64_t man; }`, the
reference's `(n, e, m)` tuple: 12 digits as an integer from 10^11 to
10^12, or 0. Exponents stay within about ±200. The 14-digit windows of
the function engines (below 10^14, sums below 10^15) fit in 64 bits.
Where the reference leans on Python's unbounded integers, the C version
computes the same result differently:

* `mul` and `div`: the exact product and the dividend reach 24 digits.
  Multiplication works on 6-digit halves; division is long division a
  digit at a time (the remainder stays below 10^13). Both give the
  reference's truncations.
* `using` (fixed point): the reference forms `m * 10^nd` and shifts it,
  up to 10^21 and more. C tests for error 6 from the exponent first,
  then shifts `m` once by the difference, with no product.
* `to_int`: for 1E50 the reference makes a 51-digit integer. C
  saturates at ±10000, as the 8085's FTOI does. Every use (an index, a
  line number, a loop count, BEEP's count) gives the same outcome
  either way, since all of them are errors or stops well before 10000.
* A line number typed with many digits: parsed with saturation too.

On small targets 64-bit (and even 32-bit) division and 64-bit
multiplication are calls into the compiler's runtime. That runtime comes
with every compiler, so the C version uses `*`, `/` and `%` as the
reference does, and the freestanding check lists exactly which helpers
it needs. (A first plan routed every division through an in-house
routine; on a Cortex-M0 multiplication and shifts would have needed the
same, and the code would no longer read as the reference.)

A value on the evaluator's stack is tagged: a number, or a string. A
string is a literal in the program (its RAM offset and length, up to
about 77 steps, which PRINT joins whole) or a string memory's 7 codes,
as basic.asm's values are.

In memory a value is 8 bytes as math/Cells.md lays them out (packed
BCD); load and store convert. So the RAM image is the reference's byte
for byte, which the side-by-side tests compare.

## 3. Running, waiting, stopping

The language runs statement by statement, as basic/reference.py's
`run_from` does. A call to the core (section 4) is a slice of work: it
ends when its budget is spent, or earlier when the machine waits. Any
program runs in slices, `10 GOTO 10` as much as any: each call runs
statements until the budget is spent, and the next goes on from there.
A statement is never cut, but INPUT. A slice may overrun its budget by
one statement: no statement is long (a line is 80 steps; the
evaluator's stacks are 9 and 16 deep); the overrun is a debt the next
slices pay before any statement, so a SIN (590 units) in slices of 16
still takes its time. BEEP n calls the host's beep n
times at once, as the 8085 version does; the host's beep must return at
once.

Where a run waits, and what ends the wait (Machine.md section 6):

| Wait | Ended by |
|---|---|
| before each statement, the budget spent | the next call |
| PRINT: the display, until a key | ENTER or CONT goes on; ON breaks; ↓ goes on under DEBUG; ↑ held shows the line and the cursor, let go the PRINT again; in DEF mode a reservable key jumps to its label; SHFT is kept |
| PAUSE: about 0.85 s | the time passing; ON breaks |
| INPUT, before each variable: a line in the editor | ENTER (the line, or alone: the rest skipped); CL brings the prompt back; ON breaks |
| DEBUG: leaving a line, its number and `:` | ↓ runs the next line; CONT runs on; anything else is RUN mode, the break kept |

Where a run stops, keeping what CONT, ↑ held and ↓ need:

| Stop | Kept |
|---|---|
| ON (BREAK AT n), during a statement, PRINT, PAUSE or INPUT | where to continue; a break at INPUT continues from the INPUT statement's start (it asks again), as the 8085 does |
| STOP (BREAK AT n) | where to continue |
| an error (`30:    1....`) | the line and the step where it was met, for ↑ held; no CONT |
| END, the program's end | nothing to continue |

That state survives between commands: where CONT goes on and whether it
may (the 8085's CONTP, CONTOK), the line ↑ shows and its step (VIEWP,
ERRP), DEBUG and its line (DBG, DBGL), the last statement (LASTP),
whether AREAD has a value (ARDOK). It lives in the struct, named as in
the 8085 version, so the two can be compared.

The machine layer (keys, modes, editor, display) is a state machine
driven by events: a key down, a key up, time passing. It runs the
language when RUN, CONT, ↓ or a DEF key asks, and shows its displays.
While a program runs, keys other than ON are dropped, as the 8085's
BRKCHK does.

## 4. The interface

```c
#include "pc1211.h"

typedef struct pc1211_host {        /* machine/Machine.md section 1 */
    void *ctx;
    /* the display; the cursor's kind: 0 underscore, 1 block, 2 frame.
       The host blinks the cursor (Machine.md section 1). */
    void (*show)(void *ctx, const uint8_t cells[24], uint8_t annunciators,
                 int8_t cursor_column, uint8_t cursor_kind);
    void (*beep)(void *ctx);        /* starts a beep and returns at once */
    /* the files, by header (a kind, then 7 name codes): each returns
       PC1211_OK, PC1211_NO_FILE (load only), PC1211_FAILED or
       PC1211_NO_FILES (the host keeps none) */
    int  (*load)(void *ctx, const uint8_t header[8], uint8_t *to,
                 uint16_t size, uint16_t *length);
    int  (*save)(void *ctx, const uint8_t header[8], const uint8_t *from,
                 uint16_t length);
    int  (*remove)(void *ctx, const uint8_t header[8]);
} pc1211_host;

typedef struct pc1211 { /* all of it here: its size is known */ } pc1211;

void     pc1211_power_on(pc1211 *m, const pc1211_host *host);
void     pc1211_key(pc1211 *m, uint32_t now_ms, uint8_t code, bool down);
int      pc1211_run(pc1211 *m, uint32_t now_ms, uint32_t budget,
                    uint32_t *wake_ms);
size_t   pc1211_size(void);
uint8_t *pc1211_ram(pc1211 *m);    /* the RAM image, reference's layout */
```

* `pc1211_power_on` is a new battery: memory cleared, DEG, RUN mode.
  The ON key is a key like the others.
* Keys come in as events, down and up, with the time, instead of the
  8085's polled HKEY and HHELD: a held key repeats (◀ ▶ while editing,
  ↑ ↓ in PRO) from its down's time, so a host that calls late gets the
  repeats it missed, counted from the time.
* `pc1211_run` does up to `budget` units of work (section 6) and says
  why it returned: waiting for a key; waiting until `*wake_ms` (PAUSE,
  BEEP, a held key's next repeat); the budget spent, more to do. A host
  calls it from its loop, and need not call again before a key or the
  wake time when it waits.
* The struct is defined in pc1211.h, so a caller can place it anywhere,
  static included; `pc1211_size()` is for the Python binding, since the
  size depends on the ABI. Within it, a 2 KB buffer where a file loads
  before it is copied (a failed load changes nothing; a data file is up
  to 1632 bytes).

Below the machine, the language has its own interface, which the tests
use (section 7):

```c
#include "basic.h"

void basic_init(basic *b);                                /* all cleared, DEG */
void basic_new(basic *b);
int  basic_enter(basic *b, const uint8_t *codes, int n);  /* PRO: a line */
int  basic_command(basic *b, const uint8_t *codes, int n);
int  basic_input(basic *b, const uint8_t *codes, int n);  /* n < 0: ENTER alone */
void basic_load_program(basic *b, const uint8_t *body, uint16_t n);
```

basic_command and basic_input return BASIC_DONE (the run is over),
BASIC_WAIT_INPUT, or BASIC_NOT_YET (a statement of the machine layer:
the binding raises NotImplementedError, as the reference does);
basic_enter returns 0, an error code or BASIC_NOT_YET.

* Text comes in as the PC-1211's codes, as the editor gives them (the
  exponent marker, a recalled line's keyword steps), not as text: the
  tokenizer follows basic.asm's TOKENIZE. The binding turns the tests'
  text into codes, as pc1211-portal's test_basic.py does today
  (`keys()`, which moves to pc1211).
* `basic_command` runs until the run ends, waits for an INPUT line
  (`basic_input` goes on), or has run the struct's `budget` statements
  (the reference's `budget`, which the replay tools use to stop programs
  that never end: a count of statements, not of units).
* Displays (results, PRINT, PAUSE, errors, BREAK AT) go to an output
  callback, as codes of any length (a long USING text is longer than
  24); the tape statements to a tape callback `(op, name, cell)` that
  may return an error, as the reference's `tape` hook does. The mode,
  PLEN, the budget and the RAM image are the struct's fields.
* Errors are codes returned up the calls: a freestanding build has no
  setjmp.

## 5. Files

```
c/
  Design.md      this
  pc1211.h/.c    the public interface: the struct, the host, power on,
                 keys, run
  number.h/.c    numbers: the reference's math, cells in and out
  basic.h/.c     the language: tokenizer, evaluator, statements, RUN mode
  machine.h/.c   keys, modes, editor, displays, the tape's statements
  Makefile       libpc1211 (shared, for the tests), and the freestanding
                 check (section 7)
  pc1211_c.py    the Python binding (ctypes): the numbers API, Basic
                 (reference.Basic's), Machine (test_machine.py's)
```

basic/impl.py learns `c`: `PC1211_IMPL=c` runs every pc1211 tool and
test on this version.

## 6. Work units and speed

A unit is a millisecond of the PC-1211's time. A statement costs its
kind's units, plus each operand and operator its expression evaluates
(basic.h's BASIC_COST_), fitted to the timing readings
(machine/Oracle_Machine.md: UB07, UB09, 2026-12-08):

| | units | from |
|---|---|---|
| NEXT | 240 | the empty loop, 24 s for 100 passes |
| a statement (LET, GOTO...) | 70 | `A=1` adds 8 s |
| IF, its THEN's jump | 110 | `I=I+1:IF I<100 THEN 20`, 27 s |
| PRINT, PAUSE | 250 | 20 `PAUSE I`, 27 s: 1.1 s each, 0.85 of it PAUSE's wait |
| an operand: number, variable, π, string | 10 | `+1` four times adds 12 s |
| an operator | 20 | |
| SIN COS TAN ASN ACS ATN | 590 | `A=SIN 30`, 91 s |
| LOG LN EXP | 110 | `A=LOG 2`, 43 s |
| √ | 90 | `A=√2`, 41 s |
| ^ | 240 | not read: LN, EXP and a product |

Not read, so **choice**: COS, TAN, the arc functions as SIN; LN and EXP
as LOG; INT ABS SGN DEG DMS, * and / as +; GOTO as any statement,
whatever the distance to its line; a literal's cost whatever its digits.
The model has nine costs for eight readings: c/test_speed.py checks it
reproduces them (within 0.5 s, a stopwatch's precision), which a
regression would break; a new reading is what would test it.

* As fast as possible: the host gives a large budget each call.
* A plausible PC-1211: the host gives a unit a millisecond passed (the
  front end's F2). Marked **choice**: it imitates the speed, not the
  machine.

## 7. Tests

All in pc1211, run on every implementation:

* **Numbers.** Each operation of number.h, the engines' windows
  included, against math/reference.py on the operands the 8085's test
  uses: the generators of pc1211-portal's test_core.py (special and
  random numbers, add and mul/div pairs, integers, literal texts, USING
  masks, engine inputs) move to pc1211 (math/operands.py), shared by
  both tests. The math test list's typed lines replay through the
  reference's own parser with its arithmetic routed to the C version, as
  test_core.py routes it to the 8085's.
* **Language.** The three test lists, the 124 programs, and the
  side-by-side run against the reference (random lines and programs,
  displays and RAM image after each line). For that, replay and
  check.py take the implementation as a parameter (today they build the
  reference themselves, and test_basic.py swaps the module's class
  underneath), and the side-by-side machinery and `keys()` move from
  pc1211-portal's test_basic.py to pc1211 (basic/side_by_side.py), the
  8085's test using them from there.
* **Machine.** machine/test_machine.py and machine/test_tape.py, the C
  version their default. And side by side with the 8085 version: random
  key scripts typed into both, the frames shown and the RAM image
  compared after each. The 8085 version is the only other machine layer
  there is, so this runs in pc1211-portal, which has both.
* **Freestanding.** The library is compiled for a Cortex-M0
  (`clang --target=thumbv6m-none-eabi -ffreestanding -O2 -c`), and its
  undefined symbols (`nm -u`) are only the compiler's arithmetic helpers
  (`__aeabi_*`) and memcpy, memmove, memset, memcmp (c/Makefile's
  `check`). A compiler for the host would show none of them; this
  shows any libc call.

## 8. Steps

Each ends with `make check` passing, the new tests in it.

1. **Numbers** (2.1). number.c; the numbers API in the binding;
   math/operands.py; the numbers test; the freestanding check. Done
   when every operation agrees with the reference on the shared
   operands, the math test list's typed lines replay through it, and
   the freestanding check passes.
2. **Language** (2.2). basic.c; Basic in the binding; impl.py's
   `c`; replay, check.py and the side-by-side run taking an
   implementation. Done when the three test lists, the programs and the
   side-by-side run pass on C with no difference.
3. **Machine** (2.3). machine.c, pc1211.h's interface; Machine in the
   binding; the C and 8085 machines side by side. Done when
   test_machine.py and test_tape.py pass on C, and the side-by-side run
   finds no difference.
4. **Front end** (2.4). sdl/ on the C library, native and web; the
   dependency check's exception goes; the CI publishes it. Done when the
   online PC-1211 runs the C version and check-split has nothing to
   skip.
5. **Speed** (2.5). The units' costs set from the timing readings
   (UB09); the plausible speed an option of the front end. Done when it
   matches the readings within their precision. Done 2026-12-08
   (section 6).

## 9. Decided

Agreed with the user, 2026-12-07:

* Microcontrollers are the target; RAM is no concern (the PC-1211 has
  about 2 KB). Ported from the Python reference, C99, as fast as
  possible; a plausible speed is the host's option.
* Integers: 64-bit work, as the reference (the user has no preference).
* Speed: the user will take more timing readings on the real PC-1211;
  they are asked for when the costs are set (step 4), as test-list
  entries.
* The printer (CE-122) is not in the interface yet: a callback for a
  printed line comes with it.
* A true cassette interface may come after it. The files are the host's
  already (load, save, remove by header: the tests keep them in a
  dictionary, the SDL front end in memory, the Portal on its floppy), so
  a cassette is one more host: save writes the tape's signal
  (machine/tape.py's format), load listens until the name passes. One
  change then: a file not found is error 5 because a disk has no tape to
  wind on (Machine.md section 10); a tape is searched until ON, so load
  needs a third answer, "not yet", on which the machine waits.

Step 2.1 (numbers) and step 2.2 (language) done 2026-12-07: no
difference from the reference on any test. Step 2.3 (machine) done
2026-12-08: machine.c is machine.asm as a state machine (its waiting
loops become states pc1211_run returns from), over hooks basic.c gives
as basic.asm does (display kinds, CONT, DEBUG, breaks, ↑, AREAD, the
error pointer moving as the 8085's). test_machine.py (33 tests) and
test_tape.py pass on it; side by side with the 8085 machine layer,
random key sessions (pc1211-portal's machine/c_side_by_side.py, 5500
sessions, 220000 scripts on 11 seeds) show no difference, once two
things were fixed: the 8085's PRINT wait lost a DEF key (its register
taken by the redisplay), and basic.c did not leave an entered line's
body in the input buffer, as the 8085's does, for playback.

Step 2.4 (front end) done 2026-12-08: sdl/ runs the C library (a static
library built by its CMakeLists from c/), native and web: at full
speed each frame runs for at most about 12 ms, at the PC-1211's speed
(F2, step 2.5) a unit for each millisecond passed. Keys go to
pc1211_key as they come, down and up; typed text waits in the front end
while the machine's queue of 16 is full.

Reviewed 2026-12-07 by a subagent against the code; its findings are in
(64-bit limits, freestanding division, the language interface, the
waits and stops, the tests' plumbing). It also found that a malformed
number (`1..2`, `1ᴇ`) crashed the reference: read on the real machine
(MA116 to MA119) and fixed in the references and the 8085 version
before any C.
