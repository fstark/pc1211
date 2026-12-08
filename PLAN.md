# Plan: from one repository to three

How to reach the end state described in [FUTURE.md](FUTURE.md). This is
the migration plan; [docs/Plan.md](pc1211-portal/Plan.md) is the 8085 project's
own plan and history, which moves to pc1211-portal.

## Rules

* **Staged in this repository.** Until step 3, everything happens here.
  The parts meant for the other repositories live in two top-level
  folders laid out exactly as their destinations:
  * `portal/`, the additions to the portal repository;
  * `pc1211-portal/`, the future pc1211-portal repository.

  The rest of the tree is the future pc1211. Nothing outside this
  repository changes before step 3.
* **main is green at every commit.** `make check` passes after each
  commit, so any commit is a safe place to stop or revert to. The CI
  follows every commit too: a commit that moves a path the workflow
  uses fixes the workflow in the same commit.
* **A commit moves or edits, never both.** Moves use `git mv`. A move
  commit may fix the paths and links its move breaks, nothing else.
  Splitting a file, rewriting code or adding an API is an edit commit.
* **Byte-identical outputs.** Step 1 moves and splits files but changes
  no behaviour, so every build output keeps its fingerprint (step 0).
* **History is not carried.** Step 3 copies the folders out; each new
  commit there says which pc1211 commit it was copied from.

## Step 0: the safety net

Nothing moves yet. When this step ends, `make check` passes on today's
tree, the CI runs it, and the baseline fingerprints are committed.

