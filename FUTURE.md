# Future: three repositories

The end state. How to get there is a separate question.

## pc1211: the Sharp PC-1211

Everything about the PC-1211, and nothing about other machines: no 8085
and no Portal.

* The manuals and the notes taken from them.
* The test lists measured on the real PC-1211 (math, basic, machine).
* The Python reference: the specification as code. It replays the test
  lists, and the other implementations are checked against it.
* The sample programs (the book, Troy Press, Sharp), with their published
  sizes and sessions.
* The cassette format and its tools (WAV to program and back).
* A PC-1211 in C, reusable outside this repository: freestanding (no
  floating point, no libc, 12-digit BCD), a core that returns control to
  its caller, the same program bytes as the real machine. It is tested
  against the Python reference on every test list.
* The online PC-1211 (fstark.github.io/pc1211/), running the C version.

## portal: the Micral Portal

Everything about the Portal, and nothing about the PC-1211.

* The hardware description.
* The disks: images, a page per disk, recovered files and leftovers.
* The Portal emulator, which boots the Portal's ROM and runs Prologue. It
  contains the only 8085 emulator of the three repositories.
* The online Portal (fstark.github.io/portal/). Its built-in disks include
  the PC-1211 boot disk, copied in from pc1211-portal like any other disk.

## pc1211-portal: a PC-1211 for the Portal

It produces a boot disk that runs the PC-1211 on the Portal, real or
emulated.

* The PC-1211 in 8085 assembly: numeric core, language, machine layer.
* The Portal hardware layer and the disk builder.
* The Portal-side choices: keyboard mapping, cassette on the floppy,
  printer layout.
* Tests: the 8085 code against the Python reference and test lists from
  pc1211, on the 8085 emulator from portal; the boot disk on the Portal
  emulator.

It has no online page of its own: the disk is booted on the online
Portal.

## Dependencies

pc1211-portal uses the other two (pinned versions); pc1211 and portal
use nothing. The one exception is a file: the PC-1211 boot disk, copied
into portal's built-in disks.
