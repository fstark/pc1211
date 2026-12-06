; The PC-1211 machine layer (machine/Machine.md): keys, modes, the line
; editor, displays, running and stopping programs. On top of
; basic/core/basic.asm (which it calls and whose hooks DISP, GETLN and
; BRKCHK it provides), below the hardware layer (HAL) that the including
; file provides:
;   HKEY    A = the next key pressed (Machine.md section 2) or 0; never waits
;   HSHOW   show 24 cells at HL, annunciators D, cursor column E (FFH:
;           none), cursor kind C (0 underscore, 1 block, 2 frame)
;   HTIME   HL = milliseconds, free running
;   HBEEP   one beep
; and MRAM: page-aligned, 1024 bytes of scratch.
; Entry: MSTART, with SP set; it never returns.

; ---------------------------------------------------------------- keys
K_ENTER equ     0F0h
K_CL    equ     0F1h
K_MODE  equ     0F2h
K_SHIFT equ     0F3h
K_UP    equ     0F4h
K_DOWN  equ     0F5h
K_LEFT  equ     0F6h
K_RIGHT equ     0F7h
K_ON    equ     0F8h
K_OFF   equ     0F9h
K_DEL   equ     0FAh                    ; SHFT ◀
K_INS   equ     0FBh                    ; SHFT ▶

M_DEF   equ     0
M_RUN   equ     1
M_PRO   equ     2
M_RES   equ     3

DS_PROMPT equ   0                       ; what the display holds
DS_EDIT equ     1                       ; a line being typed or edited
DS_RESULT equ   2                       ; a result, MEM
DS_ERROR equ    3
DS_LINE equ     4                       ; a program line (PRO)
DS_SHOWN equ    5                       ; anything else (BREAK AT)

EDMAX   equ     78                      ; steps (Machine.md section 5)
FRAME   equ     0FFh                    ; an insertion frame in the buffer
C_FRAME equ     4Dh                     ; its glyph
C_PROMPT equ    32h                     ; >
C_QMARK equ     13h                     ; ?

; ---------------------------------------------------------------- scratch
EXBUF   equ     MRAM + 100h             ; a line expanded, 640 columns
RCELLS  equ     MRAM + 60h              ; the window of it, 24
MCELLS  equ     MRAM                    ; the cells last shown, 24
MDISP   equ     MRAM + 20h              ; a display basic made, 24
MMODE   equ     MRAM + 40h
SHIFTF  equ     MRAM + 41h
DSTATE  equ     MRAM + 42h
EDLEN   equ     MRAM + 43h
EDCUR   equ     MRAM + 44h
GHOST   equ     MRAM + 45h              ; a key shown past the limit, or 0
MCURE   equ     MRAM + 46h              ; the cursor last shown
MCURK   equ     MRAM + 47h
SHOWN   equ     MRAM + 48h              ; basic showed something
PLAYOK  equ     MRAM + 49h              ; playback possible
PREFL   equ     MRAM + 4Ah              ; INPUT: a message before the text
INWAIT  equ     MRAM + 4Bh              ; INPUT: prompt shown, nothing typed
PSEPM   equ     MRAM + 4Ch
PLINE   equ     MRAM + 4Eh              ; word: the program line shown
SCRL    equ     MRAM + 50h              ; word: first column shown
PREFP   equ     MRAM + 52h              ; word
PROMPTP equ     MRAM + 54h              ; word: INPUT's message
PROMPTL equ     MRAM + 56h
CURC    equ     MRAM + 58h              ; word: the cursor's column
TOTC    equ     MRAM + 5Ah              ; word: columns in all
T0      equ     MRAM + 5Ch              ; word: PAUSE start time
MTMP    equ     MRAM + 5Eh
LNGAP   equ     MRAM + 4Dh              ; a recalled line: a space shown
                                        ; after this many steps (0: none)

; ================================================================ main

