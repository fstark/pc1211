; The PC-1211 on the Micral Portal: the numeric core, basic and the machine
; layer at 1000H, under the Portal's hardware layer (Machine.md section 1):
; the KR3600 keyboard, the 32 DL1416T cells, the 8253 ticking on the 8259's
; IR7, the floppy for the tape's files (fdc.asm). mkdisk.py puts it on a
; disk the boot ROM loads (Portal.md).

        cpu     8085undoc
CORE_RAM        equ     0E000h          ; the core's scratch, one page
BAS_RAM         equ     0A000h          ; basic's scratch, 1024 bytes
MRAM            equ     0B000h          ; the machine's scratch, 1024 bytes
IMG             equ     0C000h          ; the PC-1211 RAM image, 1792 bytes
HRAM            equ     0D000h          ; this layer's
TBUF            equ     9800h           ; the machine's file buffer, 2 KB
STACK           equ     0F000h

VECTORS         equ     0FE0h           ; the 8259's CALLs, 4 bytes apart
        org     1000h
        include "core.asm"
        include "basic.asm"
        include "machine.asm"
        include "fdc.asm"

; ---------------------------------------------------------------- RAM
pt_MS           equ     HRAM                    ; word: milliseconds
pt_PEND         equ     HRAM + 2                ; a key after SHFT, or 0
pt_CURC         equ     HRAM + 3                ; cursor column, FFH none
pt_CURK         equ     HRAM + 4                ; its kind
pt_PHASE        equ     HRAM + 5                ; the blink: 0 the cell, 2-3 the cursor
pt_BASE         equ     HRAM + 6                ; word: when the cursor was last shown
pt_DBUF         equ     HRAM + 8                ; the 24 cells shown, as characters
pt_SHADOW       equ     HRAM + 32               ; the 32 cells as last written
pt_SAVE         equ     HRAM + 64               ; the 32 cells under the help
pt_PAR          equ     HRAM + 96               ; the tick's parity, as the frames show it
pt_FRMK         equ     01h                     ; in pt_DBUF: an insertion frame
FD_RAM          equ     HRAM + 0A0h             ; fdc.asm's, 26 bytes
SL_KEY          equ     HRAM + 0C0h             ; the file looked for: kind, name
SL_HIT          equ     HRAM + 0C8h             ; its track, FFH none
SL_FREE         equ     HRAM + 0C9h             ; the first free track, FFH none
SL_TRK          equ     HRAM + 0CAh             ; the track being read
SL_STOP         equ     HRAM + 0CBh             ; stop at the file looked for
SL_DATA         equ     HRAM + 0CCh             ; word: where its bytes are
SL_LEN          equ     HRAM + 0CEh             ; word: how many
SL_SEC          equ     HRAM + 0D0h             ; the sector being written
SL_DST          equ     HRAM + 0D1h             ; the track written
SL_NF           equ     HRAM + 0D2h             ; Ctrl+L: files,
SL_NFREE        equ     HRAM + 0D3h             ; free tracks
SL_REM          equ     HRAM + 0D4h             ; word: bytes still to read
SL_BAD          equ     HRAM + 0D6h             ; tracks not read, in a row
pt_LBUF         equ     HRAM + 0E0h             ; a line of 32, for the display
SBUF            equ     HRAM + 100h             ; a sector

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
        call    FDINIT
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
        call    FDTICK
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
        cpi     1Dh                     ; Ctrl+H: the help
        jnz     pt_hk5
        call    pt_help
        jmp     pt_hk3
pt_hk5:    cpi     0Ch                     ; Ctrl+L: the files
        jnz     pt_hk4
        call    pt_list
        jmp     pt_hk3
pt_hk4:    push    d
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

; Port 10H bit 1 is 0 while a key is down (seen with probe.asm).
HHELD:  push    b
        mov     b,a
        in      P_KST
        rrc
        rrc
        cmc                             ; CY: bit 1 clear, a key held
        mov     a,b
        pop     b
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

