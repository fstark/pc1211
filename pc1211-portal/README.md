# PC-1211 on the Micral Portal

A Sharp PC-1211 for the R2E/CCMC Micral Portal (1980): the PC-1211 in
8085 assembly, over the Portal's hardware, on a disk the Portal's boot
ROM starts, for the real machine or its emulator (try it in the browser
on the online Portal).

It implements pc1211 (github.com/fstark/pc1211): the rules, the test
lists measured on a real PC-1211, the Python reference it is checked
against, the programs. The Portal, its emulator, the 8085 emulator and
the assembler are portal's (github.com/fstark/portal). paths.py and
paths.sh say where both are.

* [Plan.md](Plan.md): the 8085 project's plan, decisions and history.
* [math/](math/): the numeric core, core.asm ([Core.md](math/Core.md)),
  tested routine by routine against pc1211's math/reference.py
  (test_core.py).
* [basic/](basic/): the language, basic.asm ([Core.md](basic/Core.md)),
  tested side by side with pc1211's basic/reference.py on the test lists,
  the programs and random lines (test_basic.py); repl.py types at it.
* [machine/](machine/): the machine layer, machine.asm, over a host
  interface ([Host.md](machine/Host.md)); machine8085.py lets pc1211's
  machine/test_machine.py run on it.
* [impl8085.py](impl8085.py): this version as an implementation for
  pc1211's tools and tests (`PC1211_IMPL`).
* [portal/](portal/): the PC-1211 on the Portal
  ([Portal.md](portal/Portal.md)): pc1211.asm, the floppy (fdc.asm,
  fdtest.asm), the disk (mkdisk.py, write.sh for a real floppy), the
  cheat sheet, the tests on the Portal's emulator.
