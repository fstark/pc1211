# The PC-1211 machine layer

Everything around the language: keys, modes, the line editor, displays,
running and stopping programs. It is written in 8085 assembly
(machine/core/machine.asm), on top of basic/core/basic.asm and the numeric
core, and below a small hardware layer (HAL) that each host implements.

Sources are marked: **manual** (instruction manual, page), **oracle**
(machine/Oracle_Machine.md and basic/Oracle_Basic.md), **choice** (not
known; picked here, to check). Open questions are in the last section.

## 1. The hardware layer

The same machine binary runs on every host: the Python tests, the SDL
front end and the Portal. A host provides five routines; nothing else in
the machine layer touches hardware.

| Routine | Does |
|---|---|
| HKEY | the next key pressed, A = its code (section 2), or 0 if none; never waits |
| HHELD | CY set if the key last returned by HKEY is still held down (hosts that cannot tell say released) |
| HSHOW | show the display: 24 cells at HL (PC-1211 codes), the annunciators in D (section 3), the cursor column in E (FFH none) and its kind in C (0 underscore, 1 block, 2 insertion frame); the host blinks it |
| HTIME | HL = a free-running count of milliseconds |
| HBEEP | one beep |

Tape and printer routines come later. Blinking is the host's: the
DL1416T cells of the Portal cannot blink by themselves, and a window
can draw a blinking cursor however it likes. **choice**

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
  line being run; ON breaks. In DEF mode a reservable key jumps to its
  label. **manual** pp.55, 93, **oracle** (memory: DEF keys interrupt a
  PRINT wait, not a PAUSE)
* PAUSE shows for about 0.85 s and goes on. **manual** p.58
* INPUT waits for a line: `?` alone, or the message; with `,` after the
  message the message goes when typing starts, with `;` the typed text
  follows it. CL brings the prompt back. ENTER alone skips the rest of the
  line. **manual** pp.53-54
* STOP shows `BREAK AT n` (basic); CONT continues. **manual** p.69
* DEBUG runs line by line: after each line its number and `:`, and ↓
  runs the next; manual calculations are allowed in between; CONT runs on
  normally. **manual** pp.37, 72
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
* In RUN and PRO, SHFT + key types its steps at the cursor (insertion
  frames are filled first, then more room is made). **manual** p.43
* How a label is told apart from the steps in memory is unknown: a
  reserve tape would show it. **choice** for now.

## 9. Open questions

1. The cursor on a keyword step: which columns blink?
2. The reserve memory's layout (a reserve tape).