; Character A in column B (0 the leftmost); kept in pt_SHADOW.
pt_cell:   push    h
        push    psw
        mov     a,b
        lxi     h,pt_SHADOW
        call    pt_index
        pop     psw
        mov     m,a
        push    psw
        mvi     a,P_DISP
        sub     b
        sta     pt_cl1 + 1
        pop     psw
        pop     h
pt_cl1:    out     P_DISP                  ; the port is set above
        ret

; The blink, when waiting for a key: about half a second on, half off,
; from the last HSHOW on. On, the phase's bit 0 is the tick's parity: the
; block and the insertion cursors flip between two characters every
; tick (10 ms), which the eye sees as one (Portal.md section 5).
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
        jz      pt_bl2
        mov     e,a
        lda     pt_MS                   ; 10 a tick: bit 1 the parity
        rrc
        ani     01h
        ora     e
pt_bl2:    lxi     h,pt_PHASE
        cmp     m
        jz      pt_bl1
        mov     m,a
        call    pt_curs
pt_bl1:    lda     pt_MS                   ; the frames, at each tick
        rrc
        ani     01h
        lxi     h,pt_PAR
        cmp     m
        cnz     pt_frames
        pop     d
        pop     psw
        ret

; The insertion frames but the cursor's, _ and ^ as parity A (stored at
; HL). In pt_DBUF a frame is pt_FRMK, a code the DL1416T shows blank: so
; it is between ticks, and the cursor's frame blinks with a blank.
pt_frames: mov     m,a
        push    b
        lxi     h,pt_DBUF
        mvi     b,0
pt_fr1:    mov     a,m
        cpi     pt_FRMK
        jnz     pt_fr2
        lda     pt_CURC
        cmp     b
        jz      pt_fr2
        push    h
        lda     pt_PAR
        lxi     h,pt_CURSORS + 4
        call    pt_index
        mov     a,m
        pop     h
        call    pt_cell
pt_fr2:    inx     h
        inr     b
        mov     a,b
        cpi     24
        jnz     pt_fr1
        pop     b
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
        lda     pt_PHASE
        ani     01h
        mov     c,a
        lda     pt_CURK
        add     a
        add     c
        lxi     h,pt_CURSORS
        call    pt_index
        mov     a,m
pt_cu1:    call    pt_cell
pt_cu2:    pop     b
        pop     psw
        ret

; The cursors at parity 0 and 1: the underscore; the block, O and * (the
; 8 outer segments and the 8 inner: all 16 lit, as the DL1416T's own
; cursor, which the Portal does not wire); the insertion, _ and ^ (the
; bottom bar under the caret).
pt_CURSORS: db     "__*O^_"

; Ctrl+H: the keys, a line at a time on the display; a key the next,
; Esc or Ctrl+H back. The cells under it come back after.
pt_help:   push    psw
        push    b
        push    d
        call    pt_keep
        lxi     h,pt_HLINES
pt_he2:    mov     a,m
        ora     a
        jz      pt_he7                     ; the end
        call    pt_line
        call    pt_wkey
        cpi     1Bh
        jz      pt_he7
        cpi     1Dh
        jnz     pt_he2
pt_he7:    call    pt_back
        pop     d
        pop     b
        pop     psw
        ret

; The 32 cells kept in pt_SAVE, and put back.
pt_keep:   lxi     h,pt_SHADOW
        lxi     d,pt_SAVE
        mvi     b,32
pt_sv1:    mov     a,m
        stax    d
        inx     h
        inx     d
        dcr     b
        jnz     pt_sv1
        ret
pt_back:
        lxi     h,pt_SAVE
        mvi     b,0
pt_rs1:    mov     a,m
        call    pt_cell
        inx     h
        inr     b
        mov     a,b
        cpi     32
        jnz     pt_rs1
        ret

; The text at HL (ASCII, 0-ended) on the 32 cells, blanks after; HL
; after its 0.
pt_line:   mvi     b,0
pt_ln1:    mov     a,m
        inx     h
        ora     a
        jz      pt_ln2
        call    pt_cell
        inr     b
        jmp     pt_ln1
