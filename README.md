# PC-1211 on the Micral Portal

**Try it in your browser: https://fstark.github.io/pc1211/**
(and on an emulated Micral Portal: https://fstark.github.io/pc1211/portal/)

A Sharp PC-1211 reimplemented in 8085 assembly for the R2E/CCMC Portal.
No ROM dump exists; behavior comes from the manuals and from measurements on
a real PC-1211.

* [pc1211-portal/Plan.md](pc1211-portal/Plan.md): the plan and the decisions behind it.
* [math/](math/): number representation, operations, functions, USING;
  the numeric core in 8085 assembly ([core/](pc1211-portal/math/),
  [Core.md](pc1211-portal/math/Core.md)).
  [Oracle_Math.md](math/Oracle_Math.md) is the corpus measured on the real
  PC-1211, [Numbers.md](math/Numbers.md) the rules for numbers,
  arithmetic, display and conversions, [Functions.md](math/Functions.md) the
  functions, [Cells.md](math/Cells.md) a memory's 8 bytes,
  [reference.py](math/reference.py) all of it as code; it
  replays the corpus and reports mismatches.
* [basic/](basic/): the language. [Oracle_Basic.md](basic/Oracle_Basic.md):
  precedence, implicit multiplication, statements.
  [Language.md](basic/Language.md) the rules,
  [reference.py](basic/reference.py) the Python reference; it replays the
  basic, machine and math corpora. [run.py](basic/run.py) runs a .bas
  file through it. [core/](pc1211-portal/basic/) the language in 8085 assembly,
  described in [Core.md](pc1211-portal/basic/Core.md); [test_basic.py](pc1211-portal/basic/test_basic.py)
  runs it against the reference; [repl.py](pc1211-portal/basic/repl.py) lets you type at
  it in a shell.
  [programs/](basic/programs/): 121 programs from the book 119 Practical
  Programs for the TRS-80 Pocket Computer, one by aldweb, Tunnels &
  Traps (Troy Press, ported), Sharp's Cannon Shot Game and a factorial
  program the earlier C interpreter was tested with, with their
  published sizes and sessions;
  `check.py` runs them against the reference.
  [PC1500_Interpreter.md](docs/pc-1500/PC1500_Interpreter.md): the PC-1500 ROM's
  interpreter, as a model.
* [machine/](machine/): everything around the language.
  [Oracle_Machine.md](machine/Oracle_Machine.md): power-on state, error
  display, memory, LIST, speed. [Machine.md](machine/Machine.md) the
  machine layer (keys, modes, editor, displays) and its hardware layer;
  [core/](pc1211-portal/machine/) it in 8085 assembly, played key by key by
  [test_machine.py](machine/test_machine.py); [sdl/](sdl/) the
  PC-1211 on screen (SDL3), running that binary. [Tape.md](machine/Tape.md) the cassette
  format, [tape.py](machine/tape.py) WAV to program and back.
  [portal/](portal/emulator/): the Portal emulator ([Portal.md](pc1211-portal/portal/Portal.md))
  and its disks; a real PC-1211 boot disk is written by Greaseweazle
  ([disks/README.md](portal/disks/README.md#real-disks)).
* [docs/PC-1211_Manual_Reference.md](docs/PC-1211_Manual_Reference.md):
  extracted reference from the instruction manual.
* [docs/PC-1211_Service_Manual_Notes.md](docs/PC-1211_Service_Manual_Notes.md):
  RAM map, buffers and 12-digit arithmetic from the service manual.
* [docs/wav2bin.c](docs/wav2bin.c): a tape-to-file converter for Sharp
  pockets; its CodeOld table is the PC-1211's character and token codes.
* [manuals/](manuals/): the PC-1211 instruction and service manuals, the
  CE-122 service manual, the Tandy PC-1 printer manual.
* [tests/](tests/): BASIC programs written for the earlier C
  interpreter.
* [archive/](archive/): the earlier C interpreter and its design documents,
  kept for reference. Build and run its tests from `archive/c-interpreter`.

Hardware details of the Portal: https://github.com/fstark/portal
