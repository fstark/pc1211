# The checks of the whole repository (PLAN.md, step 0).
#
#   make check         every test, the fingerprints, the links, the native
#                      builds of both front ends: run after every commit
#   make check-tests   the same without the native builds (the CI runs it)
#   make check-web     the web builds of both front ends (Emscripten, from
#                      $EMSDK or ~/emsdk): slower, at the end of each step
#   make check-split   each staged part alone, in a temporary layout like
#                      PLAN.md's step 3: at the end of each step
#
# Each stops at the first failure. The Portal's boot ROM is required (from
# ../portal, or PORTAL_ROM): without it the Portal tests would be skipped
# and the check would pass having tested nothing.

PY ?= python3
EMSDK ?= $(HOME)/emsdk
ASL = portal/emulator/i8085/asl/bin/asl
export PORTAL_REQUIRE_ROM = 1
# The front end's ROM, when PORTAL_ROM names it (its CMake default is ../portal).
ROM_FLAG = $(if $(PORTAL_ROM),-DPORTAL_ROM=$(PORTAL_ROM))

PORTAL_SDL = portal/emulator/sdl
# The 8085 version, for the pc1211 tests that take an implementation.
IMPL8085 = pc1211-portal/impl8085.py

.PHONY: check check-tests check-native check-web check-split asl portal-assets

check: check-tests check-native

check-tests: asl portal-assets
	$(MAKE) -C portal/emulator/i8085 test
	$(PY) pc1211-portal/math/test_core.py
	$(PY) basic/reference.py --strict
	$(MAKE) -C c check
	$(PY) math/test_numbers.py
	$(PY) c/test_speed.py
	PC1211_IMPL=c $(PY) basic/side_by_side.py --strict
	PC1211_IMPL=c $(PY) basic/programs/check.py
	PC1211_IMPL=c $(PY) machine/test_tape.py Tape.test_load_and_run
	$(PY) pc1211-portal/basic/test_basic.py --strict
	$(PY) basic/programs/check.py
	$(PY) machine/test_machine.py
	PC1211_IMPL=$(IMPL8085) $(PY) machine/test_machine.py
	$(PY) pc1211-portal/machine/c_side_by_side.py 200
	$(PY) machine/test_tape.py
	PC1211_IMPL=$(IMPL8085) $(PY) machine/test_tape.py Tape.test_load_and_run
	$(MAKE) -C portal/emulator test
	$(PY) pc1211-portal/portal/test_portal.py
	$(PY) tools/fingerprint.py
	$(PY) tools/links.py
	$(PY) tools/deps.py

check-native: asl portal-assets
	cd sdl && cmake --preset native >/dev/null && cmake --build --preset native
	cd portal/emulator/sdl && cmake --preset native $(ROM_FLAG) >/dev/null && cmake --build --preset native

check-web: asl portal-assets
	. $(EMSDK)/emsdk_env.sh >/dev/null 2>&1 && cd sdl && \
	    cmake --preset web >/dev/null && cmake --build --preset web
	. $(EMSDK)/emsdk_env.sh >/dev/null 2>&1 && cd portal/emulator/sdl && \
	    cmake --preset web $(ROM_FLAG) >/dev/null && cmake --build --preset web

# Each staged part alone, as step 3 sets them apart: slower, at the end of
# each step (PLAN.md, step 1.7).
check-split: check-native
	$(PY) tools/check_split.py

asl:
	@test -x $(ASL) || portal/emulator/i8085/build-asl.sh

# The PC-1211's disk, which pc1211-portal makes, and its cheat sheet, put
# where the Portal front end reads its built-in disks and sheets (until
# step 3 commits copies there). Rewritten only when they change, so the
# front end is not rebuilt for nothing.
portal-assets: asl
	@mkdir -p $(PORTAL_SDL)/disks
	@$(PY) pc1211-portal/portal/mkdisk.py $(PORTAL_SDL)/disks/pc1211.img.new >/dev/null
	@cmp -s $(PORTAL_SDL)/disks/pc1211.img.new $(PORTAL_SDL)/disks/pc1211.img && \
	    rm $(PORTAL_SDL)/disks/pc1211.img.new || \
	    mv $(PORTAL_SDL)/disks/pc1211.img.new $(PORTAL_SDL)/disks/pc1211.img
	@cmp -s pc1211-portal/portal/pc1211.txt $(PORTAL_SDL)/sheets/pc1211.txt || \
	    cp pc1211-portal/portal/pc1211.txt $(PORTAL_SDL)/sheets/pc1211.txt