pt_ln2:    mov     a,b
        cpi     32
        rnc
        mvi     a,' '
        call    pt_cell
        inr     b
        jmp     pt_ln2

; Wait for a key: A, its 7-bit code.
pt_wkey:   in      P_KST
        rrc
        jnc     pt_wkey
        in      P_KEY
        ani     7Fh
        ret

; The lines of the help, 32 characters at most; the keys as the Portal's
; keyboard names them.
pt_HLINES: db      "HELP. ANY KEY: NEXT. ESC: QUIT",0
        db      "LINE FEED = MODE (RUN PRO...)",0
        db      "CR = ENTER",0
        db      "ESC = CL (CLEAR)",0
        db      "RESET = BREAK (PC-1211 ON)",0
        db      "<- = LEFT ARROW",0
        db      "SHIFT -> = RIGHT ARROW",0
        db      "ANN<- = UP ARROW",0
        db      "]-ANN = DOWN ARROW",0
        db      "INS = INSERT",0
        db      "SUP OR DEL = DELETE",0
        db      "& = SHFT (DEF: & THEN A LETTER)",0
        db      "@ = E (EXPONENT)",0
        db      "SHIFT INS = PI",0
        db      "SHIFT SUP = SQUARE ROOT",0
        db      "CTRL L = THE FILES ON THE DISK",0
        db      "CTRL H = THIS HELP",0
        db      0

; ---------------------------------------------------------------- files
; The machine's files (HLOAD, HSAVE, HDEL: Machine.md section 1) on the
; floppy, one a track (Portal.md section 5): sector 1 the header, the
; data from sector 2, 3840 bytes at most. A track whose sector 1 is all
; E5H (formatted, never written) is free; one starting with SL_MAGIC
; holds a file; any other (the boot records, a track not read) is never
; written. A file is written data first, header last; a file replaced
; loses its old track after.
;
; The header sector: SL_MAGIC (8), the file's header (a kind, 7 name
; codes), its length (word), zeros.

SL_TRKS equ     40
SL_MAX  equ     15 * 256

SL_MAGIC: db    "PC-1211",1

; HLOAD: the file with header HL into DE, BC bytes at most.
HLOAD:  push    d
        push    b
        mvi     a,1
        call    sl_find
        pop     b
        pop     d
        mvi     a,1                     ; none
        rc
        xchg
        shld    SL_DATA
        lhld    SBUF + 16               ; its length: room enough?
        shld    SL_LEN
        call    cmphd2                  ; (CY: HL < BC)
        jz      hl_ok
        jnc     sl_fail
hl_ok:  shld    SL_REM                  ; (HL: the length)
        mvi     a,2
        sta     SL_SEC
hl_1:   lhld    SL_REM                  ; bytes still to read
        mov     a,h
        ora     l
        jz      hl_end
        lda     SL_HIT
        mov     b,a
        lda     SL_SEC
        mov     c,a
        lxi     h,SBUF
        call    FDREAD
        jc      sl_fail
        lhld    SL_REM                  ; this sector's: 256 (B = 0), or
        mov     a,h                     ; the rest
        ora     a
        jz      hl_2
        dcr     h
        mvi     b,0
        jmp     hl_3
hl_2:   mov     b,l
        mov     l,a                     ; (A = 0)
hl_3:   shld    SL_REM
        lhld    SL_DATA
        lxi     d,SBUF
hl_4:   ldax    d
        mov     m,a
        inx     d
        inx     h
        dcr     b
        jnz     hl_4
        shld    SL_DATA
        lxi     h,SL_SEC
        inr     m
        jmp     hl_1
hl_end: lhld    SL_LEN
        mov     b,h
        mov     c,l
        ora     a
        ret