MSTART:
        call    BINIT
        mvi     a,M_RUN
        sta     MMODE
        xra     a
        sta     SHIFTF
m_reset:
        call    clr_edit
        call    show_prompt
m_loop:
        call    getkey
        call    m_key
        jmp     m_loop

; Wait for a key: A.
getkey:
GKLOOP: call    HKEY
        ora     a
        jz      GKLOOP
        ret

; One key, A.
m_key:  cpi     K_SHIFT
        jz      tog_shift
        cpi     K_MODE
        jz      m_mode
        cpi     K_ON
        jz      m_ca
        cpi     K_OFF
        rz
        mov     b,a
        lda     SHIFTF
        ora     a
        mov     a,b
        jz      mk1
        xra     a
        sta     SHIFTF
        mov     a,b
        call    shifted
        jc      m_reskey
mk1:    cpi     K_ENTER
        jz      m_enter
        cpi     K_CL
        jz      m_cl
        cpi     K_LEFT
        jz      m_lr
        cpi     K_RIGHT
        jz      m_lr
        cpi     K_UP
        jz      m_ud
        cpi     K_DOWN
        jz      m_ud
        cpi     K_INS
        jz      m_ins
        cpi     K_DEL
        jz      m_del
        cpi     0F0h
        rnc                             ; nothing else of the specials
        jmp     m_char

tog_shift:
        lda     SHIFTF
        xri     1
        sta     SHIFTF
        jmp     reshow

m_mode: xra     a
        sta     SHIFTF
        lda     MMODE
        inr     a
        ani     3
        sta     MMODE
m_ca:   xra     a                       ; ON: everything cleared
        sta     SHIFTF
m_cl:   call    clr_edit
        jmp     show_prompt

; A = the key after SHFT: its second function, or CY set with A = the
; label of a reservable key.
shifted:
        lxi     h,SHTAB
sh1:    mov     b,m
        inx     h
        mov     c,m
        inx     h
        mov     d,a
        mov     a,b
        ora     a
        mov     a,d
        jz      sh2
        cmp     b
        jnz     sh1
        mov     a,c
        ora     a
        ret
sh2:    lxi     h,RESKEYS               ; a reservable key?
sh3:    mov     b,m
        inx     h
        mov     d,a
        mov     a,b
        ora     a
        mov     a,d
        rz                              ; no: the key itself (CY clear)
        cmp     b
        jnz     sh3
        stc
        ret

; A reservable key with SHFT: in DEF mode, run its label.
m_reskey:
        mov     b,a
        lda     MMODE
        cpi     M_DEF
        rnz                             ; RUN, PRO, RESERVE: stage 2
        mov     a,b
        lxi     h,TEXT                  ; RUN "x"
        mvi     m,62h                   ; R
        inx     h
        mvi     m,65h                   ; U
        inx     h
        mvi     m,5Eh                   ; N
        inx     h
        mvi     m,C_QT
        inx     h
        mov     m,a
        inx     h
        mvi     m,C_QT
        inx     h
        mvi     m,0
        jmp     do_cmd

; ================================================================ editor

clr_edit:
        xra     a
        sta     LNGAP
        sta     EDLEN
        sta     EDCUR
        sta     GHOST
        sta     PREFL
        sta     INWAIT
        lxi     h,0
        shld    SCRL
        mvi     a,DS_PROMPT
        sta     DSTATE
        ret

; A character typed.
m_char: mov     b,a
        lda     DSTATE
        cpi     DS_EDIT
        jz      mc_ed
        cpi     DS_RESULT
        jnz     mc_new
        mov     a,b                     ; + - * / after a result: the
        cpi     C_PLUS                  ; result goes in first
        jz      mc_chain
        cpi     C_MIN
        jz      mc_chain
        cpi     C_MUL
        jz      mc_chain
        cpi     C_DIV
        jnz     mc_new
