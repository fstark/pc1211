; A test of fdc.asm on the real Portal: reading, writing and reading back
; a track of the disk it boots from. mkdisk.py OUT.img fdtest.asm puts it
; on a disk the boot ROM loads.
;
; In turn, each shown on the display:
;   READ   track 0, sector 1
;   SAVE   track 39 read, its 16 sectors kept in memory
;   WRITE  track 39 written with a pattern (sector s, byte i: s XOR i)
;   CHECK  track 39 read back and compared (a difference: the sector,
;          the byte's index and what it reads, in hex)
;   BACK   track 39 written back as it was
; then FLOPPY OK, or the step that failed: its track, sector and the
; 765's ST0 ST1 ST2 in hex (CHECK: the first byte that differs). The
; motor (port 11H 30H) stops 3 s after the last sector.

        cpu     8085undoc
STACK   equ     0F000h
FD_RAM  equ     2000h                   ; fdc.asm's
SEC     equ     2022h                   ; the sector of a step
BUF     equ     2100h                   ; a sector
KEEP    equ     3000h                   ; track 39, 4 KB
VECTORS equ     0FE0h                   ; the 8259's CALLs, 4 bytes apart
T_TEST  equ     39

P_KEY   equ     11h
P_DISP  equ     9Fh                     ; the leftmost cell; the rightmost 80H
P_PIC0  equ     60h
P_PIC1  equ     61h
P_PITC  equ     73h
P_PIT0  equ     70h
P_PIT1  equ     71h

        org     1000h
ENTRY:  di
        lxi     sp,STACK
        xra     a
        out     P_KEY
        call    FDINIT
        lxi     h,VECTORS + 7*4         ; IR7: the tick, as pc1211.asm
        mvi     m,0C3h
        inx     h
        mvi     m,TICK & 0FFh
        inx     h
        mvi     m,TICK >> 8
        mvi     a,0F6h
        out     P_PIC0
        mvi     a,VECTORS >> 8
        out     P_PIC1
        mvi     a,7Fh
        out     P_PIC1
        mvi     a,34h
        out     P_PITC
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

        lxi     h,S_READ                ; READ: track 0, sector 1
        call    show
        mvi     b,0
        mvi     c,1
        lxi     h,BUF
        call    FDREAD
        lxi     h,S_READ
        jc      failed

        lxi     h,S_SAVE                ; SAVE: track 39 kept
        call    show
        lxi     d,KEEP
        lxi     h,FDREAD
        call    track
        lxi     h,S_SAVE
        jc      failed

        lxi     h,S_WRITE               ; WRITE: the pattern
        call    show
        mvi     a,1
wr1:    sta     SEC
        call    pattern
        lda     SEC
        mov     c,a
        mvi     b,T_TEST
        lxi     h,BUF
        call    FDWRITE
        lxi     h,S_WRITE
        jc      failed
        lda     SEC
        inr     a
        cpi     17
        jc      wr1

        lxi     h,S_CHECK               ; CHECK: read back
        call    show
        mvi     a,1
ck1:    sta     SEC
        mov     c,a
        mvi     b,T_TEST
        lxi     h,BUF
        call    FDREAD
        lxi     h,S_CHECK
        jc      failed
        lxi     h,BUF
        mvi     b,0
ck2:    mov     a,b
        mov     c,a
        lda     SEC
        xra     c
        cmp     m
        jnz     differs
        inx     h
        inr     b
        jnz     ck2
        lda     SEC
        inr     a
        cpi     17
        jc      ck1

        lxi     h,S_BACK                ; BACK: as it was
        call    show
        lxi     d,KEEP
        lxi     h,FDWRITE
        call    track
        lxi     h,S_BACK
        jc      failed
        lxi     h,S_OK
        call    show
        jmp     $

; The 256 bytes of sector SEC's pattern into BUF.
pattern:
        lxi     h,BUF
        mvi     b,0
pa1:    lda     SEC
        xra     b
        mov     m,a
        inx     h
        inr     b
        jnz     pa1
        ret

; Track 39's 16 sectors, at DE on, read or written by the routine at HL.
track:  shld    tr3 + 1
        mvi     a,1
tr1:    sta     SEC
        push    d
        mov     c,a
        mvi     b,T_TEST
        xchg
tr3:    call    0                       ; FDREAD or FDWRITE (set above)
        pop     d
        rc
        lxi     h,256
        dad     d
        xchg
        lda     SEC
        inr     a
        cpi     17
        jc      tr1
        ora     a
        ret

; Step HL failed: its name, track, sector, ST0 ST1 ST2.
failed: call    show
        mvi     b,6
        lda     FD_CMD                  ; the track and sector fdc.asm
        call    hex                     ; last used
        inr     b
        lda     FD_CMD + 1
        call    hex
        inr     b
        lda     FD_ST0
        call    hex
        inr     b
        lda     FD_ST1
        call    hex
        inr     b
        lda     FD_ST2
        call    hex
        jmp     $

; CHECK: sector SEC differs at byte B, which reads (HL): the three.
differs:
        mov     d,m
        mov     e,b
        lxi     h,S_DIFF
        call    show
        mvi     b,17
        lda     SEC
        call    hex
        inr     b
        mov     a,e
        call    hex
        inr     b
        mov     a,d
        call    hex
        jmp     $

; The text at HL (0-ended) on the 32 cells, blanks after.
show:   mvi     b,0
sh1:    mov     a,m
        inx     h
        ora     a
        jz      sh2
        call    cell
        inr     b
        jmp     sh1
sh2:    mov     a,b
        cpi     32
        rnc
        mvi     a,' '
        call    cell
        inr     b
        jmp     sh2

; A in hex in cells B and B+1; B after them.
hex:    push    psw
        rrc
        rrc
        rrc
        rrc
        call    hex1
        pop     psw
hex1:   ani     0Fh
        adi     '0'
        cpi     '9' + 1
        jc      hex2
        adi     7
hex2:   call    cell
        inr     b
        ret

; Character A in column B (0 the leftmost).
cell:   push    psw
        mvi     a,P_DISP
        sub     b
        sta     cl1 + 1
        pop     psw
cl1:    out     P_DISP
        ret

TICK:   push    psw
        push    h
        call    FDTICK
        mvi     a,20h
        out     P_PIC0
        pop     h
        pop     psw
        ei
        ret

S_READ:  db     "READ  ",0
S_SAVE:  db     "SAVE  ",0
S_WRITE: db     "WRITE ",0
S_CHECK: db     "CHECK ",0
S_BACK:  db     "BACK  ",0
S_DIFF:  db     "CHECK DIFFERS:",0
S_OK:    db     "FLOPPY OK: READ WRITE CHECK",0

        include "fdc.asm"