; HSAVE: BC bytes at DE as the file with header HL.
HSAVE:  xchg
        shld    SL_DATA
        xchg
        push    h                       ; the header
        mov     h,b
        mov     l,c
        shld    SL_LEN
        lxi     b,SL_MAX                ; too long?
        call    cmphd2
        pop     h
        jz      hs_ok
        jnc     sl_fail
hs_ok:  xra     a
        call    sl_find                 ; the old one, a free track
        lda     SL_FREE
        cpi     0FFh
        jnz     hs_1
        lda     SL_HIT                  ; none free: over the old one
        cpi     0FFh
        jz      sl_fail
hs_1:   sta     SL_DST
        mvi     a,2
        sta     SL_SEC
        lhld    SL_DATA
        xchg                            ; DE = the bytes
        lhld    SL_LEN                  ; HL = how many still
hs_2:   mov     a,h
        ora     l
        jz      hs_hdr
        push    h                       ; a sector: 256 of them, or the
        lxi     b,SBUF                  ; rest and zeros
        mvi     a,0
hs_3:   push    psw
        mov     a,h
        ora     l
        jz      hs_4
        ldax    d
        inx     d
        dcx     h
        jmp     hs_5
hs_4:   xra     a
hs_5:   stax    b
        inx     b
        pop     psw
        dcr     a
        jnz     hs_3
        pop     h
        push    d
        push    h
        lda     SL_DST
        mov     b,a
        lda     SL_SEC
        mov     c,a
        lxi     h,SBUF
        call    FDWRITE
        pop     h
        pop     d
        jc      sl_fail
        lxi     b,(-256) & 0FFFFh       ; 256 fewer (or none left)
        dad     b
        jc      hs_6
        lxi     h,0
hs_6:   lxi     b,SL_SEC
        ldax    b
        inr     a
        stax    b
        jmp     hs_2
hs_hdr: lxi     h,SBUF                  ; the header, last
        xra     a
        mvi     b,0
hs_7:   mov     m,a
        inx     h
        dcr     b
        jnz     hs_7
        lxi     d,SL_MAGIC
        lxi     h,SBUF
        mvi     b,8
        call    sl_copy
        lxi     d,SL_KEY
        mvi     b,8
        call    sl_copy
        lda     SL_LEN
        mov     m,a
        inx     h
        lda     SL_LEN + 1
        mov     m,a
        lda     SL_DST
        mov     b,a
        mvi     c,1
        lxi     h,SBUF
        call    FDWRITE
        jc      sl_fail
        lda     SL_HIT                  ; the old one goes
        cpi     0FFh
        jz      sl_done
        lxi     h,SL_DST
        cmp     m
        jz      sl_done
        jmp     sl_erase

; HDEL: the file with header HL gone.
HDEL:   mvi     a,1
        call    sl_find
        jnc     sl_erase
sl_done:
        ora     a
        ret

; Track SL_HIT free again: its sector 1 all E5H.
sl_erase:
        lxi     h,SBUF
        mvi     a,0E5h
        mvi     b,0
se_1:   mov     m,a
        inx     h
        dcr     b
        jnz     se_1
        lda     SL_HIT
        mov     b,a
        mvi     c,1
        lxi     h,SBUF
        call    FDWRITE
        jnc     sl_done
sl_fail:
        mvi     a,2
        stc
        ret

; B bytes from DE to HL.
sl_copy:   ldax    d
        mov     m,a
        inx     d
        inx     h
        dcr     b
        jnz     sl_copy
        ret

; The file with header HL (kept in SL_KEY): SL_HIT its track, SL_FREE
; the first free one (FFH: none). A = 1: stop at the file, its header
; in SBUF, CY set if none; A = 0: read every track.
sl_find:
        sta     SL_STOP
        xchg
        lxi     h,SL_KEY
        mvi     b,8
        call    sl_copy
        mvi     a,0FFh
        sta     SL_HIT
        sta     SL_FREE
        xra     a
        sta     SL_TRK
        sta     SL_BAD
