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
; CORE_RAM: 205 bytes of RAM within one page, set by the including file.
; A window (Numbers.md section 11) is 7 bytes: two overflow digits, then
; the 12 digits of a mantissa.

T_MAN           equ     CORE_RAM        ; window: Y (add)
XP              equ     CORE_RAM + 8    ; pointer to X
YP              equ     CORE_RAM + 10   ; pointer to Y
YSGN            equ     CORE_RAM + 12   ; Y's sign as used (negated by FSUB)
CNT             equ     CORE_RAM + 13   ; loop counter (multiply, divide)
YPTR            equ     CORE_RAM + 16   ; multiply: pointer into Y's mantissa
S1              equ     CORE_RAM + 24   ; window: X (add, multiply), remainder (divide)
S2              equ     CORE_RAM + 32   ; window: 10 X (multiply), -Y (divide)
S3              equ     CORE_RAM + 40   ; window: Y (divide)
ACC             equ     CORE_RAM + 48   ; 13 bytes: product; quotient window (divide)
DV              equ     CORE_RAM + 64   ; 8 bytes: the value being displayed
UFLG            equ     CORE_RAM + 72   ; USING: bit 0 point, bit 1 floating
UIP             equ     CORE_RAM + 73   ; USING: # before the point
UND             equ     CORE_RAM + 74   ; USING: # after the point
UEXP            equ     CORE_RAM + 75   ; USING: exponent, signed
K0              equ     CORE_RAM + 80   ; functions: first table level
WMODE           equ     CORE_RAM + 81   ; functions: 0 logarithm tables, 1 arctangent
WJ              equ     CORE_RAM + 82   ; functions: level 0..12
WQ              equ     CORE_RAM + 83   ; functions: count at this level
WR              equ     CORE_RAM + 84   ; functions: pointer to the remainder window
SQE             equ     CORE_RAM + 86   ; square root: the result's biased exponent
QBUF            equ     CORE_RAM + 88   ; 13 bytes: the counts q[0..12]
WP              equ     CORE_RAM + 104  ; window: P (engine)
WZ              equ     CORE_RAM + 112  ; window: the amount P grows by
WS              equ     CORE_RAM + 120  ; window: the engine's sum
N1              equ     CORE_RAM + 128  ; numbers: temporaries of the functions
N2              equ     CORE_RAM + 136
N3              equ     CORE_RAM + 144
N4              equ     CORE_RAM + 152
N5              equ     CORE_RAM + 160
FXP             equ     CORE_RAM + 176  ; functions: pointer to X
PX              equ     CORE_RAM + 178  ; EXP and ^: pointer to X
PY              equ     CORE_RAM + 180  ; ^: pointer to Y
LE              equ     CORE_RAM + 182  ; LOG: the exponent, added at the end
INV             equ     CORE_RAM + 183  ; LOG: x < 1 went through 1/x
NATF            equ     CORE_RAM + 184  ; LOG: 1 for LN
IPART           equ     CORE_RAM + 185  ; 10^x: the integer part
FNEGF           equ     CORE_RAM + 186  ; 10^x: the sign of x
ARCF            equ     CORE_RAM + 187  ; ATN 0, ASN 1, ACS 2
ARSGN           equ     CORE_RAM + 188  ; ATN, ASN, ACS: the sign of x
ATE             equ     CORE_RAM + 189  ; atan: t's biased exponent
AMODE           equ     CORE_RAM + 190  ; trig: angle mode, 0 DEG, 1 RAD, 2 GRAD
TRF             equ     CORE_RAM + 191  ; SIN 0, COS 1, TAN 2
TSGN            equ     CORE_RAM + 192  ; SIN, TAN: the sign of the angle
OCT             equ     CORE_RAM + 193  ; trig: octant byte (reference.trig)
TE              equ     CORE_RAM + 194  ; trig: exponent counter, then th's
TQ              equ     CORE_RAM + 195  ; trig: quadrant count
FVK             equ     CORE_RAM + 196  ; input: digits kept (up to 10)
FVI             equ     CORE_RAM + 197  ; input: significant digits before the point
FVZ             equ     CORE_RAM + 198  ; input: zeros after the point before the first digit
FVS             equ     CORE_RAM + 199  ; input: a significant digit was seen
FVX             equ     CORE_RAM + 200  ; input: exponent, its last 2 digits
FVN             equ     CORE_RAM + 201  ; input: exponent negative
DIVP            equ     CORE_RAM + 202  ; PDIV, VEC: pointer to the divisor
VGROW           equ     CORE_RAM + 204  ; VEC 1 (the divisor P grows), PDIV 0

; ---------------------------------------------------------------- digit helpers
; All take HL -> the most significant byte and keep HL. The ...n forms
; take the length in bytes in C; the others work on 6 bytes (12 digits).

; Shift right A digits (1 .. 2C-1), truncating; zeros come in at the top.
; Uses A, B, C, D, E.
shr_digits:
        mvi     c,6
shr_digitsn:
        push    h
        push    b                       ; C = length
        ora     a
        rar                             ; A = whole bytes, CY = odd digit
        push    psw
        ora     a
        jz      shrd_nib
        mov     b,a                     ; B = whole bytes
        mov     e,c
        mov     a,c
        sub     b
        mov     c,a                     ; C = bytes that move
        mov     a,e
        dcr     a
        add     l
        mov     l,a                     ; HL -> last byte (destination)
        sub     b
        mov     e,a
        mov     d,h                     ; DE -> source, B bytes higher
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
        pop     b
        pop     h
        rnc
        mvi     b,0
        jmp     nib_shrn

; Shift right one digit; B (00h or 10h) is the digit shifted in at the
; top, as a high nibble. Uses A, B, C, D.
nib_shr:
        mvi     c,6
nib_shrn:
        push    h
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

; Shift left A digits (1..11) over 6 bytes; zeros come in at the bottom.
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

; (HL) = (HL) + (DE) + CY, C bytes BCD; CY out. Keeps HL, DE, B. Uses A, C.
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

; (HL) = 99..99 - (HL), C bytes, digit by digit, no borrow. Keeps HL.
; Uses A, C.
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

; (HL) = (HL) + 1, C bytes BCD. Keeps HL. Uses A, C.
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

; (HL) = 10^(2C) - (HL): the ten's complement, C bytes. Keeps HL. Uses A, C.
tens_compn:
        push    b
        call    comp9n
        pop     b
        jmp     bcd_incn

; (DE) = a window holding the 6 mantissa bytes at HL. Uses A, C.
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

; ---------------------------------------------------------------- normalize
; X (at XP) = the number with sign B, the window at HL, and exponent DE
; (biased, 16-bit signed) for the window's 12 lower digits: shift right,
; truncating, while the overflow digits are not 0 (exponent + 1 each),
; left while the first digit is 0 (exponent - 1 each); exponent 100 or
; more is error 1 (X unchanged), -100 or less gives 0, an empty window
; gives 0 (Numbers.md section 11, reference.normalize). The window is
; used up.
NORM:
        push    h
        mvi     c,7
norm1:  mov     a,m
        ora     a
        jnz     norm2
        inr     l
        dcr     c
        jnz     norm1
        pop     h
        jmp     zero_x
norm2:  pop     h
norm3:  mov     a,m                     ; overflow digits
        ora     a
        jz      norm4
        push    b
        push    d
        mvi     b,0
        mvi     c,7
        call    nib_shrn
        pop     d
        pop     b
        inx     d
        jmp     norm3
norm4:  inr     l                       ; HL -> the 12 digits
        push    h
        mvi     c,0                     ; C = leading zero digits
norm5:  mov     a,m
        ora     a
        jnz     norm6
        inr     c
        inr     c
        inr     l
        jmp     norm5
