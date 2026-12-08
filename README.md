# Sharp PC-1211

**Try it in your browser: https://fstark.github.io/pc1211/**

The Sharp PC-1211 pocket computer (1980), described from its manuals and
from measurements on a real one, and implemented to that description.
No ROM dump exists: every rule is the manual's, a reading on the real
machine, or a choice, marked as such.

Two repositories build on this one:
[pc1211-portal](https://github.com/fstark/pc1211-portal), the PC-1211 in
8085 assembly for the Micral Portal, tested against the reference here;
and [portal](https://github.com/fstark/portal), the Micral Portal and its
emulator, which boots it (https://fstark.github.io/portal/).

* [math/](math/): numbers. [Oracle_Math.md](math/Oracle_Math.md), the
  readings on the real PC-1211; [Numbers.md](math/Numbers.md), the rules
  for numbers, arithmetic, display and conversions;
  [Functions.md](math/Functions.md), the functions;
  [Cells.md](math/Cells.md), a memory's 8 bytes;
  [reference.py](math/reference.py), all of it as code.
* [basic/](basic/): the language. [Oracle_Basic.md](basic/Oracle_Basic.md),
  the readings; [Language.md](basic/Language.md), the rules;
  [reference.py](basic/reference.py), the Python reference: it replays
  the three test lists. [run.py](basic/run.py) runs a .bas file through
  it; [impl.py](basic/impl.py) chooses the implementation the tools and
  tests run (`PC1211_IMPL`).
  [programs/](basic/programs/): 121 programs from the book 119 Practical
  Programs for the TRS-80 Pocket Computer, one by aldweb, Tunnels &
  Traps (Troy Press, ported), Sharp's Cannon Shot Game and a factorial
  program the earlier C interpreter was tested with, with their
  published sizes and sessions; `check.py` runs them.
* [machine/](machine/): everything around the language.
  [Oracle_Machine.md](machine/Oracle_Machine.md), the readings (power-on
  state, errors, memory, LIST, speed); [Machine.md](machine/Machine.md),
  the machine layer (keys, modes, editor, displays, the tape) and its
  host interface; [test_machine.py](machine/test_machine.py), its tests,
  key by key, on any implementation with a machine layer;
  [Tape.md](machine/Tape.md), the cassette format, and
  [tape.py](machine/tape.py), WAV to program and back.
* [c/](c/): the PC-1211 in C99 for microcontrollers (and anything
  else): numbers, language, machine; [Design.md](c/Design.md).
* [sdl/](sdl/): the PC-1211 on screen (SDL3), native and in the
  browser, running the C version: https://fstark.github.io/pc1211/.
* [docs/](docs/): [PC-1211_Manual_Reference.md](docs/PC-1211_Manual_Reference.md),
  the instruction manual's reference;
  [PC-1211_Service_Manual_Notes.md](docs/PC-1211_Service_Manual_Notes.md),
  the RAM map, buffers and 12-digit arithmetic of the service manual;
  [wav2bin.c](docs/wav2bin.c), a tape converter for Sharp pockets, whose
  CodeOld table is the PC-1211's character and token codes;
  [pc-1500/](docs/pc-1500/), the PC-1500's ROM and its interpreter, as a
  model.
* [manuals/](manuals/): the PC-1211 instruction, applications and
  service manuals, the CE-122 service manual, the Tandy PC-1 printer
  manual, photos of the keys and the display.

`make check` runs every test.
