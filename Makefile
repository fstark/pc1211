# The checks of the whole repository (PLAN.md, step 0).
#
#   make check         every test, the fingerprints, the links, the native
#                      builds of both front ends: run after every commit
#   make check-tests   the same without the native builds (the CI runs it)
#   make check-web     the web builds of both front ends (Emscripten, from
#                      $EMSDK or ~/emsdk): slower, at the end of each step
#
# Each stops at the first failure. The Portal's boot ROM is required (from
# ../portal, or PORTAL_ROM): without it the Portal tests would be skipped
# and the check would pass having tested nothing.

PY ?= python3
EMSDK ?= $(HOME)/emsdk
ASL = portal/tools/asl/bin/asl
export PORTAL_REQUIRE_ROM = 1
# The front end's ROM, when PORTAL_ROM names it (its CMake default is ../portal).
ROM_FLAG = $(if $(PORTAL_ROM),-DPORTAL_ROM=$(PORTAL_ROM))

.PHONY: check check-tests check-native check-web asl

check: check-tests check-native

check-tests: asl
	$(MAKE) -C portal/emu test
	$(PY) pc1211-portal/math/test_core.py
	$(PY) basic/reference.py --strict
	$(PY) pc1211-portal/basic/test_basic.py --strict
	$(PY) basic/programs/check.py
	$(PY) machine/test_machine.py
	$(PY) machine/test_tape.py
	$(MAKE) -C portal/emulator test
	$(PY) tools/fingerprint.py
	$(PY) tools/links.py

check-native: asl
	cd sdl && cmake --preset native >/dev/null && cmake --build --preset native
	cd portal/emulator/sdl && cmake --preset native $(ROM_FLAG) >/dev/null && cmake --build --preset native

check-web: asl
	. $(EMSDK)/emsdk_env.sh >/dev/null 2>&1 && cd sdl && \
	    cmake --preset web >/dev/null && cmake --build --preset web
	. $(EMSDK)/emsdk_env.sh >/dev/null 2>&1 && cd portal/emulator/sdl && \
	    cmake --preset web $(ROM_FLAG) >/dev/null && cmake --build --preset web

asl:
	@test -x $(ASL) || portal/tools/build-asl.sh