mc_chain:
        lda     MDISP + 23
        cpi     C_SP
        jz      mc_new                  ; not a number
        push    b
        call    clr_edit
        mvi     a,DS_EDIT
        sta     DSTATE
        lxi     h,MDISP
        mvi     c,24
mc1:    mov     a,m                     ; skip the leading spaces
        cpi     C_SP
        jnz     mc2
        inx     h
        dcr     c
        jmp     mc1
mc2:    mov     a,m
        push    h
        push    b
        call    ed_put
        pop     b
        pop     h
        inx     h
        dcr     c
        jnz     mc2
        pop     b
        jmp     mc_ed
mc_new: push    b
        call    clr_edit
        mvi     a,DS_EDIT
        sta     DSTATE
        pop     b
mc_ed:  mov     a,b
        call    ed_put
        jmp     render

; Put A at the cursor: over the step there, or at the end; past the
; limit it only shows under the cursor.
ed_put: mov     b,a
        lda     INWAIT                  ; INPUT: the prompt goes
        ora     a
        jz      ep0
        xra     a
        sta     INWAIT
ep0:    lda     EDCUR
        mov     c,a
        lda     EDLEN
        cmp     c
        jz      ep_end
        mvi     h,TEXT >> 8             ; over the step at the cursor
        mvi     a,TEXT & 0FFh
        add     c
        mov     l,a
        jnc     ep1
        inr     h
ep1:    mov     m,b
        mov     a,c
        inr     a
        sta     EDCUR
        ret
ep_end: cpi     EDMAX
        jc      ep2
        mov     a,b                     ; full: shown, not kept
        sta     GHOST
        ret
ep2:    mvi     h,TEXT >> 8
        mvi     a,TEXT & 0FFh
        add     c
        mov     l,a
        jnc     ep3
        inr     h
ep3:    mov     m,b
        inx     h
        mvi     m,0
        mov     a,c
        inr     a
        sta     EDLEN
        sta     EDCUR
        xra     a
        sta     GHOST
        ret

; HL = the address of step A of the buffer.
stepad: mov     l,a
        mvi     h,0
        push    d
        lxi     d,TEXT
        dad     d
        pop     d
        ret

m_lr:   mov     b,a
        lda     DSTATE
        cpi     DS_EDIT
        jz      lr_ed
        cpi     DS_RESULT
        jz      m_play
        cpi     DS_ERROR
        jz      m_play
        cpi     DS_LINE
        jz      m_recall
        ret
lr_ed:  xra     a
        sta     GHOST
        lda     EDCUR
        mov     c,a
        mov     a,b
        cpi     K_LEFT
        jnz     lr_r
        mov     a,c
        ora     a
        jz      render
        dcr     a
        sta     EDCUR
        jmp     render
lr_r:   lda     EDLEN
        cmp     c
        jz      render
        mov     a,c
        inr     a
        sta     EDCUR
        jmp     render

; INS: an empty step (a frame) at the cursor; at the limit the last step
; is lost (UB08).
m_ins:  lda     DSTATE
        cpi     DS_EDIT
        rnz
        lda     EDCUR                   ; at the end: nothing to open
        mov     b,a
        lda     EDLEN
        cmp     b
        rz
        lda     EDLEN
        cpi     EDMAX
        jc      in_1
        dcr     a                       ; full: lose the last
        sta     EDLEN
in_1:   mov     c,a                     ; c = steps now
        lda     EDCUR
        mov     b,a
        mov     a,c
        call    stepad                  ; HL = the end
in_2:   mov     a,c
        cmp     b
        jz      in_3
        dcx     h
        mov     a,m
        inx     h
        mov     m,a
        dcx     h
        dcr     c
        jmp     in_2
in_3:   mvi     m,FRAME
        lda     EDLEN
        inr     a
        sta     EDLEN
        call    stepad
        mvi     m,0
        jmp     render

; DEL: the step at the cursor goes.
m_del:  lda     DSTATE
        cpi     DS_EDIT
        rnz
        lda     EDCUR
        mov     b,a
        lda     EDLEN
        cmp     b
        jz      render
        dcr     a
        sta     EDLEN
        mov     a,b
        call    stepad