norm6:  ani     0F0h
        jnz     norm7
        inr     c
norm7:  pop     h
        mov     a,c
        ora     a
        jz      norm8
        mov     a,e
        sub     c
        mov     e,a
        mov     a,d
        sbi     0
        mov     d,a
        mov     a,c
        push    b
        push    d
        call    shl_digits
        pop     d
        pop     b
norm8:  mov     a,d
        ora     a
        jnz     norm_hi
        mov     a,e
        cpi     EXP_BIAS + 100
        jnc     err_ovf
        cpi     EXP_BIAS - 99
        jc      zero_x
        xchg                            ; DE -> the 12 digits
        lhld    XP
        mov     m,b
        inr     l
        mov     m,a
        inr     l
        mvi     c,6
norm9:  ldax    d
        mov     m,a
        inr     l
        inr     e
        dcr     c
        jnz     norm9
        ora     a                       ; CY clear
        ret
norm_hi:
        jm      zero_x                  ; far below -99
err_ovf:
        mvi     a,ERR_OVERFLOW
        stc
        ret

; X (at XP) = 0. CY clear.
zero_x:
        lhld    XP
        mvi     c,V_SIZE
        jmp     clear_n                 ; XRA there clears CY

; ---------------------------------------------------------------- add, subtract
; X = X + Y and X = X - Y (Numbers.md section 5, reference.add). The
; operand with the smaller exponent is shifted right, truncating. The
; PC-1211 alignment accident: when X is the smaller one and the exponents
; have the same sign, or Y is the smaller one and eY < 0 <= eX, the
; machine takes its first step on the operand Y's last digit names (bit 3
; set, 8 or 9: X; clear: Y). If that is the larger one, both operands
; lose their 12th aligned digit, even when the smaller one vanishes.
; X's and Y's mantissas go into windows (S1, T_MAN); X is written by
; NORM at the end, so X and Y may be the same number. Error 1 if the sum
; reaches exponent 100 (X unchanged); a result below 1E-99 is 0.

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
        lxi     d,T_MAN
        call    copy_man7               ; T = Y's mantissa
        lhld    XP
        inr     l
        mov     b,m                     ; B = X exponent
        inr     l
        mov     a,m
        ora     a
        jz      fadd_y                  ; X = 0: the result is Y
        lxi     d,S1
        call    copy_man7               ; S1 = X's mantissa
        lhld    YP
        inr     l
        mov     c,m                     ; C = Y exponent
        mov     a,b
        sub     c
        jz      fadd_comb               ; same exponent: no shift
        jc      fadd_xs
        ; X has the larger exponent: Y is shifted right A digits.
        mov     d,a                     ; D = shift
        mvi     e,0                     ; E = 1: both lose their 12th digit
        mov     a,b
        xra     c
        jp      fadd2                   ; exponents of the same sign
        lda     T_MAN + 6
        ani     08h
        jz      fadd2                   ; Y ends in 0..7: Y goes first
        inr     e                       ; 8 or 9: X went first
fadd2:  mov     a,d
        cpi     12
        jnc     fadd_yv                 ; Y vanishes
        push    b
        push    d
        lxi     h,T_MAN + 1
        call    shr_digits
        pop     d
        pop     b
        jmp     fadd3
fadd_xs:
        ; Y has the larger exponent: X's window is shifted right.
        cma
        inr     a                       ; A = eY - eX
        mov     d,a                     ; D = shift
        mvi     e,0
        mov     a,b
        xra     c
        jm      fadd4                   ; eX < 0 <= eY: X goes first
        lda     T_MAN + 6
        ani     08h
        jnz     fadd4                   ; Y ends in 8 or 9: X goes first
        inr     e                       ; 0..7: Y went first
fadd4:  mov     a,d
        cpi     12
        jnc     fadd_xv                 ; X vanishes
        push    b
        push    d
        lxi     h,S1 + 1
        call    shr_digits
        pop     d
        pop     b
        mov     b,c                     ; B = the larger exponent
fadd3:  mov     a,e
        ora     a
        jz      fadd_comb
        lxi     h,T_MAN + 6             ; one place too far: the 12th
        mov     a,m                     ; digit of each window is gone
        ani     0F0h
        mov     m,a
        lxi     h,S1 + 6
        mov     a,m
        ani     0F0h
        mov     m,a
fadd_comb:
        mov     e,b
        mvi     d,0                     ; DE = the larger exponent
        lhld    XP
        mov     b,m                     ; B = X's sign
        lda     YSGN
        xra     b
        ani     SIGN_NEG                ; CY clear
        lxi     h,S1
        jnz     fadd_diff
        push    d
        lxi     d,T_MAN
        mvi     c,7
        call    bcd_addn                ; a carry lands in the overflow digits
        pop     d
        jmp     NORM
fadd_diff:
        ; S1 + (10^14 - 1 - T) + 1: carry out when |X| >= |Y|.
        push    d
        push    b
        lxi     h,T_MAN
        mvi     c,7
        call    comp9n
        lxi     h,S1
        lxi     d,T_MAN
        mvi     c,7
        stc
        call    bcd_addn
        pop     b
        pop     d
        jc      NORM                    ; sign stays X's
        mvi     c,7
        call    tens_compn              ; |Y| - |X|
        lda     YSGN
        mov     b,a                     ; sign is Y's
        jmp     NORM

fadd_yv:
        ; Y vanishes: the result is X, less its 12th digit if X went first.
        mov     a,e
        ora     a
        rz                              ; X unchanged, CY clear
        jmp     fadd_cut
fadd_xv:
        ; X vanishes: the result is Y, less its 12th digit if Y went first.
        mov     a,e
        ora     a
        jz      fadd_y
        call    fadd_y
fadd_cut:
        lhld    XP
        mov     a,l
        adi     7
        mov     l,a                     ; HL -> the last two digits
        mov     a,m
        ani     0F0h
        mov     m,a
        ora     a                       ; CY clear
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

; DE = biased exponent of X plus (or minus, fmd_expm) Y's, 16-bit. Uses A, H, L.
fmd_expp:
        lhld    YP
        inr     l
        mov     e,m
        mvi     d,0
        lhld    XP
        inr     l
        mov     l,m
        mvi     h,0
        dad     d
        xchg
        ret
fmd_expm:
        lhld    YP
        inr     l
        mov     a,m
        cma
        mov     e,a
        mvi     d,0FFh
        inx     d                       ; DE = -bY
        lhld    XP
        inr     l
        mov     l,m
        mvi     h,0
        dad     d
        xchg
        ret

