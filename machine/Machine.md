# The PC-1211 machine layer

Everything around the language: keys, modes, the line editor, displays,
running and stopping programs, above the language and below a small host
interface (section 1) that each host implements. machine/test_machine.py
checks it on any implementation: today the 8085 version
(pc1211-portal's machine/machine.asm).

Sources are marked: **manual** (instruction manual, page), **oracle**
(machine/Oracle_Machine.md and basic/Oracle_Basic.md), **choice** (not
known; picked here, to check). Open questions are in the last section.

## 1. The host interface

What the PC-1211 needs from the world around it; nothing else in the
machine layer touches hardware. Each implementation offers it in its
own terms: the 8085 version as routines and registers (pc1211-portal's
machine/Host.md), the C version as functions (c/).

| What | Does |
|---|---|
| key | the next key pressed, its code (section 2), or none; never waits |
| held | whether the key last given is still held down (hosts that cannot tell say released) |
| show | show the display: 24 cells (PC-1211 codes), the annunciators (section 3), the cursor's column (or none) and its kind (underscore, block, insertion frame); the host blinks it (below) |
| time | a free-running count of milliseconds |
| beep | one beep |
| load | the file of a header (a kind, then 7 name codes, 0-padded) into memory, up to a size: its length; or no such file (nothing written), failed, no files kept |
| save | bytes as the file of a header, replacing one with that header; or failed (full, the disk), no files kept |
| delete | the file of a header gone (none: done); or failed, no files kept |

The files stand for the cassette (section 10): the tests keep them in a
dictionary, the SDL front end in memory for the session, the Portal on
its floppy (pc1211-portal's portal/Portal.md section 3). The printer's
come later. Blinking is the host's: the DL1416T cells of the Portal
cannot blink by themselves, and a window can draw a blinking cursor
however it likes. **choice** The three cursors (**manual** p.11,
pp.23-24, the user):

* the underscore `_` after the last step, where the next key goes: steady,
  it does not blink (the user's PC-1211);
* the block on a step: it alternates with the character under it, so
  that character can still be read;
* the insertion frame on an empty step opened by INS (top and bottom rows
  full, the corner dots of rows 2 and 6): where the next key goes in;
  steady, as the underscore (the user's PC-1211).

BASIC's BEEP n sounds n beeps.

## 2. Keys

The PC-1211 has 55 keys. **manual** p.9, pp.91-94

| Key | Code | With SHFT |
|---|---|---|
| A-Z | the letter's code 51H-6AH | in DEF mode: run the program labelled with it (the 18 reservable keys); in RUN and PRO: type its reserve program; Q-P give `! " # $ % ¥ ? : , ;` (UC01) |
| 0-9, `.` | 40H-49H, 4AH | |
| `+ - * /` | 35H-38H | |
| `=` | 34H | reservable key |
| `(` `)` | 30H, 31H | `<` `>` |
| √ | 1AH | `^` |
| SPC | 11H | reservable key |
| EXP | 4BH, the exponent marker | |
| ↑ | F4H | π |
| ↓ | F5H | |
| ◀ | F6H | DEL |
| ▶ | F7H | INS |
| ENTER | F0H | |
| CL | F1H | |
| MODE | F2H | |
| SHFT | F3H | |
| ON (CA/BREAK) | F8H | |
| OFF | F9H | |

SHFT lights the SHFT annunciator until the next key; pressed again, it
goes off. **manual** p.12

## 3. Display

24 cells and the annunciators: SHFT, DEG RAD GRAD, DEF RUN PRO RESERVE
(the battery dot is the host's). **manual** pp.10-11

| Bit of D | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| annunciator | SHFT | DEG | RAD | GRAD | DEF | RUN | PRO | RESERVE |

* Waiting with nothing typed: the prompt `>` in column 1. **manual** p.10
* A typed line shows from its start; past 24 columns it shifts left so
  the cursor stays in view. **manual** p.10
* A recalled line shows from its start. A keyword is one step but its
  letters take several columns; the cursor on it blinks its first
  column. **manual** p.11
* Numbers right-justified, errors and the rest as basic/Language.md
  section 6 says.

## 4. Modes

MODE steps DEF → RUN → PRO → RESERVE → DEF and shows the prompt. Power
on keeps the mode and angle mode of power off (after a reset: RUN, DEG).
**manual** pp.10, 13, **oracle** UA01

| Mode | What it does |
|---|---|
| RUN | manual calculation, commands, running programs |
| DEF | as RUN, and SHFT + a reservable key runs the program labelled with it |
| PRO | entering, listing and correcting program lines |
| RESERVE | writing the reserve programs of the 18 reservable keys |

## 5. The line editor

One editor serves RUN, DEF, PRO, RESERVE and INPUT.

* The input buffer holds steps: a typed character is one step; a line
  recalled from memory (playback, a program line, a reserve program)
  keeps its keywords as one step each. **manual** pp.25, 30, **oracle**
  UB08
* Typing stops at 78 steps, in RUN as in PRO: the 79th key shows under
  the cursor and is not stored. **oracle** UB08, UC01 (the manual says
  80 characters with ENTER, p.25)
* The 24th key typed shifts the display left: the cursor after it shows.
  **oracle** UC01
* ◀ ▶ move the cursor by steps; typing over a step replaces it; INS
  opens one empty step (the insertion frame) at the cursor; DEL removes
  the step at the cursor. INS at the limit loses the last step. **manual**
  pp.23-24, **oracle** UB08
* Held ◀ ▶ run at 10 steps a second after about a second. **manual** p.25
* CL clears the line. **manual** p.92
* ENTER tokenizes the buffer (basic) and hands it on.

## 6. RUN and DEF

* A line typed and ENTER: a command or a calculation (basic BCMD); the
  result shows right-justified. **manual** p.15
* After a result, `+ - * /` start a new line with the result's text in
  front: `7.` then `-` gives `7.-`. Any other key starts afresh. **manual**
  p.16
* Playback: ◀ or ▶ right after ENTER recalls the line, as steps, cursor
  on its first step; after an error, on the step where it was detected.
  The line can then be edited and ENTERed again. **manual** pp.23-25, 75
* Errors: `1....` or `30:    1....` (basic). CL or ON clears. In a
  program, ↑ held shows the line with the cursor on the error. **manual**
  p.75
* RUN starts a program. While it runs, ON breaks it and shows `BREAK AT
  n`, also during INPUT or PRINT; CONT continues. **manual** pp.72, 91,
  **oracle** UC01
* PRINT shows and waits: ENTER continues (CONT too); ↑ held shows the
  line being run, the cursor on the PRINT, and let go the PRINT again; ↓
  continues debugging; ON breaks. In DEF mode a reservable key jumps to
  its label. **manual** pp.55, 93, **oracle** (DEF keys interrupt a PRINT
  wait, not a PAUSE)
* Any other key at a PRINT stops the run there, quietly (no `BREAK AT`),
  and is taken as at the prompt: `1+2` ENTER shows `3.`; CONT goes on
  after the PRINT. **oracle** UC04, **manual** p.55 (a PRINT restarts
  with ENTER or CONT)
* PAUSE shows for about 0.85 s and goes on. **manual** p.58
* INPUT waits for a line: `?` alone, or the message; with `,` after the
  message the message goes when typing starts, with `;` the typed text
  follows it. CL brings the prompt back. ENTER alone skips the rest of the
  line. **manual** pp.53-54
* STOP shows `BREAK AT n` (basic); CONT continues. **manual** p.69
* DEBUG runs line by line: leaving a line it stops with its number and
  `:`, and ↓ runs the next; manual calculations are allowed in between;
  CONT runs on normally. Under DEBUG a PRINT stops too, its display
  shown (the manual's example checks memories there). ↓ after any break
  runs one line under DEBUG. **manual** pp.37, 72, 93
* ↑ held after an error in a program, or after a break, shows the line,
  `30 A=5+*3`, the cursor where the error was met or the run stopped;
  let go, the prompt. **manual** pp.37, 75, 93
* AREAD: a DEF key passes what the display shows (the line being typed,
  or a result) to the program it starts; AREAD, its first statement,
  takes it. **manual** p.70
* Held ◀ ▶ while editing, and ↑ ↓ in PRO, repeat after about a second,
  ten a second. **manual** pp.25, 32
* END or the last line: the prompt.

## 7. PRO

* A typed line with a number and ENTER is stored (basic BENTER) and shown
  in LIST form with the colon, which means "as in memory"; the cursor
  goes. A number alone deletes the line. **manual** pp.30, 34
* ↓ and ↑ show the next and previous line; from nothing shown, ↓ the
  first line and ↑ the last. **manual** pp.32, 93-94
* ▶ on a shown line brings the cursor in, on the first step after the
  number; the colon becomes a space, on the display only (not a step:
  UB08 shows a recalled line fills to the same 78), `20 C=...`. The line
  is then edited as in section 5 and ENTERed. **manual** p.33, **oracle**
  UC01
* LIST [n] shows a line. **manual** p.73

## 8. RESERVE and the reservable keys

* The 48-step reserve memory holds, per key, its label (one step) and its
  steps, no colon. **manual** p.45
* In RESERVE, SHFT + key shows `A:` and its steps; typing and ENTER store
  them; NEW clears all. Full: error 4. **manual** pp.41-45
* In RUN and PRO, SHFT + key types its steps at the cursor: over
  insertion frames first, then in new steps; at the end of the line
  added. **manual** p.43; over a step that is not a frame: inserted,
  **choice**
* In memory a label is a code from E0H (A) to F2H (SPC) in the order A S
  D F G H J K L = Z X C V B N M SPC, F0H skipped (it ends a tape file):
  no step reaches E0H, so the steps run to the next label or a 0. How the
  PC-1211 marks them is unknown: a reserve tape would show it. **choice**

## 9. The front end

sdl/ runs a PC-1211 on a computer, drawn as the PC-1211 (SDL3 and Dear
ImGui, as ../bodgewire does; C++23). It runs the C version (c/,
pc1211.h) as fast as the computer goes, a frame's work at most about
12 ms, or, F2, at the PC-1211's speed as the timing readings set it
(c/Design.md section 6, **choice**); the host interface: the display,
the beep, the files kept for the session.

    cd sdl
    cmake --preset native && cmake --build --preset native
    ./build/native/pc1211

The keys can be clicked, or typed: characters as on the PC-1211 (a
second function such as `"` or `:` sends SHFT and its key), Return
ENTER, Esc CL, Tab MODE, the arrows, Backspace (◀ then DEL), Delete
(DEL), Insert (INS), F1 BREAK, F2 the speed, Alt + a reservable key SHFT and that key
The `web` preset builds it for the browser with Emscripten:

    source ~/emsdk/emsdk_env.sh
    cmake --preset web && cmake --build --preset web
    cd build/web && python3 -m http.server 8211

then http://localhost:8211/pc1211.html (each push to main also publishes
it on GitHub Pages, .github/workflows/web.yml:
https://fstark.github.io/pc1211/); with `?report` the page also sends
its console and errors to that server, whose log shows them. PC1211_KEYS,
PC1211_SHOT (a BMP of the screen after the keys) and PC1211_SLOW (start
at the PC-1211's speed) are for checking the drawing.

## 10. The tape

The cassette's statements (**manual** pp.77-83) save to and load from
the host's files (section 1); basic parses them (basic/Language.md
section 4) and calls TAPE with the operation, the name and the first
memory.

* A file is a kind and a name. Kinds: 80H a program, 8FH data (the
  tape's identifiers, Tape.md), 81H the reserve programs. **choice**: on
  a tape the PC-1211 cannot tell a program from reserve programs
  (**manual** p.79), so CLOAD in the wrong mode loads one as the other;
  here they are kept apart.
* The name: the first 7 characters of a string, a literal or a string
  memory. **manual** p.77
* CSAVE: the program (PLEN steps); in RESERVE the 48 reserve steps.
  **manual** p.77
* **choice**, the user's: CSAVE with nothing to save (no program; in
  RESERVE, no reserve program) deletes the file of that name. The
  PC-1211 only shows the prompt. A disk keeps one file a name: saving
  again replaces it.
* CLOAD: the file into the program memory (or the reserve memory), the
  steps past it cleared; CONT no longer possible. A file not there is
  error 5. **choice**: the PC-1211 searches the tape on until ON
  (**manual** p.79); a disk has no tape to wind on, the user's choice.
* The file loads into a buffer first, so a failed load changes nothing.
  **choice**: on the PC-1211 an error during the transfer leaves the
  program memory invalid (**manual** p.79).
* CLOAD?: error 5 unless the file equals the memory, byte for byte;
  with nothing in the memory, the prompt at once. **manual** pp.79-80
* CHAIN: CLOAD of a program, then RUN from its start, the line or the
  label given (evaluated before the load); the memories are kept, the
  stacks emptied as RUN empties them. In a program or typed. **manual**
  pp.80-81
* PRINT#: the memories from the one named (A by default) to the last
  one the program leaves free, 26 + (1424 - steps) / 8, as 8-byte cells
  as they are in memory: the PC-1211's own layout on tape is unknown
  (Tape.md). INPUT#: the file's cells into the memories from the one
  named, until either ends. **manual** pp.81-82
* CSAVE, CLOAD and CLOAD? in a program: error 1. **choice**: the manual
  says they are typed only (pp.77-79).
* A host with no files (FFH): the statement does nothing, as before
  this was written.

## 11. Open questions

1. The cursor on a keyword step: which columns blink?
2. The reserve memory's layout (a reserve tape).