sf_1:   lda     SL_TRK
        call    sl_class
        ora     a
        jnz     sf_2
        lda     SL_FREE                 ; free
        inr     a
        jnz     sf_4
        lda     SL_TRK
        sta     SL_FREE
        jmp     sf_4
sf_2:   dcr     a
        jnz     sf_4                    ; not ours
        lxi     h,SBUF + 8              ; a file: this one?
        lxi     d,SL_KEY
        mvi     b,8
sf_3:   ldax    d
        cmp     m
        jnz     sf_4
        inx     d
        inx     h
        dcr     b
        jnz     sf_3
        lda     SL_TRK
        sta     SL_HIT
        lda     SL_STOP
        ora     a
        rnz                             ; (CY clear)
sf_4:   call    sl_gone
        jc      sf_5
        lxi     h,SL_TRK
        inr     m
        mov     a,m
        cpi     SL_TRKS
        jc      sf_1
sf_5:   lda     SL_HIT
        cpi     0FFh
        cmc                             ; CY: none (A = FFH)
        rz
        ora     a
        ret

; Track A's sector 1 into SBUF: A = 0 free, 1 a file, 2 neither, 3 not
; read. Two tracks not read in a row end a scan (SL_BAD): no disk, or
; the end of a shorter one; a track read starts the count again.
sl_class:
        mov     b,a
        mvi     c,1
        lxi     h,SBUF
        call    FDREAD
        lxi     h,SL_BAD
        mvi     a,3
        jc      sc_bad
        mvi     m,0
        lxi     h,SBUF
        lxi     d,SL_MAGIC
        mvi     b,8
sc_1:   ldax    d
        cmp     m
        jnz     sc_2
        inx     d
        inx     h
        dcr     b
        jnz     sc_1
        mvi     a,1
        ret
sc_2:   lxi     h,SBUF
        mvi     b,0
sc_3:   mov     a,m
        cpi     0E5h
        mvi     a,2
        rnz
        inx     h
        dcr     b
        jnz     sc_3
        xra     a
        ret
sc_bad: inr     m
        ret

; CY set when a scan stops: two tracks not read in a row.
sl_gone:
        lda     SL_BAD
        cpi     2
        cmc
        ret

; Ctrl+L: the files on the disk, one a line: its kind, its name, its
; size; a key the next, Esc or Ctrl+L back; at the end how many, and the
; tracks free. The cells come back after.
pt_list:   push    psw
        push    b
        push    d
        call    pt_keep
        xra     a
        sta     SL_NF
        sta     SL_NFREE
        sta     SL_TRK
        sta     SL_BAD
pl_1:   lxi     h,pt_LREAD
        call    pt_line
pl_2:   lda     SL_TRK
        call    sl_class
        cpi     3
        jz      pl_bad
        ora     a
        jnz     pl_3
        lxi     h,SL_NFREE
        inr     m
        jmp     pl_4
pl_3:   dcr     a
        jnz     pl_4
        lxi     h,SL_NF
        inr     m
        call    pl_file
        call    pt_wkey
        cpi     1Bh
        jz      pl_end
        cpi     0Ch
        jz      pl_end
        lxi     h,SL_TRK
        inr     m
        mov     a,m
        cpi     SL_TRKS
        jc      pl_1
        jmp     pl_last
pl_4:   call    sl_gone
        jc      pl_last
        lxi     h,SL_TRK
        inr     m
        mov     a,m
        cpi     SL_TRKS
        jc      pl_2
        jmp     pl_last
pl_bad: lxi     h,pt_LBUF               ; TRACK 00 NOT READ: ST0 ST1 ST2
        lxi     d,pt_LTRACK
        call    pl_text
        lda     SL_TRK
        call    pl_num
        lxi     d,pt_LNOTRD
        call    pl_text
        lda     FD_ST0
        call    pl_hex
        lda     FD_ST1
        call    pl_hex
        lda     FD_ST2
        call    pl_hex
        mvi     m,0
        lxi     h,pt_LBUF
        call    pt_line
        call    pt_wkey
        cpi     1Bh
        jz      pl_end
        cpi     0Ch
        jz      pl_end
        jmp     pl_4