; X = X * Y: the exact product truncated to 12 digits (Numbers.md
; section 4, reference.mul). Error 1 at exponent 100; below 1E-99, 0.
;
; The 24-digit product is built in ACC from Y's last byte to its first:
; for each byte, add X (S1) as many times as its low digit and 10 X (S2)
; as many times as its high digit into ACC's top 7 bytes, then shift ACC
; right one byte. No digit shifts in the loop. NORM then keeps the top 12
; digits of the product (ACC+1 .. ACC+7 as a window).
FMUL:
        shld    XP
        xchg
        shld    YP
        inr     l
        inr     l
        mov     a,m
        ora     a
        jz      zero_x                  ; Y = 0
        lhld    XP
        inr     l
        inr     l
        mov     a,m
        ora     a
        jz      zero_x                  ; X = 0
        lxi     d,S1
        call    copy_man7               ; S1 = X
        lxi     h,S2
        lxi     d,S1
        mvi     c,7
        call    copy_n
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
        ; The product is ACC+1 .. ACC+12. As a window, its first 14 digits
        ; carry the exponent eX + eY - 1 for their lower 12.
        call    fmd_expp
        lxi     h,-EXP_BIAS - 1
        dad     d
        xchg
        call    fmd_sign
        lxi     h,ACC + 1
        jmp     NORM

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
; As the reference: q = floor(X * 10^12 / Y), 12 or 13 digits, with the
; exponent eX - eY - 1, normalised. q is found by restoring division, one
; digit at a time: subtract Y from the remainder (add its ten's
; complement) until it goes negative, add Y back, shift the remainder
; left one digit.
FDIV:
        shld    XP
        xchg
        shld    YP
        inr     l
        inr     l
        mov     a,m
        ora     a
        jz      err_ovf                 ; Y = 0: error 1
        lhld    XP
        inr     l
        inr     l
        mov     a,m
        ora     a
        jz      zero_x                  ; X = 0
        lxi     d,S1
        call    copy_man7               ; S1 = remainder = X
        lhld    YP
        inr     l
        inr     l
        lxi     d,S3
        call    copy_man7               ; S3 = Y
        lxi     h,S2
        lxi     d,S3
        mvi     c,7
        call    copy_n
        lxi     h,S2
        mvi     c,7
        call    tens_compn              ; S2 = 10^14 - Y
        lxi     h,ACC
        mvi     c,7
        call    clear_n                 ; q
        mvi     a,13
        sta     CNT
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
        push    b
        lxi     h,ACC
        mvi     c,7
        call    nib_shln
        lxi     h,S1
        mvi     c,7
        call    nib_shln                ; remainder * 10
        pop     b
        lda     ACC + 6
        ora     b
        sta     ACC + 6
        lda     CNT
        dcr     a
        sta     CNT
        jnz     fdiv_digit
        call    fmd_expm
        lxi     h,EXP_BIAS - 1
        dad     d
        xchg                            ; DE = bX - bY + 127
        call    fmd_sign
        lxi     h,ACC
        jmp     NORM

; ---------------------------------------------------------------- input
; X (HL) = the number typed at DE (Numbers.md section 3, reference.literal):
; digits, an optional point and digits (a point after the first is
; ignored: 1..2 is 1.2, MA116), then optionally E, a sign and exponent
; digits (ASCII, the EXP key as 'E'; no digits: the exponent 0, MA117). The upper 10 significant
; digits are kept, the rest dropped, the weight of the whole input
; retained; of the exponent only the last 2 digits count (manual p.13).
; No sign in front: a minus is an operator. On return DE points just
; past the number. Exponent 100 or more: error 1 (X unchanged); -100 or
; less: 0.
FVAL:
        shld    XP
        push    d
        lxi     h,S1
        mvi     c,7
        call    clear_n                 ; the kept digits
        xra     a
        sta     FVK
        sta     FVI
        sta     FVZ
        sta     FVS
        sta     FVX
        sta     FVN
        pop     d
fv_int: ldax    d                       ; digits before the point
        sui     '0'
        cpi     10
        jnc     fv_pt
        mov     b,a
        inx     d
        lda     FVS
        ora     a
        jnz     fvi1
        mov     a,b
        ora     a
        jz      fv_int                  ; a leading zero
        mvi     a,1
        sta     FVS
fvi1:   lxi     h,FVI
        inr     m
        call    fv_keep
        jmp     fv_int
fv_pt:  ldax    d
        cpi     '.'
        jnz     fv_exp
        inx     d
fv_frac:
        ldax    d                       ; digits after the point
        cpi     '.'                     ; a later point: ignored (MA116)
        jnz     fvf_dig
        inx     d
        jmp     fv_frac
fvf_dig:
        sui     '0'
        cpi     10
        jnc     fv_exp
        mov     b,a
        inx     d
        lda     FVS
        ora     a
        jnz     fvf1
        mov     a,b
        ora     a
        jnz     fvf0
        lxi     h,FVZ                   ; a zero before the first digit
        inr     m
        jmp     fv_frac
fvf0:   mvi     a,1
        sta     FVS
fvf1:   call    fv_keep
        jmp     fv_frac
fv_exp: ldax    d
        cpi     'E'
        jnz     fv_end
        inx     d
        ldax    d
        cpi     '-'
        jnz     fve1
        mvi     a,1
        sta     FVN
        inx     d
        jmp     fve2
fve1:   cpi     '+'
        jnz     fve2
        inx     d
fve2:   ldax    d
        sui     '0'
        cpi     10
        jnc     fv_end
        mov     b,a
        inx     d
        lda     FVX                     ; keep the last 2 digits:
fve3:   sui     10                      ; (FVX mod 10) * 10 + digit
        jnc     fve3
        adi     10
        mov     c,a
        add     a
        add     a
        add     c
        add     a
        add     b
        sta     FVX
        jmp     fve2
fv_end: push    d
        lda     FVS
        ora     a
        jz      fv_zero
        lda     FVI                     ; exponent of the first digit
        ora     a
        jz      fve4
        dcr     a                       ; FVI - 1
        mov     l,a
        mvi     h,0
        jmp     fve5
fve4:   lda     FVZ                     ; -(FVZ + 1)
        inr     a
        cma
        inr     a
        mov     l,a
        mvi     h,0FFh
fve5:   lda     FVX                     ; plus the typed exponent
        mov     e,a
        mvi     d,0
        lda     FVN
        ora     a
        jz      fve6
        mov     a,e
        cma
        mov     e,a
        mvi     d,0FFh
        inx     d
fve6:   dad     d
        lxi     d,EXP_BIAS
        dad     d
        xchg                            ; DE = biased exponent
        mvi     b,0
        lxi     h,S1
        call    NORM
        pop     d
        ret
fv_zero:
        call    zero_x
        pop     d
        ret

; Keep digit B as the next of the 10 kept digits. Uses A, C, H, L.
fv_keep:
        lda     FVK
        cpi     10
        rnc
        mov     c,a
        mvi     a,11
        sub     c                       ; position from the right: 11 - k
        lxi     h,S1
        call    setdig
        lxi     h,FVK
        inr     m
        ret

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
        lhld    XP
        push    h
        push    psw
        xchg
        lxi     h,DV
        call    FMOV                    ; DV = X
        pop     psw
        mov     b,a
        mvi     a,11
        sub     b                       ; 11 - e digits after the units
        push    psw
        lxi     h,DV + V_MAN
        call    shr_digits
        pop     psw
        lxi     h,DV + V_MAN
        call    shl_digits              ; DV = X truncated
        pop     h
        push    h
        inr     l
        inr     l
        xchg
        lxi     h,DV + V_MAN
        mvi     c,6
        call    wcmpn
        pop     h
        rz                              ; no fraction: X stays (CY clear)
        mov     a,m
        ora     a
        jp      fint1
        push    h                       ; negative: one more in magnitude
        lxi     h,DV
        lxi     d,ONE
        call    FSUB
        pop     h
fint1:  lxi     d,DV
        jmp     FMOV
fint_small:
        ; |X| < 1: 0, or -1 for a negative number.
        lhld    XP
        mov     a,m
        ora     a
        jp      zero_x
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

; ---------------------------------------------------------------- window toolkit
; The loops under the functions (Functions.md, "Shared loops", LOG, ATN),
; on 7-byte windows. Window arithmetic is modulo 10^14.

; Compare the windows at HL and DE (C bytes for wcmpn): CY set if
; (HL) < (DE), Z set if equal. Keeps HL, DE. Uses A, B, C.
wcmp:
        mvi     c,7
wcmpn:
        push    h
        push    d
wcmp1:  ldax    d
        mov     b,a
        mov     a,m
        cmp     b
        jnz     wcmp2
        inr     l
        inr     e
        dcr     c
        jnz     wcmp1
wcmp2:  pop     d
        pop     h
        ret

