# The Portal emulator

A headless emulator of the R2E/CCMC Micral Portal (1980): enough of it
to run its boot ROM, Prologue from the original disks, and the PC-1211
built for it. It lives here until it moves to the portal repository
(github.com/fstark/portal, `../portal`), whose docs it draws on: what is
known of the hardware is there (docs/hardware.md, docs/findings.md,
docs/filesystem.md; Prologue's basics in docs/prologue.md), the ROM's disassembly in ../micral-p2/portal/disasm.

Sources are marked: **known** (the ROM's code, the chips' datasheets,
the portal docs), **seen** (what Prologue does with it), **guess** (not
known; picked so that the software works, to check on the real machine).

    python3 machine/portal/test_portal.py           the tests
    machine/portal/disks/convert.sh                 the disk images, by hxcfe
    python3 machine/portal/mkdisk.py machine/portal/disks/pc1211.img

## 1. Files

| File | Is |
|---|---|
| portal.hpp, portal.cpp | the machine, C++23: CPU, memory, devices |
| portal_c.h, portal_c.cpp | a C interface, for Python (ctypes) and others |
| portal.py | the Python wrapper (`Portal`); builds libportal with the Makefile |
| test_portal.py | the tests |
| pc1211.asm | the PC-1211 (core, basic, machine layer) over the Portal's hardware |
| mkdisk.py | a disk the boot ROM loads pc1211.asm from |
| disks/ | the images of the original disks, made by hxcfe (README.md) |
| sdl/ | the front end: the display drawn, the keyboard typed (section 6) |

The 8085 is machine/emu's (i8085.c), which now takes interrupts: INTR
through an acknowledge callback (the 8259 answers with a CALL), RST 5.5,
6.5, 7.5 and TRAP, masked by SIM.

## 2. Machine

| Part | Emulated |
|---|---|
| CPU | 8085 at 3 MHz: **guess** (the NEC D8085AC is a 3 MHz part; the ROM's notes say 5) |
| Memory | 64 KB of RAM; the 2 KB ROM over 0000H-07FFH while SOD is low **known** (the ROM sets SOD before running from F800H). Writes there while the ROM is in are lost: **guess** |
| 10H in | bit 0 a key is ready **known**; bits 6, 7 the printer ready: always 1 **seen** |
| 10H out | the printer: a character, bit 7 its strobe; it is taken on the strobe's fall **seen** (disk 0010's printer routine) |
| 11H in | the key (7 bits), which reading takes **known** |
| 11H out | logged: 00 at reset, 30 before booting, 08 and 38 under Prologue. TRANSP-S (disk 0010) calls 11H the serial line's port and sets its low nibble to 0DH for 300 baud; LOEXT-O ORs 0DH into it **seen** |
| 00H out | the serial line's data: kept in `serial` (machine.serial, portal_serial). IMP-O, MODIMP-O, MODENS-O and TELECOM-O send to it **seen** |
| 01H | the serial line's command and status: reads FFH (ready). TRANSP-S: out 04H DTR, 06H DTR and RTS; in bit 0 a character received, 2 DSR, 4 CTS, 7 sent; a driver's source in the disks' leftovers adds 1 error, 3 carrier detect, and out bit 3 the baud rate's selection, "no use". IMP-S waits for bit 7 and bits 3 and 5 (`AND 40`, "CTS") **seen** |
| 40H-48H | the 8257 DMA: channel 0 for the floppy **known**; autoload, TC stop |
| 50H, 51H | the µPD765: status, data **known**; DMA mode only; four drives |
| 60H, 61H | the 8259, single, 8085 mode **known**; IR6 the floppy **known** |
| 70H-73H | the 8253 **seen** (Prologue loads counters 0 and 1 with 100, mode 2) |
| IR7 | counter 1's output, counter 1 counting counter 0's, counter 0 a 1 MHz clock: 100 interrupts a second **guess**, which makes Prologue's delays run |
| 80H-9FH | the 32 DL1416T cells, 9FH the leftmost **known** |
| others | logged (IN reads FFH) |

Floppy commands: Specify, Sense Drive Status, Recalibrate, Seek, Sense
Interrupt Status, Read Data (and Deleted, Track), Write Data (and
Deleted), Read ID, Format Track. A seek takes a few thousand T-states, a
command a few thousand more: no rotation, no real timing ("the clock
does not matter yet"). The images are single sided, 40 tracks of 16
sectors of 256 bytes, the IDs C = the track, H = 0, R = 1-16, N = 1.

## 3. Disks

disks/ holds the images of the 25 dumps of ../portal/disks/dumps, made
by hxcfe (disks/convert.sh). hxcfe writes the tracks a disk has: most
were formatted for 35 tracks (140 KB images), 0016 for 38; 0007, 0010,
0012 and 0024 have 40. A sector past the end of an image is not found,
as on an unformatted track. Where a sector's CRC fails (0001, 0005 and
0012, one sector or a few each) hxcfe keeps the data read, which the
emulator reads as good. 0001's track 34 has a sector ID read as sector
0, and its image is a sector short: its end is off by one sector. Disk
0010's image matches the files extracted in ../portal/disks/files.

## 4. What runs

* The boot ROM: ` PORTAL.._`, its commands, booting from a drive
  (Return: drive 0, sector 128).
* Prologue 1.5, from disk 0010: the prompt `-> _`, `/` lists the files;
  its banner goes to the printer: "Realisations Etudes Electroniques",
  "P R O L O G U E Version 1.5 Date 9`\0`/3`\0`/81", "Espace
  Utilisateur [ 44C4 , FF60 ]". The NULs are sent to the printer too
  (seen): the date's fields padded with them, it seems. Prologue 1.9
  (0001) sends DC3 (13H), then NULs where its banner's text would be.
* The PC-1211, from mkdisk.py's disk: below.

Each dump booted from drive 0, five seconds (2026-12-06):

| Disks | Boots to |
|---|---|
| 0002 0006 0007 0010 0013 0016 0022 0025 | Prologue (R.E.E. banner), `-> _` |
| 0008 0009 0014 | the same, Prologue E (SY/PO.O) |
| 0011 0023 | the same, Prologue G (TELECOM.O), touching ports 00H and 01H |
| 0005 0015 0019 | Prologue C (CCMC banner) running `EX,VERIF` |
| 0001 0020 0021 | Prologue A running `EX,TESTIMP`, touching ports 00H and 01H |
| 0012 0024 | `TEST MEMOIRE BANC 1 ...`, the memory test |
| 0003 0004 0017 0018 | ` PORTAL..` again: data disks (RETOUR, SAISIE, STATUS.O), no system at sector 128 |

Ports 00H and 01H (IN 01H, OUT 00H = 1AH) come with the Epson printer and
transmission disks: the serial line (section 2), the UART or the 2652, it
seems. What each disk holds: disks/NNNN.md.

## 5. The PC-1211 on the Portal

pc1211.asm is machine/core/test_main.asm's layout (code at 1000H, the
image at C000H, the stack below F000H) with the Portal as its hardware
layer (Machine.md section 1):

