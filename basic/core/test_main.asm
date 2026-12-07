; Test image for the basic layer: the numeric core and basic at 1000H,
; the hooks as I/O ports that basic/test_basic.py answers.

        cpu     8085undoc
CORE_RAM        equ     0E000h          ; the core's scratch, one page
BAS_RAM         equ     0A000h          ; basic's scratch, 1024 bytes
IMG             equ     0C000h          ; the PC-1211 RAM image, 1792 bytes
        org     1000h
        include "core.asm"
        include "basic.asm"

DISP:   out     0F0h                    ; HL = 24 codes, A = kind
        ora     a                       ; go on
        ret
GETLN:  in      0F1h                    ; TEXT filled; A = 0, 1 or 2
        ret
BRKCHK: in      0F2h                    ; bit 0: stop the run
        rrc
        ret
BEEPN:  ret                             ; the sound is the machine's
TAPE:   out     0F3h                    ; A operation, DE name, HL memory
        in      0F3h                    ; 0 done, else the error code
        ora     a
        rz
        stc
        ret
