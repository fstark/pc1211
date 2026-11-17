; The 8085 numeric core (math/Core.md). A library: no ORG here; the
; including file places it.
;
; Every value is 8 bytes (number.inc); the routines here assume a number.
; Convention: HL -> destination, DE -> source (read only).
; Return CY clear on success, CY set with A = error code on error.
; No value crosses a 256-byte boundary, so pointers step with INR/DCR
; on L and E.

        include "number.inc"

; X = Y. Any value, number or not: also a load or a store without rounding.
FMOV:
        mvi     c,V_SIZE
fmov1:  ldax    d
        mov     m,a
        inr     e
        inr     l
        dcr     c
        jnz     fmov1
        ora     a                       ; CY clear
        ret

; X = -X. Zero stays unsigned.
FNEG:
        push    h
        mvi     a,V_MAN
        add     l
        mov     l,a
        mov     a,m                     ; first mantissa byte
        pop     h
        ora     a                       ; zero? CY clear
        rz
        mov     a,m                     ; V_TYPE
        xri     SIGN_NEG
        mov     m,a
        ora     a
        ret

; X = |X|.
FABS:
        mov     a,m                     ; V_TYPE
        ani     TYPE_MASK               ; ANI clears CY
        mov     m,a
        ret

; CY set if rounding the number at HL to 10 digits would carry its
; exponent to 100: exponent 99, digits 1-10 all 9, digit 11 at least 5.
; Keeps HL and DE.
round_ovf:
        push    h
        inr     l                       ; V_EXP
        mov     a,m
        cpi     EXP_BIAS + 99
        jnz     rovf_no
        mvi     c,5
rovf1:  inr     l
        mov     a,m
        cpi     99h
        jnz     rovf_no
        dcr     c
        jnz     rovf1
        inr     l                       ; digits 11 and 12
        mov     a,m
        cpi     50h                     ; CY = digit 11 below 5
        cmc                             ; CY = overflow
        pop     h
        ret
rovf_no:
        pop     h
        ora     a                       ; CY clear
        ret

; X = X rounded to 10 digits, half away from zero (Numbers.md sections 2
; and 7): what a memory holds and what the display shows. Digits 11 and
; 12 become 0. Error 1 if the rounding carries the exponent to 100; X is
; then unchanged.
FROUND:
        call    round_ovf
        jc      fround_err
        mvi     a,V_MAN + 5
        add     l
        mov     l,a                     ; digits 11 and 12
        mov     a,m
        mvi     m,0
        cpi     50h                     ; CY = digit 11 below 5
        cmc                             ; CY = round up
        mvi     c,5
fround1:
        dcr     l
        mov     a,m
        aci     0
        daa
        mov     m,a
        dcr     c                       ; DCR keeps CY
        jnz     fround1
        rnc                             ; no carry out of the 10 digits
        ; 9999999999 rounded up: mantissa 1000000000, exponent + 1, which
        ; round_ovf has checked stays below 100. HL is on V_MAN.
        mvi     m,10h
        dcr     l                       ; V_EXP
        inr     m
        ora     a
        ret
fround_err:
        mvi     a,ERR_OVERFLOW
        stc
        ret

; Store into a memory: X = Y rounded to 10 digits. On error 1 the memory
; keeps its old value (MA99).
FST:
        xchg
        call    round_ovf               ; on the source
        xchg
        jc      fround_err
        push    h
        call    FMOV
        pop     h
        jmp     FROUND
