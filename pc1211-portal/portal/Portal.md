# The PC-1211 on the Portal

A PC-1211 for the R2E/CCMC Micral Portal (1980): the 8085 version (math/,
basic/, machine/) over the Portal's hardware, on a disk its boot ROM
starts, with the tape's files on the floppy. The Portal, its emulator
and what is known of its hardware are portal's (emulator/README.md,
docs/ports.md).

Sources are marked: **known** (the Portal's ROM, the chips' datasheets),
**seen** (on the real machine), **guess** (not known; picked so that it
works, to check on the real machine), **choice**.

    python3 portal/mkdisk.py pc1211.img            the PC-1211 and its demo programs
    portal/write.sh                                the PC-1211 disk on a real floppy, by Greaseweazle
    python3 portal/mkdisk.py OUT.img portal/fdtest.asm
                                                   a test of the floppy's writing (section 3)
    python3 portal/test_portal.py                  the tests, on portal's emulator

## 1. Files

| File | Is |
|---|---|
| pc1211.asm | the PC-1211 (core, basic, machine layer) over the Portal's hardware (section 2) |
| fdc.asm | the floppy, polled: read and write a sector, the motor (section 3) |
| fdtest.asm | a disk testing fdc.asm on the real machine (section 3) |
| mkdisk.py | a disk the boot ROM loads pc1211.asm from (portal's disks/mkboot.py), with the demo programs |
| write.sh | that disk written on a real floppy (portal's disks/write.sh) |
| pc1211.txt | the cheat sheet the Portal front end shows beside the disk |
| test_portal.py | the PC-1211 booted on portal's emulator: keys, display, files |

## 2. The hardware layer

pc1211.asm is machine/test_main.asm's layout (code at 1000H, the image
at C000H, the stack below F000H) with the Portal as its hardware layer
(machine/Host.md):

* HKEY: the keyboard's codes mapped to PC-1211 keys; a second function
  gives SHFT then its key. The codes are the keyboard ROM's
  (portal's roms/keyboard.bin, checked key by key with its probe.asm):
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
  (chosen on the real display with portal's probe.asm): the block is `O` and `*`
  (the 8 outer segments and the 8 inner: all 16 lit, as the chip's own
  cursor), half a second with the character under it; the insertion
  frame `_` and `^` (the bottom bar under the caret, which the DL1416T
  draws low), steady on the frames, blinking with a blank at the
  cursor; the underscore `_`. Every 4 ticks shows flicker. **choice**
* HTIME: 10 ms a tick of IR7 (the 8253 set as Prologue sets it: portal's
  docs/ports.md).
* HHELD: port 10H bit 1 (clear while a key is down); HBEEP: nothing
  (no beeper known).

`10 FOR I=1 TO 100:NEXT I` takes 0.6 s, against
24 s on the PC-1211.

## 3. The tape on the floppy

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

fdc.asm does what the ROM does (its code, micral-p2's disassembly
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

The PC-1211's disk (mkdisk.py's default, and the Portal front end's
built-in one) carries the demo programs: pc1211's basic/programs files
tagged `# demo NAME`, now CANNON (Sharp's Cannon Shot Game) and TUNNELS (Tunnels &
Traps). `CLOAD "TUNNELS"` then RUN.

fdtest.asm (mkdisk.py OUT.img fdtest.asm) tests fdc.asm on the real
machine with the disk it boots from: it reads track 0, keeps track 39,
writes it with a pattern, reads it back, writes it back as it was, and
shows `FLOPPY OK: READ WRITE CHECK`, or the step that failed with the
track, the sector and the 765's ST0 ST1 ST2 in hex (`WRITE 27 01 40 02
00`: track 39 write protected).

## 4. Open questions

1. Writing on the real drive: fdtest.asm, then CSAVE.
