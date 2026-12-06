; The PC-1211 on the Micral Portal: the numeric core, basic and the machine
; layer at 1000H, under the Portal's hardware layer (Machine.md section 1):
; the KR3600 keyboard, the 32 DL1416T cells, the 8253 ticking on the 8259's
; IR7. mkdisk.py puts it on a disk the boot ROM loads (Portal.md).

        cpu     8085undoc
CORE_RAM        equ     0E000h          ; the core's scratch, one page
BAS_RAM         equ     0A000h          ; basic's scratch, 1024 bytes
MRAM            equ     0B000h          ; the machine's scratch, 1024 bytes
IMG             equ     0C000h          ; the PC-1211 RAM image, 1792 bytes
HRAM            equ     0D000h          ; this layer's
STACK           equ     0F000h

VECTORS         equ     0FE0h           ; the 8259's CALLs, 4 bytes apart
        org     1000h
        include "core.asm"
        include "basic.asm"
        include "machine.asm"

; ---------------------------------------------------------------- RAM
pt_MS           equ     HRAM                    ; word: milliseconds
pt_PEND         equ     HRAM + 2                ; a key after SHFT, or 0
pt_CURC         equ     HRAM + 3                ; cursor column, FFH none
pt_CURK         equ     HRAM + 4                ; its kind
pt_PHASE        equ     HRAM + 5                ; the blink: 0 the cell, 2 the cursor
pt_BASE         equ     HRAM + 6                ; word: when the cursor was last shown
pt_DBUF         equ     HRAM + 8                ; the 24 cells shown, as characters

; ---------------------------------------------------------------- ports
P_KST   equ     10h                     ; keyboard status: bit 0 a key
P_KEY   equ     11h                     ; keyboard data
P_PIC0  equ     60h
P_PIC1  equ     61h
P_PITC  equ     73h                     ; 8253 control
P_PIT0  equ     70h
P_PIT1  equ     71h
P_DISP  equ     9Fh                     ; the leftmost cell; the rightmost 80H

ENTRY:  di
        lxi     sp,STACK
        xra     a
        out     P_KEY
        lxi     h,0
        shld    pt_MS
        shld    pt_BASE
        sta     pt_PEND
        sta     pt_PHASE
        dcr     a
        sta     pt_CURC
        lxi     h,VECTORS + 7*4         ; IR7: the tick
        mvi     m,0C3h
        inx     h
        mvi     m,TICK & 0FFh
        inx     h
        mvi     m,TICK >> 8
        mvi     a,0F6h                  ; ICW1: A7-A5 111, interval 4, single, edge
        out     P_PIC0
        mvi     a,VECTORS >> 8          ; ICW2
        out     P_PIC1
        mvi     a,7Fh                   ; IR7 only
        out     P_PIC1
        mvi     a,34h                   ; counters 0 and 1: rate generators /100,
        out     P_PITC                  ; as Prologue sets them (100 a second)
        mvi     a,100
        out     P_PIT0
        xra     a
        out     P_PIT0
        mvi     a,74h
        out     P_PITC
        mvi     a,100
        out     P_PIT1
        xra     a
        out     P_PIT1
        ei
        jmp     MSTART

; IR7, 100 times a second: 10 milliseconds more.
TICK:   push    psw
        push    h
        lhld    pt_MS
        mvi     a,10
        add     l
        mov     l,a
        jnc     pt_tk1
        inr     h
pt_tk1:    shld    pt_MS
        mvi     a,20h                   ; non-specific EOI
        out     P_PIC0
        pop     h
        pop     psw
        ei
        ret

; A = a key or 0. A typed second function gives SHFT, then its key.
HKEY:   push    h
        call    pt_blink
        lda     pt_PEND
        ora     a
        jz      pt_hk1
        push    psw
        xra     a
        sta     pt_PEND
        pop     psw
        pop     h
        ret
pt_hk1:    in      P_KST
        rrc
        jnc     pt_hk3                     ; none
        in      P_KEY
        ani     7Fh
        push    d
        mov     e,a
        mvi     d,0
        lxi     h,SHKT
        dad     d
        mov     a,m                     ; SHFT first?
        lxi     h,KEYT
        dad     d
        pop     d
        ora     a
        mov     a,m
        jz      pt_hk2
        sta     pt_PEND
        mvi     a,0F3h                  ; SHFT
pt_hk2:    pop     h
        ora     a
        ret
pt_hk3:    xra     a
        pop     h
        ret

; HL += A.
pt_index:  add     l
        mov     l,a
        rnc
        inr     h
        ret

; HL = milliseconds.
HTIME:  lhld    pt_MS
        ret

HBEEP:  ret                             ; no beeper known

HHELD:  ora     a                       ; cannot tell: released
        ret

; Show 24 cells at HL, the annunciators D, the cursor at E of kind C.
HSHOW:  push    psw
        push    b
        push    d
        push    h
        mov     a,e
        sta     pt_CURC
        mov     a,c
        sta     pt_CURK
        xchg                            ; DE cells
        mvi     c,0                     ; C counts the columns
pt_hs1:    ldax    d
        cpi     80h
        jc      pt_hs2
        mvi     a,7Fh                   ; '?'
pt_hs2:    lxi     h,ASCT
        call    pt_index
        mov     a,m
        lxi     h,pt_DBUF
        push    psw
        mov     a,c
        call    pt_index
        pop     psw
        mov     m,a
        mov     b,c
        call    pt_cell
        inx     d
        inr     c
        mov     a,c
        cpi     24
        jnz     pt_hs1
        pop     h                       ; the annunciators, from D
        pop     d
        push    d
        push    h
        mvi     b,24
        mov     a,d
        ani     01h
        mvi     a,' '
        jz      pt_hs3
        mvi     a,'S'
