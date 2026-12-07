# The PC-1211 in C (Design.md).
#
#   make            libpc1211, the shared library the Python binding loads
#   make check      the freestanding check: built for a Cortex-M0, the
#                   library needs nothing but the compiler's arithmetic
#                   helpers and memcpy, memmove, memset, memcmp
CC ?= cc
CFLAGS ?= -std=c99 -O2 -Wall -Wextra -Wpedantic
SRC = number.c
HDR = number.h

ifeq ($(shell uname -s),Darwin)
LIB = libpc1211.dylib
SHARED = -dynamiclib
else
LIB = libpc1211.so
SHARED = -shared -fPIC
endif

# Cortex-M0: no 64-bit multiply, no divide, no 64-bit variable shift in
# hardware, so the compiler calls its runtime for them (libgcc,
# compiler-rt), which every microcontroller toolchain ships; libc is not
# allowed. The objects go to build-m0/, overwritten each time.
M0 = clang --target=thumbv6m-none-eabi -std=c99 -ffreestanding -O2 -Wall -Wextra
M0_OBJ = $(SRC:%.c=build-m0/%.o)
ALLOWED = __aeabi_lmul __aeabi_uldivmod __aeabi_ldivmod __aeabi_uidivmod \
          __aeabi_uidiv __aeabi_idiv __aeabi_idivmod __aeabi_llsl \
          __aeabi_llsr __aeabi_lasr memcpy memmove memset memcmp

$(LIB): $(SRC) $(HDR)
	$(CC) $(CFLAGS) -fPIC $(SHARED) -o $@ $(SRC)

build-m0/%.o: %.c $(HDR)
	@mkdir -p build-m0
	$(M0) -c $< -o $@

check: $(M0_OBJ)
	@bad=$$(nm -u $(M0_OBJ) | awk 'NF {print $$NF}' | grep -v ':$$' | sort -u | \
	        grep -vxF $(ALLOWED:%=-e %)); \
	if [ -n "$$bad" ]; then echo "not freestanding, needs: $$bad"; exit 1; fi; \
	echo "freestanding: $(SRC) for a Cortex-M0 needs only the compiler's helpers"

.PHONY: check