de1:    inx     h
        mov     a,m
        dcx     h
        mov     m,a
        inx     h
        ora     a
        jnz     de1
        jmp     render

; The buffer, frames removed and 0-terminated, ready for basic.
ed_done:
        lxi     h,TEXT
        mov     d,h
        mov     e,l
        lda     EDLEN
        mov     c,a
        mvi     b,0
ed1:    mov     a,c
        ora     a
        jz      ed3
        mov     a,m
        cpi     FRAME
        jz      ed2
        stax    d
        inx     d
        inr     b
ed2:    inx     h
        dcr     c
        jmp     ed1
ed3:    xra     a
        stax    d
        mov     a,b
        sta     EDLEN
        ret

; ================================================================ display

; D = the annunciators.
annu:   lda     SHIFTF
        mov     d,a                     ; bit 0
        lda     MODE                    ; basic's angle mode: 0 DEG ..
        inr     a
        mov     b,a
        mvi     a,1
an1:    rlc
        dcr     b
        jnz     an1
        ora     d
        mov     d,a
        lda     MMODE
        adi     4
        mov     b,a
        mvi     a,1
an2:    rlc
        dcr     b
        jnz     an2
        ora     d
        mov     d,a
        ret

; Show the 24 cells at HL with cursor E, kind C (kept for reshow).
mshow:  push    b
        push    d
        lxi     d,MCELLS
        mvi     b,24
ms1:    mov     a,m
        stax    d
        inx     h
        inx     d
        dcr     b
        jnz     ms1
        pop     d
        pop     b
        mov     a,e
        sta     MCURE
        mov     a,c
        sta     MCURK
reshow: lda     MCURE
        mov     e,a
        lda     MCURK
        mov     c,a
        call    annu
        lxi     h,MCELLS
        jmp     HSHOW

show_prompt:
        mvi     a,DS_PROMPT
        sta     DSTATE
        lxi     h,EXBUF
        push    h
        mvi     m,C_PROMPT
        inx     h
        mvi     b,23
sp1:    mvi     m,C_SP
        inx     h
        dcr     b
        jnz     sp1
        pop     h
        mvi     e,0FFh
        mvi     c,0
        jmp     mshow