pl_last:
        lxi     h,pt_LBUF               ; N FILES, M TRACKS FREE
        lda     SL_NF
        call    pl_num
        lxi     d,pt_LFILES
        call    pl_text
        lda     SL_NFREE
        call    pl_num
        lxi     d,pt_LFREE
        call    pl_text
        mvi     m,0
        lxi     h,pt_LBUF
        call    pt_line
        call    pt_wkey
pl_end: call    pt_back
        pop     d
        pop     b
        pop     psw
        ret

; The file whose header is in SBUF on the display: PRO NAME 1347 STEPS.
pl_file:
        lxi     h,pt_LBUF
        lda     SBUF + 8
        lxi     d,pt_LPRO
        cpi     80h
        jz      pf_1
        lxi     d,pt_LRSV
        cpi     81h
        jz      pf_1
        lxi     d,pt_LDAT
pf_1:   call    pl_text
        lxi     d,SBUF + 9              ; the name, as the display has it
        mvi     b,7
pf_2:   ldax    d
        cpi     80h
        jc      pf_3
        mvi     a,7Fh
pf_3:   push    h
        lxi     h,ASCT
        call    pt_index
        mov     a,m
        pop     h
        mov     m,a
        inx     h
        inx     d
        dcr     b
        jnz     pf_2
        push    h
        lhld    SBUF + 16               ; the size: steps, or memories
        lda     SBUF + 8
        cpi     8Fh
        jnz     pf_4
        mvi     b,3
pf_5:   mov     a,h
        ora     a
        rar
        mov     h,a
        mov     a,l
        rar
        mov     l,a
        dcr     b
        jnz     pf_5
pf_4:   xchg
        pop     h
        mvi     m,' '
        inx     h
        call    pl_dec
        lxi     d,pt_LSTEPS
        lda     SBUF + 8
        cpi     8Fh
        jnz     pf_6
        lxi     d,pt_LMEMS
pf_6:   call    pl_text
        mvi     m,0
        lxi     h,pt_LBUF
        jmp     pt_line

; The text at DE (0-ended) to HL on.
pl_text:   ldax    d
        ora     a
        rz
        mov     m,a
        inx     d
        inx     h
        jmp     pl_text

; A in hex at HL, a blank before.
pl_hex: mvi     m,' '
        inx     h
        push    psw
        rrc
        rrc
        rrc
        rrc
        call    ph_1
        pop     psw
ph_1:   ani     0Fh
        adi     '0'
        cpi     '9' + 1
        jc      ph_2
        adi     7
ph_2:   mov     m,a
        inx     h
        ret

; A (0-99) in decimal at HL, no leading zero.
pl_num: mvi     e,'0' - 1
pn_1:   inr     e
        sui     10
        jnc     pn_1
        adi     '0' + 10
        mov     d,a
        mov     a,e
        cpi     '0'
        jz      pn_2
        mov     m,a
        inx     h
pn_2:   mov     m,d
        inx     h
        ret

; DE (0-9999) in decimal at HL, 4 columns, leading blanks.
pl_dec: mvi     c,' '                   ; what a leading zero shows
        push    h
        lxi     h,pt_POW
pd_1:   mov     a,m                     ; the next power of ten, in BC'
        inx     h
        mov     b,m
        inx     h
        xthl
        push    h
        mov     h,b                     ; HL = the power
        mov     l,a
        mvi     b,'0' - 1
pd_2:   inr     b                       ; DE -= power until it would go
        mov     a,e                     ; below 0
        sub     l
        mov     e,a
        mov     a,d
        sbb     h
        mov     d,a
        jnc     pd_2
        mov     a,e
        add     l
        mov     e,a
        mov     a,d
        adc     h
        mov     d,a
        mov     a,l                     ; the units: always a digit
        cpi     1
        jz      pd_3
        mov     a,b
        cpi     '0'
        jnz     pd_3
        mov     b,c                     ; a leading zero
        jmp     pd_4
