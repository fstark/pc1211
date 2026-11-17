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
; CORE_RAM: 80 bytes of RAM within one page, set by the including file.

T_MAN           equ     CORE_RAM        ; 6 bytes: a mantissa (add)
XP              equ     CORE_RAM + 8    ; pointer to X
YP              equ     CORE_RAM + 10   ; pointer to Y
YSGN            equ     CORE_RAM + 12   ; Y's sign as used (negated by FSUB)
CNT             equ     CORE_RAM + 13   ; loop counter (multiply, divide)
FIRST           equ     CORE_RAM + 14   ; divide: no digit produced yet
ADJ             equ     CORE_RAM + 15   ; divide: exponent adjustment
YPTR            equ     CORE_RAM + 16   ; multiply: pointer into Y's mantissa
S1              equ     CORE_RAM + 24   ; 7 bytes: X (multiply), remainder (divide)
S2              equ     CORE_RAM + 32   ; 7 bytes: 10 X (multiply), -Y (divide)
S3              equ     CORE_RAM + 40   ; 7 bytes: Y (divide)
ACC             equ     CORE_RAM + 48   ; 13 bytes: product; quotient (divide)
DV              equ     CORE_RAM + 64   ; 8 bytes: the value being displayed
UFLG            equ     CORE_RAM + 72   ; USING: bit 0 point, bit 1 floating
UIP             equ     CORE_RAM + 73   ; USING: # before the point
UND             equ     CORE_RAM + 74   ; USING: # after the point
UEXP            equ     CORE_RAM + 75   ; USING: exponent, signed

; ---------------------------------------------------------------- mantissa helpers
; All take HL -> the most significant byte and keep HL. Without a count
; in C they work on 6 bytes (12 digits).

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
        mvi     c,6
        ; fall through

; Shift C bytes left one digit, 0 in at the bottom. Uses A, B, C, D.
nib_shln:
        push    h
        mov     a,c
        dcr     a
        add     l
        mov     l,a
        mvi     b,0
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

; (HL) = (HL) + (DE) + CY, 6 bytes BCD (C bytes for bcd_addn); CY out.
; Keeps HL, DE, B. Uses A, C.
bcd_add6:
        mvi     c,6
bcd_addn:
        push    h
        push    d
        push    psw
        dcr     c
        mov     a,l
        add     c
        mov     l,a
        mov     a,e
        add     c
        mov     e,a
        inr     c
        pop     psw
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

; (HL) = 999999999999 - (HL), digit by digit, no borrow; 6 bytes (C for
; comp9n). Keeps HL. Uses A, C.
comp9:
        mvi     c,6
comp9n:
        push    h
comp1:  mvi     a,99h
        sub     m
        mov     m,a
        inr     l
        dcr     c
        jnz     comp1
        pop     h
        ret

; (HL) = (HL) + 1, 6 bytes BCD (C for bcd_incn). Keeps HL. Uses A, C.
bcd_inc6:
        mvi     c,6
bcd_incn:
        push    h
        mov     a,c
        dcr     a
        add     l
        mov     l,a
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

; ---------------------------------------------------------------- multiply, divide

; Write the result of a multiply or divide into X. HL = biased exponent
; as a 16-bit signed number, B = sign, DE -> 6 bytes of mantissa
; (normalised). Exponent 100 or more: error 1. -100 or less: 0.
fmd_finish:
        mov     a,h
        ora     a
        jnz     fmdf_hi
        mov     a,l
        cpi     EXP_BIAS + 100
        jnc     fadd_ovf
        cpi     EXP_BIAS - 99
        jc      fadd_zero
        mov     c,a
        lhld    XP
        mov     m,b
        inr     l
        mov     m,c
        inr     l
        mvi     c,6
fmdf1:  ldax    d
        mov     m,a
        inr     l
        inr     e
        dcr     c
        jnz     fmdf1
        ora     a                       ; CY clear
        ret
fmdf_hi:
        jm      fadd_zero               ; far below -99
        jmp     fadd_ovf

; Sign of X * Y or X / Y into B. Uses A, H, L.
fmd_sign:
        lhld    YP
        mov     b,m
        lhld    XP
        mov     a,m
        xra     b
        ani     SIGN_NEG
        mov     b,a
        ret

; (DE) = 00h followed by the 6 mantissa bytes at HL. Uses A, C.
copy_man7:
        xra     a
        stax    d
        inr     e
        mvi     c,6
