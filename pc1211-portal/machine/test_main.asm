; Test image for the machine layer: core, basic and machine at 1000H, the
; hardware layer as I/O ports that machine/test_machine.py answers.

        cpu     8085undoc
CORE_RAM        equ     0E000h          ; the core's scratch, one page
BAS_RAM         equ     0A000h          ; basic's scratch, 1024 bytes
MRAM            equ     0B000h          ; the machine's scratch, 1024 bytes
IMG             equ     0C000h          ; the PC-1211 RAM image, 1792 bytes
TBUF            equ     9800h           ; a file loaded, 2048 bytes
        org     1000h
        include "core.asm"
        include "basic.asm"
        include "machine.asm"

HKEY:   in      0E0h                    ; A = a key or 0
        ret
HSHOW:  out     0E2h                    ; HL cells, D annunciators, E, C
        ret
HTIME:  in      0E3h                    ; HL = milliseconds
        mov     l,a
        in      0E4h
        mov     h,a
        ret
HBEEP:  out     0E5h
        ret
HHELD:  in      0E1h                    ; bit 0: the key is held
        rrc
        ret
HLOAD:  mvi     a,1                     ; the files, kept by the tests:
        jmp     hfile                   ; HL header, DE data, BC length
HSAVE:  mvi     a,2
        jmp     hfile
HDEL:   mvi     a,3
hfile:  out     0E6h
        in      0E6h                    ; 0 done (BC set for HLOAD), else
        ora     a                       ; the error
        rz
        stc
        ret
ENTRY:  lxi     sp,0F000h
        jmp     MSTART