; (HL) = (HL) - (DE), C bytes BCD; CY set if there was no borrow. The
; 8080 manual's decimal subtraction: 99h + carry - subtrahend + minuend,
; DAA. Keeps HL, DE. Uses A, B, C.
bcd_subn:
        push    h
        push    d
        dcr     c
        mov     a,l
        add     c
        mov     l,a
        mov     a,e
        add     c
        mov     e,a
        inr     c
        stc                             ; no borrow into the last byte
bcds1:  ldax    d
        mov     b,a
        mvi     a,99h
        aci     0
        sub     b
        add     m
        daa
        mov     m,a
        dcr     l
        dcr     e
        dcr     c
        jnz     bcds1
        pop     d
        pop     h
        ret

; (HL) = (DE), C bytes. Keeps HL, DE. Uses A, C.
copy_n:
        push    h
        push    d
cpn1:   ldax    d
        mov     m,a
        inr     l
        inr     e
        dcr     c
        jnz     cpn1
        pop     d
        pop     h
        ret

; DE -> table entry T(A) for level k = A, in the tables WMODE selects:
; logarithm TABLE[min(k, 12)], arctangent TABLE[min(k + 13, 19)].
table_ptr:
        mov     e,a
        lda     WMODE
        ora     a
        mov     a,e
        jnz     tbp1
        cpi     13
        jc      tbp2
        mvi     a,12
        jmp     tbp2
tbp1:   cpi     7
        jc      tbp3
        mvi     a,6
tbp3:   adi     13
tbp2:   mov     e,a                     ; index * 7
        add     a
        add     a
        add     a
        sub     e
        adi     TABLE & 0FFh
        mov     e,a
        mvi     d,TABLE >> 8            ; the table does not cross a page
        ret

; CY set if level A is live: the pseudo-multiplication step is done only
; while k < 13 (logarithm) or k < 7 (arctangent).
live:
        mov     b,a
        lda     WMODE
        ora     a
        mov     a,b
        jnz     live1
        cpi     13
        ret
live1:  cpi     7
        ret

; A = level k = K0 + WJ.
level:
        push    b
        lda     WJ
        mov     b,a
        lda     K0
        add     b
        pop     b
        ret

; WZ = the window at DE shifted right A digits (0..13). Uses all.
wshr:
        push    psw
        lxi     h,WZ
        mvi     c,7
        call    copy_n
        pop     psw
        ora     a
        rz
        mvi     c,7
        jmp     shr_digitsn

; (HL) += WZ, or -= WZ, modulo 10^14.
wz_add:
        lxi     d,WZ
        mvi     c,7
        xra     a
        jmp     bcd_addn
wz_sub:
        lxi     d,WZ
        mvi     c,7
        jmp     bcd_subn

; QBUF[WJ] = WQ.
store_q:
        lda     WJ
        adi     QBUF & 0FFh
        mov     l,a
        mvi     h,QBUF >> 8
        lda     WQ
        mov     m,a
        ret

; q[0..12] (QBUF) = pseudo_divide(window at HL, k0 = A, tables B):
; at each level count how many times T(k) can be subtracted, then shift
; the remainder left one digit. The remainder is used up. It is VEC's
; loop with T(k) as the divisor and no growth.
PDIV:
        mvi     c,0
        jmp     vec0

; WS = engine(window at HL, k0 = A, tables B): reference.engine, the
; loop under LOG (B = 0) and ATN (B = 1). The window is used up.
ENGINE:
        call    VEC
        jmp     QSUM

; q[0..12] = the counts of the engine's pseudo-division: P = 10^11; at
; each level, while the remainder >= P, subtract P and grow P by P >> k
; (logarithm) or by the remainder before the subtraction >> 2k
; (arctangent), while the level is live.
VEC:
        mvi     c,1
vec0:   push    psw
        mov     a,c
        sta     VGROW
        pop     psw
        sta     K0
        mov     a,b
        sta     WMODE
        shld    WR
        lxi     h,WP
        shld    DIVP                    ; VEC divides by P
        mvi     c,7
        call    clear_n
        mvi     a,10h
        sta     WP + 1                  ; P = 10^11
        xra     a
        sta     WJ
vec1:   xra     a
        sta     WQ
        lda     VGROW
        ora     a
        jnz     vec2
        call    level                   ; PDIV divides by T(k)
        call    table_ptr
        xchg
        shld    DIVP
vec2:   lhld    DIVP
        xchg
        lhld    WR
        call    wcmp
        jc      vec5                    ; remainder < divisor
        lda     VGROW
        ora     a
        jz      vec3n                   ; PDIV: the divisor stays
        call    level
        call    live
        push    psw                     ; CY: this level grows P
        jnc     vec3
        mov     c,a                     ; WZ = P >> k, or remainder >> 2k,
        lda     WMODE                   ; taken before the subtraction
        ora     a
        mov     a,c
        lxi     d,WP
        jz      vec2a
        add     a
        lhld    WR
        xchg
vec2a:  call    wshr
vec3:   call    vsub
        pop     psw
        jnc     vec2
        lxi     h,WP
        call    wz_add                  ; P += WZ
        jmp     vec2
vec3n:  call    vsub
        jmp     vec2

; Remainder -= divisor, one more count.
vsub:   lhld    DIVP
        xchg
        lhld    WR
        mvi     c,7
        call    bcd_subn
        lxi     h,WQ
        inr     m
        ret

vec5:   call    store_q
        lda     WJ
        cpi     12
        rz
        inr     a
        sta     WJ
        lhld    WR
        mvi     c,7
        call    nib_shln
        jmp     vec1

; WS = sum of q[j] * T(K0 + j), from j = 12 down to 0, shifting right one
; digit between levels (modulo 10^14).
QSUM:
        lxi     h,WS
        mvi     c,7
        call    clear_n
        mvi     a,12
        sta     WJ
qsm1:   call    level
        call    table_ptr
        lda     WJ
        adi     QBUF & 0FFh
        mov     l,a
        mvi     h,QBUF >> 8
        mov     b,m                     ; B = q[j]
        lxi     h,WS
qsm2:   mov     a,b
        ora     a
        jz      qsm3
        mvi     c,7
        call    bcd_addn                ; WS += T (CY clear from ORA)
        dcr     b
        jmp     qsm2
qsm3:   lda     WJ
        ora     a
        rz
        dcr     a
        sta     WJ
        mvi     b,0
        mvi     c,7
        call    nib_shrn
        jmp     qsm1

; Window at HL = v * 10^p: A = p (0..13), B = v (0..9). Uses A, C, H, L.
mkdig:
        push    psw
        push    h
        mvi     c,7
        call    clear_n
        pop     h
        pop     psw
        ; fall through

; Digit p (A, 0..13, counted from the right) of the window at HL |= B.
; The digit is expected to be 0. Uses A, L.
setdig:
        call    digpos
        ora     m
        mov     m,a
        ret

; Digit p (A) of the window at HL += B, the carry going up. Uses A, L.
adddig:
        call    digpos
        add     m
        daa
adg1:   mov     m,a
        rnc
        dcr     l
        mov     a,m
        adi     1
        daa
        jmp     adg1

; HL -> the byte of digit p (A) of the window at HL; A = B moved to that
; digit's place.
digpos:
        ora     a
        rar                             ; A = byte from the right, CY = high digit
        push    psw
        cma
        inr     a
        adi     6
        add     l
        mov     l,a
        pop     psw
        mov     a,b
        rnc
        rlc
        rlc
        rlc
        rlc
        ret