cpm1:   mov     a,m
        stax    d
        inr     l
        inr     e
        dcr     c
        jnz     cpm1
        ret

; Clear C bytes at HL. Uses A, C.
clear_n:
        xra     a
clr1:   mov     m,a
        inr     l
        dcr     c
        jnz     clr1
        ret

; X = X * Y: the exact product truncated to 12 digits (Numbers.md
; section 4, reference.mul). Error 1 at exponent 100; below 1E-99, 0.
;
; The 24-digit product is built in ACC from Y's last byte to its first:
; for each byte, add X (S1) as many times as its low digit and 10 X (S2)
; as many times as its high digit into ACC's top 7 bytes, then shift ACC
; right one byte. No digit shifts in the loop.
FMUL:
        shld    XP
        xchg
        shld    YP
        inr     l
        inr     l
        mov     a,m
        ora     a
        jz      fadd_zero               ; Y = 0
        lhld    XP
        inr     l
        inr     l
        mov     a,m
        ora     a
        jz      fadd_zero               ; X = 0
        lxi     d,S1
        call    copy_man7               ; S1 = X
        lxi     h,S1
        lxi     d,S2
        mvi     c,7
fmul1:  mov     a,m
        stax    d
        inr     l
        inr     e
        dcr     c
        jnz     fmul1
        lxi     h,S2
        mvi     c,7
        call    nib_shln                ; S2 = 10 X
        lxi     h,ACC
        mvi     c,13
        call    clear_n
        lhld    YP
        mov     a,l
        adi     V_MAN + 5
        mov     l,a
        shld    YPTR                    ; Y's last mantissa byte
        mvi     a,6
        sta     CNT
fmul_byte:
        lhld    YPTR
        mov     a,m
        push    psw
        ani     0Fh
        mov     b,a
        lxi     d,S1
        call    acc_add_times
        pop     psw
        rrc
        rrc
        rrc
        rrc
        ani     0Fh
        mov     b,a
        lxi     d,S2
        call    acc_add_times
        lxi     h,ACC + 12              ; ACC right one byte
        lxi     d,ACC + 11
        mvi     c,12
fmul2:  ldax    d
        mov     m,a
        dcr     l
        dcr     e
        dcr     c
        jnz     fmul2
        mvi     m,0
        lhld    YPTR
        dcr     l
        shld    YPTR
        lda     CNT
        dcr     a
        sta     CNT
        jnz     fmul_byte
        ; The product is in ACC+1 .. ACC+12, 24 digits. If its first digit
        ; is 0, shift up one digit; otherwise the exponent gains 1.
        mvi     b,1
        lda     ACC + 1
        ani     0F0h
        jnz     fmul3
        lxi     h,ACC + 1
        mvi     c,7
        call    nib_shln
        mvi     b,0
fmul3:  ; exponent: eX + eY + B, biased: bX + bY - 128 + B
        lhld    XP
        inr     l
        mov     e,m
        mvi     d,0
        lhld    YP
        inr     l
        mov     l,m
        mvi     h,0
        dad     d
        mov     e,b
        dad     d                       ; + B (D is 0)
        lxi     d,-EXP_BIAS
        dad     d
        push    h
        call    fmd_sign
        pop     h
        lxi     d,ACC + 1
        jmp     fmd_finish

; ACC (top 7 bytes) += (DE), 7 bytes, B times. Keeps DE. Uses A, B, C, H, L.
acc_add_times:
        mov     a,b
        ora     a
        rz
        lxi     h,ACC
aat1:   mvi     c,7
        xra     a                       ; CY clear
        call    bcd_addn
        dcr     b
        jnz     aat1
        ret

