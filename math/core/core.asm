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

; ---------------------------------------------------------------- scratch
; CORE_RAM: 16 bytes of RAM within one page, set by the including file.

T_MAN           equ     CORE_RAM        ; 6 bytes: a mantissa
XP              equ     CORE_RAM + 8    ; pointer to X
YP              equ     CORE_RAM + 10   ; pointer to Y
YSGN            equ     CORE_RAM + 12   ; Y's sign as used (negated by FSUB)

; ---------------------------------------------------------------- mantissa helpers
; All take HL -> the most significant of 6 bytes (12 digits) and keep HL.

; Shift right A digits (1..11), truncating; zeros come in at the top.
; Uses A, B, C, D, E.
shr_digits:
        push    h
        ora     a
        rar                             ; A = bytes, CY = odd digit
        push    psw
        ora     a
        jz      shrd_nib
        mov     b,a
        mov     a,l
        adi     5
        mov     l,a                     ; HL -> last byte (destination)
        sub     b
        mov     e,a
        mov     d,h                     ; DE -> source, B bytes higher
        mvi     a,6
        sub     b
        mov     c,a
shrd1:  ldax    d
        mov     m,a
        dcr     l
        dcr     e
        dcr     c
        jnz     shrd1
        mov     c,b
shrd2:  mvi     m,0
        dcr     l
        dcr     c
        jnz     shrd2
shrd_nib:
        pop     psw
        pop     h
        rnc
        mvi     b,0
        ; fall through

; Shift right one digit; B (00h or 10h) is the digit shifted in at the
; top, as a high nibble. Uses A, B, C, D.
nib_shr:
        push    h
        mvi     c,6
nibr1:  mov     a,m
        rrc
        rrc
        rrc
        rrc                             ; nibbles swapped
        mov     d,a
        ani     0Fh                     ; old high digit, now low
        ora     b
        mov     m,a
        mov     a,d
        ani     0F0h                    ; old low digit, now high: next byte's top
        mov     b,a
        inr     l
        dcr     c
        jnz     nibr1
        pop     h
        ret

; Shift left A digits (1..11); zeros come in at the bottom.
; Uses A, B, C, D, E.
shl_digits:
        push    h
        ora     a
        rar
        push    psw
        ora     a
        jz      shld_nib
        mov     b,a
        mov     a,l
        add     b
        mov     e,a
        mov     d,h                     ; DE -> source, B bytes lower
        mvi     a,6
        sub     b
        mov     c,a
shld1:  ldax    d
        mov     m,a
        inr     l
        inr     e
        dcr     c
        jnz     shld1
        mov     c,b
shld2:  mvi     m,0
        inr     l
        dcr     c
        jnz     shld2
shld_nib:
        pop     psw
        pop     h
        rnc
        ; fall through

; Shift left one digit, 0 in at the bottom. Uses A, B, C, D.
nib_shl:
        push    h
        mov     a,l
        adi     5
        mov     l,a
        mvi     b,0
        mvi     c,6
nibl1:  mov     a,m
        rrc
        rrc
        rrc
        rrc
        mov     d,a
        ani     0F0h                    ; old low digit, now high
        ora     b
        mov     m,a
        mov     a,d
        ani     0Fh                     ; old high digit: next byte's bottom
        mov     b,a
        dcr     l
        dcr     c
        jnz     nibl1
        pop     h
        ret

; (HL) = (HL) + (DE) + CY, 6 bytes BCD; CY out. Keeps HL, DE. Uses A, C.
bcd_add6:
        push    h
        push    d
        push    psw
        mov     a,l
        adi     5
        mov     l,a
        mov     a,e
        adi     5
        mov     e,a
        pop     psw
        mvi     c,6
bcda1:  ldax    d
        adc     m
        daa
        mov     m,a
        dcr     l
        dcr     e
        dcr     c                       ; DCR keeps CY
        jnz     bcda1
        pop     d
        pop     h
        ret

; (HL) = 999999999999 - (HL), digit by digit, no borrow. Keeps HL. Uses A, C.
comp9:
        push    h
        mvi     c,6
comp1:  mvi     a,99h
        sub     m
        mov     m,a
        inr     l
        dcr     c
        jnz     comp1
        pop     h
        ret

; (HL) = (HL) + 1, 6 bytes BCD. Keeps HL. Uses A, C.
bcd_inc6:
        push    h
        mov     a,l
        adi     5
        mov     l,a
        mvi     c,6
        stc
binc1:  mov     a,m
        aci     0
        daa
        mov     m,a
        dcr     l
        dcr     c
        jnz     binc1
        pop     h
        ret

; ---------------------------------------------------------------- add, subtract
; X = X + Y and X = X - Y (Numbers.md section 5, reference.add). The
; operand with the smaller exponent is shifted right, truncating. The
; PC-1211 alignment bug: when Y is the one shifted, eY < 0 <= eX and the
; first digit shifted out is 8 or 9, the last kept digit becomes 0.
; Error 1 if the sum reaches exponent 100 (X is then undefined); a result
; below 1E-99 is 0.