; Show MDISP (basic's last display), no cursor.
show_mdisp:
        lxi     h,MDISP
        mvi     e,0FFh
        mvi     c,0
        jmp     mshow

; The buffer as the display shows it: INPUT's message, then each step,
; a keyword as its name and a space; the window follows the cursor.
render: lxi     d,EXBUF
        lxi     h,0                     ; column
        shld    CURC
        lda     INWAIT
        ora     a
        jnz     rd_wait
        lda     PREFL                   ; the message before the text
        ora     a
        jz      rd0
        mov     b,a
        push    h
        lhld    PREFP
rdp:    mov     a,m
        stax    d
        inx     h
        inx     d
        dcr     b
        jnz     rdp
        pop     h
        lda     PREFL
        mov     l,a
rd0:    mvi     c,0                     ; step index
rd1:    lda     EDCUR
        cmp     c
        jnz     rd2
        shld    CURC
rd2:    lda     EDLEN
        cmp     c
        jz      rd9
        lda     LNGAP                   ; a recalled line: the space where
        ora     a                       ; LIST shows the colon, display
        jz      rd2a                    ; only (Machine.md section 7)
        cmp     c
        jnz     rd2a
        mvi     a,C_SP
        stax    d
        inx     d
        inx     h
        lda     EDCUR                   ; the cursor on the step after it
        cmp     c
        jnz     rd2a
        shld    CURC
rd2a:   push    h
        mov     a,c
        call    stepad
        mov     a,m
        pop     h
        push    b
        call    expand                  ; DE on, B = columns
        mov     a,b
        add     l
        mov     l,a
        jnc     rd3
        inr     h
rd3:    pop     b
        inr     c
        jmp     rd1
rd9:    shld    TOTC
        lda     GHOST                   ; a key past the limit: shown at
        ora     a                       ; the cursor
        jz      rd10
        stax    d
        inx     h
        shld    TOTC
rd10:   ; the window: the cursor in view
        lhld    CURC
        xchg
        lhld    SCRL
        call    cmphd                   ; SCRL > CURC: from the cursor
        jc      rd11
        jz      rd11
        xchg
        shld    SCRL
        jmp     rd12
rd11:   lxi     b,23
        dad     b                       ; SCRL + 23 < CURC: shift
        call    cmphd
        jnc     rd12
        xchg
        lxi     b,-23 & 0FFFFh
        dad     b
        shld    SCRL
rd12:   ; copy 24 columns from SCRL
        lhld    SCRL
        xchg
        lhld    TOTC
        call    subde                   ; HL = columns from SCRL
        mov     a,h
        ora     a
        mvi     b,24
        jnz     rd13
        mov     a,l
        cpi     24
        jnc     rd13
        mov     b,a
rd13:   lhld    SCRL
        lxi     d,EXBUF
        dad     d
        lxi     d,RCELLS
        push    d
        mvi     c,24
rd14:   mov     a,b
        ora     a
        jz      rd15
        mov     a,m
        stax    d
        inx     h
        inx     d
        dcr     b
        dcr     c
        jmp     rd14
rd15:   mov     a,c
        ora     a
        jz      rd16
        mvi     a,C_SP
        stax    d
        inx     d
        dcr     c
        jmp     rd15
rd16:   ; cursor column and kind
        lhld    SCRL
        xchg
        lhld    CURC
        call    subde
        mov     e,l
        mvi     c,0                     ; at the end: underscore
        lda     GHOST
        ora     a
        jnz     rd17                    ; on a key past the limit: block
        lda     EDCUR
        mov     b,a
        lda     EDLEN
        cmp     b
        jz      rd18
        mov     a,b
        call    stepad
        mov     a,m
        cpi     FRAME
        mvi     c,2
        jz      rd18
rd17:   mvi     c,1
rd18:   pop     h
        jmp     mshow
rd_wait:                                ; INPUT before a key: its prompt
        lda     PROMPTL
        ora     a
        jz      rw_q
        mov     b,a
        lhld    PROMPTP
        lxi     d,EXBUF
rw1:    mov     a,m
        stax    d
        inx     h
        inx     d
        dcr     b
        jnz     rw1
        lda     PROMPTL
        mov     l,a
        mvi     h,0
        jmp     rw2
rw_q:   mvi     a,C_QMARK
        stax    d
        inx     d
        lxi     h,1
rw2:    shld    TOTC
        lxi     h,0
        shld    SCRL
        shld    CURC
rd12x:  ; the window from 0, no cursor
        lhld    TOTC
        mov     a,h
        ora     a
        mvi     b,24
        jnz     rx1
        mov     a,l
        cpi     24
        jnc     rx1
        mov     b,a
rx1:    lxi     h,EXBUF
        lxi     d,RCELLS
        push    d
        mvi     c,24
rx2:    mov     a,b
        ora     a
        jz      rx3
        mov     a,m
        stax    d
        inx     h
        inx     d
        dcr     b
        dcr     c
        jmp     rx2
rx3:    mov     a,c
        ora     a
        jz      rx4
        mvi     a,C_SP
        stax    d
        inx     d
        dcr     c
        jmp     rx3
rx4:    pop     h
        mvi     e,0FFh
        mvi     c,0
        jmp     mshow

; Step A as shown, at DE: B = its columns.
expand: cpi     FRAME
        jnz     ex1
        mvi     a,C_FRAME
        jmp     ex_one
ex1:    cpi     T_GE
        jz      ex_ge
        cpi     T_LE
        jz      ex_le
        cpi     T_NE
        jz      ex_ne
        cpi     80h
        jc      ex_one
        push    h
        push    d
        call    kwname                  ; DE = name, C = length
        mov     b,c
        mov     h,d
        mov     l,e
        pop     d
        push    b
ex2:    mov     a,m
        stax    d
        inx     h
        inx     d
        dcr     c
        jnz     ex2
        mvi     a,C_SP
        stax    d
        inx     d
        pop     b
        inr     b
        pop     h
        ret
ex_one: stax    d
        inx     d
        mvi     b,1
        ret
ex_ge:  mvi     a,C_GT
        mvi     b,C_EQ
        jmp     ex_two
ex_le:  mvi     a,C_LT
        mvi     b,C_EQ
        jmp     ex_two
ex_ne:  mvi     a,C_LT
        mvi     b,C_GT
ex_two: stax    d
        inx     d
        mov     a,b
        stax    d
        inx     d
        mvi     b,2
        ret

; ================================================================ ENTER

m_enter:
        lda     DSTATE
        cpi     DS_EDIT
        rnz                             ; ENTER on a display: nothing
        call    ed_done
        lda     MMODE
        cpi     M_PRO
        jz      en_pro
        cpi     M_RES
        rz                              ; RESERVE: stage 2
do_cmd: xra     a
        sta     SHOWN
        mvi     a,DS_PROMPT
        sta     DSTATE
        call    BCMD
        mvi     a,1
        sta     PLAYOK
        lda     BSTAT
        cpi     2
        jz      dc_brk
dc_show:
        lda     SHOWN
        ora     a
        jz      show_prompt
        jmp     show_mdisp
dc_brk: lda     SHOWN                   ; broken: BREAK AT n, unless
        ora     a                       ; something says more
        jnz     show_mdisp
        call    dclear
        lxi     d,S_BREAK
        mvi     c,9
        call    dputs
        lhld    CONTP
        call    line_of
        call    dputn
        call    keep_dbuf
        mvi     a,DS_SHOWN
        sta     DSTATE
        jmp     show_mdisp

; DBUF to MDISP.
keep_dbuf:
        lxi     h,DBUF
        lxi     d,MDISP
        mvi     b,24
kd1:    mov     a,m
        stax    d
        inx     h
        inx     d
        dcr     b
        jnz     kd1
        mvi     a,1
        sta     SHOWN
        ret

; PRO: a numbered line is stored and shown; anything else is a command.
en_pro: lxi     h,TEXT
ep_sp:  mov     a,m
        cpi     C_SP
        jnz     ep_d
        inx     h
        jmp     ep_sp
ep_d:   call    isdigit
        jnc     do_cmd
        call    BENTER
        jc      ep_err
        lda     PCNT                    ; the length written (0: deleted)
        ora     a
        jz      show_prompt
        lhld    GP                      ; where it went
        jmp     show_line
ep_err: push    psw
        xra     a
        sta     SHOWN
        pop     psw
        lxi     h,0
        call    show_err                ; (DISP: kept, shown below)
        jmp     show_mdisp

; Show the program line at HL in LIST form (PRO).
show_line:
        xra     a
        sta     SHOWN
        call    list_line               ; through DISP
        jmp     show_mdisp

; ================================================================ recall

; Playback: the line last run, as steps; the cursor on its first step,
; or after an error on the step where it was met.
m_play: lda     PLAYOK
        ora     a
        rz
        lda     DSTATE
        push    psw
        call    clr_edit
        mvi     a,DS_EDIT
        sta     DSTATE
        lxi     h,INBUF
        lxi     d,TEXT
        mvi     b,0
pl1:    mov     a,m
        stax    d
        ora     a
        jz      pl2
        inx     h
        inx     d
        inr     b
        jmp     pl1
pl2:    mov     a,b
        sta     EDLEN
        pop     psw
        cpi     DS_ERROR
        jnz     render
        lhld    ERRP                    ; the step of the error
        lxi     d,(-INBUF) & 0FFFFh
        dad     d
        mov     a,h
        ora     a
        jnz     render                  ; not in this line
        mov     a,l
        cmp     b
        jnc     render
        sta     EDCUR
        jmp     render

; PRO: the line shown, to edit: its number's digits, then its steps; the
; cursor on the first step after the number.
m_recall:
        call    clr_edit
        mvi     a,DS_EDIT
        sta     DSTATE
        lhld    PLINE
        push    h
        call    linenum                 ; HL = the number
        lxi     d,TEXT
        call    decdig                  ; digits as values 0-9
        mvi     h,TEXT >> 8             ; as codes
        mvi     l,TEXT & 0FFh
        mvi     b,0
rc1:    call    cmphd
        jz      rc2
        mov     a,m
        adi     C_0
        mov     m,a
        inx     h
        inr     b
        jmp     rc1
rc2:    mov     a,b
        sta     EDCUR
        sta     LNGAP
        pop     h
        inx     h
        inx     h
rc3:    mov     a,m
        stax    d
        ora     a
        jz      rc4
        inx     h
        inx     d
        inr     b
        jmp     rc3
rc4:    mov     a,b
        sta     EDLEN
        jmp     render

; PRO: ↓ the next line, ↑ the previous; with no line shown, ↓ the first
; and ↑ the last (manual pp.93-94).
m_ud:   mov     b,a
        lda     MMODE
        cpi     M_PRO
        rnz                             ; RUN, DEF: stage 2
        lhld    PLEN
        mov     a,h
        ora     l
        rz
        lda     DSTATE
        cpi     DS_LINE
        jz      ud_line
        mov     a,b
        cpi     K_DOWN
        lxi     h,PROG
        jz      show_line
        call    lastline
        jmp     show_line
ud_line:
        lhld    PLINE
        mov     a,b
        cpi     K_DOWN
        jnz     ud_up
        call    nextl
        call    cmp_pend
        rnc                             ; the last: stays
        jmp     show_line
ud_up:  xchg                            ; DE = the line shown
        lxi     h,PROG
        call    cmphd
        rz                              ; the first: stays
uu1:    push    h
        call    nextl
        call    cmphd
        pop     b
        jz      uu2
        jmp     uu1
uu2:    mov     h,b
        mov     l,c
        jmp     show_line

; HL = the start of the last line.
lastline:
        lxi     h,PROG
ll_1:   push    h
        call    nextl
        call    cmp_pend
        pop     d
        jc      ll_1
        xchg
        ret

; ================================================================ hooks

; basic shows something (A = kind, HL = DBUF).
DISP:   cpi     1
        jz      d_print
        cpi     2
        jz      d_pause
        cpi     3
        jz      d_list
        push    psw
        call    keep_dbuf
        pop     psw
        mvi     b,DS_RESULT
        ora     a
        jz      dsp1
        mvi     b,DS_SHOWN
        cpi     4
        jz      dsp1
        mvi     b,DS_ERROR
dsp1:   mov     a,b
        sta     DSTATE
        ora     a
        ret
d_list: call    keep_dbuf               ; one line; ↑ ↓ for the others
        lhld    LLINE
        shld    PLINE
        mvi     a,DS_LINE
        sta     DSTATE
        stc
        ret

; PRINT: shown until ENTER; ON breaks; in DEF mode a reservable key
; jumps to its label (Machine.md section 6).
d_print:
        call    show_dbuf
dpr1:   call    getkey
        cpi     K_ENTER
        jz      dpr_go
        cpi     K_ON
        jz      dpr_brk
        cpi     K_SHIFT
        jnz     dpr2
        lda     SHIFTF
        xri     1
        sta     SHIFTF
        call    reshow
        jmp     dpr1
dpr2:   mov     b,a
        lda     SHIFTF
        ora     a
        jz      dpr1
        xra     a
        sta     SHIFTF
        call    reshow
        lda     MMODE
        cpi     M_DEF
        jnz     dpr1
        mov     a,b
        call    shifted
        jnc     dpr1
        stc                             ; A = the label
        ret
dpr_go: ora     a
        ret
dpr_brk:
        xra     a
        stc
        ret

; PAUSE: shown for about 0.85 s; ON breaks.
d_pause:
        call    show_dbuf
        call    HTIME
        shld    T0
dpa1:   call    HKEY
        cpi     K_ON
        jz      dpr_brk
        call    HTIME
        xchg
        lhld    T0
        xchg
        call    subde
        lxi     d,850
        call    cmphd
        jc      dpa1
        ora     a
        ret

show_dbuf:
        lxi     h,DBUF
        mvi     e,0FFh
        mvi     c,0
        jmp     mshow

; INPUT: a line typed, into TEXT. DE = the message (0: none), C its
; length, B = , or ; after it. A = 0 a line, 1 ENTER alone, 2 break.
GETLN:  xchg
        shld    PROMPTP
        mov     a,c
        sta     PROMPTL
        mov     a,b
        sta     PSEPM
gl_new: call    clr_edit
        mvi     a,DS_EDIT
        sta     DSTATE
        lda     PSEPM
        cpi     C_SEMI
        jnz     gl1
        lhld    PROMPTP                 ; ; : the text after the message
        shld    PREFP
        lda     PROMPTL
        sta     PREFL
        jmp     gl2
gl1:    mvi     a,1                     ; ? or the message, until a key
        sta     INWAIT
gl2:    call    render
gl3:    call    getkey
        cpi     K_ENTER
        jz      gl_ent
        cpi     K_ON
        jz      gl_brk
        cpi     K_CL
        jz      gl_new
        cpi     K_MODE
        jz      gl3
        cpi     K_UP
        jz      gl3
        cpi     K_DOWN
        jz      gl3
        cpi     K_SHIFT
        jnz     gl4
        call    tog_shift
        jmp     gl3
gl4:    mov     b,a
        lda     SHIFTF
        ora     a
        mov     a,b
        jz      gl5
        xra     a
        sta     SHIFTF
        mov     a,b
        call    shifted
        jc      gl3
gl5:    cpi     K_LEFT
        jz      gl_lr
        cpi     K_RIGHT
        jz      gl_lr
        cpi     K_INS
        jz      gl_ins
        cpi     K_DEL
        jz      gl_del
        cpi     0F0h
        jnc     gl3
        call    ed_put
        call    render
        jmp     gl3
gl_lr:  call    lr_ed
        jmp     gl3
gl_ins: call    m_ins
        jmp     gl3
gl_del: call    m_del
        jmp     gl3
gl_ent: lda     EDLEN
        ora     a
        mvi     a,1
        rz
        call    ed_done
        xra     a
        ret
gl_brk: mvi     a,2
        ret

; Before each statement of a run: ON breaks.
BRKCHK: call    HKEY
        cpi     K_ON
        stc
        rz
        ora     a
        ret

; ================================================================ tables

; Second functions: key, then what SHFT + key gives (Machine.md section 2).
SHTAB:  db      61h,14h, 67h,12h, 55h,15h, 62h,18h, 64h,16h ; Q! W" E# R$ T%
        db      69h,17h, 65h,13h, 59h,1Dh, 5Fh,1Bh, 60h,1Ch ; Y¥ U? I: O, P;
        db      K_UP,19h, 1Ah,39h, 30h,33h, 31h,32h         ; ↑π √^ (< )>
        db      K_LEFT,K_DEL, K_RIGHT,K_INS
        db      0
RESKEYS:
        db      51h,63h,54h,56h,57h,58h,5Ah,5Bh,5Ch,34h     ; A S D F G H J K L =
        db      6Ah,68h,53h,66h,52h,5Eh,5Dh,11h             ; Z X C V B N M SPC
        db      0