; X = X / Y: the exact quotient truncated to 12 digits (Numbers.md
; section 4, reference.div). Divide by 0 is error 1; error 1 at exponent
; 100; below 1E-99, 0.
;
; Restoring division, one digit at a time: subtract Y from the remainder
; (add its ten's complement) until it goes negative, add Y back, shift
; the remainder left one digit. If the first digit is 0 (|X| < |Y|) it is
; dropped and the exponent loses 1: the 12 digits kept are then those of
; floor(X * 10^12 / Y) either way.
FDIV:
        shld    XP
        xchg
        shld    YP
        inr     l
        inr     l
        mov     a,m
        ora     a
        jz      fadd_ovf                ; Y = 0: error 1
        lhld    XP
        inr     l
        inr     l
        mov     a,m
        ora     a
        jz      fadd_zero               ; X = 0
        lxi     d,S1
        call    copy_man7               ; S1 = remainder = X
        lhld    YP
        inr     l
        inr     l
        lxi     d,S3
        call    copy_man7               ; S3 = Y
        lxi     h,S3
        lxi     d,S2
        mvi     c,7
fdiv1:  mov     a,m
        stax    d
        inr     l
        inr     e
        dcr     c
        jnz     fdiv1
        lxi     h,S2
        mvi     c,7
        call    comp9n
        mvi     c,7
        call    bcd_incn                ; S2 = 10^14 - Y
        lxi     h,ACC
        mvi     c,6
        call    clear_n                 ; quotient
        mvi     a,12
        sta     CNT
        mvi     a,1
        sta     FIRST
        sta     ADJ
fdiv_digit:
        mvi     b,0
        lxi     h,S1
fdiv2:  lxi     d,S2
        mvi     c,7
        xra     a
        call    bcd_addn                ; remainder - Y
        jnc     fdiv3                   ; went negative
        inr     b
        jmp     fdiv2
fdiv3:  lxi     d,S3
        mvi     c,7
        xra     a
        call    bcd_addn                ; add Y back; the carry is the borrow's
        lda     FIRST
        ora     a
        jz      fdiv4
        xra     a
        sta     FIRST
        ora     b
        jnz     fdiv4
        sta     ADJ                     ; first digit 0: dropped
        jmp     fdiv5
fdiv4:  push    b
        lxi     h,ACC
        mvi     c,6
        call    nib_shln
        pop     b
        lda     ACC + 5
        ora     b
        sta     ACC + 5
        lda     CNT
        dcr     a
        sta     CNT
        jz      fdiv6
fdiv5:  lxi     h,S1
        mvi     c,7
        call    nib_shln                ; remainder * 10
        jmp     fdiv_digit
fdiv6:  ; exponent: eX - eY - 1 + ADJ, biased: bX - bY + 127 + ADJ
        lhld    YP
        inr     l
        mov     c,m                     ; C = bY
        lhld    XP
        inr     l
        mov     e,m
        mvi     d,0                     ; DE = bX
        lda     ADJ
        adi     EXP_BIAS - 1
        mov     l,a
        mvi     h,0
        dad     d
        mov     a,l
        sub     c
        mov     l,a
        mov     a,h
        sbi     0
        mov     h,a
        push    h
        call    fmd_sign
        pop     h
        lxi     d,ACC
        jmp     fmd_finish

; ---------------------------------------------------------------- display

; Text at HL = the number at DE as the display shows it (Numbers.md
; section 7, reference.display): rounded to 10 digits, trailing zeros
; dropped, fixed point when the digits fit in 10 positions, otherwise
; mantissa, E, a sign position (space or -) and two exponent digits.
; ASCII, 0-terminated, at most 16 characters; B = the length. Error 1 if
; the rounding carries to exponent 100 (MA98). The number is not changed.
FDISP:
        push    h
        lxi     h,DV
        call    FMOV
        lxi     h,DV
        call    FROUND
        pop     h
        rc
        push    h                       ; start of the text, for the length
        lda     DV + V_MAN
        ora     a
        jnz     fdsp_nz
        mvi     m,'0'
        inx     h
        mvi     m,'.'
        inx     h
        jmp     fdsp_end
fdsp_nz:
        lda     DV
        ora     a
        jp      fdsp_pos
        mvi     m,'-'
        inx     h
fdsp_pos:
        mvi     b,10                    ; B = significant digits
fdsp1:  mov     a,b
        dcr     a
        call    digit_at
        cpi     '0'
        jnz     fdsp2
        dcr     b
        jmp     fdsp1
fdsp2:  lda     DV + V_EXP
        sui     EXP_BIAS
        mov     c,a                     ; C = exponent, signed
        cpi     10
        jc      fdsp_fix                ; 0 <= e <= 9
        ora     a
        jp      fdsp_flt                ; e >= 10
        cma
        inr     a                       ; -e
        add     b
        cpi     11
        jnc     fdsp_flt                ; d - e > 10
        ; 0.000ddd
        mvi     m,'0'
        inx     h
        mvi     m,'.'
        inx     h
        mov     a,c
        cma                             ; -e - 1 leading zeros
        ora     a
        jz      fdsp4
        mov     d,a
fdsp3:  mvi     m,'0'
        inx     h
        dcr     d
        jnz     fdsp3
fdsp4:  mvi     e,0
fdsp5:  mov     a,e
        call    digit_at
        mov     m,a
        inx     h
        inr     e
        mov     a,e
        cmp     b
        jnz     fdsp5
        jmp     fdsp_end
fdsp_fix:
        ; max(d, e + 1) digits, the point after digit e
        inr     a
        cmp     b
        jnc     fdsp6
        mov     a,b
fdsp6:  mov     d,a
        mvi     e,0
fdsp7:  mov     a,e
        call    digit_at
        mov     m,a
        inx     h
        mov     a,e
        cmp     c
        jnz     fdsp8
        mvi     m,'.'
        inx     h
fdsp8:  inr     e
        mov     a,e
        cmp     d
        jnz     fdsp7
        jmp     fdsp_end
fdsp_flt:
        xra     a
        call    digit_at
        mov     m,a
        inx     h
        mvi     m,'.'
        inx     h
        mvi     e,1
fdsp9:  mov     a,e
        cmp     b
        jnc     fdsp10
        call    digit_at
        mov     m,a
        inx     h
        inr     e
        jmp     fdsp9
fdsp10: mvi     m,'E'
        inx     h
        mvi     m,' '
        mov     a,c
        ora     a
        jp      fdsp11
        mvi     m,'-'
        cma
        inr     a
fdsp11: inx     h
        mvi     d,'0'                   ; tens
fdsp12: sui     10
        jc      fdsp13
        inr     d
        jmp     fdsp12
fdsp13: adi     10 + '0'
        mov     m,d
        inx     h
        mov     m,a
        inx     h
fdsp_end:
        mvi     m,0
        pop     d
        mov     a,l
        sub     e
        mov     b,a                     ; length
        ora     a                       ; CY clear
        ret

; A = digit A (0..9) of DV's mantissa, as an ASCII character. Keeps DE.
digit_at:
        push    d
        ora     a
        rar                             ; A = byte, CY = low digit
        push    psw
        adi     (DV + V_MAN) & 0FFh
        mov     e,a
        mvi     d,(DV + V_MAN) >> 8
        ldax    d
        mov     e,a
        pop     psw
        mov     a,e
        jc      digat1
        rrc
        rrc
        rrc
        rrc
digat1: ani     0Fh
        ori     '0'
        pop     d
        ret

; ---------------------------------------------------------------- compare, INT, SGN, to integer

; Compare X (HL) and Y (DE) on all 12 digits (Numbers.md section 9,
; reference.compare): A = 0 if equal, 1 if X > Y, FFh if X < Y, with Z and
; S set to match. Neither number changes. Unequal numbers are compared by
; the sign of X - Y computed by FSUB, as the reference does, so X - Y
; overflowing is error 1 (CY set).
FCMP:
        push    h
        push    d
        mvi     c,V_SIZE
fcmp1:  ldax    d
        cmp     m
        jnz     fcmp2
        inr     l
        inr     e
        dcr     c
        jnz     fcmp1
        pop     d
        pop     h
        xra     a                       ; equal: A = 0, Z, CY clear
        ret
fcmp2:  pop     d
        pop     h
        push    d
        xchg                            ; DE -> X
        lxi     h,DV
        call    FMOV                    ; DV = X
        pop     d
        lxi     h,DV
        call    FSUB                    ; DV = X - Y
        rc
        lda     DV
        ora     a
        jm      fcmp3
        mvi     a,1                     ; X > Y (also if X - Y came out 0)
        ora     a
        ret
fcmp3:  mvi     a,0FFh
        ora     a                       ; S set, CY clear
        ret

; X = INT X, the largest integer <= X, on all 12 digits (Numbers.md
; section 10, reference.int_).
FINT:
        shld    XP
        inr     l
        inr     l
        mov     a,m
        ora     a
        rz                              ; 0
        dcr     l
        mov     a,m
        sui     EXP_BIAS
        jm      fint_small              ; e < 0
        cpi     11
        rnc                             ; e >= 11: already an integer (CY clear)
        ; Clear the digits after digit e (0 = first); B collects them.
        mov     c,a                     ; C = e
        mvi     b,0
        ora     a
        rar                             ; A = byte holding digit e, CY = e odd
        mov     d,a
        adi     V_MAN
        add     l
        sui     V_EXP
        mov     l,a                     ; HL -> byte of digit e
        mov     a,c
        rar                             ; CY = e odd
        jc      fint1
        mov     a,m                     ; e even: clear the low digit here
        ani     0Fh
        mov     b,a
        mov     a,m
        ani     0F0h
        mov     m,a
fint1:  mov     a,d
        inr     l                       ; whole bytes after it
        inr     a
        cpi     6
        jnc     fint3
        mov     e,a
fint2:  mov     a,m
        ora     b
        mov     b,a
        mvi     m,0
        inr     l
        inr     e
        mov     a,e
        cpi     6
        jc      fint2
fint3:  mov     a,b
        ora     a
        rz                              ; nothing cleared: done
        lhld    XP
        mov     a,m
        ora     a
        rp                              ; positive: truncation is the floor
        ; Negative with a fraction: one unit more in magnitude, at digit e.
        mov     a,d
        adi     V_MAN
        add     l
        mov     l,a                     ; HL -> byte of digit e
        mov     a,c
        rar
        mvi     a,10h                   ; e even: the high digit
        jnc     fint4
        mvi     a,01h                   ; e odd: the low digit
fint4:  add     m
        daa
        mov     m,a
        jnc     fint6
fint5:  mov     a,d                     ; carry into the bytes above
        ora     a
        jz      fint7                   ; out of the top: 10^(e+1)
        dcr     d
        dcr     l
        mov     a,m
        adi     1                       ; the carry (ORA above cleared CY)
        daa
        mov     m,a
        jc      fint5
fint6:  ora     a
        ret
fint7:  lhld    XP                      ; mantissa 1000..., exponent + 1
        inr     l
        inr     m
        inr     l
        mvi     m,10h
        ora     a
        ret
fint_small:
        ; |X| < 1: 0, or -1 for a negative number.
        lhld    XP
        mov     a,m
        ora     a
        jp      fadd_zero
        mvi     c,V_SIZE
        call    clear_n
        lhld    XP
        mvi     m,SIGN_NEG
fint_one:
        inr     l
        mvi     m,EXP_BIAS
        inr     l
        mvi     m,10h
        ora     a
        ret

; X = SGN X: -1, 0 or 1 (Numbers.md section 10).
FSGN:
        shld    XP
        inr     l
        inr     l
        mov     a,m
        ora     a
        rz
        lhld    XP
        mov     a,m
        push    psw
        mvi     c,V_SIZE
        call    clear_n
        pop     psw
        lhld    XP
        mov     m,a                     ; the sign stays
        jmp     fint_one

; HL = the number at DE as an integer, for an index or a line number
; (Numbers.md section 9, reference.to_int): rounded to 10 digits, then
; truncated. A magnitude above 9999 gives +-10000: every range basic
; checks is well inside, so it still fails the check. Error 1 if the
; rounding overflows. The number is not changed.
FTOI:
        lxi     h,DV
        call    FMOV
        lxi     h,DV
        call    FROUND
        rc
        lxi     h,0
        lda     DV + V_MAN
        ora     a
        rz                              ; 0 (CY clear)
        lda     DV + V_EXP
        cpi     EXP_BIAS
        jc      ftoi_zero               ; |X| < 1: 0
        sui     EXP_BIAS
        cpi     4
        jnc     ftoi_big
        inr     a
        mov     b,a                     ; B = digits before the point
        mvi     c,0                     ; C = digit index
ftoi1:  dad     h                       ; HL * 10
        mov     d,h
        mov     e,l
        dad     h
        dad     h
        dad     d
        mov     a,c
        push    h
        call    digit_at
        pop     h
        sui     '0'
        mov     e,a
        mvi     d,0
        dad     d
        inr     c
        dcr     b
        jnz     ftoi1
        jmp     ftoi_sign
ftoi_zero:
        ora     a                       ; HL = 0, CY clear
        ret
ftoi_big:
        lxi     h,10000
ftoi_sign:
        lda     DV
        ora     a
        rp                              ; CY clear
        mov     a,h                     ; HL = -HL
        cma
        mov     h,a
        mov     a,l
        cma
        mov     l,a
        inx     h
        ora     a
        ret

; ---------------------------------------------------------------- USING

; Text at HL = the number at DE under a USING mask (Numbers.md section 8,
; reference.using). Basic parses the mask: B = number of # before the
; point, C = number of # after it, A bit 0 = the mask has a point, bit 1
; = floating (^). The value is rounded to 10 digits, then truncated to the
; mask; at most 9 decimals are shown (manual p.59, oracle ME10).
; Fixed: the first # is kept for the sign, the text is right-justified to
; the mask's width; too many integer digits is error 6. Floating: one
; digit, the decimals, E and the exponent as on the display.
; ASCII, 0-terminated, length in B, as FDISP. Error 1 if the rounding
; overflows. The number is not changed.
FUSING:
        sta     UFLG
        mov     a,b
        sta     UIP
        mov     a,c
        sta     UND
        push    h
        lxi     h,DV
        call    FMOV
        lxi     h,DV
        call    FROUND
        pop     h
        rc
        push    h                       ; start of the text, for the length
        lda     DV + V_EXP
        sui     EXP_BIAS
        sta     UEXP                    ; -128 for zero
        lda     UND
        cpi     10
        jc      fus0
        mvi     a,9                     ; at most 9 decimals
fus0:   mov     d,a                     ; D = decimals shown
        lda     UFLG
        ani     2
        jnz     fus_flt
        ; Fixed. B = 1 if a minus sign shows: negative, and some shown
        ; digit is not 0, i.e. e + decimals >= 0 (digit 0 is never 0).
        mvi     b,0
        lda     DV
        ora     a
        jp      fus1
        lda     UEXP
        add     d
        jm      fus1
        mvi     b,1
fus1:   lda     UEXP                    ; C = integer digits: e + 1, or 1 ("0")
        ora     a
        jm      fus2
        inr     a
        jmp     fus3
fus2:   mvi     a,1
fus3:   mov     c,a
        lda     UIP
        cmp     c
        jc      fus_err6
        jz      fus_err6                ; integer digits must be < the # count
        ; Pad to the mask's width: # count + point - (sign + digits + point
        ; + decimals shown) = UIP + UND - B - C - D.
        lda     UND
        mov     e,a
        lda     UIP
        add     e
        sub     b
        sub     c
        mov     e,a                     ; E = padding + decimals shown
        lda     UND
        cpi     10
        jc      fus4
        mvi     a,9