FSUB:
        ldax    d
        xri     SIGN_NEG
        jmp     fadd0
FADD:
        ldax    d
fadd0:  sta     YSGN
        shld    XP
        xchg
        shld    YP                      ; HL -> Y
        inr     l
        inr     l
        mov     a,m
        ora     a
        rz                              ; Y = 0: X unchanged, CY clear
        lxi     d,T_MAN                 ; T = Y's mantissa
        mvi     c,6
fadd1:  mov     a,m
        stax    d
        inr     l
        inr     e
        dcr     c
        jnz     fadd1
        lhld    XP
        inr     l
        mov     b,m                     ; B = X exponent
        inr     l
        mov     a,m
        ora     a
        jz      fadd_y                  ; X = 0: the result is Y
        lhld    YP
        inr     l
        mov     c,m                     ; C = Y exponent
        mov     a,b
        sub     c
        jz      fadd_comb               ; same exponent: no shift
        jc      fadd_xs
        ; X has the larger exponent: shift T right A digits.
        cpi     12
        rnc                             ; Y vanishes: X unchanged, CY clear
        mov     d,a                     ; D = shift
        mvi     e,0                     ; E = alignment bug
        mov     a,c
        cpi     EXP_BIAS
        jnc     fadd2                   ; eY >= 0
        mov     a,b
        cpi     EXP_BIAS
        jc      fadd2                   ; eX < 0
        lda     T_MAN + 5
        ani     0Fh
        cpi     8
        jc      fadd2                   ; first digit out below 8
        inr     e
fadd2:  push    d
        mov     a,d
        lxi     h,T_MAN
        call    shr_digits
        pop     d
        mov     a,e
        ora     a
        jz      fadd_comb
        lda     T_MAN + 5
        ani     0F0h                    ; last kept digit = 0
        sta     T_MAN + 5
        jmp     fadd_comb
fadd_xs:
        ; Y has the larger exponent: shift X right, X takes Y's exponent.
        cma
        inr     a                       ; A = eY - eX
        cpi     12
        jnc     fadd_y                  ; X vanishes: the result is Y
        lhld    XP
        inr     l
        mov     m,c
        inr     l
        call    shr_digits
fadd_comb:
        lhld    XP
        lda     YSGN
        xra     m
        mov     b,a                     ; bit 7: signs differ
        inr     l
        inr     l                       ; HL -> X mantissa
        lxi     d,T_MAN
        mov     a,b
        ani     SIGN_NEG                ; CY clear
        jnz     fadd_diff
        call    bcd_add6
        rnc
        ; Carry out of 12 digits: shift right, 1 on top, exponent + 1.
        mvi     b,10h
        call    nib_shr
        dcr     l                       ; X exponent
        mov     a,m
        cpi     EXP_BIAS + 99
        jz      fadd_ovf
        inr     m
        ora     a
        ret
fadd_ovf:
        mvi     a,ERR_OVERFLOW
        stc
        ret

fadd_diff:
        ; X + (999999999999 - T) + 1: carry out when |X| >= |T|.
        xchg
        call    comp9                   ; on T
        xchg
        stc
        call    bcd_add6
        jc      fadd_norm               ; sign stays X's
        call    comp9                   ; |T| - |X| = ten's complement
        call    bcd_inc6
        lhld    XP
        lda     YSGN
        mov     m,a                     ; sign is Y's
fadd_norm:
        ; Shift left over the leading zeros, exponent down; 0 if nothing
        ; is left or the exponent falls below -99.
        lhld    XP
        inr     l
        inr     l
        mvi     b,0                     ; B = leading zero digits
        mvi     c,6
fnrm1:  mov     a,m
        ora     a
        jnz     fnrm2
        inr     b
        inr     b
        inr     l
        dcr     c
        jnz     fnrm1
        jmp     fadd_zero
fnrm2:  ani     0F0h
        jnz     fnrm3
        inr     b
fnrm3:  mov     a,b
        ora     a
        rz                              ; already normalised, CY clear
        lhld    XP
        inr     l
        mov     a,m
        sub     b
        cpi     EXP_BIAS - 99
        jc      fadd_zero
        mov     m,a
        inr     l
        mov     a,b
        call    shl_digits
        ora     a
        ret
fadd_zero:
        lhld    XP
        xra     a                       ; CY clear
        mvi     c,V_SIZE
fzero1: mov     m,a
        inr     l
        dcr     c
        jnz     fzero1
        ret

fadd_y:
        ; The result is Y, with the sign it has in this operation.
        lhld    YP
        xchg
        lhld    XP
        call    FMOV
        lhld    XP
        lda     YSGN
        mov     m,a
        ora     a                       ; CY clear
        ret
