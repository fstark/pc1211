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

    python3 portal/emulator/test_portal.py          the tests
    portal/disks/convert.sh                         the disk images, by hxcfe
    python3 pc1211-portal/portal/mkdisk.py pc1211.img
                                                    the PC-1211 and its demo programs
    portal/disks/write.sh                           a real disk, by Greaseweazle (disks/README.md)
    python3 pc1211-portal/portal/mkdisk.py OUT.img portal/debug/probe.asm
                                                    a probe of the real machine (below)
    python3 pc1211-portal/portal/mkdisk.py OUT.img pc1211-portal/portal/fdtest.asm
                                                    a test of the floppy's writing (section 5)

## 1. Files

| File | Is |
|---|---|
| portal.hpp, portal.cpp | the machine, C++23: CPU, memory, devices |
| portal_c.h, portal_c.cpp | a C interface, for Python (ctypes) and others |
| portal.py | the Python wrapper (`Portal`); builds libportal with the Makefile |
| test_portal.py | the tests |
| pc1211.asm | the PC-1211 (core, basic, machine layer) over the Portal's hardware |
| fdc.asm | the floppy, polled: read and write a sector, the motor (section 5) |
| fdtest.asm | a disk testing fdc.asm on the real machine (section 5) |
| mkdisk.py | a disk the boot ROM loads pc1211.asm from, with the demo programs |
| disks/ | the images of the original disks, made by hxcfe (README.md) |
| sdl/ | the front end: the display drawn, the keyboard typed (section 6) |

The 8085 is portal/emu's (i8085.c), which now takes interrupts: INTR
through an acknowledge callback (the 8259 answers with a CALL), RST 5.5,
6.5, 7.5 and TRAP, masked by SIM.

## 2. Machine

| Part | Emulated |
|---|---|
| CPU | 8085 at 3 MHz: **guess** (the NEC D8085AC is a 3 MHz part; the ROM's notes say 5) |
| Memory | 64 KB of RAM; the 2 KB ROM over 0000H-07FFH while SOD is low **known** (the ROM sets SOD before running from F800H). Writes there while the ROM is in are lost: **guess** |
| 10H in | 42H at rest **seen** (probe.asm, on the real machine). Bit 0 a key is ready **known**; bit 1 clear while a key is down **seen**; bit 6 the printer ready: Prologue waits for it before every character, with no timeout, so a printer that stays busy stops Prologue at its banner, the display still on the ROM's ` PORTAL..` **seen** (0010 at 3B0FH; 0001, 0005). Bit 7: Prologue waits for it only after sending DC3 (13H), which 1.5 sends after 255 characters and then every 80, 1.9 first and then every 80 **seen** (0010 at 3AFEH); what it means is not known. The emulator sets 7 at a strobe until it is read once **guess** |
| 10H out | the printer: a character, bit 7 its strobe; it is taken on the strobe's fall **seen** (disk 0010's printer routine) |
| 11H in | the key (7 bits), which reading takes **known** |
| 11H out | logged: 00 at reset, 30 before booting, 08 and 38 under Prologue. TRANSP-S (disk 0010) calls 11H the serial line's port and sets its low nibble to 0DH for 300 baud; LOEXT-O ORs 0DH into it **seen**. Bits 4-5 the floppy's motor: the ROM writes 30H, then waits 0.6 s (at 3 MHz) before its first read (F895H-F8A2H in its RAM copy); Prologue writes 38H before reading the catalog **guess** |
| 00H out | the serial line's data: kept in `serial` (machine.serial, portal_serial). IMP-O, MODIMP-O, MODENS-O and TELECOM-O send to it **seen** |
| 01H | the serial line's command and status: reads FFH (ready). TRANSP-S: out 04H DTR, 06H DTR and RTS; in bit 0 a character received, 2 DSR, 4 CTS, 7 sent; a driver's source in the disks' leftovers adds 1 error, 3 carrier detect, and out bit 3 the baud rate's selection, "no use". IMP-S waits for bit 7 and bits 3 and 5 (`AND 40`, "CTS") **seen** |
| 40H-48H | the 8257 DMA: channel 0 for the floppy **known**; autoload, TC stop |
| 50H, 51H | the µPD765: status, data **known**; DMA mode only; four drives |
| 60H, 61H | the 8259, single, 8085 mode **known**; IR6 the floppy **known** |
| 70H-73H | the 8253 **seen** (Prologue loads counters 0 and 1 with 100, mode 2) |
| IR7 | counter 1's output, counter 1 counting counter 0's, counter 0 a 1 MHz clock: 100 interrupts a second **guess**, which makes Prologue's delays run |
| 80H-9FH | the 32 DL1416T cells, 9FH the leftmost **known**. Only codes 20H-5FH show a character; the others a blank **known** (the datasheet; seen with probe.asm). The chip's own cursor (all segments lit) cannot be loaded: its CU input is not on A5, A6 or D7 **seen**, probably tied high (Prologue draws `_`) |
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