; ---------------------------------------------------------------- square root
; X = square root of X (Functions.md, reference.sqr; $F0E9): digit by
; digit subtraction of odd numbers, 12 root digits, the exact root
; truncated. Negative is error 1 (MD12), X unchanged.
;
; S1 is the remainder r, S2 the odd number (2 z + 10^p), S3 the root z.
FSQR:
        shld    XP
        mov     a,m
        ora     a
        jm      err_ovf                 ; negative
        inr     l
        inr     l
        mov     a,m
        ora     a
        rz                              ; 0 (CY clear)
        lxi     d,S1
        call    copy_man7               ; r = the mantissa
        lhld    XP
        inr     l
        mov     a,m
        rar
        jnc     fsq1                    ; even exponent
        lxi     h,S1
        mvi     c,7
        call    nib_shln                ; odd: r = shl(r)
fsq1:   lhld    XP
        inr     l
        mov     a,m
        adi     EXP_BIAS
        rar                             ; floor(e / 2), biased
        sta     SQE
        lxi     h,S2
        mvi     a,11
        mvi     b,1
        call    mkdig                   ; odd = 10^11
        lxi     h,S3
        mvi     c,7
        call    clear_n                 ; z = 0
        mvi     a,11
        sta     WJ                      ; p
fsq2:   xra     a
        sta     WQ                      ; d
fsq3:   lxi     h,S1
        lxi     d,S2
        call    wcmp
        jc      fsq4                    ; r < odd
        mvi     c,7
        call    bcd_subn                ; r -= odd
        lxi     h,S2
        lda     WJ
        mvi     b,2
        call    adddig                  ; odd += 2 * 10^p
        lxi     h,WQ
        inr     m
        jmp     fsq3
fsq4:   lda     WQ
        mov     b,a
        lda     WJ
        lxi     h,S3
        call    setdig                  ; digit p of z = d
        lda     WJ
        ora     a
        jz      fsq5
        lxi     h,S2                    ; odd = 2 z + 10^(p-1)
        lxi     d,S3
        mvi     c,7
        call    copy_n
        mvi     c,7
        xra     a
        call    bcd_addn
        lda     WJ
        dcr     a
        mvi     b,1
        call    setdig
        lxi     h,S1
        mvi     c,7
        call    nib_shln                ; r = shl(r)
        lxi     h,WJ
        dcr     m
        jmp     fsq2
fsq5:   lda     SQE
        mov     e,a
        mvi     d,0
        mvi     b,0
        lxi     h,S3
        jmp     NORM

; ---------------------------------------------------------------- 10^x, EXP, LOG, LN, ^
; The functions work on copies (N1..N5) and write X at the end: an error
; leaves X unchanged.


; (HL) = 1 / (DE); HL and DE must be different numbers.
frecip:
        push    d
        push    h
        lxi     d,ONE
        call    FMOV
        pop     h
        pop     d
        jmp     FDIV

; A = the BCD byte A as binary (0..99). Uses B, C.
bcd2bin:
        mov     b,a
        ani     0F0h
        rrc
        rrc
        rrc
        rrc
        mov     c,a                     ; tens
        add     a
        add     a
        add     c
        add     a                       ; tens * 10
        mov     c,a
        mov     a,b
        ani     0Fh
        add     c
        ret

; A = the binary A (0..99) as a BCD byte. Uses B, C.
bin2bcd:
        mvi     b,0
b2b1:   sui     10
        jc      b2b2
        inr     b
        jmp     b2b1
b2b2:   adi     10
        mov     c,a
        mov     a,b
        rlc
        rlc
        rlc
        rlc
        ora     c
        ret

; X = 10^X (Functions.md, reference.ten_power; $F1D4). The integer part
; becomes the exponent; the fraction goes through PDIV on the logarithm
; tables, then P = 10^12 grows by P >> k for each count (pseudo-
; multiplication, truncating). Negative X: the reciprocal of the result.
; |X| >= 100: 0 for negative X, error 1 for positive (X unchanged).
F10X:
        shld    FXP
        mov     a,m
        sta     FNEGF
        inr     l
        mov     b,m                     ; B = biased exponent
        inr     l
        mov     a,m
        ora     a
        jnz     tp1
        mvi     b,EXP_BIAS              ; 0: e = 0
tp1:    mov     a,b
        cpi     EXP_BIAS + 2
        jc      tp_w
        lhld    FXP                     ; e >= 2
        shld    XP
        lda     FNEGF
        ora     a
        jm      zero_x
        jmp     err_ovf
tp_w:   push    b                       ; w = m
        lhld    FXP
        inr     l
        inr     l
        lxi     d,S1
        call    copy_man7
        pop     b
        mvi     a,EXP_BIAS - 1
        sub     b
        jnc     tp2                     ; e < 0: k0 = -e - 1
        mov     b,a                     ; e >= 0: w = m * 10^(e+1), k0 = 0
tp_sh:  lxi     h,S1
        mvi     c,7
        push    b
        call    nib_shln
        pop     b
        inr     b
        jnz     tp_sh
        xra     a
tp2:    push    psw                     ; A = k0
        lda     S1                      ; integer part: the top two digits
        call    bcd2bin
        sta     IPART
        xra     a
        sta     S1
        pop     psw
        lxi     h,S1
        mvi     b,0
        call    PDIV
        lxi     h,S2
        mvi     a,12
        mvi     b,1
        call    mkdig                   ; P = 10^12
        mvi     a,12
        sta     WJ
tp3:    call    level
        call    live
        jnc     tp5                     ; past the live levels: no growth
        sta     WQ                      ; k
        lda     WJ
        adi     QBUF & 0FFh
        mov     l,a
        mvi     h,QBUF >> 8
        mov     a,m
        ora     a
        jz      tp5
        sta     CNT
tp4:    lxi     d,S2
        lda     WQ
        call    wshr
        lxi     h,S2
        call    wz_add                  ; P += P >> k
        lxi     h,CNT
        dcr     m
        jnz     tp4
tp5:    lda     WJ
        ora     a
        jz      tp6
        dcr     a
        sta     WJ
        jmp     tp3
tp6:    lxi     h,S2
        mvi     b,0
        mvi     c,7
        call    nib_shrn                ; shr(P)
        lhld    FXP
        shld    XP
        lda     IPART
        adi     EXP_BIAS
        mov     e,a
        mvi     d,0
        mvi     b,0
        lxi     h,S2
        call    NORM
        rc
        lda     FNEGF
        ora     a
        rp                              ; CY clear
        lhld    FXP                     ; negative X: X = 1 / X
        xchg
        lxi     h,N1
        call    FMOV
        lhld    FXP
        lxi     d,N1
        jmp     frecip

; X = EXP X = 10^(X * 0.434294481903), the product truncated (MC45).
FEXP:
        shld    PX
        xchg
        lxi     h,N5
        call    FMOV
        lxi     h,N5
        lxi     d,LOG10E
        call    FMUL
        rc
        lxi     h,N5
        call    F10X
        rc
        lhld    PX
        lxi     d,N5
        jmp     FMOV

; X = LOG X, or LN X (Functions.md, reference.log_; $F165, $F161). Zero
; or negative: error 1. X < 1 goes through 1/X and is negated. For
; X = m * 10^E: LOG X = E + log10 m, E added as an exact integer through
; the public add (LOG 1E99 = 99); log10 m from ENGINE on the logarithm
; tables with f = m - 1. LN = LOG / log10 e.
FLN:
        mvi     a,1
        jmp     flog0
FLOG:
        xra     a
flog0:  sta     NATF
        shld    FXP
        mov     a,m
        ora     a
        jm      err_ovf                 ; negative
        inr     l
        inr     l
        mov     a,m
        ora     a
        jz      err_ovf                 ; zero
        lhld    FXP
        xchg
        lxi     h,N4
        call    FMOV                    ; N4 = X
        xra     a
        sta     INV
        lda     N4 + V_EXP
        cpi     EXP_BIAS
        jnc     fl1
        lxi     h,N1                    ; X < 1: N4 = 1 / N4
        lxi     d,N4
        call    frecip
        lxi     h,N4
        lxi     d,N1
        call    FMOV
        mvi     a,1
        sta     INV