pd_3:   mvi     c,'0'                   ; zeros show from now on
pd_4:   pop     h
        mov     m,b
        inx     h
        xthl
        mov     a,l
        cpi     (pt_POW + 8) & 0FFh
        jnz     pd_1
        pop     h
        ret

pt_POW: dw      1000, 100, 10, 1
pt_LREAD:  db      "READING THE DISK...",0
pt_LFILES: db      " FILES, ",0
pt_LFREE:  db      " TRACKS FREE",0
pt_LPRO:   db      "PRO ",0
pt_LRSV:   db      "RSV ",0
pt_LDAT:   db      "DAT ",0
pt_LSTEPS: db      " STEPS",0
pt_LMEMS:  db      " MEMORIES",0
pt_LTRACK: db      "TRACK ",0
pt_LNOTRD: db      " NOT READ:",0

; PC-1211 code -> the DL1416T character (codes 80H up: ?); the frame's
; glyph (4DH) pt_FRMK, drawn by pt_frames
ASCT    db      020h,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh
        db      03Fh,020h,022h,03Fh,021h,023h,025h,05Ch,024h,05Bh,05Dh,02Ch,03Bh,03Ah,040h,026h
        db      03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh
        db      028h,029h,03Eh,03Ch,03Dh,02Bh,02Dh,02Ah,02Fh,05Eh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh
        db      030h,031h,032h,033h,034h,035h,036h,037h,038h,039h,02Eh,045h,023h,001h,05Fh,03Fh
        db      03Fh,041h,042h,043h,044h,045h,046h,047h,048h,049h,04Ah,04Bh,04Ch,04Dh,04Eh,04Fh
        db      050h,051h,052h,053h,054h,055h,056h,057h,058h,059h,05Ah,03Fh,03Fh,03Fh,03Fh,03Fh
        db      03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh,03Fh

; ASCII -> PC-1211 key code, 0 none. The codes are the Portal keyboard's
; (its ROM, ../portal/roms/keyboard.bin): LINE FEED 0AH MODE, ← 08H ◀,
; SHIFT → 60H ▶, ANN← 7EH ↑, ]-ANN 7DH ↓, INS 7BH INS, SUP 7CH DEL, RESET
; 19H BREAK; Ctrl+E gives 17H (↑), Ctrl+H 1DH (the help, in HKEY).
KEYT    db      000h,000h,000h,0F8h,0F7h,000h,0F3h,0FAh,0F6h,000h,0F2h,000h,000h,0F0h,000h,000h
        db      000h,000h,000h,0F6h,000h,000h,0FBh,0F4h,0F5h,0F8h,000h,0F1h,000h,000h,000h,000h
        db      011h,061h,067h,055h,062h,064h,0F3h,000h,030h,031h,037h,035h,05Fh,036h,04Ah,038h
        db      040h,041h,042h,043h,044h,045h,046h,047h,048h,049h,059h,060h,030h,034h,031h,065h
        db      04Bh,051h,052h,053h,054h,055h,056h,057h,058h,059h,05Ah,05Bh,05Ch,05Dh,05Eh,05Fh
        db      060h,061h,062h,063h,064h,065h,066h,067h,068h,069h,06Ah,0F4h,01Ah,01Ah,01Ah,000h
        db      0F7h,051h,052h,053h,054h,055h,056h,057h,058h,059h,05Ah,05Bh,05Ch,05Dh,05Eh,05Fh
        db      060h,061h,062h,063h,064h,065h,066h,067h,068h,069h,06Ah,0FBh,0FAh,0F5h,0F4h,0FAh

; ASCII -> 1: SHFT first (a second function)
SHKT    db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h
        db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h
        db      000h,001h,001h,001h,001h,001h,000h,000h,000h,000h,000h,000h,001h,000h,000h,000h
        db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,001h,001h,001h,000h,001h,001h
        db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h
        db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,001h,000h,000h,001h,000h
        db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h
        db      000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h,000h

