; The value layout, 8 bytes, used everywhere (math/Core.md).
; No value crosses a 256-byte boundary.

V_TYPE          equ     0               ; type and sign
V_EXP           equ     1               ; number: exponent + EXP_BIAS, 0 for zero
V_MAN           equ     2               ; number: 6 bytes, 12 digits packed BCD, MSB first
V_SIZE          equ     8

SIGN_NEG        equ     80h             ; V_TYPE bit 7: negative number
TYPE_MASK       equ     7Fh             ; V_TYPE bits 0-6: 0 for a number
EXP_BIAS        equ     128

ERR_OVERFLOW    equ     1               ; error codes shown on the display
ERR_FORMAT      equ     6               ; a number does not fit a USING mask