fl1:    lda     N4 + V_EXP
        sui     EXP_BIAS
        sta     LE                      ; E
        lxi     h,N4 + V_MAN
        lxi     d,S1
        call    copy_man7
        lda     S1 + 1
        sui     10h
        sta     S1 + 1                  ; m - 10^11
        lxi     h,N2
        shld    XP
        lxi     h,S1
        mvi     b,0
        lxi     d,EXP_BIAS
        call    NORM                    ; N2 = f = normalize(+, 0, m - 1)
        lda     N2 + V_MAN
        ora     a
        jz      fl2                     ; f = 0: log10 m = 0
        lda     N2 + V_EXP
        mov     b,a
        mvi     a,EXP_BIAS
        sub     b                       ; k0 = -exponent(f)
        push    psw
        lxi     h,N2 + V_MAN
        lxi     d,S1
        call    copy_man7
        pop     psw
        push    psw
        lxi     h,S1
        mvi     b,0
        call    ENGINE                  ; WS
        pop     psw
        mov     b,a
        mvi     a,EXP_BIAS - 1
        sub     b
        mov     e,a
        mvi     d,0                     ; exponent -k0 - 1
        lxi     h,N3
        shld    XP
        mvi     b,0
        lxi     h,WS
        call    NORM                    ; N3 = log10 m
        jmp     fl3
fl2:    lxi     h,N3
        mvi     c,V_SIZE
        call    clear_n
fl3:    lxi     h,N4                    ; N4 = from_int(E)
        mvi     c,V_SIZE
        call    clear_n
        lda     LE
        ora     a
        jz      fl4
        call    bin2bcd
        cpi     10h
        jnc     fl3a
        rlc
        rlc
        rlc
        rlc
        sta     N4 + V_MAN
        mvi     a,EXP_BIAS
        sta     N4 + V_EXP
        jmp     fl4
fl3a:   sta     N4 + V_MAN
        mvi     a,EXP_BIAS + 1
        sta     N4 + V_EXP
fl4:    lxi     h,N4
        lxi     d,N3
        call    FADD                    ; E + log10 m, E first
        lda     INV
        ora     a
        jz      fl5
        lxi     h,N4
        call    FNEG
fl5:    lda     NATF
        ora     a
        jz      fl6
        lxi     h,N4
        lxi     d,LOG10E
        call    FDIV
fl6:    lhld    FXP
        lxi     d,N4
        jmp     FMOV

; X = X ^ Y (Functions.md, reference.power; $F89C) with the PC-1211's
; checks: a zero base gives 0 whatever Y (MB03, MB04, MB16), a negative
; base is error 1 (MB01, MB02), Y = 0 gives 1; otherwise 10^(LOG X * Y).
FPWR:
        shld    PX
        xchg
        shld    PY
        lhld    PX
        inr     l
        inr     l
        mov     a,m
        ora     a
        rz                              ; 0 ^ Y = 0 (CY clear)
        lhld    PX
        mov     a,m
        ora     a
        jm      err_ovf                 ; negative base
        lhld    PY
        inr     l
        inr     l
        mov     a,m
        ora     a
        jnz     pw1
        lhld    PX                      ; X ^ 0 = 1
        lxi     d,ONE
        jmp     FMOV
pw1:    lhld    PX
        xchg
        lxi     h,N5
        call    FMOV
        lxi     h,N5
        call    FLOG
        rc
        lhld    PY
        xchg
        lxi     h,N5
        call    FMUL
        rc
        lxi     h,N5
        call    F10X
        rc
        lhld    PX
        lxi     d,N5
        jmp     FMOV

; ---------------------------------------------------------------- ATN, ASN, ACS
; In degrees (Functions.md, reference.arc; $F496 ATN, $F49A ASN, $F492
; ACS). The angle mode is applied by the caller.


; The number at HL (0 < t <= 1) = atan t in degrees: ENGINE on the
; arctangent tables with k0 = -e, normalised with exponent e + 1
; (reference.atan_engine).
atan_num:
        shld    XP
        inr     l
        mov     a,m
        sta     ATE
        inr     l
        lxi     d,S1
        call    copy_man7
        lda     ATE
        mov     b,a
        mvi     a,EXP_BIAS
        sub     b                       ; k0 = -e
        lxi     h,S1
        mvi     b,1
        call    ENGINE
        lda     ATE
        inr     a
        mov     e,a
        mvi     d,0                     ; e + 1
        mvi     b,0
        lxi     h,WS
        jmp     NORM

; X = ATN X, ASN X, ACS X, in the angle mode B (0 DEG, 1 RAD, 2 GRAD;
; the result in degrees is divided by 180/pi or 0.9). ASN, ACS: c = sqrt(1 - x^2) and
; t = |x| / c or c / |x|, a zero divisor gives 90; |x| > 1 is error 1.
; t >= 1: 90 - atan(1/t), through the public subtract (MC28, MC30).
; Negative x: the result negated, and for ACS 180 + it. X is written at
; the end; an error leaves it unchanged.
FATN:
        xra     a
        jmp     arc0
FASN:
        mvi     a,1
        jmp     arc0
FACS:
        mvi     a,2
arc0:   sta     ARCF
        mov     a,b
        sta     AMODE
        shld    FXP
        mov     a,m
        sta     ARSGN
        xchg
        lxi     h,N4
        call    FMOV
        xra     a
        sta     N4                      ; N4 = |x|
        lda     ARCF
        ora     a
        jnz     arc1
        lxi     h,N3                    ; ATN: t = |x|
        lxi     d,N4
        call    FMOV
        jmp     arc_t
arc1:   lxi     h,N4
        lxi     d,ONE
        call    FCMP
        cpi     1
        jz      err_ovf                 ; |x| > 1
        lxi     h,N2
        lxi     d,N4
        call    FMOV
        lxi     h,N2
        lxi     d,N4
        call    FMUL                    ; x^2
        lxi     h,N1
        lxi     d,ONE
        call    FMOV
        lxi     h,N1
        lxi     d,N2
        call    FSUB                    ; 1 - x^2
        lxi     h,N1
        call    FSQR                    ; c
        lda     ARCF
        cpi     1
        jnz     arc2
        lda     N1 + V_MAN              ; ASN: t = |x| / c
        ora     a
        jz      arc_90
        lxi     h,N3
        lxi     d,N4
        call    FMOV
        lxi     h,N3
        lxi     d,N1
        call    FDIV
        jmp     arc_t
arc2:   lda     N4 + V_MAN              ; ACS: t = c / |x|
        ora     a
        jz      arc_90
        lxi     h,N3
        lxi     d,N1
        call    FMOV
        lxi     h,N3
        lxi     d,N4
        call    FDIV
arc_t:  lda     N3 + V_MAN
        ora     a
        jz      arc_0                   ; t = 0: 0
        lda     N3 + V_EXP
        cpi     EXP_BIAS
        jc      arc3                    ; t < 1
        lxi     h,N2                    ; t >= 1: 90 - atan(1/t)
        lxi     d,N3
        call    frecip
        lxi     h,N2
        call    atan_num
        lxi     h,N5
        lxi     d,NINETY
        call    FMOV
        lxi     h,N5
        lxi     d,N2
        call    FSUB
        jmp     arc_sign
arc3:   lxi     h,N3
        call    atan_num
        lxi     h,N5
        lxi     d,N3
        call    FMOV
        jmp     arc_sign
arc_90: lxi     h,N5
        lxi     d,NINETY
        call    FMOV
        jmp     arc_sign
arc_0:  lxi     h,N5
        mvi     c,V_SIZE
        call    clear_n