* HKEY: the KR3600's ASCII mapped to PC-1211 keys, as the SDL front
  end maps typed characters (Machine.md section 9); a second function
  gives SHFT then its key. Return ENTER, Esc CL, Tab MODE, Backspace and
  ^S ◀, ^D ▶, ^E ↑, ^X ↓, DEL and ^G DEL, ^V INS, ^C BREAK (ON), ^F and
  `&` SHFT, `` ` `` and `@` EXP, `\` and `]` √, `[` and `~` π. **choice**
* HSHOW: the 24 cells in columns 0-23; then `S` for SHFT, the mode
  (`DEF RUN PRO RSV`) and the angle (`DEG RAD GRA`): `SRUN DEG`. The
  DL1416T has no π, √ or ¥: `[`, `]`, `\`. **choice**
* The cursor blinks from HKEY's polling, half a second on, half off:
  `_` the underscore, `#` the block, `[` the insertion frame. **choice**
* HTIME: 10 ms a tick of IR7 (the 8253 set as Prologue sets it).
* HHELD: released (the KR3600 cannot tell); HBEEP: nothing (no beeper
  known).

The disk is the MOS records the boot ROM reads from sector 128: data
records (C2H) at absolute addresses, then an execute record (C6H) at
ENTRY; the rest E5. `10 FOR I=1 TO 100:NEXT I` takes 0.6 s, against
24 s on the PC-1211.

## 6. The front end

sdl/ draws the 32 cells as red 16-segment characters (the DL1416T's 64,
upper case; `.` a dot), types the computer's keyboard as the Portal's
and shows the printer's paper below; SDL3 and Dear ImGui as machine/sdl,
C++23. The boot ROM (PORTAL_ROM, ../portal's) and three disks are built
in (sdl/make_assets.py): the PC-1211, 0010 (Prologue 1.5) and 0022
(Prologue Portal). The `web` preset builds it for the browser, as
machine/sdl's; the GitHub Pages workflow publishes it under portal/,
taking the ROM from the portal repo.

    cd machine/portal/sdl
    cmake --preset native && cmake --build --preset native
    ./build/native/portal                   drive 0: the PC-1211; Return boots it
    ./build/native/portal ../disks/0010.img Prologue

The paper shows what the printer receives, but only line feeds and
the characters from 20H on: NUL, CR and the other control codes print
nothing (a guess about the Telpar printer; machine.printed keeps every
byte). The machine runs at 3 MHz in real time. Return, Esc, Tab, Backspace give
their ASCII codes, Delete 7FH, Insert ^V, the arrows ^E ^X ^S ^D (what
pc1211.asm takes for ↑ ↓ ◀ ▶), Ctrl+letter the control codes. Lock
(on at start) types letters as capitals, as the keyboard's lock does:
the ROM takes only `B` and `G`. Clicking a drive offers the built-in
disks (a fresh copy: what was written is lost) and Eject; a file
dropped on the window goes in drive 0, in the browser too (SDL puts it
in the page's memory file system). Beside the paper (48 columns, the
printer's) is the cheat sheet of the disk last inserted (sdl/sheets/, a
text file per built-in disk; a file loaded that is a built-in disk gets
its sheet). PORTAL_KEYS (typed at start, `|`
for Return) and PORTAL_SHOT (a BMP of the window after four seconds) are
for checking the drawing. The SDL and ImGui sources can come from
machine/sdl's build instead of the network:
`-DFETCHCONTENT_SOURCE_DIR_SDL3=../../sdl/build/native/_deps/sdl3-src`
(and `_IMGUI`, `imgui-src`) at the first configure.

## 7. Open questions

1. The 8253's clock and wiring, the interrupt lines of the keyboard,
   the UART (IM6402) and the 2652; ports 00H and 01H (section 4).
2. Port 11H's output bits (the motor?), port 10H's bits 6 and 7.
3. The CPU clock.
4. The keyboard (seen, keyboard.bin): AZERTY, tables for Shift (40H),
   Ctrl (80H, a guess) and the lock (200H: capitals, digits
   unshifted). Is the lock on after a reset?
5. Does the ROM mirror elsewhere while SOD is low; do writes reach the
   RAM under it?