1. **`make check`** at the root, the one command run after every commit.
   It runs, stopping at the first failure:
   * `make -C machine/emu test` (the 8085 emulator, the asl wrapper);
   * `python3 math/test_core.py`;
   * `python3 basic/reference.py`: the three test lists replayed, failing
     on any difference and on any entry not yet replayed (a `--strict`
     option: today only differences fail);
   * `python3 basic/test_basic.py --strict` (the 8085 basic against the
     reference, and `check.py`'s programs run on it);
   * `python3 basic/programs/check.py` (0 with problems);
   * `python3 machine/test_machine.py`, `python3 machine/test_tape.py`;
   * `make -C machine/portal test`, with the boot ROM required: today
     the Portal tests are skipped when the ROM is missing, which would
     let the check pass having tested nothing;
   * the native builds of both SDL front ends;
   * the fingerprints and the links (below).

   `make check-web` builds both web front ends with Emscripten (from
   `~/emsdk`, or `$EMSDK`). It is slower: run at the end of each step.
   The CI runs `make check-tests` (all but the native builds, which on
   Linux would need SDL's system packages) and builds the web pages only
   when it passes.
2. **Fingerprints.** `tools/fingerprint.py` hashes the data our scripts
   produce, not the files they write (generated sources name their
   generator's path, which moves):
   * the assembled 8085 binaries (math core test, basic test, machine
     image);
   * the PC-1211 boot disk and the fdtest disk, as bytes;
   * the Portal front end's assets: the ROM, each built-in disk, each
     cheat sheet.

   Kept in `tools/fingerprints.txt`. `--check` compares, `--update`
   rewrites; an update is its own commit, saying why the outputs changed.
   Compiler-built files (the .wasm, the native binaries) are not hashed:
   they depend on the compiler's version.
3. **Links.** `tools/links.py`: every relative link in a `.md` file
   points to a file or folder that exists. It takes a folder, so step 3
   runs it in each repository.

## Step 1: the target layout, staged

The tree takes the shape of FUTURE.md. When this step ends:
`make check`, `make check-web` and `make check-split` (1.7) pass, the
fingerprints are unchanged, and the online pages still work after a
push.

**Done 2026-12-07**, as below but for these:

* The paths went into their one place as each part was created by the
  moves, not before (`portal/` and `pc1211-portal/` did not exist yet):
  `pc1211-portal/paths.py` and `paths.sh` (PC1211_ROOT and PORTAL_ROOT
  override them); portal needs none, finding everything from its own
  root.
* `repl.py` moved to `pc1211-portal/basic/` (1.2).
* `tape.load` uses `load_program`, a method both implementations got.
* portal's defaults (the ROM, convert.sh's dumps) are its own
  repository's when it has them, staged the portal repository's next
  to it: step 3 drops the second.
* `portal/IMPORT.md` lists what step 3 does with portal/ beyond copying.
* `check-split` found a bug: asl keeps its include path in about 255
  characters, which deep folders overflowed. asm.py now passes short
  links.
* `portal/venv` is a local link to the Greaseweazle venv at pc1211's
  root (ignored), until step 3 recreates it in the portal repository.

1. **One place for the paths** (edit). Today scripts find each other
   with relative paths (`os.path.join(HERE, '..', 'emu')`, `../emu` in
   Makefiles, `${ROOT}/math/core/...` in CMake, `../../../portal` for the
   ROM, `<two levels up>/tools/asl` in `asm.py`, `../../..` in
   `write.sh`). Each future repository gets one file naming the roots it
   needs (its own, and pc1211-portal's two dependencies): a `paths.py`
   for Python, variables for Make, CMake and the shell scripts. Moves
   then change those files, and step 3 changes them once more.
2. **One way to choose an implementation** (edit). The pc1211 tools and
   tests that run a PC-1211 take the implementation from outside:
   `PC1211_IMPL` (`basic/impl.py`), naming `reference`, later `c`, or the
   file of a module living elsewhere that provides `name`, `Basic` and
   `Machine` (`pc1211-portal/impl8085.py`).
   * Language: `tape.py run`, `test_tape.py`'s `test_load_and_run`: any
     object with `reference.Basic`'s API (with `load_program`, CLOAD's
     effect); the reference by default.
   * `repl.py` is built on the 8085 build's hooks (live displays, INPUT
     asked at the terminal, Ctrl-C), which the reference's API does not
     have: it moves to `pc1211-portal/basic/`. A pc1211 one can come with
     the C version.
   * Machine: `test_machine.py`, against a machine API (press keys, read
     the display, the cursor, the annunciators, the files). Until step 2
     it has no default: run alone it says so and fails; the root
     `make check` names the 8085 one.
   * `check.py` and the replay do not take an implementation yet: they
     build the reference themselves, and `test_basic.py` swaps the
     module's class to run them on the 8085. Step 2.2 gives them a
     parameter (c/Design.md section 7).
   * The display table `test_machine.py` borrows from `test_basic.py`
     (`SHOWN`: the reference's `CHARS` with EXPM shown as E) moves into
     `reference.py`.

   Then `test_machine.py` splits: the tests stay; the 8085 machine (the
   player half of today's file) becomes a class the step 1.4 moves take
   to `pc1211-portal/machine/`.
3. **The Portal front end reads files** (edit). Today `make_assets.py`
   builds the PC-1211 disk itself (`mkdisk.pc1211_disk()`) and its
   CMakeLists depends on the PC-1211's sources. Instead it reads every
   built-in disk and sheet from its own folders
   (`machine/portal/sdl/disks/`, `sheets/`); the root Makefile builds
   `pc1211.img` there (ignored by git) before the front end. The
   fingerprints show the same disk.
4. **Moves**, one commit per group, paths fixed in the same commit:
   * to `pc1211-portal/`:
     * `math/core/`, `math/test_core.py` → `math/`
     * `basic/core/`, `basic/test_basic.py` → `basic/`
     * `machine/core/`, the 8085 machine class → `machine/`
     * `machine/portal/{pc1211,fdc,fdtest}.asm`, `mkdisk.py` → `portal/`
     * `machine/portal/sdl/sheets/pc1211.txt` → `portal/` (the root
       Makefile copies it into the front end's `sheets/`, ignored)
     * `docs/Plan.md` → `Plan.md`
   * to `portal/`:
     * `machine/emu/` → `emu/` (later `emulator/i8085/`, 2026-12-08)
     * `machine/portal/{portal.cpp,portal.hpp,portal_c.cpp,portal_c.h,portal.py,test_portal.py,Makefile}` → `emulator/`
     * `machine/portal/sdl/` → `emulator/sdl/`
     * `machine/portal/probe.asm` → `debug/`
     * `machine/portal/disks/`: `NNNN.img` → `disks/images/`; `NNNN.md`,
       `leftovers/`, `convert.sh`, `write.sh`, `portal.cfg`,
       `README.md` → `disks/`; `software.md` → `software/`
     * `tools/build-asl.sh` → `tools/` (asl is then built in
       `portal/tools/asl/`; the old `tools/asl/` is deleted locally, or
       it would hide a wrong path)
   * within pc1211:
     * `reference/` → `manuals/`
     * `machine/sdl/` → `sdl/`
     * `basic/PC1500_Interpreter.md` → `docs/pc-1500/`

   `.gitignore` follows each move.
5. **Splits** (edit), each one commit:
   * `mkdisk.py`: the bootable disk (`records`, and `disk` without its
     files) becomes `portal/tools/mkboot.py`; the PC-1211, its tape
     files and their codes stay in `pc1211-portal/portal/mkdisk.py`,
     which calls it. Fingerprints: the PC-1211 disk and the fdtest disk
     unchanged.
   * `test_portal.py`: the Portal's tests (ROM, Prologue, programs booted
     through `mkboot.py`) stay; the `PC1211` and `PC1211Files` classes go
     to `pc1211-portal/portal/test_portal.py`.
   * `write.sh`: it takes an image, required; building the PC-1211 disk
     first moves to a small script in `pc1211-portal/portal/`.
     `convert.sh` writes into `images/`. Neither runs in `make check`
     (they need the Greaseweazle and hxcfe): tried by hand at the end of
     the step.
   * `math/Core.md`: the 8-byte value layout (section "Values, 8 bytes")
     is the PC-1211's memory as the C version must also lay it out, and
     `Language.md` defines cells by it: it goes to pc1211 (`math/Cells.md`);
     the rest goes to `pc1211-portal/math/Core.md`.
   * `basic/Core.md` → `pc1211-portal/basic/Core.md`, its references to
     pc1211's documents fixed.
   * `Machine.md` section 1: the host interface as an API (what is
     needed) stays; the 8085 ABI (registers, flags, ports E0H-E6H) goes
     to `pc1211-portal/machine/Host.md`.
   * `Portal.md`: sections 1-4, 6 and 7 to `portal/emulator/README.md`,
     except the hardware facts of section 2 (the ports), which go to
     `portal/docs/ports.md`; section 5 to `pc1211-portal/portal/Portal.md`.
   * `README.md`: pc1211's own; `pc1211-portal/README.md` new; the
     portal additions listed for step 3.
   * The pc1211 documents that point at 8085 or Portal files
     (`Machine.md`, `Language.md`, `Tape.md`, `check.py`'s docstring...)
     name them as the other repositories' files, not as paths here.
6. **Deletions** (edit): `archive/` and `tests/`.
7. **The boundaries, checked** (edit), the last commits of the step:
   * `tools/deps.py`, in `make check`: in code and build files (not
     prose, not FUTURE.md, PLAN.md, `.gitignore`, the root `Makefile`,
     `tools/` or the CI, which glue the parts until step 3), and in
     Markdown links, the pc1211 part never reaches `portal/` or
     `pc1211-portal/`, and `portal/` never reaches the other two. It
     had one named exception, `sdl/` running the 8085 machine binary,
     until step 2.4. It looks for paths as text, so it cannot
     see one built by `os.path.join`: hence the next check.
   * `make check-split`: each part copied alone (its tracked files only,
     `git archive`) into a temporary layout like step 3's: pc1211 alone;
     `portal/` over a copy of the portal repository; `pc1211-portal/`
     with the other two as `ext/`. Each one's own check runs there. Any
     path crossing a boundary fails, however it is written. Run at the
     end of steps 1 and 2.

## Step 2: the C version

A PC-1211 in C in `c/`, as FUTURE.md describes it. Its detailed design
is a session of its own, held when step 1 is done; this step fixes the
goal, the order and the tests.

1. **Numbers.** The 12-digit BCD arithmetic, functions and formatting.
   Tested against `math/reference.py`, with random and special operands
   as `test_core.py` does for the 8085. That calls for a numbers API, as
   for the language and the machine: the operand generation moves to the
   pc1211 part, and the 8085 test uses it too.
2. **Language.** Behind `reference.Basic`'s API, through a Python
   binding of the library: the three test lists, the programs
   (`check.py`), and a side-by-side run with the reference (random lines
   and programs, the displays and the RAM image compared, cells in the
   layout of `math/Cells.md`).
3. **Machine.** The keys, modes, editor and displays over the host
   interface's API, tested by `machine/test_machine.py` through the
   machine API; it becomes that test's default.
4. **The front end.** `sdl/` runs the C library, native and web. The
   dependency check's exception goes; the CI publishes the C version.
   Done 2026-12-08, at full speed (a frame's work at most 12 ms).
5. **Speed.** The units' costs set from the timing readings
   (machine/Oracle_Machine.md, UB09), and a plausible PC-1211 speed in
   the front end as an option. Done 2026-12-08: F2, c/test_speed.py.

When this step ends: `make check` runs every test on the Python
reference, the C version and the 8085 version; the online PC-1211 runs
the C version; the dependency check has no exceptions;
`make check-split` passes, nothing skipped.

## Step 3: copy out

Done on a quiet tree, in one sitting, and reversible until the pushes.
Every copy comes from one commit S of this repository, the last staged
tree (each copy's commit names it), with `git archive S <folder>`: never
from the working tree, never with `cp -r`, which would bring ignored
build folders and the asl sources. Copies first, deletions last: nothing
is deleted here before both copies exist. Order: portal, the
pc1211-portal files, pc1211's cleanup, then pc1211-portal's wiring,
which pins the other two.

1. **portal.** Its `.gitignore` first: it ignores `*.img`, which would
   silently leave out the disk images; it gains `__pycache__/`,
   `*.dylib`, `*.so`, `build/`, `emulator/i8085/asl/` and the Greaseweazle
   `venv/`. Then `portal/` is copied in, one commit naming S:
   * one file merged by hand: `disks/README.md` (the existing dump
     table and the disk index); `docs/hardware.md` gains a link to
     `ports.md`;
   * `software/` goes into `disks/` (portal/IMPORT.md): its README and
     `software.md` merged as `disks/software.md`, `system/` dropped
     (copies of disk files), `slash/` and `status/` to
     `disks/extracted/`;
   * the emulator takes the ROM from its repository's `roms/`;
   * `pc1211.img` and `pc1211.txt` committed as a built-in disk and
     sheet (built by pc1211-portal from S);
   * a `make check` (the 8085 emulator, the Portal emulator, Prologue's
     boot, the links) and a workflow publishing the online Portal; its
     README's link goes to its own page.

   `git status --ignored` shows nothing left out.
2. **pc1211-portal, its files.** A new repository (the user creates it
   on GitHub; locally `git init`); `pc1211-portal/` copied in from S,
   one commit naming S.
3. **pc1211.** Only now: `portal/` and `pc1211-portal/` deleted; the
   root `Makefile`'s glue and the staged rules of the dependency check
   go; the workflow publishes the PC-1211 only, and `/pc1211/portal/`
   becomes a page redirecting to `fstark.github.io/portal/`, where the
   PC-1211 page's link (sdl/web/shell.html) then goes. README links
   updated. FUTURE.md and PLAN.md deleted, their work done.
4. **pc1211-portal, its wiring.** Submodules `ext/pc1211` and
   `ext/portal`, added from the local repositories at the commits of
   3.1 and 3.3 (not pushed yet), then `git submodule set-url` to their
   https addresses (portal's remote is SSH, which anonymous clones
   cannot use). Its `paths.py` and variables point into `ext/`; asl is
   built in `ext/portal/emulator/i8085/asl/`. Its own `make check`: the
   8085 tests against the reference, the PC-1211 disk, whose
   fingerprint must match, the disk booted on the Portal emulator.
5. **Checks**, before any push: `make check` and `make check-web` in all
   three; `links.py` in each; the built-in PC-1211 disk in portal
   matches the fingerprint.
6. **Pushes**, in order:
   1. the user sets the portal repository's Pages to deploy from GitHub
      Actions; push portal; open the online Portal, boot the PC-1211;
   2. push pc1211 (its redirect needs the Portal page working); open
      the online PC-1211 and the redirect;
   3. push pc1211-portal (created on GitHub at 3.2); clone it
      fresh with `--recursive` and run `make check` there.

**By hand**: the steps of 3.6 for the user; recreating the Greaseweazle
`venv/` in the portal repository; trying `write.sh` and `convert.sh`
at the end of step 1 and after step 3.
