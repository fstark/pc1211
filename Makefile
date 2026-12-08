# The checks of the repository.
#
#   make check         every test, the links, the front end's native build:
#                      run after every commit
#   make check-tests   the same without the native build (the CI runs it)
#   make check-web     the front end's web build (Emscripten, from $EMSDK
#                      or ~/emsdk), as the CI publishes it
#
# The tests run on the Python reference and on the C version (c/). The
# 8085 version's are pc1211-portal's (github.com/fstark/pc1211-portal),
# which runs them against this repository.

PY ?= python3
EMSDK ?= $(HOME)/emsdk

.PHONY: check check-tests check-native check-web

check: check-tests check-native

check-tests:
	$(PY) basic/reference.py --strict
	$(PY) basic/programs/check.py
	$(MAKE) -C c check
	$(PY) math/test_numbers.py
	$(PY) c/test_speed.py
	PC1211_IMPL=c $(PY) basic/side_by_side.py --strict
	PC1211_IMPL=c $(PY) basic/programs/check.py
	$(PY) machine/test_machine.py
	$(PY) machine/test_tape.py
	PC1211_IMPL=c $(PY) machine/test_tape.py Tape.test_load_and_run
	$(PY) tools/links.py

check-native:
	cd sdl && cmake --preset native >/dev/null && cmake --build --preset native

check-web:
	. $(EMSDK)/emsdk_env.sh >/dev/null 2>&1 && cd sdl && \
	    cmake --preset web >/dev/null && cmake --build --preset web