pc1211.asm is pc1211-portal/machine/test_main.asm's layout (code at 1000H, the
image at C000H, the stack below F000H) with the Portal as its hardware
layer (Machine.md section 1):

* HKEY: the keyboard's codes mapped to PC-1211 keys; a second function
  gives SHFT then its key. The codes are the keyboard ROM's
  (../portal/roms/keyboard.bin, checked key by key with probe.asm):
  the keypad gives the same codes as the digits above the letters, and
  Ctrl gives the control codes but for A 1FH, E 17H, W 05H, H 1DH, J
  1EH, M 1CH. **choice**, after the keys' labels:

  | Key | Code | PC-1211 |
  |---|---|---|
  | LINE FEED | 0AH | MODE |
  | CR, ESC, RESET | 0DH, 1BH, 19H | ENTER, CL, BREAK (ON) |
  | ← | 08H | ◀ |
  | SHIFT → (the @ key) | 60H `` ` `` | ▶ |
  | ANN←, ]-ANN | 7EH `~`, 7DH `}` | ↑, ↓ |
  | INS, SUP, DEL | 7BH `{`, 7CH `\|`, 7FH | INS, DEL, DEL |
  | SHIFT INS, SHIFT SUP, SHIFT ]-ANN | `[`, `\`, `]` | π, √, √ |
  | `&`, `@` | | SHFT, EXP |
  | Ctrl+S, D, E, X | 13H, 04H, 17H, 18H | ◀ ▶ ↑ ↓ |
  | Ctrl+C, F, G, V | | BREAK, SHFT, DEL, INS |

  Ctrl+H (1DH) shows the keys on the display, a line a key, Esc back
  (the cells come back as they were): the help.
* HSHOW: the 24 cells in columns 0-23; then `S` for SHFT, the mode
  (`DEF RUN PRO RSV`) and the angle (`DEG RAD GRA`): `SRUN DEG`. The
  DL1416T has no π, √ or ¥: `[`, `]`, `\`. **choice**
* The cursor blinks from HKEY's polling, half a second on, half off.
  The DL1416T has no cursor the Portal can use, so it is made of
  characters flipped every tick (10 ms), which the eye sees as one
  (chosen on the real display with probe.asm): the block is `O` and `*`
  (the 8 outer segments and the 8 inner: all 16 lit, as the chip's own
  cursor), half a second with the character under it; the insertion
  frame `_` and `^` (the bottom bar under the caret, which the DL1416T
  draws low), steady on the frames, blinking with a blank at the
  cursor; the underscore `_`. Every 4 ticks shows flicker. **choice**
* HTIME: 10 ms a tick of IR7 (the 8253 set as Prologue sets it).
* HHELD: port 10H bit 1 (clear while a key is down); HBEEP: nothing
  (no beeper known).

probe.asm is a disk to find out what the real machine does (mkdisk.py
OUT.img probe.asm): candidate cursors, the codes the datasheet leaves
undefined, and the keys' codes with port 10H, live.

The disk is the MOS records the boot ROM reads from sector 128: data
records (C2H) at absolute addresses, then an execute record (C6H) at
ENTRY; the rest E5. `10 FOR I=1 TO 100:NEXT I` takes 0.6 s, against
24 s on the PC-1211.

### The tape on the floppy

The cassette's statements (machine/Machine.md section 10) keep their
files on the disk in drive 0, the disk the PC-1211 booted from or any
other put there after: HLOAD, HSAVE and HDEL in pc1211.asm, over
fdc.asm. **choice**, agreed with the user: the Portal has one drive.

* One file a track, tracks 0-39: sector 1 its header, its data from
  sector 2 (3840 bytes at most; a program is 1424 at most, data 1632).
  The header: `PC-1211` and 01H, the file's kind (80H program, 81H
  reserve programs, 8FH data) and name (7 PC-1211 codes, 0-padded), its
  length (a word), zeros.
* A track whose sector 1 is all E5H, as formatted, is free; one whose
  sector 1 starts with that magic holds a file; any other (the boot
  records from sector 128, a Prologue disk's catalog, a track that does
  not read) is never written. So the boot image (tracks 8-12 now)
  needs no list of its own, and a Prologue disk is left alone.
* Saving writes the data first and the header last, on the first free
  track; then the file it replaces loses its header (all E5H again). A
  disk with no free track takes the file over the one it replaces, or
  says error 5. Deleting writes the header E5H.
* Loading and deleting read the tracks' sector 1 in turn until the
  file; saving reads all 40 (the one it replaces, the first free). Two
  tracks in a row that do not read end the search: no disk, or the end
  of a 35-track one.
* Ctrl+L (0CH, unused by the keys) lists the files, one a line, the
  cells kept as Ctrl+H keeps them: `PRO TUNNELS 1349 STEPS`, `RSV KEYS
  48 STEPS`, `DAT SCORES 204 MEMORIES`; a key the next, Esc or Ctrl+L
  back; at the end `2 FILES, 33 TRACKS FREE`. A track that does not
  read shows too, with the 765's ST0 ST1 ST2: `TRACK 35 NOT READ: 40 04
  00` (no data). **choice**

fdc.asm does what the ROM does (its code, ../micral-p2's disassembly
and the bytes left in its RAM after a boot), but polls the 765's status
instead of waiting for its interrupt (IR6 stays masked):

* Specify 03 53 30 (step rate 5, head unload 3, head load 18H, DMA).
* Read and write data: 46H and 45H (MFM), head 0, N = 1 (256 bytes),
  GPL 20H, DTL 00, as the ROM reads; EOT the sector itself, so a 765
  whose TC would not come stops there anyway (then ST0 40H with ST1 80H,
  end of cylinder, counts as done). The ROM has EOT 16. **guess** for
  writing: the ROM never writes.
* The 8257's channel 0: the address, the count 0FFH with 40H (the DMA
  writes memory: a read) or 80H (a write), the mode E5H (the ROM's:
  channel 0 and 2, autoload, TC stop, extended write); E4H first, which
  resets its byte flip-flop.
* A command byte when the 765 is not busy and asks for one (RQM, DIO
  0); the result bytes until it is no longer busy. A seek or
  recalibrate ends with Sense Interrupt Status's ST0 having seek end
  (20H): 80H (nothing yet) and C0H-C3H (a drive's ready line changed)
  are passed over; it is good when its bits 7-6 are 0, all the ROM
  looks at. Then 20 ms for the head to settle. Every wait gives up
  after a few seconds: no disk, no index.
* Before the first command, after Specify, Sense Interrupt Status until
  80H: what the 765 still had to say (after the ROM, ready changes).
* Three tries 0.3 s apart, recalibrating before each again (the ROM
  tries for ever). The motor: 30H on port 11H and the ROM's 0.6 s wait
  when it was off; off (00H) 3 s after the last sector, from the tick.
* On the real Portal (2026-12-06), the first version found the file on
  track 1 but not the one on track 0, the first track read: its three
  quick tries failed. A stale status answered as the seek's (it took
  any first answer but 80H), or the drive not ready yet after the
  spin-up: either fits, and the above is for both. To check.

The PC-1211's disk (mkdisk.py's default, and the front end's built-in
one) carries the demo programs: basic/programs' files tagged `# demo
NAME`, now CANNON (Sharp's Cannon Shot Game) and TUNNELS (Tunnels &
Traps). `CLOAD "TUNNELS"` then RUN.

fdtest.asm (mkdisk.py OUT.img fdtest.asm) tests fdc.asm on the real
machine with the disk it boots from: it reads track 0, keeps track 39,
writes it with a pattern, reads it back, writes it back as it was, and
shows `FLOPPY OK: READ WRITE CHECK`, or the step that failed with the
track, the sector and the 765's ST0 ST1 ST2 in hex (`WRITE 27 01 40 02
00`: track 39 write protected).

## 6. The front end

sdl/ draws the 32 cells as red 16-segment characters (the DL1416T's 64,
upper case; `.` a dot), types the computer's keyboard as the Portal's
and shows the printer's paper below; SDL3 and Dear ImGui as sdl/,
C++23. The boot ROM (PORTAL_ROM, ../portal's) and three disks are built
in (sdl/make_assets.py): the PC-1211, 0010 (Prologue 1.5) and 0022
(Prologue Portal). The `web` preset builds it for the browser, as
sdl/'s; the GitHub Pages workflow publishes it under portal/,
taking the ROM from the portal repo.

    cd portal/emulator/sdl
    cmake --preset native && cmake --build --preset native
    ./build/native/portal                   drive 0: the PC-1211; Return boots it
    ./build/native/portal ../../disks/images/0010.img Prologue

The paper shows what the printer receives, but only line feeds and
the characters from 20H on: NUL, CR and the other control codes print
nothing (a guess about the Telpar printer; machine.printed keeps every
byte). The machine runs at 3 MHz in real time, in steps of a
millisecond: a segment glows as long as it was lit over the frame, as
the eye sees the cells (the cursors flip characters every 10 ms). The
computer's keys give what the Portal's keyboard gives (section 5):
Return CR, Esc ESC, Tab LINE FEED, Backspace and ← the ← key (08H), →
60H, ↑ 7EH (ANN←), ↓ 7DH (]-ANN), Insert 7BH (INS), Delete 7FH,
Ctrl+letter the keyboard ROM's control codes; a key held down clears
port 10H bit 1. Lock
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
sdl/'s build instead of the network:
`-DFETCHCONTENT_SOURCE_DIR_SDL3=../../../sdl/build/native/_deps/sdl3-src`
(and `_IMGUI`, `imgui-src`) at the first configure.

## 7. Open questions

1. The 8253's clock and wiring, the interrupt lines of the keyboard,
   the UART (IM6402) and the 2652; ports 00H and 01H (section 4).
2. Port 11H's output bits: 4-5 the motor (section 2), the others;
   port 10H's bits 6 and 7.
3. The CPU clock.
4. The keyboard (seen, keyboard.bin): AZERTY, tables for Shift (40H),
   Ctrl (80H, a guess) and the lock (200H: capitals, digits
   unshifted). Is the lock on after a reset?
5. Does the ROM mirror elsewhere while SOD is low; do writes reach the
   RAM under it?
6. Writing on the real drive: fdtest.asm, then CSAVE.
7. ../portal/roms/portal_variant.bin, "from another machine", is not
   another ROM: its 173 bytes that differ from portal.bin all lose bits
   (mostly 7 and 6: the JMP F800H at 0014H reads 43H 00H F8H), all in
   the 432H bytes used. A bad read of the same ROM, it seems; it does
   not boot here.