arc_sign:
        lda     ARSGN
        ora     a
        jp      arc_end
        lxi     h,N5
        call    FNEG
        lda     ARCF
        cpi     2
        jnz     arc_end
        lxi     h,N4                    ; ACS: 180 + (-angle), 180 first
        lxi     d,ONE80
        call    FMOV
        lxi     h,N4
        lxi     d,N5
        call    FADD
        lxi     h,N5
        lxi     d,N4
        call    FMOV
arc_end:
        lxi     h,N5
        call    from_deg
        rc
        lhld    FXP
        lxi     d,N5
        jmp     FMOV

; The number at HL, an angle in degrees, into the angle mode (AMODE):
; RAD divides by 180/pi, GRAD by 0.9 (reference.from_degrees).
from_deg:
        lda     AMODE
        ora     a
        rz
        call    mode_const
        jmp     FDIV

; The number at HL, an angle in the angle mode, into degrees: RAD
; multiplies by 180/pi, GRAD by 0.9 (reference.to_degrees; $F85A).
to_deg:
        lda     AMODE
        ora     a
        rz
        call    mode_const
        jmp     FMUL

; DE -> 180/pi for RAD (AMODE 1), 0.9 for GRAD.
mode_const:
        cpi     1
        lxi     d,R2D
        rz
        lxi     d,GRADK
        ret

; The constant table (AUX_CONST, $FBE9; Functions.md, Constants), as
; windows: log10(1+10^-k) * 10^k for k = 0..11, log10 e, then
; atan(10^-k) in degrees * 10^(k-1) for k = 0..5, then 180/pi * 10^-1.
; ---------------------------------------------------------------- SIN, COS, TAN
; X = SIN X, COS X, TAN X in the angle mode B (0 DEG, 1 RAD, 2 GRAD:
; the angle is first multiplied by 180/pi or 0.9). Functions.md,
; reference.trig and rotate ($F3A2, $F391, $F39E):
; * |x| >= 1 degree: x mod 360 by aligned repeated subtraction keeping
;   all 12 digits (the PC-1211 difference, MC18), in an 8-byte register
;   since a * 10 reaches 15 digits; |x| >= 1E10 is error 1. Then the
;   quadrant by subtracting 90, the octant byte, and a >= 45 becomes
;   90 - a.
; * rotate: PDIV on the arctangent tables, then X = 1, Y = 0 and per
;   count Z = Y, Y += X, X -= Z >> 2k; t = Y / X.
; * TAN: 1/t in odd octants (TAN 90: divide by 0, error 1). SIN, COS:
;   1 or |t| over sqrt(t^2 + 1), with t's sign. A flip bit of the octant
;   byte negates the result.
; X is written at the end; an error leaves it unchanged.
FSIN:
        xra     a
        jmp     trig0
FCOS:
        mvi     a,1
        jmp     trig0
FTAN:
        mvi     a,2
trig0:  sta     TRF
        mov     a,b
        sta     AMODE
        shld    FXP
        xchg
        lxi     h,N4
        call    FMOV                    ; N4 = x
        lxi     h,N4
        call    to_deg
        rc
        lda     N4
        sta     TSGN
        lda     TRF
        cpi     1
        jnz     tr1
        xra     a                       ; COS: no sign, octant 1
        sta     TSGN
        mvi     a,1
        jmp     tr2
tr1:    xra     a
tr2:    sta     OCT
        lda     N4 + V_MAN
        ora     a
        jz      tr_small                ; 0
        lda     N4 + V_EXP
        cpi     EXP_BIAS
        jc      tr_small                ; below 1 degree: no reduction
        cpi     EXP_BIAS + 10
        jnc     err_ovf                 ; 1E10 or more
        sui     EXP_BIAS
        sta     TE                      ; e
        lxi     h,ACC                   ; ACC (8 bytes) = m
        mvi     c,2
        call    clear_n
        lxi     h,ACC + 2
        lxi     d,N4 + V_MAN
        mvi     c,6
        call    copy_n
tr3:    lxi     h,ACC                   ; while a >= 360: a -= 360
        lxi     d,AY360
        mvi     c,8
        call    wcmpn
        jc      tr4
        mvi     c,8
        call    bcd_subn
        jmp     tr3
tr4:    lda     TE                      ; e -= 1; done below 0; a *= 10
        ora     a
        jz      tr5
        dcr     a
        sta     TE
        lxi     h,ACC
        mvi     c,8
        call    nib_shln
        jmp     tr3
tr5:    xra     a                       ; quadrant: subtract 90s
        sta     TQ
tr6:    lxi     h,ACC + 1
        lxi     d,A90
        call    wcmp
        jc      tr7
        mvi     c,7
        call    bcd_subn
        lxi     h,TQ
        inr     m
        jmp     tr6
tr7:    lda     OCT                     ; q = q + oct; oct = q | q << 4
        mov     b,a
        lda     TQ
        add     b
        mov     b,a
        rlc
        rlc
        rlc
        rlc
        ani     0F0h
        ora     b
        sta     OCT
        lxi     h,ACC + 1               ; a >= 45: a = 90 - a, oct + 1
        lxi     d,A45
        call    wcmp
        jc      tr8
        lxi     h,T_MAN
        lxi     d,A90
        mvi     c,7
        call    copy_n
        lxi     h,T_MAN
        lxi     d,ACC + 1
        mvi     c,7
        call    bcd_subn
        lxi     h,ACC + 1
        lxi     d,T_MAN
        mvi     c,7
        call    copy_n
        lxi     h,OCT
        inr     m
tr8:    lxi     h,N3                    ; th = normalize(+, 0, a)
        shld    XP
        lxi     h,ACC + 1
        mvi     b,0
        lxi     d,EXP_BIAS
        call    NORM
        jmp     tr_rot
tr_small:
        lxi     h,N3                    ; th = |x|
        lxi     d,N4
        call    FMOV
        xra     a
        sta     N3
tr_rot: lda     N3 + V_MAN              ; te = exponent of th, 0 for 0
        ora     a
        mvi     a,EXP_BIAS
        jz      tr9
        lda     N3 + V_EXP
tr9:    sta     TE
        mov     b,a
        mvi     a,EXP_BIAS + 1
        sub     b                       ; k0 = 1 - te
        push    psw
        lxi     h,N3 + V_MAN
        lxi     d,S1
        call    copy_man7
        pop     psw
        lxi     h,S1
        mvi     b,1
        call    PDIV                    ; q, on the arctangent tables
        lxi     h,WP                    ; X = 10^12
        mvi     a,12
        mvi     b,1
        call    mkdig
        lxi     h,WS                    ; Y = 0
        mvi     c,7
        call    clear_n
        mvi     a,12
        sta     WJ
tr10:   lda     WJ
        adi     QBUF & 0FFh
        mov     l,a
        mvi     h,QBUF >> 8
        mov     a,m
        sta     CNT
tr11:   lda     CNT
        ora     a
        jz      tr13
        call    level
        call    live
        push    psw                     ; CY: this level updates X
        jnc     tr11a
        add     a
        lxi     d,WS
        call    wshr                    ; WZ = Y >> 2k, before Y changes
tr11a:  lxi     h,WS                    ; Y += X
        lxi     d,WP
        mvi     c,7
        xra     a
        call    bcd_addn
        pop     psw
        jnc     tr12
        lxi     h,WP
        call    wz_sub                  ; X -= Z >> 2k
tr12:   lxi     h,CNT
        dcr     m
        jmp     tr11
tr13:   lda     WJ
        ora     a
        jz      tr14
        dcr     a
        sta     WJ
        lxi     h,WS                    ; Y >> 1 between levels
        mvi     b,0
        mvi     c,7
        call    nib_shrn
        jmp     tr10