pt_hs3:    call    pt_cell
        inr     b
        mov     a,d                     ; the mode: bits 4-7
        lxi     h,pt_MODES
        call    pt_word3
        mvi     a,' '
        call    pt_cell
        inr     b
        mov     a,d                     ; the angle: bits 1-3, as bits 5-7
        add     a
        add     a
        add     a
        add     a
        lxi     h,pt_ANGLES
        call    pt_word3
        lhld    pt_MS                      ; the cursor shows at once
        shld    pt_BASE
        mvi     a,2
        sta     pt_PHASE
        call    pt_curs
        pop     h
        pop     d
        pop     b
        pop     psw
        ret

; The 3 letters at HL of the first bit set in A's bits 4-7 (4 entries,
; then blanks), in columns B on.
pt_word3:  mvi     e,4
pt_w31:    ral
        jc      pt_w33
        inx     h
        inx     h
        inx     h
        dcr     e
        jnz     pt_w31
pt_w33:    mvi     e,3
pt_w34:    mov     a,m
        call    pt_cell
        inx     h
        inr     b
        dcr     e
        jnz     pt_w34
        ret

pt_MODES:  db      "RSVPRORUNDEF   "       ; bit 7 RESERVE, 6 PRO, 5 RUN, 4 DEF
pt_ANGLES: db      "GRARADDEG      "       ; bit 3 GRAD, 2 RAD, 1 DEG (as bits 7-5)

; Character A in column B (0 the leftmost).
pt_cell:   push    psw
        mvi     a,P_DISP
        sub     b
        sta     pt_cl1 + 1
        pop     psw
pt_cl1:    out     P_DISP                  ; the port is set above
        ret

; The blink, when waiting for a key: about half a second on, half off,
; from the last HSHOW on.
pt_blink:  push    psw
        push    d
        lhld    pt_BASE
        xchg
        lhld    pt_MS
        mov     a,l
        sub     e
        mov     a,h
        sbb     d                       ; the high byte of pt_MS - pt_BASE
        ani     02h                     ; 512 ms
        xri     02h                     ; 2 on, 0 off
        lxi     h,pt_PHASE
        cmp     m
        jz      pt_bl1
        mov     m,a
        call    pt_curs
pt_bl1:    pop     d
        pop     psw
        ret

; Draw the cursor's cell as pt_PHASE says.
pt_curs:   push    psw
        push    b
        lda     pt_CURC
        cpi     24
        jnc     pt_cu2                     ; none
        mov     b,a
        lxi     h,pt_DBUF
        call    pt_index
        mov     a,m                     ; the cell
        mov     c,a
        lda     pt_PHASE
        ora     a
        mov     a,c
        jz      pt_cu1
        lda     pt_CURK
        lxi     h,pt_CURSORS
        call    pt_index
        mov     a,m
pt_cu1:    call    pt_cell
pt_cu2:    pop     b
        pop     psw
        ret

pt_CURSORS: db     "_#["                   ; underscore, block, insertion frame

; PC-1211 code -> the DL1416T character (codes 80H up: ?)
ASCT    db      020h,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh
        db      03Fh,020h,022h,03Fh,021h,023h,025h,05Ch,024h,05Bh,05Dh,02Ch,03Bh,03Ah,040h,026h
        db      03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh
        db      028h,029h,03Eh,03Ch,03Dh,02Bh,02Dh,02Ah,02Fh,05Eh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh
        db      030h,031h,032h,033h,034h,035h,036h,037h,038h,039h,02Eh,045h,023h,05Bh,05Fh,03Fh
        db      03Fh,041h,042h,043h,044h,045h,046h,047h,048h,049h,04Ah,04Bh,04Ch,04Dh,04Eh,04Fh
        db      050h,051h,052h,053h,054h,055h,056h,057h,058h,059h,05Ah,03Fh,03Fh,03Fh,03Fh,03Fh
        db      03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh

; ASCII -> PC-1211 key code, 0 none
KEYT    db      000h,000h,000h,0F8h,0F7h,0F4h,0F3h,0FAh,0F6h,0F2h,0F0h,000h,000h,0F0h,000h,000h
        db      000h,000h,000h,0F6h,000h,000h,0FBh,000h,0F5h,000h,000h,0F1h,000h,000h,000h,000h
        db      011h,061h,067h,055h,062h,064h,0F3h,000h,030h,031h,037h,035h,05Fh,036h,04Ah,038h
        db      040h,041h,042h,043h,044h,045h,046h,047h,048h,049h,059h,060h,030h,034h,031h,065h
        db      04Bh,051h,052h,053h,054h,055h,056h,057h,058h,059h,05Ah,05Bh,05Ch,05Dh,05Eh,05Fh
        db      060h,061h,062h,063h,064h,065h,066h,067h,068h,069h,06Ah,0F4h,01Ah,01Ah,01Ah,000h
        db      04Bh,051h,052h,053h,054h,055h,056h,057h,058h,059h,05Ah,05Bh,05Ch,05Dh,05Eh,05Fh
        db      060h,061h,062h,063h,064h,065h,066h,067h,068h,069h,06Ah,000h,000h,000h,0F4h,0FAh

; ASCII -> 1: SHFT first (a second function)
SHKT    db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h
        db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h
        db      000h,001h,001h,001h,001h,001h,000h,000h,000h,000h,000h,000h,001h,000h,000h,000h
        db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,001h,001h,001h,000h,001h,001h
        db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h
        db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,001h,000h,000h,001h,000h
        db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h
        db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,001h,000h

