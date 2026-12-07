; The Portal's floppy drive 0, polled: the µPD765 at 50H (status) and
; 51H (data), its data through the 8257's channel 0, the motor on port
; 11H. The boot ROM's way, read from its code (Portal.md section 3):
; Specify 03 53 30, 256-byte MFM sectors, the DMA's mode E5H, the motor's
; 30H and its spin-up delay. The ROM waits for the 765's interrupt (IR6);
; this polls the status register instead, so IR6 stays masked.
;
; The including file defines FD_RAM (26 bytes) and calls FDTICK every
; 10 ms. Entry points (all registers but SP changed):
;   FDINIT   at start: the track not known, the motor's count at 0
;   FDREAD   track B (0-39), sector C (1-16) into the 256 bytes at HL
;   FDWRITE  the 256 bytes at HL to track B, sector C
; both: CY set if it failed after 3 tries 0.3 s apart, FD_ST0-FD_ST2
; its status.
;   FDTICK   the motor off 3 s after the last sector

P_FST   equ     50h                     ; the 765's main status
P_FDT   equ     51h                     ; its data
P_DADR  equ     40h                     ; the 8257: channel 0's address,
P_DCNT  equ     41h                     ; its count,
P_DMOD  equ     48h                     ; the mode
P_CTL   equ     11h                     ; bits 4-5: the motor (guess)
FD_MOTON equ    30h                     ; what the ROM writes before booting

FD_TRK  equ     FD_RAM                  ; the head's track, FFH not known
FD_SPEC equ     FD_RAM + 1              ; Specify sent
FD_MOT  equ     FD_RAM + 2              ; word: ticks until the motor stops
FD_TRIES  equ     FD_RAM + 4
FD_OP   equ     FD_RAM + 5              ; 46H read, 45H write
FD_ST0  equ     FD_RAM + 6              ; the last result: ST0 (or ST0 and
FD_ST1  equ     FD_RAM + 7              ; PCN of a Sense Interrupt Status),
FD_ST2  equ     FD_RAM + 8              ; ST1, ST2, C, H, R, N
FD_CMD  equ     FD_RAM + 13             ; track, sector, buffer (word)

FDINIT: mvi     a,0FFh
        sta     FD_TRK
        xra     a
        sta     FD_SPEC
        lxi     h,0
        shld    FD_MOT
        ret

FDTICK: lhld    FD_MOT
        mov     a,h
        ora     l
        rz
        dcx     h
        shld    FD_MOT
        mov     a,h
        ora     l
        rnz
        out     P_CTL                   ; A = 0: off
        ret

FDREAD: mvi     a,46h                   ; MFM read data
        jmp     fd_rw
FDWRITE:
        mvi     a,45h                   ; MFM write data
fd_rw:  sta     FD_OP
        mov     a,b
        sta     FD_CMD
        mov     a,c
        sta     FD_CMD + 1
        shld    FD_CMD + 2
        mvi     a,3
        sta     FD_TRIES
fd_try: call    fd_on
        call    fd_seek
        jc      fd_again
        call    fd_xfer
        rnc
fd_again:
        mvi     a,0FFh                  ; recalibrate before the next try,
        sta     FD_TRK                  ; 0.3 s on (the drive not ready
        lxi     h,FD_TRIES              ; yet: the ROM tries for ever)
        dcr     m
        stc
        rz
        lxi     d,4000h
        call    fd_wait
        jmp     fd_try

; Wait DE times 56 cycles (the ROM's loop): 4000H 0.3 s at 3 MHz.
fd_wait:
        xthl
        xthl
        dcx     d
        mov     a,e
        ora     d
        jnz     fd_wait
        ret

; The motor on, spun up if it was off; 3 s more before it stops.
fd_on:  lhld    FD_MOT
        mov     a,h
        ora     l
        lxi     h,300
        shld    FD_MOT
        rnz
        mvi     a,FD_MOTON
        out     P_CTL
        lxi     d,84C6h                 ; the ROM's delay (F899H): 0.6 s at
        call    fd_wait                 ; 3 MHz
        lda     FD_SPEC
        ora     a
        rnz
        inr     a
        sta     FD_SPEC
        lxi     h,fd_specify
        mvi     c,3
        call    fd_out
        mvi     b,8                     ; then what the 765 still had to
fo3:    push    b                       ; say (ready changes, the ROM's
        lxi     h,fd_sis                ; last seek): until 80H, nothing
        mvi     c,1
        call    fd_out
        call    fd_in
        pop     b
        lda     FD_ST0
        cpi     80h
        rz
        dcr     b
        jnz     fo3
        ret

fd_specify:
        db      03h, 53h, 30h           ; step 5, unload 3, load 18H; DMA

; The head on track FD_CMD (recalibrated first if not known).
fd_seek:
        lda     FD_TRK
        cpi     0FFh
        jnz     fs1
        lxi     h,fd_recal
        mvi     c,2
        call    fd_out
        call    fd_sense
        rc
        xra     a
        sta     FD_TRK
        call    fd_settle
fs1:    lda     FD_CMD
        lxi     h,FD_TRK
        cmp     m
        rz
        sta     fd_seekc + 2
        lxi     h,fd_seekc
        mvi     c,3
        call    fd_out
        call    fd_sense
        rc
        lda     FD_ST1                  ; PCN: where the head is
        lxi     h,FD_CMD
        cmp     m
        jz      fs2
        stc
        ret
fs2:    sta     FD_TRK
fd_settle:
        lxi     d,0400h                 ; the head settles: 20 ms
        call    fd_wait
        ora     a
        ret

fd_recal:
        db      07h, 00h                ; recalibrate drive 0
fd_seekc:
        db      0Fh, 00h, 00h           ; seek drive 0 (the track set here)

; Sense Interrupt Status until the seek ends: 80H is nothing yet, C0H-C3H
; a drive's ready line that changed (not this seek's), then ST0 with
; seek end (20H), normal when its bits 7-6 are 0 (the ROM looks at those
; only). CY set if it ended badly or never did.
fd_sense:
        lxi     d,0