tr14:   lxi     h,N1                    ; N1 = normalize(+, te - 1, Y)
        shld    XP
        lda     TE
        dcr     a
        mov     e,a
        mvi     d,0
        mvi     b,0
        lxi     h,WS
        call    NORM
        lxi     h,N2                    ; N2 = normalize(+, 0, X)
        shld    XP
        mvi     b,0
        lxi     d,EXP_BIAS
        lxi     h,WP
        call    NORM
        lxi     h,N1
        lxi     d,N2
        call    FDIV                    ; t
        rc
        lda     N1 + V_MAN              ; t takes the angle's sign
        ora     a
        jz      tr15
        lda     TSGN
        ani     SIGN_NEG
        sta     N1
tr15:   lda     TRF
        cpi     2
        jnz     tr_sc
        lda     OCT                     ; TAN
        ani     1
        jz      tr16
        lxi     h,N2
        lxi     d,N1
        call    frecip                  ; 1 / t
        rc
        lxi     h,N1
        lxi     d,N2
        call    FMOV
tr16:   lda     OCT
        ani     10h
        jmp     tr_flip
tr_sc:  lxi     h,N2                    ; SIN, COS: c = sqrt(t^2 + 1)
        lxi     d,N1
        call    FMOV
        lxi     h,N2
        lxi     d,N1
        call    FMUL
        rc
        lxi     h,N2
        lxi     d,ONE
        call    FADD
        rc
        lxi     h,N2
        call    FSQR
        lda     OCT                     ; 1 or |t|, over c
        ani     1
        lxi     d,ONE
        jnz     tr17
        lxi     d,N1
tr17:   lxi     h,N3
        call    FMOV
        xra     a
        sta     N3
        lxi     h,N3
        lxi     d,N2
        call    FDIV
        rc
        lda     N3 + V_MAN              ; with t's sign
        ora     a
        jz      tr18
        lda     N1
        sta     N3
tr18:   lxi     h,N1
        lxi     d,N3
        call    FMOV
        lda     OCT
        ani     20h
tr_flip:
        jz      tr_end
        lxi     h,N1
        call    FNEG
tr_end: lhld    FXP
        lxi     d,N1
        jmp     FMOV

; ---------------------------------------------------------------- DEG, DMS, PI
; Built from the operations (Functions.md, reference.deg_, dms_; $F531,
; $F564). DEG: dd.mmss to degrees, (mm + ss.ss / 60) / 60 + d. DMS:
; degrees to dd.mmss, the same with 60 and 100 exchanged. The integer
; part is the second operand of the last add, so the fraction is the one
; shifted and the add bug cannot fire (MD10). The sign stays outside
; (MD09). X is written at the end; an error leaves it unchanged.
FDEG:
        shld    FXP
        lxi     h,HUNDRED
        lxi     d,SIXTY
        jmp     dd0
FDMS:
        shld    FXP
        lxi     h,SIXTY
        lxi     d,HUNDRED
dd0:    shld    PX                      ; K1: the fraction is multiplied by it
        xchg
        shld    PY                      ; K2: and divided by it
        lhld    FXP
        mov     a,m
        sta     ARSGN
        xchg
        lxi     h,N1
        call    FMOV
        xra     a
        sta     N1                      ; a = |x|
        lxi     h,N2
        lxi     d,N1
        call    FMOV
        lxi     h,N2
        call    FINT                    ; d = INT a
        lxi     h,N3
        lxi     d,N1
        call    FMOV
        lxi     h,N3
        lxi     d,N2
        call    FSUB                    ; a - d
        lhld    PX
        xchg
        lxi     h,N3
        call    FMUL                    ; f = (a - d) * K1
        rc
        lxi     h,N4
        lxi     d,N3
        call    FMOV
        lxi     h,N4
        call    FINT                    ; mm = INT f
        lxi     h,N3
        lxi     d,N4
        call    FSUB                    ; f - mm
        lhld    PX
        xchg
        lxi     h,N3
        call    FMUL                    ; ss = (f - mm) * K1
        rc
        lhld    PY
        xchg
        lxi     h,N3
        call    FDIV                    ; ss / K2
        lxi     h,N4
        lxi     d,N3
        call    FADD                    ; mm + ss / K2, mm first
        lhld    PY
        xchg
        lxi     h,N4
        call    FDIV                    ; / K2
        lxi     h,N4
        lxi     d,N2
        call    FADD                    ; + d, d second
        rc
        lda     ARSGN
        ora     a
        jp      dd1
        lxi     h,N4
        call    FNEG
dd1:    lhld    FXP
        lxi     d,N4
        jmp     FMOV

; X = pi, 3.14159265359: rounded, as on the PC-1500 (MD01).
FPI:
        lxi     d,PI
        jmp     FMOV

; Number constants and the table share one page: values are read with
; INR E / INR L, so none may cross a 256-byte boundary (Placement).
        if      (($ & 0FFh) + 94 + 140) > 100h
        align   100h
        endif
ONE:    db      00h, EXP_BIAS, 10h, 00h, 00h, 00h, 00h, 00h
LOG10E: db      00h, EXP_BIAS - 1, 43h, 42h, 94h, 48h, 19h, 03h   ; $FC60
NINETY: db      00h, EXP_BIAS + 1, 90h, 00h, 00h, 00h, 00h, 00h
ONE80:  db      00h, EXP_BIAS + 2, 18h, 00h, 00h, 00h, 00h, 00h
R2D:    db      00h, EXP_BIAS + 1, 57h, 29h, 57h, 79h, 51h, 31h   ; 180/pi, $FC98
GRADK:  db      00h, EXP_BIAS - 1, 90h, 00h, 00h, 00h, 00h, 00h   ; 0.9 degree per grad
AY360:  db      00h, 36h, 00h, 00h, 00h, 00h, 00h, 00h            ; 360 * 10^11, 16 digits
A90:    db      09h, 00h, 00h, 00h, 00h, 00h, 00h                 ; 90 * 10^11, a window
A45:    db      04h, 50h, 00h, 00h, 00h, 00h, 00h                 ; 45 * 10^11
PI:     db      00h, EXP_BIAS, 31h, 41h, 59h, 26h, 53h, 59h       ; MD01: rounded
HUNDRED:db      00h, EXP_BIAS + 2, 10h, 00h, 00h, 00h, 00h, 00h
SIXTY:  db      00h, EXP_BIAS + 1, 60h, 00h, 00h, 00h, 00h, 00h
TABLE:
        db      00h, 30h,10h,29h,99h,56h,64h
        db      00h, 41h,39h,26h,85h,15h,82h
        db      00h, 43h,21h,37h,37h,82h,64h
        db      00h, 43h,40h,77h,47h,93h,19h
        db      00h, 43h,42h,72h,76h,86h,27h
        db      00h, 43h,42h,92h,31h,04h,45h
        db      00h, 43h,42h,94h,26h,47h,56h
        db      00h, 43h,42h,94h,46h,01h,89h
        db      00h, 43h,42h,94h,47h,97h,32h
        db      00h, 43h,42h,94h,48h,16h,86h
        db      00h, 43h,42h,94h,48h,18h,82h
        db      00h, 43h,42h,94h,48h,19h,01h
        db      00h, 43h,42h,94h,48h,19h,03h
        db      00h, 45h,00h,00h,00h,00h,00h
        db      00h, 57h,10h,59h,31h,37h,50h
        db      00h, 57h,29h,38h,69h,76h,83h
        db      00h, 57h,29h,57h,60h,41h,45h
        db      00h, 57h,29h,57h,79h,32h,21h
        db      00h, 57h,29h,57h,79h,51h,11h
        db      00h, 57h,29h,57h,79h,51h,31h
