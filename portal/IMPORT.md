# Into the portal repository

This folder is laid out as the portal repository (PLAN.md, step 3): its
files are copied there as they are, but for these.

* README.md, "Structure", gains:
  * [emulator](emulator): the Portal emulator, headless, its 8085
    (i8085/: also asl's wrapper and build-asl.sh, the assembler) and its
    SDL front end ([README](emulator/README.md))

  and its disks/ line mentions mkboot.py (a disk the boot ROM starts,
  from any program)

  and its link to the online Portal points at fstark.github.io/portal/.
* disks/README.md is merged by hand with the existing one (its table of
  the dumps; this one indexes the pages and says how to read and write
  real disks).
* docs/hardware.md gains a link to docs/ports.md.
* software/ goes into disks/, the source of all Portal software:
  software/README.md and software/software.md merge into
  disks/software.md, linked from disks/README.md; software/system/ is
  dropped (its A.O-H.O are disks/files/0001/PORTAL.O, 0002/SYSPOT.O,
  0005/PORTAL.O, 0006/SYSTPOR.O, 0008/SY_PO.O.LEGALIZED,
  0010/SYSTPOT.O, 0011/TELECOM.O, 0012/SYSTPOR.O, byte for byte);
  software/slash/ and software/status/ go to disks/extracted/ (versions
  of / and STATUS matching no disk file, not even as a prefix: their
  origin unknown). The root software/ is gone.
* .gitignore: `*.img` stops ignoring disks/images/ and
  emulator/sdl/disks/; add `__pycache__/`, `*.dylib`, `*.so`, `build/`,
  `emulator/i8085/asl/`, `venv/`.
* emulator/sdl/disks/pc1211.img and emulator/sdl/sheets/pc1211.txt are
  copied in from pc1211-portal, as a built-in disk and its sheet.
* This file is not copied.