fe1:    push    d
        lxi     h,fd_sis
        mvi     c,1
        call    fd_out
        call    fd_in
        pop     d
        lda     FD_ST0
        cpi     80h
        jz      fe3
        ani     0C0h
        cpi     0C0h
        jz      fe3
        lda     FD_ST0
        ani     20h
        jz      fe3
        lda     FD_ST0
        ani     0C0h
        rz
        stc
        ret
fe3:    dcx     d
        mov     a,d
        ora     e
        jnz     fe1
        stc
        ret

fd_sis: db      08h

; One sector, track and head where they should be: the DMA set, the
; command sent, its result read. CY set unless it ended normally (or
; past its end of track with nothing else wrong: the sector is EOT, for a
; 765 whose TC would not come).
fd_xfer:
        lxi     h,300                   ; 3 s more
        shld    FD_MOT
        mvi     a,0E4h                  ; channel 0 off (the flip-flop
        out     P_DMOD                  ; reset), channel 2 as the ROM
        lhld    FD_CMD + 2              ; leaves it
        mov     a,l
        out     P_DADR
        mov     a,h
        out     P_DADR
        mvi     a,0FFh                  ; 256 bytes
        out     P_DCNT
        lda     FD_OP
        cpi     46h
        mvi     a,40h                   ; read: the DMA writes memory
        jz      fx1
        mvi     a,80h                   ; write: it reads memory
fx1:    out     P_DCNT
        mvi     a,0E5h
        out     P_DMOD
        lxi     h,FD_CMD + 4            ; the 9 bytes
        lda     FD_OP
        mov     m,a
        inx     h
        mvi     m,00h                   ; head 0, drive 0
        inx     h
        lda     FD_CMD
        mov     m,a                     ; C
        inx     h
        mvi     m,00h                   ; H
        inx     h
        lda     FD_CMD + 1
        mov     m,a                     ; R
        inx     h
        mvi     m,01h                   ; N: 256 bytes
        inx     h
        mov     m,a                     ; EOT: this sector
        inx     h
        mvi     m,20h                   ; GPL, as the ROM
        inx     h
        mvi     m,00h                   ; DTL (N is not 0: unused)
        lxi     h,FD_CMD + 4
        mvi     c,9
        call    fd_out
        call    fd_in
        rc
        lda     FD_ST0
        ani     0C0h
        rz
        cpi     40h                     ; abnormal: only "end of cylinder"?
        stc
        rnz
        lda     FD_ST1
        cpi     80h
        stc
        rnz
        lda     FD_ST2
        ora     a
        rz
        stc
        ret

; The C command bytes at HL to the 765: each when it asks for one.
fd_out: lxi     d,0                     ; not busy first (a few s)
fo0:    in      P_FST
        ani     10h
        jz      fo2
        dcx     d
        mov     a,d
        ora     e
        jnz     fo0
        stc
        ret
fo2:    call    fd_rqm
        rc
        ani     40h                     ; it reads (DIO 0)?
        stc
        rnz
        mov     a,m
        out     P_FDT
        inx     h
        dcr     c
        jnz     fo2
        ora     a
        ret

; The result bytes into FD_ST0 on, until the 765 is no longer busy. CY
; set if it never ends (no disk, no index).
fd_in:  lxi     h,FD_ST0
        mvi     c,8                     ; at most 7, kept
fi1:    call    fd_rqm
        rc
        mov     b,a
        ani     10h
        rz                              ; done (CY clear)
        mov     a,b
        ani     40h
        jz      fi1                     ; it wants a byte: never here
        in      P_FDT
        dcr     c
        jz      fi1
        mov     m,a
        inx     h
        jmp     fi1

; Wait for the 765's RQM: A = its status. CY set after about 5 s.
fd_rqm: push    d
        push    b
        lxi     d,0
        mvi     b,4
fr1:    in      P_FST
        ora     a
        jm      fr2                     ; RQM
        dcx     d
        mov     a,d
        ora     e
        jnz     fr1
        dcr     b
        jnz     fr1
        stc
fr2:    pop     b
        pop     d
        ret
