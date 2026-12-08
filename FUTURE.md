# Future: three repositories

The end state. How to get there: [PLAN.md](PLAN.md).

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

```
pc1211/
  README.md
  manuals/           the PDFs and key photos (today's reference/)
  docs/              manual reference, service manual notes, reference
                     card, wav2bin.c, pc-1500/ (with PC1500_Interpreter.md)
  math/              Numbers.md, Functions.md, Cells.md (a value's 8
                     bytes in memory), Oracle_Math.md, reference.py
  basic/             Language.md, Oracle_Basic.md, reference.py, run.py,
                     impl.py (which implementation: PC1211_IMPL)
    programs/        book/, aldweb/, troypress/, sharp/, misc/, tape/
  machine/           Machine.md, Oracle_Machine.md, test_machine.py,
                     keys.py (key scripts, the display's text), Tape.md,
                     tape.py
  c/                 the C PC-1211 (numbers, basic, machine: one library)
                     and its Python binding
  sdl/               the PC-1211 on screen, native and web, running c/
  .github/workflows  the online PC-1211
```

## portal: the Micral Portal

Everything about the Portal, and nothing about the PC-1211.

* The hardware description.
* The disks: images, a page per disk, recovered files and leftovers.
* The Portal emulator, which boots the Portal's ROM and runs Prologue. It
  contains the only 8085 emulator of the three repositories.
* A tool that makes a disk the boot ROM starts, from any 8085 program.
* The online Portal (fstark.github.io/portal/). Its built-in disks include
  the PC-1211 boot disk, copied in from pc1211-portal like any other disk.

Today's layout stays; the new parts are added to it.

```
portal/
  docs/              ports.md, the hardware half of Portal.md (hardware.md
                     links to it)
  debug/             the debug ROM, and probe.asm
  disks/
    README.md        the disk index, and real disks (Greaseweazle)
    dumps/           as today: .afi, flux, labels
    images/          NNNN.img
    NNNN.md          a page per disk
    leftovers/       text and binaries recovered from free space
    software.md      the programs on the disks (today's software/README.md
                     merged in: disks/ is the source of all Portal software)
    extracted/       software/'s slash/ and status/: versions of / and
                     STATUS found outside the disks' files
    convert.sh, write.sh, portal.cfg
    mkboot.py        a bootable disk from a program (the generic half of
                     today's mkdisk.py)
  emulator/          the Portal: portal.cpp, portal_c.cpp, portal.py,
                     its tests, README.md (the emulator half of Portal.md)
    i8085/           the 8085: i8085.c, cpu.py, asm.py, dis85.py;
                     build-asl.sh (asl, built next to it)
    sdl/             the front end, native and web
      sheets/        a cheat sheet per built-in disk (pc1211.txt copied
                     in with its disk)
    disks/           the built-in disks (pc1211.img copied in)
  .github/workflows  the online Portal
```

## pc1211-portal: a PC-1211 for the Portal

It produces a boot disk that runs the PC-1211 on the Portal, real or
emulated.

* The PC-1211 in 8085 assembly: numeric core, language, machine layer.
* The Portal hardware layer, and a tool that puts the PC-1211 on a
  bootable disk and adds, replaces or edits the tape files on it.
  The tape's side of it is kept general enough to serve another
  floppy-based port one day.
* The Portal-side choices: keyboard mapping, cassette on the floppy,
  printer layout.
* Tests: the 8085 code against the Python reference and test lists from
  pc1211, on the 8085 emulator from portal; the boot disk on the Portal
  emulator.

It has no online page of its own: the disk is booted on the online
Portal.

```
pc1211-portal/
  README.md, Plan.md the 8085 project's plan and history
  paths.py, paths.sh where pc1211 and portal are (ext/)
  impl8085.py        this version as an implementation for pc1211's tests
  math/              core.asm, number.inc, Core.md, test_core.py
  basic/             basic.asm, Core.md, test_basic.py, repl.py (typing at
                     the 8085 build, through its hooks)
  machine/           machine.asm, Host.md (the 8085 ABI), the 8085 build
                     wrapped as a machine for pc1211's test_machine.py
  portal/            pc1211.asm, fdc.asm, fdtest.asm, Portal.md (the
                     PC-1211 half), the disk tool (the PC-1211 half of
                     today's mkdisk.py), pc1211.txt (the cheat sheet),
                     test_portal.py (the PC-1211 booted on the Portal),
                     a script writing the disk to a real floppy
  ext/pc1211         submodule
  ext/portal         submodule
```

## How the implementations are tested

The tests are written once, in pc1211, against an API. Each
implementation provides that API, so the same tests check all of them.
The pc1211 tools and tests that run a PC-1211 (the tests, tape.py)
take the implementation from outside: `reference`, `c`, or a
Python class living elsewhere (`PC1211_IMPL`).

* Language: the test lists replay on anything with `reference.Basic`'s
  API (enter, command, keys, mode...): the Python reference, the C
  version, the 8085 version.
* Machine: test_machine.py types keys into a machine and checks the
  display, the cursor and the annunciators. A machine is anything with
  its API (press the keys, read the display back); the C version by
  default, the 8085 version when pc1211-portal runs it.

## The host interface

What the PC-1211 needs from the world around it: a key and whether it is
held, showing the display (24 cells, annunciators, cursor and its kind),
a millisecond clock, a beep, loading, saving and deleting a file (the
cassette).

* The API, the what: pc1211's Machine.md, and the C functions in c/.
* The ABI, the how for the 8085 (registers, flags, ports):
  pc1211-portal's Host.md.

## Dependencies

pc1211-portal uses the other two through git submodules, at pinned
versions; pc1211 and portal use nothing. The one exception is a file:
the PC-1211 boot disk (and its cheat sheet), copied into portal's
built-in disks.

Dropped: archive/ and tests/ (the earlier C interpreter and its tests);
git history keeps them.