fus4:   mov     d,a                     ; D = decimals shown
        mov     a,e
        sub     d
        jz      fus6
fus5:   mvi     m,' '
        inx     h
        dcr     a
        jnz     fus5
fus6:   mov     a,b
        ora     a
        jz      fus7
        mvi     m,'-'
        inx     h
fus7:   lda     UEXP                    ; integer digits
        ora     a
        jp      fus8
        mvi     m,'0'
        inx     h
        jmp     fus9
fus8:   mvi     e,0
fus8a:  mov     a,e
        call    digit_or0
        mov     m,a
        inx     h
        lda     UEXP
        cmp     e
        jz      fus9
        inr     e
        jmp     fus8a
fus9:   lda     UFLG
        ani     1
        jz      fus10
        mvi     m,'.'
        inx     h
fus10:  mov     a,d                     ; decimals: digit e + 1, e + 2, ...
        ora     a
        jz      fdsp_end
        lda     UEXP
        mov     e,a
fus11:  inr     e
        mov     a,e
        call    digit_or0
        mov     m,a
        inx     h
        dcr     d
        jnz     fus11
        jmp     fdsp_end
fus_err6:
        pop     h
        mvi     a,ERR_FORMAT
        stc
        ret
fus_flt:
        lda     DV
        ora     a
        jp      fusf1
        mvi     m,'-'
        inx     h
fusf1:  xra     a
        call    digit_at
        mov     m,a
        inx     h
        lda     UFLG
        ani     1
        jz      fusf2
        mvi     m,'.'
        inx     h
fusf2:  mov     a,d
        ora     a
        jz      fusf4
        mvi     e,1
fusf3:  mov     a,e
        call    digit_at
        mov     m,a
        inx     h
        inr     e
        dcr     d
        jnz     fusf3
fusf4:  lda     DV + V_MAN
        ora     a
        jz      fusf5                   ; zero: exponent 00
        lda     UEXP
fusf5:  mov     c,a
        jmp     fdsp10                  ; E, sign, two digits, end

; A = digit A of DV's mantissa as ASCII, or '0' when A is outside 0..11.
digit_or0:
        ora     a
        jm      dgo1
        cpi     12
        jnc     dgo1
        jmp     digit_at
dgo1:   mvi     a,'0'
        ret
