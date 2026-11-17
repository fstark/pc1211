; Test image for the numeric core: the library at 1000H, nothing else.
; math/test_core.py loads it in the emulator and calls routines by name.

        cpu     8085undoc
        org     1000h
        include "core.asm"
