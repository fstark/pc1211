# Into the portal repository

This folder is laid out as the portal repository (PLAN.md, step 3): its
files are copied there as they are, but for these.

* README.md, "Structure", gains:
  * [emu](emu): the 8085 emulator (C, with Python bindings) and asl's
    wrapper
  * [emulator](emulator): the Portal emulator, headless, with its SDL
    front end ([README](emulator/README.md))
  * [tools](tools): build-asl.sh (the assembler), mkboot.py (a disk the
    boot ROM starts, from any program)

  and its link to the online Portal points at fstark.github.io/portal/.
* disks/README.md is merged by hand with the existing one (its table of
  the dumps; this one indexes the pages and says how to read and write
  real disks).
* docs/hardware.md gains a link to docs/ports.md; software/README.md a
  link to software/software.md.
* .gitignore: `*.img` stops ignoring disks/images/ and
  emulator/sdl/disks/; add `__pycache__/`, `*.dylib`, `*.so`, `build/`,
  `tools/asl/`, `venv/`.
* emulator/sdl/disks/pc1211.img and emulator/sdl/sheets/pc1211.txt are
  copied in from pc1211-portal, as a built-in disk and its sheet.
* This file is not copied.
