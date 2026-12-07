; The PC-1211 language in 8085 assembly: basic/Language.md, transcribed
; from basic/reference.py (same RAM image, same order of checks, same
; errors). Numbers go to the numeric core (math/core.asm); this file
; never looks inside a number except to test its sign or zero.
;
; The including file defines, before including this file:
;   IMG      page-aligned, 1792 bytes: the PC-1211 RAM image, laid out as
;            reference.py's addresses (RESERVE 0, PROG 48, TOP 1472, W-Z,
;            the stacks at 1504, the input buffer at 1536, A-V at 1616)
;   BAS_RAM  page-aligned, 1024 bytes of scratch for this file
; and, anywhere, the three hooks to the machine layer:
;   DISP     show the 24 codes at HL; A = 0 a result or MEM, 1 PRINT,
;            2 PAUSE, 3 a LIST line, 4 BREAK AT, 5 an error. Returns CY
;            clear to go on. CY set: for PRINT and PAUSE, A = 0 breaks
;            the run (CONT goes on after it), A = a reservable key's code
;            jumps to the line with that label (DEF mode); for LIST, stop
;            listing.
;   GETLN    a line typed at INPUT, into TEXT (codes, 0-terminated); DE =
;            the prompt's characters or 0, C its length, B = the code
;            after the prompt (, or ;) or 0. Returns A = 0 a line, 1 ENTER
;            alone, 2 break (CONT asks again)
;   BRKCHK   called before each statement of a run: CY set breaks it
;   BEEPN    BEEP: sound HL times
;   TAPE     a tape statement, parsed: A = the operation (TP_CSAVE ...
;            TP_INPUT), DE = the name (7 codes, 0-padded), HL = the first
;            memory for PRINT# and INPUT# (1: A). CY set with A = an error
;            code to show it (K_NI: not written). After CHAIN, the program
;            loaded runs (machine/Machine.md section 10).
; A DEF key sets ARDOK and ARDTXT (what the display showed) for AREAD.
;
; Entry points (all registers changed):
;   BINIT    power on: everything cleared, DEG, no USING
;   BNEW     NEW
;   BENTER   TEXT holds a program line typed in PRO mode: insert, replace
;            or delete it. CY set with A = error code if refused.
;   BCMD     TEXT holds a line typed in RUN mode: run it, showing through
;            DISP. BSTAT afterwards: 0, 1 a statement not written yet
;            (machine layer), 2 the run broken (BRKCHK, DISP, GETLN).
;            ERRP: where the last error was met; LLINE: the line LIST
;            showed last; CONTOK: whether CONT can go on.
;
; Text and displays use the PC-1211's character codes (reference.py
; CHARS): space 11H, digits 40H-49H, A-Z 51H-6AH; the exponent marker is
; 4BH. A string value on the evaluator's stack is 8 bytes: from a memory,
; 01H and up to 7 codes padded with 0, as stored; a literal, 02H, the
; address of its first character and its length.

; ---------------------------------------------------------------- codes
C_SP    equ     11h
C_QT    equ     12h
C_DOL   equ     18h
C_PI    equ     19h
C_SQR   equ     1Ah
C_COM   equ     1Bh
C_SEMI  equ     1Ch
C_COL   equ     1Dh
C_LP    equ     30h
C_RP    equ     31h
C_GT    equ     32h
C_LT    equ     33h
C_EQ    equ     34h
C_PLUS  equ     35h
C_MIN   equ     36h
C_MUL   equ     37h
C_DIV   equ     38h
C_POW   equ     39h
C_0     equ     40h
C_DOT   equ     4Ah
C_EXP   equ     4Bh
C_A     equ     51h
C_Z     equ     6Ah
EOL     equ     0
STR_MARK equ    01h                     ; byte 0 of a string in a memory
STR_LIT equ     02h                     ; byte 0 of a string literal on the stack

T_GE    equ     82h
T_LE    equ     83h
T_NE    equ     84h
T_TO    equ     90h
T_STEP  equ     91h
T_THEN  equ     92h
T_RUN   equ     0B0h
T_NEW   equ     0B1h
T_MEM   equ     0B2h
T_LIST  equ     0B3h
T_GRAD  equ     0C0h
T_PRINT equ     0C1h
T_INPUT equ     0C2h
T_RADIAN equ    0C3h
T_DEGREE equ    0C4h
T_CLEAR equ     0C5h
T_IF    equ     0D0h
T_FOR   equ     0D1h
T_LET   equ     0D2h
T_REM   equ     0D3h
T_END   equ     0D4h
T_NEXT  equ     0D5h
T_STOP  equ     0D6h
T_GOTO  equ     0D7h
T_GOSUB equ     0D8h
T_PAUSE equ     0DAh
T_BEEP  equ     0DBh
T_USING equ     0DDh
T_RETURN equ    0DEh

; ---------------------------------------------------------------- the image
PROG    equ     IMG + 48
TOP     equ     IMG + 1472
WZC     equ     IMG + 1472              ; W-Z, 4 cells
STACKS  equ     IMG + 1504
GOSTK   equ     STACKS                  ; 4 return addresses, 2 bytes
FORSTK  equ     STACKS + 8              ; 4 loops, 6 bytes (st_for)
INBUF   equ     IMG + 1536              ; 80 steps
AVC     equ     IMG + 1616              ; A-V, 22 cells
IMGEND  equ     IMG + 1792
AREA    equ     1424
DEPTH   equ     4

; ---------------------------------------------------------------- scratch
VSTK    equ     BAS_RAM                 ; 9 values (BD01, BD02)
T1      equ     BAS_RAM + 48h           ; 8-byte temporaries
T2      equ     BAS_RAM + 50h
OSTK    equ     BAS_RAM + 60h           ; 15 operators: kind, priority
DBUF    equ     BAS_RAM + 80h           ; the 24 columns being built
PRE     equ     BAS_RAM + 98h           ; letters of an abbreviation, 8
ERRSP   equ     BAS_RAM + 0A0h          ; words
PLEN    equ     BAS_RAM + 0A2h          ; program bytes from PROG
EP      equ     BAS_RAM + 0A4h          ; the evaluator's pointer
HERE    equ     BAS_RAM + 0A6h          ; the running statement
TN      equ     BAS_RAM + 0A8h          ; target cell number
GP      equ     BAS_RAM + 0AAh          ; a statement's pointer
TOUT    equ     BAS_RAM + 0ACh          ; tokenizer output
KSTART  equ     BAS_RAM + 0AEh          ; tokenizer: start of a word
KEND    equ     BAS_RAM + 0B0h          ; tokenizer: end of the best keyword
SV      equ     BAS_RAM + 0B2h
FNA     equ     BAS_RAM + 0B4h          ; function routine
FLIM    equ     BAS_RAM + 0B6h
FSTEP   equ     BAS_RAM + 0B8h
FE      equ     BAS_RAM + 0BAh          ; FOR entry
LQ      equ     BAS_RAM + 0BCh
SPTR    equ     BAS_RAM + 0BEh          ; a string's characters
RP      equ     BAS_RAM + 0C0h          ; run pointer
DP      equ     BAS_RAM + 0C2h          ; display pointer
LNUM    equ     BAS_RAM + 0C4h
LSTART  equ     BAS_RAM + 0C6h          ; LIST from this body
PROMPT  equ     BAS_RAM + 0C8h
MODE    equ     BAS_RAM + 0D0h          ; bytes: 0 DEG, 1 RAD, 2 GRAD
MASKON  equ     BAS_RAM + 0D1h          ; USING: on, # before, # after,
MASKB   equ     BAS_RAM + 0D2h          ; flags (FUSING's A)
MASKC   equ     BAS_RAM + 0D3h
MASKA   equ     BAS_RAM + 0D4h
NGOS    equ     BAS_RAM + 0D5h
NFOR    equ     BAS_RAM + 0D6h
VCNT    equ     BAS_RAM + 0D7h
OCNT    equ     BAS_RAM + 0D8h
EXPECT  equ     BAS_RAM + 0D9h
COND    equ     BAS_RAM + 0DAh
TCNT    equ     BAS_RAM + 0DBh
TS      equ     BAS_RAM + 0DCh          ; target is a string
BSTAT   equ     BAS_RAM + 0DDh
NITEM   equ     BAS_RAM + 0DEh
SEPN    equ     BAS_RAM + 0DFh
SEPC    equ     BAS_RAM + 0E0h
LSEP    equ     BAS_RAM + 0E1h
WANT    equ     BAS_RAM + 0E2h
BOP     equ     BAS_RAM + 0E3h
CURP    equ     BAS_RAM + 0E4h
RPRIO   equ     BAS_RAM + 0E5h
RRIGHT  equ     BAS_RAM + 0E6h
KBTOK   equ     BAS_RAM + 0E7h
KBLEN   equ     BAS_RAM + 0E8h
PCNT    equ     BAS_RAM + 0E9h
DREM    equ     BAS_RAM + 0EAh
PKIND   equ     BAS_RAM + 0EBh
SLEN    equ     BAS_RAM + 0ECh
NEG     equ     BAS_RAM + 0EDh
HASN    equ     BAS_RAM + 0EEh
LB0     equ     BAS_RAM + 0EFh
LB1     equ     BAS_RAM + 0F0h
STARTED equ     BAS_RAM + 0F1h
DDP     equ     BAS_RAM + 0F2h          ; word
HPT     equ     BAS_RAM + 0F4h
HEX     equ     BAS_RAM + 0F5h
ERRP    equ     BAS_RAM + 0F6h          ; word: where the last error was met
LLINE   equ     BAS_RAM + 0F8h          ; word: the line LIST last showed
CONTP   equ     BAS_RAM + 0FAh          ; word: where CONT goes on
CONTOK  equ     BAS_RAM + 0FCh          ; CONT possible
PSEP    equ     BAS_RAM + 0FDh          ; INPUT prompt: , ; or 0
LBLV    equ     BAS_RAM + 58h           ; a reservable key's label as a
LBLCH   equ     BAS_RAM + 0FEh          ; string value, and its character
ITEMS   equ     BAS_RAM + 100h          ; PRINT items, 40 values
NTXT    equ     BAS_RAM + 240h          ; a number as text, 100
NUMTXT  equ     BAS_RAM + 2A8h          ; a literal for FVAL, 88
DBG     equ     BAS_RAM + 300h          ; DEBUG: stop between lines
DBGNEXT equ     BAS_RAM + 301h          ; what CONT sets DBG to (then 0)
DBGL    equ     BAS_RAM + 302h          ; word: the line last run (DEBUG)
ARDOK   equ     BAS_RAM + 304h          ; AREAD takes ARDTXT (DEF key)
LASTP   equ     BAS_RAM + 306h          ; word: after the statement last run
VIEWP   equ     BAS_RAM + 308h          ; word: what ↑ shows after a break
ARDTXT  equ     BAS_RAM + 310h          ; what was shown, codes, 0-ended
TPOP    equ     BAS_RAM + 360h          ; a tape statement: the operation,
TCHN    equ     BAS_RAM + 361h          ; CHAIN's line or label given,
TCELL   equ     BAS_RAM + 362h          ; word: PRINT#'s first memory,
TNAME   equ     BAS_RAM + 368h          ; the name, 7 codes and a 0,
TVAL    equ     BAS_RAM + 370h          ; CHAIN's line or label, 8 bytes
TEXT    equ     BAS_RAM + 380h          ; the typed line, 128

; Priorities (reference.py P_*), and the operator kinds that are not a
; binary operator's own code or a function's token.
P_REL   equ     0
P_ADD   equ     1
P_MUL   equ     2
P_NEG   equ     3
P_POW   equ     4
P_FN    equ     5
P_IMP   equ     6
P_POW3  equ     7
P_NONE  equ     0FFh
K_NEG   equ     1
K_LP    equ     2
K_AN    equ     3                       ; A(
K_AS    equ     4                       ; A$(
K_IMP   equ     5                       ; implicit multiplication
K_NI    equ     0FFh                    ; error code: not written yet
K_BRK   equ     0FEh                    ; not an error: the run is broken
T_CONT  equ     0B4h
T_DEBUG equ     0B5h
T_AREAD equ     0DCh
T_CSAVE equ     0B6h
T_CLOAD equ     0B7h
T_CHAIN equ     0D9h
C_QM    equ     13h                     ; ? (CLOAD?)
C_HASH  equ     15h                     ; # (PRINT#, INPUT#)
TP_CSAVE equ    1                       ; the tape operations (TAPE)
TP_CLOAD equ    2
TP_VERIFY equ   3                       ; CLOAD?
TP_CHAIN equ    4
TP_PRINT equ    5                       ; PRINT#
TP_INPUT equ    6                       ; INPUT#

; ================================================================ entries

BINIT:
        lxi     h,IMG
        lxi     b,IMGEND - IMG
        call    zfill
        lxi     h,0
        shld    PLEN
        xra     a
        sta     MODE
        sta     MASKON
        sta     NGOS
        sta     NFOR
        sta     BSTAT
        sta     CONTOK
        sta     DBG
        sta     DBGNEXT
        sta     ARDOK
        ret

BNEW:
        xra     a
        sta     CONTOK
        lxi     h,0
        shld    PLEN
        lxi     h,PROG
        lxi     b,STACKS - PROG
        call    zfill
        lxi     h,AVC
        lxi     b,IMGEND - AVC
        jmp     zfill

BENTER:
        lxi     h,enter_
        jmp     CATCH

BCMD:
        xra     a
        sta     BSTAT
        lxi     h,command
        call    CATCH
        rnc
        cpi     K_NI
        jz      notimpl
        lxi     h,0
        jmp     show_err

notimpl:
        mvi     a,1
        sta     BSTAT
        ret

; ================================================================ errors
; CATCH calls the routine at HL; CY clear if it returned, CY set with A =
; the code if it raised an error. They nest.
CATCH:
        xchg
        lhld    ERRSP
        push    h
        lxi     h,0
        dad     sp
        shld    ERRSP
        xchg
        call    callhl
        pop     h
        shld    ERRSP
        ora     a
        ret
callhl: pchl

err1:   mvi     a,1
        jmp     THROW
err2:   mvi     a,2
        jmp     THROW
err3:   mvi     a,3
        jmp     THROW
err4:   mvi     a,4
THROW:  push    psw
        lhld    EP                      ; where the error was met (the
        shld    ERRP                    ; evaluator's pointer)
        pop     psw
        lhld    ERRSP
        sphl
        pop     h
        shld    ERRSP
        stc
        ret

; ================================================================ helpers

; Zero BC bytes from HL.
zfill:  mov     a,b
        ora     c
        rz
        mvi     m,0
        inx     h
        dcx     b
        jmp     zfill

; HL = HL - DE.
subde:  mov     a,l
        sub     e
        mov     l,a
        mov     a,h
        sbb     d
        mov     h,a
        ret

; Compare HL with DE, unsigned: CY if HL < DE, Z if equal.
cmphd:  mov     a,h
        cmp     d
        rnz
        mov     a,l
        cmp     e
        ret

; HL = -HL.
neghl:  mov     a,l
        cma
        mov     l,a
        mov     a,h
        cma
        mov     h,a
        inx     h
        ret

; Copy 8 bytes from DE to HL. HL and DE kept.
cp8:    push    h
        push    d
        mvi     b,8
cp81:   ldax    d
        mov     m,a
        inx     h
        inx     d
        dcr     b
        jnz     cp81
        pop     d
        pop     h
        ret

; Zero the 8 bytes at HL; HL kept.
zero8:  push    h
        mvi     b,8
z81:    mvi     m,0
        inx     h
        dcr     b
        jnz     z81
        pop     h
        ret

; CY if HL < the end of the program. HL and DE kept.
cmp_pend:
        push    d
        push    h
        lhld    PLEN
        lxi     d,PROG
        dad     d
        xchg
        pop     h
        call    cmphd
        pop     d
        ret

; HL = the line after the one starting at HL.
nextl:  inx     h
        inx     h
nextl1: mov     a,m
        inx     h
        ora     a
        jnz     nextl1
        ret

; HL = the EOL at or after HL.
to_eol: mov     a,m
        ora     a
        rz
        inx     h
        jmp     to_eol

; CY if A is a letter. A kept.
isletter:
        cpi     C_A
        jc      isl_n
        cpi     C_Z + 1
        ret
isl_n:  ora     a
        ret

; CY if A is a function token or √. A kept.
isfn:   cpi     C_SQR
        stc
        rz
        cpi     0A0h
        jc      isl_n
        cpi     0AEh
        ret

; CY if A is a digit. A kept.
isdigit:
        cpi     C_0
        jc      isl_n
        cpi     C_0 + 10
        ret

; Fail with error 1 if the value at HL is a string. HL kept.
numck:  mov     a,m
        ani     7Fh
        jnz     err1
        ret

; HL = n (0..999) as stored: D = E0H + hundreds, E = tens and units in
; BCD.
tobcd:  mvi     b,0
tb1:    lxi     d,-100
        dad     d
        jnc     tb2
        inr     b
        jmp     tb1
tb2:    lxi     d,100
        dad     d
        mov     a,l
        mvi     c,0
tb3:    cpi     10
        jc      tb4
        sui     10
        inr     c
        jmp     tb3
tb4:    mov     e,a
        mov     a,c
        rlc
        rlc
        rlc
        rlc
        ora     e
        mov     e,a
        mov     a,b
        ori     0E0h                    ; as the PC-1211 stores it (tapes)
        mov     d,a
        ret

; HL = the number of the line starting at HL.
linenum:
        mov     a,m
        ani     0Fh
        mov     c,a
        inx     h
        mov     b,m
        lxi     h,0
        lxi     d,100
ln1:    mov     a,c
        ora     a
        jz      ln2
        dad     d
        dcr     c
        jmp     ln1
ln2:    mov     a,b
        rrc
        rrc
        rrc
        rrc
        ani     0Fh
        mov     c,a
        lxi     d,10
ln3:    mov     a,c
        ora     a
        jz      ln4
        dad     d
        dcr     c
        jmp     ln3
ln4:    mov     a,b
        ani     0Fh
        mov     e,a
        mvi     d,0
        dad     d
        ret

; The decimal digits of HL (unsigned) at DE, as values 0-9, no leading
; zeros; DE returned past them.
decdig: xchg
        shld    DDP
        xchg
        xra     a
        sta     STARTED
        lxi     d,10000
        call    dd_one
        lxi     d,1000
        call    dd_one
        lxi     d,100
        call    dd_one
        lxi     d,10
        call    dd_one
        mov     a,l
        lhld    DDP
        mov     m,a
        inx     h
        xchg
        ret
dd_one: mvi     b,0
ddg1:    call    cmphd
        jc      dd2
        call    subde
        inr     b
        jmp     ddg1
dd2:    mov     a,b
        ora     a
        jnz     dd3
        lda     STARTED
        ora     a
        rz
dd3:    mvi     a,1
        sta     STARTED
        push    h
        lhld    DDP
        mov     m,b
        inx     h
        shld    DDP
        pop     h
        ret

; ================================================================ strings

; A string literal at HL (on the opening quote): DE = its characters,
; C = its length, HL = after the closing quote, or on the EOL.
string_at:
        inx     h
        mov     d,h
        mov     e,l
        mvi     c,0
sa1:    mov     a,m
        ora     a
        rz
        inx     h
        cpi     C_QT
        rz
        inr     c
        jmp     sa1

; The string value at HL: DE = its characters, C = its length.
sget:   mov     a,m
        cpi     STR_LIT
        jz      sg_lit
        inx     h
        mov     d,h
        mov     e,l
        mvi     c,0
sg1:    mov     a,m
        ora     a
        rz
        inr     c
        inx     h
        mov     a,c
        cpi     7
        rz
        jmp     sg1
sg_lit: inx     h
        mov     e,m
        inx     h
        mov     d,m
        inx     h
        mov     c,m
        ret

; The same, the length cut to 7 (what a memory keeps and IF compares).
sget7:  call    sget
        mov     a,c
        cpi     8
        rc
        mvi     c,7
        ret

; A = 0 if the strings at HL and DE are equal on 7 characters, else 1.
streq7: push    d
        call    sget7
        xchg
        shld    SPTR
        mov     a,c
        sta     SLEN
        pop     h
        call    sget7
        lda     SLEN
        cmp     c
        jnz     se_ne
        lhld    SPTR
se1:    mov     a,c
        ora     a
        rz                              ; A = 0
        ldax    d
        cmp     m
        jnz     se_ne
        inx     d
        inx     h
        dcr     c
        jmp     se1
se_ne:  mvi     a,1
        ret

; ================================================================ tokenizer
; The typed codes at DE (0-terminated) into HL as stored, then EOL; at
; most C bytes in all, error 1 beyond (reference.tokenize, to_buffer).

TOKENIZE:
        shld    TOUT
        mov     a,c
        sta     TCNT
tk_loop:
        ldax    d
        ora     a
        jz      tk_end
        cpi     C_SP
        jnz     tk1
        inx     d
        jmp     tk_loop
tk1:    cpi     C_QT
        jnz     tk2
        call    emit                    ; a string, as typed
        inx     d
tk_q:   ldax    d
        ora     a
        jz      tk_loop
        call    emit
        inx     d
        cpi     C_QT
        jnz     tk_q
        jmp     tk_loop
tk2:    call    isletter
        jnc     tk3
        call    tk_word
        jnc     tk_loop
        ; REM: the rest of the line as typed
tk_rem: ldax    d
        ora     a
        jz      tk_end
        call    emit
        inx     d
        jmp     tk_rem
tk3:    cpi     C_LT
        jz      tk_rel
        cpi     C_GT
        jnz     tk_copy
tk_rel: mov     b,a                     ; <= >= <> are one step each
        mov     h,d
        mov     l,e
tk_r1:  inx     h
        mov     a,m
        cpi     C_SP
        jz      tk_r1
        mov     c,a
        mov     a,b
        cpi     C_LT
        jz      tk_r2
        mov     a,c                     ; >
        cpi     C_EQ
        jnz     tk_rn
        mvi     a,T_GE
        jmp     tk_ry
tk_r2:  mov     a,c                     ; <
        cpi     C_EQ
        mvi     a,T_LE
        jz      tk_ry
        mov     a,c
        cpi     C_GT
        jnz     tk_rn
        mvi     a,T_NE
tk_ry:  call    emit
        inx     h
        xchg
        jmp     tk_loop
tk_rn:  mov     a,b
tk_copy:
        call    emit
        inx     d
        jmp     tk_loop
tk_end: xra     a
        call    emit
        lhld    TOUT
        ret

emit:   push    h
        mov     b,a
        lda     TCNT
        ora     a
        jz      err1
        dcr     a
        sta     TCNT
        lhld    TOUT
        mov     m,b
        inx     h
        shld    TOUT
        mov     a,b
        pop     h
        ret

; A word at DE (a letter): an abbreviation, a keyword (longest), or the
; letter. DE advanced; CY set if it was REM (the rest is copied as typed).
tk_word:
        xchg
        shld    KSTART
        ; letters, spaces skipped, up to a period (reference.letters)
        lxi     d,PRE
        mvi     b,0
        shld    KEND                    ; after the last letter
tw1:    mov     a,m
        cpi     C_SP
        jz      tw_sp
        call    isletter
        jnc     tw2
        inr     b
        mov     c,a
        mov     a,b
        cpi     8
        jnc     tw_long
        mov     a,c
        stax    d
        inx     d
tw_long:
        inx     h
        shld    KEND
        jmp     tw1
tw_sp:  inx     h
        jmp     tw1
tw2:    lhld    KEND
        mov     a,m
        cpi     C_DOT
        jnz     tw_key
        mov     a,b                     ; prefix length
        cpi     7
        jnc     tw_key
        sta     PCNT
        ; the first keyword in table order that starts with the letters
        lxi     h,KWTAB
tw_a1:  mov     a,m
        ora     a
        jz      tw_key
        mov     c,a                     ; token
        inx     h
        mov     a,m                     ; length
        inx     h
        push    h
        mov     b,a
        lda     PCNT
        cmp     b
        jz      tw_a2
        jnc     tw_an                   ; longer than the keyword
tw_a2:  lxi     d,PRE
tw_a3:  ora     a
        jz      tw_ay
        mov     b,a
        ldax    d
        cmp     m
        jnz     tw_an
        inx     h
        inx     d
        mov     a,b
        dcr     a
        jmp     tw_a3
tw_ay:  pop     h
        mov     a,c
        call    emit
        lhld    KEND
        inx     h                       ; past the period
        xchg
        ora     a
        ret
tw_an:  pop     h
        dcx     h
        mov     a,m
        inx     h
        mov     e,a
        mvi     d,0
        dad     d
        jmp     tw_a1
        ; else the longest keyword at the start, spaces allowed inside
tw_key: xra     a
        sta     KBLEN
        lxi     h,KWTAB
tw_k1:  mov     a,m
        ora     a
        jz      tw_k9
        mov     c,a                     ; token
        inx     h
        mov     b,m                     ; length
        inx     h
        push    h
        push    b
        xchg                            ; DE = name
        lhld    KSTART
tw_k2:  mov     a,b
        ora     a
        jz      tw_ky
tw_k3:  mov     a,m
        cpi     C_SP
        jnz     tw_k4
        inx     h
        jmp     tw_k3
tw_k4:  xchg
        cmp     m
        xchg
        jnz     tw_kn
        inx     h
        inx     d
        dcr     b
        jmp     tw_k2
tw_ky:  pop     b
        lda     KBLEN
        cmp     b
        jnc     tw_kn2                  ; not longer
        mov     a,b
        sta     KBLEN
        mov     a,c
        sta     KBTOK
        shld    KEND
        jmp     tw_kn2
tw_kn:  pop     b
tw_kn2: pop     h
        mov     e,b
        mvi     d,0
        dad     d
        jmp     tw_k1
tw_k9:  lda     KBLEN
        ora     a
        jz      tw_letter
        lda     KBTOK
        call    emit
        lhld    KEND
        xchg
        cpi     T_REM
        stc
        rz
        ora     a
        ret
tw_letter:
        lhld    KSTART
        xchg
        ldax    d
        call    emit
        inx     d
        ora     a
        ret

; ================================================================ lines

; A program line from TEXT (reference.enter): insert, replace or delete.
enter_:
        lxi     d,TEXT
en1:    ldax    d
        cpi     C_SP
        jnz     en2
        inx     d
        jmp     en1
en2:    lxi     h,0
        mvi     b,0
en3:    ldax    d
        call    isdigit
        jnc     en4
        sui     C_0
        mov     c,a
        inr     b
        push    d
        push    b
        lxi     d,1000
        call    cmphd
        jnc     en3s                    ; stays at 1000 or more
        mov     d,h
        mov     e,l
        dad     h
        dad     h
        dad     d
        dad     h                       ; HL * 10
        mov     e,c
        mvi     d,0
        dad     d
en3s:   pop     b
        pop     d
        inx     d
        jmp     en3
en4:    mov     a,b
        ora     a
        jz      err1
        shld    LNUM
        lxi     h,INBUF
        mvi     c,78                    ; the body, 2 steps of line number
        call    TOKENIZE                ; and the end marker in 80
        lhld    LNUM
        mov     a,h
        ora     l
        jz      err1
        lxi     d,1000
        call    cmphd
        jnc     err1
        call    tobcd
        mov     a,d
        sta     LB0
        mov     a,e
        sta     LB1
        ; the new line's length
        lhld    TOUT
        lxi     d,(-(INBUF + 1)) & 0FFFFh
        dad     d                       ; body length
        mov     a,l
        ora     a
        jz      en5
        adi     3
en5:    sta     PCNT                    ; new length (0 deletes)
        ; where: the first line numbered at or after it
        lxi     h,PROG
en6:    call    cmp_pend
        jnc     en_at                   ; at the end
        lda     LB0
        cmp     m
        jc      en_at                   ; that line is higher
        jnz     en7
        inx     h
        lda     LB1
        cmp     m
        dcx     h
        jc      en_at
        jz      en_same
en7:    call    nextl
        jmp     en6
en_same:
        push    h
        call    nextl
        pop     d
        push    d
        call    subde                   ; old length
        mov     c,l
        pop     h
        jmp     en8
en_at:  mvi     c,0
en8:    shld    GP                      ; at
        mov     a,c
        sta     WANT                    ; old length
        ; plen - old + new > AREA: error 4
        lhld    PLEN
        mov     e,c
        mvi     d,0
        call    subde
        lda     PCNT
        mov     e,a
        mvi     d,0
        dad     d
        shld    SV                      ; the new plen
        xchg
        lxi     h,AREA
        call    cmphd
        jc      err4
        ; the tail: from at + old to the end, moves to at + new
        lhld    PLEN
        lxi     d,PROG
        dad     d
        push    h                       ; end
        lhld    GP
        lda     WANT
        mov     e,a
        mvi     d,0
        dad     d                       ; source
        pop     d
        xchg                            ; HL = end, DE = source
        call    subde                   ; count
        mov     b,h
        mov     c,l
        lhld    GP
        lda     PCNT
        add     l
        mov     l,a
        mvi     a,0
        adc     h
        mov     h,a                     ; destination
        push    h
        lxi     h,PCNT
        lda     WANT
        sub     m                       ; old - new
        pop     h
        jc      en_up                   ; growing: copy from the end
        ; forward copy
en9:    mov     a,b
        ora     c
        jz      en_put
        ldax    d
        mov     m,a
        inx     d
        inx     h
        dcx     b
        jmp     en9
en_up:  dad     b                       ; ends: destination and source
        xchg
        dad     b
        xchg
en10:   mov     a,b
        ora     c
        jz      en_put
        dcx     h
        dcx     d
        ldax    d
        mov     m,a
        dcx     b
        jmp     en10
en_put: lda     PCNT
        ora     a
        jz      en_done
        lhld    GP
        lda     LB0
        mov     m,a
        inx     h
        lda     LB1
        mov     m,a
        inx     h
        lxi     d,INBUF
en11:   ldax    d
        mov     m,a
        inx     h
        inx     d
        ora     a
        jnz     en11
en_done:
        lhld    SV
        shld    PLEN
        ret

; HL = the body of the line a GOTO, GOSUB, RUN or LIST value names (the
; value at HL): a line number 1-999 or a label. Error 2 if none.
find:   mov     a,m
        ani     7Fh
        jnz     fd_str
        xchg
        call    FTOI
        jc      THROW
        mov     a,h
        ora     a
        jm      err2
        ora     l
        jz      err2
        lxi     d,1000
        call    cmphd
        jnc     err2
        call    tobcd
        lxi     h,PROG
fd1:    call    cmp_pend
        jnc     err2
        mov     a,m
        cmp     d
        jnz     fd2
        inx     h
        mov     a,m
        dcx     h
        cmp     e
        jz      fd_hit
fd2:    push    d
        call    nextl
        pop     d
        jmp     fd1
fd_hit: inx     h
        inx     h
        ret
fd_str: call    sget7
        xchg
        shld    SPTR
        mov     a,c
        sta     SLEN
        lxi     h,PROG
fd3:    call    cmp_pend
        jnc     err2
        push    h
        inx     h
        inx     h
        mov     a,m
        cpi     C_QT
        jnz     fd_no
        call    string_at
        mov     a,c
        cpi     8
        jc      fd4
        mvi     c,7
fd4:    lda     SLEN
        cmp     c
        jnz     fd_no
        lhld    SPTR
fd5:    mov     a,c
        ora     a
        jz      fd_yes
        ldax    d
        cmp     m
        jnz     fd_no
        inx     d
        inx     h
        dcr     c
        jmp     fd5
fd_yes: pop     h
        jmp     fd_hit
fd_no:  pop     h
        call    nextl
        jmp     fd3

; HL = the number of the line holding address HL, 0 if none.
line_of:
        shld    LQ
        lxi     h,PROG
lo1:    call    cmp_pend
        jnc     lo_none
        push    h
        call    nextl
        dcx     h                       ; its EOL
        xchg
        lhld    LQ
        call    cmphd                   ; p <= EOL?
        jz      lo_in
        jc      lo_in
        pop     h
        xchg
        inx     h
        jmp     lo1
lo_in:  pop     h
        push    h
        inx     h
        inx     h
        xchg
        lhld    LQ
        call    cmphd                   ; p >= body?
        pop     h
        jc      lo_none
        jmp     linenum
lo_none:
        lxi     h,0
        ret

; ================================================================ memories

; HL = the address of memory n (HL): 1-22 A-V, 23-26 W-Z, 27-204 the
; flexible memories down from TOP; error 4 if it would reach the program.
celladdr:
        mov     a,h
        ora     a
        jnz     err4
        mov     a,l
        ora     a
        jz      err4
        cpi     23
        jc      ca_av
        cpi     27
        jc      ca_wz
        cpi     205
        jnc     err4
        sui     26
        mov     l,a
        mvi     h,0
        dad     h
        dad     h
        dad     h
        xchg
        lxi     h,TOP
        call    subde
        call    cmp_pend
        jc      err4
        ret
ca_av:  dcr     a
        lxi     d,AVC
        jmp     ca1
ca_wz:  sui     23
        lxi     d,WZC
ca1:    mov     l,a
        mvi     h,0
        dad     h
        dad     h
        dad     h
        dad     d
        ret

; DE = memory n (HL) read into the 8 bytes at DE; A = 1 to read a string,
; 0 a number. An all-zero memory reads as 0 or ""; the wrong type is
; error 1 (UB02).
load:   sta     WANT
        push    d
        call    celladdr
        pop     d
        push    h
        mvi     b,8
        xra     a
ld1:    ora     m
        inx     h
        dcr     b
        jnz     ld1
        pop     h
        ora     a
        jnz     ld2
        xchg
        call    zero8
        lda     WANT
        ora     a
        rz
        mvi     m,STR_MARK
        ret
ld2:    mov     a,m
        ani     7Fh
        jz      ld3
        mvi     a,1
ld3:    mov     b,a
        lda     WANT
        cmp     b
        jnz     err1
        xchg                            ; HL = destination, DE = memory
        jmp     cp8

; Memory TN = the value at HL: a number rounded to 10 digits (FST), a
; string cut to 7 characters.
store:  shld    SV
        lhld    TN
        call    celladdr
        xchg
        lhld    SV
        mov     a,m
        ani     7Fh
        jnz     sto_s
        xchg
        call    FST
        jc      THROW
        ret
sto_s:  push    d
        call    sget7
        pop     h
        mvi     m,STR_MARK
        inx     h
        mvi     b,7
sto1:   mov     a,c
        ora     a
        jz      sto2
        ldax    d
        mov     m,a
        inx     d
        inx     h
        dcr     c
        dcr     b
        jmp     sto1
sto2:   mov     a,b
        ora     a
        rz
        mvi     m,0
        inx     h
        dcr     b
        jmp     sto2

; ================================================================ evaluator
; reference.Basic.expr: values on VSTK, operators on OSTK. EXPR evaluates
; the expression at HL; the value is at VSTK, HL (and EP) after it, on a
; terminator the caller checks. EXPRC: an IF condition, where two strings
; may be compared with =.

EXPRC:  mvi     a,1
        jmp     ex0
EXPR:   xra     a
ex0:    sta     COND
        shld    EP
        xra     a
        sta     VCNT
        sta     OCNT
        inr     a
        sta     EXPECT
ex_loop:
        lhld    EP
        mov     a,m
        mov     b,a
        lda     EXPECT
        ora     a
        jz      ex_after
        mov     a,b
        cpi     C_MIN
        jnz     ex_e1
        mvi     a,K_NEG
        mvi     b,P_NEG
        call    opush
        jmp     ex_next
ex_e1:  cpi     C_PLUS
        jz      ex_next
        call    isfn
        jnc     ex_e2
        mvi     b,P_FN
        call    opush
        jmp     ex_next
ex_e2:  cpi     C_LP
        jnz     ex_e3
        mvi     a,K_LP
        mvi     b,P_NONE
        call    opush
        jmp     ex_next
ex_e3:  call    operand
        jmp     ex_loop
ex_next:
        lhld    EP
        inx     h
        shld    EP
        jmp     ex_loop

ex_after:
        mov     a,b
        cpi     C_RP
        jnz     ex_a1
ex_rp1: lda     OCNT
        ora     a
        jz      ex_done                 ; not ours: the caller's
        call    otop
        inx     h
        mov     a,m
        cpi     P_NONE
        jz      ex_rp2
        call    reduce_one
        jmp     ex_rp1
ex_rp2: call    opop
        push    psw
        lhld    EP
        inx     h
        shld    EP
        pop     psw
        call    aclose
        jmp     ex_loop
ex_a1:  cpi     C_GT
        jc      ex_a2
        cpi     C_POW + 1
        jc      ex_bin
        cpi     T_GE
        jc      ex_a2
        cpi     T_NE + 1
        jc      ex_bin
ex_a2:  cpi     C_PI
        jz      ex_imp
        call    isletter
        jnc     ex_a3
ex_imp: mvi     a,P_IMP                 ; implicit multiplication
        mvi     d,0
        call    reduce_to
        mvi     a,K_IMP
        mvi     b,P_IMP
        call    opush
        mvi     a,1
        sta     EXPECT
        jmp     ex_loop
ex_a3:  ora     a
        jz      ex_done
        cpi     C_COL
        jz      ex_done
        cpi     C_COM
        jz      ex_done
        cpi     C_SEMI
        jz      ex_done
        cpi     80h
        jc      err1                    ; a number, ( or √ (BB08..BB19)
        call    isfn
        jc      err1
        jmp     ex_done                 ; THEN, TO, STEP, a statement

ex_bin: cpi     C_POW
        jnz     ex_b1
        mvi     c,P_POW                 ; ^ after an implicit multiplication
        lda     OCNT                    ; binds tighter (BB06)
        ora     a
        jz      ex_b0
        call    otop
        mov     a,m
        cpi     K_IMP
        jz      ex_b3
        inx     h
        mov     a,m
        cpi     P_POW3
        jnz     ex_b0
ex_b3:  mvi     c,P_POW3
ex_b0:  mov     a,c
        sta     CURP
        mvi     d,1                     ; right to left
        call    reduce_to
        jmp     ex_bpush
ex_b1:  mvi     c,P_ADD
        cpi     C_PLUS
        jz      ex_b2
        cpi     C_MIN
        jz      ex_b2
        mvi     c,P_MUL
        cpi     C_MUL
        jz      ex_b2
        cpi     C_DIV
        jz      ex_b2
        mvi     c,P_REL
ex_b2:  mov     a,c
        sta     CURP
        mvi     d,0
        call    reduce_to
ex_bpush:
        lda     CURP
        mov     b,a
        lhld    EP
        mov     a,m
        call    opush
        mvi     a,1
        sta     EXPECT
        jmp     ex_next

ex_done:
        lda     EXPECT
        ora     a
        jnz     err1
ex_c1:  lda     OCNT                    ; the end closes what is open
        ora     a                       ; (BD05, BD06)
        jz      ex_ret
        call    otop
        inx     h
        mov     a,m
        cpi     P_NONE
        jz      ex_c2
        call    reduce_one
        jmp     ex_c1
ex_c2:  call    opop
        call    aclose
        jmp     ex_c1
ex_ret: lhld    EP
        ret

; A number, string, π or variable at EP. A( and A$( push their marker
; and leave the value to the index expression.
operand:
        lhld    EP
        mov     a,m
        cpi     C_PI
        jnz     op1
        call    vpush
        call    FPI
        lhld    EP
        inx     h
        shld    EP
        jmp     op_val
op1:    cpi     C_QT
        jnz     op2
        call    vpush
        push    h
        lhld    EP
        call    string_at
        shld    EP
        pop     h
        mvi     m,STR_LIT
        inx     h
        mov     m,e
        inx     h
        mov     m,d
        inx     h
        mov     m,c
        jmp     op_val
op2:    call    isdigit
        jc      op_num
        cpi     C_DOT
        jz      op_num
        cpi     C_EXP
        jnz     op3
op_num: call    vpush
        call    numlit
        jmp     op_val
op3:    call    isletter
        jnc     err1
        mov     c,a
        mvi     b,0
        inx     h
        mov     a,m
        cpi     C_DOL
        jnz     op4
        inr     b
        inx     h
op4:    mov     a,c
        cpi     C_A
        jnz     op5
        mov     a,m
        cpi     C_LP
        jnz     op5
        inx     h
        shld    EP
        mov     a,b
        adi     K_AN
        mvi     b,P_NONE
        jmp     opush
op5:    shld    EP
        mov     a,b
        sta     WANT
        mov     a,c
        sui     50h
        sta     LB0
        lda     VCNT                    ; the value is read first, then
        add     a                       ; pushed (reference: load, push_val)
        add     a
        add     a
        mov     e,a
        mvi     d,VSTK >> 8
        lda     VCNT
        cpi     9
        jnc     op6
        lda     LB0
        mov     l,a
        mvi     h,0
        lda     WANT
        call    load
op6:    call    vpush
op_val: xra     a
        sta     EXPECT
        ret

; The number literal at EP into the value at HL (FVAL); EP after it. An
; exponent marker with no digits before it is 1E... (the book's E-9).
; FVAL must read it all: a second EXP, or a point in the exponent, is
; error 1 (reference.literal, a choice).
numlit: push    h
        lhld    EP
        lxi     d,NUMTXT
        mov     a,m
        cpi     C_EXP
        jnz     nl1
        mvi     a,'1'
        stax    d
        inx     d
nl1:    mov     a,m
        call    isdigit
        jnc     nl2
        sui     C_0 - '0'
        jmp     nl_put
nl2:    cpi     C_DOT
        mvi     a,'.'
        jz      nl_put
        mov     a,m
        cpi     C_EXP
        mvi     a,'E'
        jz      nl_put
        mov     a,m
        cpi     C_MIN
        jz      nl3
        cpi     C_PLUS
        jnz     nl_end
nl3:    dcx     h
        mov     a,m
        inx     h
        cpi     C_EXP
        jnz     nl_end
        mov     a,m
        cpi     C_MIN
        mvi     a,'-'
        jz      nl_put
        mvi     a,'+'
nl_put: stax    d
        inx     d
        inx     h
        jmp     nl1
nl_end: xra     a
        stax    d
        shld    EP
        pop     h
        lxi     d,NUMTXT
        call    FVAL
        jc      THROW
        ldax    d                       ; past what FVAL read: the end?
        ora     a
        jnz     err1
        ret

; The value stack: HL = the top value (vtop), a new one (vpush, error 1
; past 9).
vpush:  lda     VCNT
        cpi     9
        jz      err1
        inr     a
        sta     VCNT
vtop:   lda     VCNT
        dcr     a
        add     a
        add     a
        add     a
        mov     l,a
        mvi     h,VSTK >> 8
        ret

; The operator stack: push A = kind, B = priority (error 1 past 15); HL =
; the top entry (otop); pop it, A = its kind (opop).
opush:  mov     c,a
        lda     OCNT
        cpi     15
        jz      err1
        inr     a
        sta     OCNT
        call    otop
        mov     m,c
        inx     h
        mov     m,b
        ret
otop:   lda     OCNT
        dcr     a
        add     a
        adi     OSTK & 0FFh
        mov     l,a
        mvi     h,OSTK >> 8
        ret
opop:   call    otop
        lda     OCNT
        dcr     a
        sta     OCNT
        mov     a,m
        ret

; A( or A$( closed (kind in A): the index on top becomes the memory.
aclose: cpi     K_AN
        jz      ac1
        cpi     K_AS
        rnz
ac1:    sui     K_AN
        sta     WANT
        call    vtop
        call    numck
        xchg
        call    FTOI
        jc      THROW
        push    h
        call    vtop
        xchg
        pop     h
        lda     WANT
        jmp     load

; Apply the stacked operators of priority A or more (D = 1: more only,
; for ^ right to left); stop at a parenthesis.
reduce_to:
        sta     RPRIO
        mov     a,d
        sta     RRIGHT
rt1:    lda     OCNT
        ora     a
        rz
        call    otop
        inx     h
        mov     a,m
        cpi     P_NONE
        rz
        mov     b,a
        lda     RPRIO
        mov     c,a
        mov     a,b
        cmp     c
        rc                              ; lower
        jnz     rt2
        lda     RRIGHT                  ; equal
        ora     a
        rnz
rt2:    call    reduce_one
        jmp     rt1

; Apply the top operator.
reduce_one:
        call    opop
        cpi     K_NEG
        jnz     ro1
        call    vtop
        call    numck
        call    FNEG
        jc      THROW
        ret
ro1:    call    isfn
        jnc     ro2
        cpi     C_SQR
        lxi     h,FSQR
        jz      ro1a
        sui     0A0h
        add     a
        mov     e,a
        mvi     d,0
        lxi     h,FNTAB
        dad     d
        mov     e,m
        inx     h
        mov     d,m
        xchg
ro1a:   shld    FNA
        call    vtop
        call    numck
        lda     MODE
        mov     b,a
        call    fncall
        jc      THROW
        ret
fncall: push    h
        lhld    FNA
        xthl
        ret
ro2:    cpi     K_IMP
        jnz     ro3
        mvi     a,C_MUL
ro3:    sta     BOP
        call    vtop
        xchg                            ; DE = Y
        lxi     h,-8
        dad     d                       ; HL = X
        call    binary
        lda     VCNT
        dcr     a
        sta     VCNT
        ret

; X (HL) = X op Y (DE), op in BOP (reference.binary).
binary: lda     BOP
        cpi     C_EQ
        jz      rel
        cpi     C_GT
        jz      rel
        cpi     C_LT
        jz      rel
        cpi     T_GE
        jnc     rel
        call    numck
        xchg
        call    numck
        xchg
        lda     BOP
        cpi     C_PLUS
        jz      FADDc
        cpi     C_MIN
        jz      FSUBc
        cpi     C_MUL
        jz      FMULc
        cpi     C_DIV
        jz      FDIVc
        call    FPWR
        jc      THROW
        ret
FADDc:  call    FADD
        jc      THROW
        ret
FSUBc:  call    FSUB
        jc      THROW
        ret
FMULc:  call    FMUL
        jc      THROW
        ret
FDIVc:  call    FDIV
        jc      THROW
        ret
rel:    mov     a,m
        ani     7Fh
        mov     b,a
        ldax    d
        ani     7Fh
        ora     b
        jz      rel_n
        ; two strings, =, in an IF condition only (BC09, BC12, BC18, BC19)
        mov     a,m
        ani     7Fh
        jz      err1
        ldax    d
        ani     7Fh
        jz      err1
        lda     BOP
        cpi     C_EQ
        jnz     err1
        lda     COND
        ora     a
        jz      err1
        push    h
        call    streq7
        pop     h
        jmp     rel_r
rel_n:  push    h
        call    FCMP
        pop     h
        jc      THROW
rel_r:  mov     c,a                     ; 0 =, 1 >, FFh <
        lda     BOP
        cpi     C_EQ
        jz      rl_eq
        cpi     T_NE
        jz      rl_ne
        cpi     C_LT
        jz      rl_lt
        cpi     C_GT
        jz      rl_gt
        cpi     T_LE
        jz      rl_le
        mov     a,c                     ; >=: not <
        cpi     0FFh
        jmp     rl_nz
rl_le:  mov     a,c                     ; not >
        cpi     1
        jmp     rl_nz
rl_eq:  mov     a,c
        ora     a
        jz      rl_t
        jmp     rl_f
rl_ne:  mov     a,c
        ora     a
        jnz     rl_t
        jmp     rl_f
rl_lt:  mov     a,c
        cpi     0FFh
        jz      rl_t
        jmp     rl_f
rl_gt:  mov     a,c
        cpi     1
        jz      rl_t
        jmp     rl_f
rl_nz:  jnz     rl_t
rl_f:   jmp     zero8
rl_t:   lxi     d,ONE
        jmp     cp8

; ================================================================ displays

; DBUF = 24 spaces; DP at its start, DREM = 24.
dclear: lxi     h,DBUF
        shld    DP
        mvi     b,24
        mvi     a,24
        sta     DREM
dc1:    mvi     m,C_SP
        inx     h
        dcr     b
        jnz     dc1
        ret

; Put A at DP, if there is room.
dput:   push    h
        push    b
        mov     b,a
        lda     DREM
        ora     a
        jz      dp1
        dcr     a
        sta     DREM
        lhld    DP
        mov     m,b
        inx     h
        shld    DP
dp1:    mov     a,b
        pop     b
        pop     h
        ret

; Put C characters from DE at DP.
dputs:  mov     a,c
        ora     a
        rz
        ldax    d
        call    dput
        inx     d
        dcr     c
        jmp     dputs

; Put the number HL in decimal at DP.
dputn:  lxi     d,NUMTXT
        call    decdig
        xchg
        lxi     d,NUMTXT
dn1:    call    cmphd
        rz
        push    h
        ldax    d
        adi     C_0
        call    dput
        pop     h
        inx     d
        jmp     dn1

; Show DBUF, A = kind.
show:   lxi     h,DBUF
        jmp     DISP

; Show error A, in line HL (0: none): the line and `:`, the code in
; column 8, 16 dots (reference.show_error).
show_err:
        push    psw
        push    h
        call    dclear
        pop     h
        mov     a,h
        ora     l
        jz      se1e
        call    dputn
        mvi     a,C_COL
        call    dput
se1e:   pop     psw
        adi     C_0
        sta     DBUF + 7
        lxi     h,DBUF + 8
        mvi     b,16
se2:    mvi     m,C_DOT
        inx     h
        dcr     b
        jnz     se2
        mvi     a,5
        jmp     show

; The text of the value at HL: DE = characters, C = length. A = 1: a
; number under USING if one is set.
vtext:  mov     b,a
        mov     a,m
        ani     7Fh
        jnz     sget
        xchg
        lxi     h,NTXT
        mov     a,b
        ora     a
        jz      vt_d
        lda     MASKON
        ora     a
        jz      vt_d
        lda     MASKB
        mov     b,a
        lda     MASKC
        mov     c,a
        lda     MASKA
        call    FUSING
        jmp     vt_c
vt_d:   call    FDISP
vt_c:   jc      THROW
        mov     c,b
        lxi     h,NTXT
        push    b
vt1:    mov     a,b                     ; ASCII to codes
        ora     a
        jz      vt9
        mov     a,m
        cpi     '.'
        mvi     d,C_DOT
        jz      vt2
        cpi     'E'
        mvi     d,C_EXP
        jz      vt2
        cpi     '-'
        mvi     d,C_MIN
        jz      vt2
        cpi     ' '
        mvi     d,C_SP
        jz      vt2
        adi     C_0 - '0'
        mov     d,a
vt2:    mov     m,d
        inx     h
        dcr     b
        jmp     vt1
vt9:    pop     b
        lxi     d,NTXT
        ret

; DBUF = the value at HL: a number right-justified, a string
; left-justified (A = 1: under USING).
showv:  mov     b,a
        mov     a,m
        ani     7Fh
        push    psw
        mov     a,b
        call    vtext
        call    dclear
        pop     psw
        jnz     dputs                   ; a string: from the left
showr:  mov     a,c                     ; right-justified
        cpi     25
        jnc     dputs
        mvi     a,24
        sub     c
        mov     l,a
        mvi     h,0
        push    d
        lxi     d,DBUF
        dad     d
        pop     d
        shld    DP
        jmp     dputs

; ================================================================ statements

; Run from HL until the end of the program, END, STOP or an error (shown
; with its line).
run_from:
        shld    RP
        xra     a
        sta     CONTOK
        lxi     h,run_body
        call    CATCH
        rnc
        cpi     K_BRK
        jz      rb_brk2
        cpi     K_NI
        jz      notimpl
        push    psw
        lhld    HERE
        call    line_of
        pop     psw
        jmp     show_err
run_body:
        lhld    RP
        shld    HERE
        call    BRKCHK
        jc      rb_brk
        lda     DBG                     ; DEBUG: leaving a line, stop and
        ora     a                       ; show its number (manual p.72)
        jz      rb_run
        lhld    RP
        call    line_of
        xchg                            ; DE = this statement's line
        lhld    DBGL
        mov     a,h
        ora     l
        jz      rb_dl
        call    cmphd
        jz      rb_run
        push    h
        call    dclear                  ; nn:
        pop     h
        call    dputn
        mvi     a,C_COL
        call    dput
        mvi     a,4
        call    show
        lxi     h,0
        shld    DBGL
        lhld    LASTP                   ; ↑ shows where it stopped
        shld    VIEWP
        lhld    RP
        shld    CONTP
        mvi     a,1
        sta     CONTOK
        mvi     a,2
        sta     BSTAT
        ret
rb_dl:  xchg
        shld    DBGL
rb_run: lhld    RP
        call    statement
        mov     a,h
        ora     l
        rz
        mov     a,m                     ; where a statement ended (a jump:
        cpi     C_COL                   ; the jump itself)
        jz      rb_lp
        ora     a
        jz      rb_lp
        push    h
        lhld    HERE
        shld    LASTP
        pop     h
        jmp     rb_lp2
rb_lp:  shld    LASTP
rb_lp2:
        mov     a,m
        cpi     C_COL
        jz      rb_col
        ora     a
        jnz     rb_go                   ; the body of a line jumped to
        inx     h                       ; EOL: the end of the program?
        call    cmp_pend
        rnc
        inx     h
        inx     h
        jmp     rb_go
rb_col: inx     h
rb_go:  shld    RP
        jmp     run_body
rb_brk: lhld    RP                      ; BREAK: CONT runs this statement
        shld    CONTP
        shld    VIEWP
        mvi     a,1
        sta     CONTOK
rb_brk2:
        mvi     a,2
        sta     BSTAT
        ret

; Break the run; CONT goes on at HL.
brk_at: shld    CONTP
        push    h
        lhld    HERE                    ; ↑ shows the statement broken
        shld    VIEWP
        pop     h
        mvi     a,1
        sta     CONTOK
        mvi     a,K_BRK
        jmp     THROW

; One statement at HL. Returns HL = where to go on (the `:` or EOL after
; it, or the body of a line jumped to), 0 to stop.
statement:
        mov     a,m
        cpi     C_QT
        jnz     st1
        call    string_at               ; a label; `:` or nothing may
        mov     a,m                     ; follow it (BC25)
        cpi     C_COL
        rz
        ora     a
        rz
st1:    mov     a,m
        inx     h
        cpi     T_AREAD
        jz      st_aread
        push    psw
        xra     a                       ; AREAD only as the first statement
        sta     ARDOK                   ; of a DEF key's program
        pop     psw
        call    tapeop
        inr     b
        dcr     b
        jnz     st_tape
        cpi     T_LET
        jz      let_
        cpi     T_REM
        jz      to_eol
        cpi     T_PRINT
        mvi     b,1
        jz      print_
        cpi     T_PAUSE
        mvi     b,2
        jz      print_
        cpi     T_USING
        jz      using_
        cpi     T_END
        jz      st_stop
        cpi     T_STOP
        jz      st_brk
        cpi     T_GOTO
        jz      st_goto
        cpi     T_GOSUB
        jz      st_gosub
        cpi     T_RETURN
        jz      st_ret
        cpi     T_IF
        jz      st_if
        cpi     T_FOR
        jz      st_for
        cpi     T_NEXT
        jz      st_next
        cpi     T_INPUT
        jz      st_input
        cpi     T_DEGREE
        mvi     b,0
        jz      st_mode
        cpi     T_RADIAN
        mvi     b,1
        jz      st_mode
        cpi     T_GRAD
        mvi     b,2
        jz      st_mode
        cpi     T_CLEAR
        jz      st_clear
        cpi     T_BEEP
        jz      st_beep
        cpi     80h
        mvi     a,K_NI
        jnc     THROW
        dcx     h
        jmp     let_

st_stop:
        lxi     h,0
        ret

; A tape statement in a program: CSAVE, CLOAD and CLOAD? are typed only
; (manual pp.77-79).
st_tape:
        mov     a,b
        cpi     TP_CHAIN
        jc      err1
        jmp     tape_

; The tape statement whose keyword A was read, HL after it: B = its
; operation (TP_...) and HL past its ? or #, or B = 0. A is kept
; (reference.tape_op).
tapeop: mov     c,a
        mvi     b,TP_CSAVE
        cpi     T_CSAVE
        rz
        mvi     b,TP_CHAIN
        cpi     T_CHAIN
        rz
        cpi     T_CLOAD
        jnz     tk1x
        mvi     b,TP_CLOAD
        mov     a,m
        cpi     C_QM
        mov     a,c
        rnz
        inx     h
        mvi     b,TP_VERIFY
        ret
tk1x:    mvi     b,TP_PRINT
        cpi     T_PRINT
        jz      tk2x
        mvi     b,TP_INPUT
        cpi     T_INPUT
        jz      tk2x
tk0x:    mvi     b,0
        ret
tk2x:    mov     a,m
        cpi     C_HASH
        mov     a,c
        jnz     tk0x
        inx     h
        ret

; Tape statement B, HL after its keyword: the name, then CHAIN's line or
; label, or PRINT#'s and INPUT#'s first memory; TAPE does it. Returns HL
; as statement does: after the statement, or for CHAIN the body to run
; (0: none), the stacks emptied as RUN does (reference.tape_).
tape_:  mov     a,b
        sta     TPOP
        call    EXPR                    ; the name: a string
        lda     VSTK
        ani     7Fh
        jz      err1
        push    h
        lxi     h,VSTK
        call    sget7
        lxi     h,TNAME
        call    put7
        lxi     h,1                     ; from A
        shld    TCELL
        xra     a
        sta     TCHN
        pop     h
        lda     TPOP
        cpi     TP_CHAIN
        jnz     tq1
        mov     a,m
        cpi     C_COM
        jnz     tq_end
        inx     h
        call    EXPR                    ; kept: the program goes
        push    h
        lda     VSTK
        cpi     STR_LIT
        jz      tq_lit
        lxi     h,TVAL
        lxi     d,VSTK
        call    cp8
        jmp     tq0
tq_lit: lxi     h,VSTK                  ; a literal: as a memory keeps it
        call    sget7
        lxi     h,TVAL
        mvi     m,STR_MARK
        inx     h
        call    put7
tq0:    mvi     a,1
        sta     TCHN
        pop     h
        jmp     tq_end
tq1:    cpi     TP_PRINT
        jc      tq_end
        mov     a,m
        cpi     C_SEMI
        jnz     tq_end
        inx     h
        call    target
        push    h
        lhld    TN
        shld    TCELL
        call    celladdr                ; error 4 past the memories
        pop     h
tq_end: mov     a,m
        cpi     C_COL
        jz      tq2
        ora     a
        jnz     err1
tq2:    push    h
        lhld    TCELL
        lxi     d,TNAME
        lda     TPOP
        call    TAPE
        jc      THROW
        pop     h
        lda     TPOP
        cpi     TP_CHAIN
        rnz
        xra     a
        sta     NGOS
        sta     NFOR
        lda     TCHN
        ora     a
        lxi     h,TVAL
        jnz     find
        lhld    PLEN
        mov     a,h
        ora     l
        rz
        lxi     h,PROG + 2
        ret

; The C codes at DE (7 at most) into 7 bytes at HL, 0 after them.
put7:   mvi     b,7
pt71:    mov     a,c
        ora     a
        jz      pt72
        ldax    d
        inx     d
        dcr     c
        jmp     pt73
pt72:    xra     a
pt73:    mov     m,a
        inx     h
        dcr     b
        jnz     pt71
        ret

; BEEP n: the machine sounds n beeps (none for n below 1).
st_beep:
        call    EXPR
        push    h
        lxi     h,VSTK
        call    numck
        xchg
        call    FTOI
        jc      THROW
        mov     a,h
        ora     a
        jm      sb1
        ora     l
        cnz     BEEPN
sb1:    pop     h
        ret

; AREAD v: in a program a DEF key started, as its first statement, v
; takes what the display showed (ARDTXT): a number or expression, or
; for a string the text (manual p.70). Anywhere else it does nothing.
st_aread:
        call    target
        lda     ARDOK
        ora     a
        rz
        xra     a
        sta     ARDOK
        push    h
        lda     TS
        ora     a
        jnz     ar_str
        lxi     d,ARDTXT
        lxi     h,INBUF
        mvi     c,80
        call    TOKENIZE
        lxi     h,INBUF
        call    EXPR
        mov     a,m
        ora     a
        jnz     err1
        call    typeck
        lxi     h,VSTK
        call    store
        pop     h
        ret
ar_str: lxi     h,T1
        call    zero8
        mvi     m,STR_MARK
        inx     h
        lxi     d,ARDTXT
        mvi     b,7
ar1:    ldax    d
        ora     a
        jz      ar2
        mov     m,a
        inx     h
        inx     d
        dcr     b
        jnz     ar1
ar2:    lxi     h,T1
        call    store
        pop     h
        ret
st_brk: shld    CONTP                   ; STOP: BREAK AT n (manual p.70);
        mvi     a,1                     ; CONT goes on after it
        sta     CONTOK
        push    h
        lhld    HERE
        shld    VIEWP
        pop     h
        dcx     h
        call    line_of
        push    h
        call    dclear
        lxi     d,S_BREAK
        mvi     c,9
        call    dputs
        pop     h
        call    dputn
        mvi     a,4
        call    show
        lxi     h,0
        ret
st_mode:
        mov     a,b
        sta     MODE
        ret
st_clear:
        push    h
        call    do_clear
        pop     h
        ret
st_goto:
        call    EXPR
        lxi     h,VSTK
        jmp     find
st_gosub:
        call    EXPR
        shld    GP
        lxi     h,VSTK
        call    find
        lda     NGOS
        cpi     DEPTH
        jz      err3
        push    h
        add     a
        mov     e,a
        mvi     d,0
        lxi     h,GOSTK
        dad     d
        xchg
        lhld    GP
        xchg
        mov     m,e
        inx     h
        mov     m,d
        lda     NGOS
        inr     a
        sta     NGOS
        pop     h
        ret
st_ret: lda     NGOS
        ora     a
        jz      err3
        dcr     a
        sta     NGOS
        add     a
        mov     e,a
        mvi     d,0
        lxi     h,GOSTK
        dad     d
        mov     e,m
        inx     h
        mov     d,m
        xchg
        ret

; CLEAR: A-V, W-Z and the free part of the shared area to zero.
do_clear:
        lxi     h,AVC
        lxi     b,IMGEND - AVC
        call    zfill
        lhld    PLEN
        lxi     d,PROG
        dad     d
        push    h
        xchg
        lxi     h,STACKS
        call    subde
        mov     b,h
        mov     c,l
        pop     h
        jmp     zfill

; An assignment target at HL: TN = the memory, TS = 1 for a string, HL
; after it.
target: mov     a,m
        call    isletter
        jnc     err1
        mov     c,a
        mvi     b,0
        inx     h
        mov     a,m
        cpi     C_DOL
        jnz     tg1
        inr     b
        inx     h
tg1:    mov     a,b
        sta     TS
        mov     a,c
        cpi     C_A
        jnz     tg2
        mov     a,m
        cpi     C_LP
        jnz     tg2
        inx     h
        call    EXPR
        mov     a,m
        cpi     C_RP
        jnz     err1
        inx     h
        push    h
        lxi     h,VSTK
        call    numck
        xchg
        call    FTOI
        jc      THROW
        shld    TN
        pop     h
        ret
tg2:    mov     a,c
        sui     50h
        mov     e,a
        mvi     d,0
        xchg
        shld    TN
        xchg
        ret

; target = expression; HL after it. (EXPR leaves TN and TS alone.)
assign: call    target
        mov     a,m
        cpi     C_EQ
        jnz     err1
        inx     h
        call    EXPR
        call    typeck
        push    h
        lxi     h,VSTK
        call    store
        pop     h
        ret

; Error 1 unless the value at VSTK is a string exactly when TS says so.
typeck: lda     VSTK
        ani     7Fh
        jz      tc1
        mvi     a,1
tc1:    mov     b,a
        lda     TS
        cmp     b
        jnz     err1
        ret

; Assignments, separated by commas (manual p.53).
let_:   call    assign
        mov     a,m
        cpi     C_COM
        rnz
        inx     h
        jmp     let_

; IF: a number is true when > 0, a string when not empty; false goes to
; the next line. THEN n is GOTO n.
st_if:  call    EXPRC
        lda     VSTK
        ani     7Fh
        jz      if_num
        push    h
        lxi     h,VSTK
        call    sget
        pop     h
        mov     a,c
        ora     a
        jz      to_eol
        jmp     if_t
if_num: lda     VSTK
        ora     a
        jm      to_eol
        lda     VSTK + 2
        ora     a
        jz      to_eol
if_t:   mov     a,m
        cpi     T_THEN
        jnz     statement
        inx     h
        call    EXPR
        lxi     h,VSTK
        jmp     find

; A FOR limit or step, the value at HL: HL = its integer part, at most 3
; digits (BC31), else error 1.
loopint:
        call    numck
        xchg
        call    FTOI
        jc      THROW
        push    h
        mov     a,h
        ora     a
        jp      li1
        call    neghl
li1:    lxi     d,1000
        call    cmphd
        pop     h
        jnc     err1
        ret

; FOR v = a TO b [STEP c]. An entry of FORSTK: where to loop back (2
; bytes), the memory (1), the limit and the step as two 12-bit numbers.
st_for: call    target
        lda     TS
        ora     a
        jnz     err1
        mov     a,m
        cpi     C_EQ
        jnz     err1
        inx     h
        call    EXPR
        push    h
        lxi     h,T1
        lxi     d,VSTK
        call    cp8
        pop     h
        mov     a,m
        cpi     T_TO
        jnz     err1
        inx     h
        call    EXPR
        push    h
        lxi     h,T2
        lxi     d,VSTK
        call    cp8
        pop     h
        mov     a,m
        cpi     T_STEP
        jnz     sf1
        inx     h
        call    EXPR
        jmp     sf2
sf1:    push    h
        lxi     h,VSTK
        lxi     d,ONE
        call    cp8
        pop     h
sf2:    shld    GP
        lxi     h,T2
        call    loopint
        shld    FLIM
        lxi     h,VSTK
        call    loopint
        shld    FSTEP
        mov     a,h
        ora     l
        jz      err1
        lda     NFOR
        cpi     DEPTH
        jz      err3
        lxi     h,T1
        call    numck
        call    store
        call    fortop1                 ; the new entry
        xchg
        lhld    GP
        xchg
        mov     m,e
        inx     h
        mov     m,d
        inx     h
        lda     TN
        mov     m,a
        inx     h
        ; limit 12 bits, step 12 bits, in 3 bytes
        lda     FLIM + 1
        ani     0Fh
        mov     b,a
        lda     FLIM
        mov     c,a                     ; BC = limit, 12 bits
        mov     a,b
        rlc
        rlc
        rlc
        rlc
        mov     b,a
        mov     a,c
        rrc
        rrc
        rrc
        rrc
        ani     0Fh
        ora     b
        mov     m,a                     ; limit bits 11-4
        inx     h
        mov     a,c
        rlc
        rlc
        rlc
        rlc
        ani     0F0h
        mov     b,a
        lda     FSTEP + 1
        ani     0Fh
        ora     b
        mov     m,a                     ; limit bits 3-0, step bits 11-8
        inx     h
        lda     FSTEP
        mov     m,a
        lda     NFOR
        inr     a
        sta     NFOR
        lhld    GP
        ret

; HL = FORSTK + 6 * NFOR (fortop1, a new entry) or 6 * (NFOR - 1).
fortop: lda     NFOR
        dcr     a
        jmp     ft1
fortop1:
        lda     NFOR
ft1:    mov     b,a
        add     a
        add     b
        add     a
        mov     e,a
        mvi     d,0
        lxi     h,FORSTK
        dad     d
        ret

; HL = the 12-bit number in A (bits 11-8, low nibble) and C, sign-extended.
sext12: ani     0Fh
        mov     h,a
        mov     l,c
        ani     08h
        rz
        mov     a,h
        ori     0F0h
        mov     h,a
        ret

; NEXT [v]: the innermost loop must be v's (else error 4; none is error
; 3). NEXT tests before it steps: if the variable has reached the limit
; the loop ends, else the step is added and the body runs again.
st_next:
        xra     a
        sta     HASN
        mov     a,m
        call    isletter
        jnc     sn1
        call    target
        mvi     a,1
        sta     HASN
sn1:    shld    GP
        lda     NFOR
        ora     a
        jz      err3
        call    fortop
        shld    FE
        lda     HASN
        ora     a
        jz      sn2
        inx     h
        inx     h
        lda     TN + 1
        ora     a
        jnz     err4
        lda     TN
        cmp     m
        jnz     err4
sn2:    lhld    FE
        inx     h
        inx     h
        mov     a,m                     ; the memory
        sta     TN
        xra     a
        sta     TN + 1
        inx     h
        mov     a,m                     ; limit bits 11-4
        inx     h
        mov     b,m                     ; limit 3-0, step 11-8
        inx     h
        mov     c,m                     ; step 7-0
        mov     a,b
        call    sext12
        shld    FSTEP
        lhld    FE
        inx     h
        inx     h
        inx     h
        mov     a,m
        rrc
        rrc
        rrc
        rrc
        mov     d,a                     ; bits 11-4 rotated: 7-4 in 3-0
        inx     h
        mov     a,m
        rrc
        rrc
        rrc
        rrc
        ani     0Fh
        mov     e,a
        mov     a,d
        ani     0F0h
        ora     e
        mov     c,a                     ; limit bits 7-0
        mov     a,d
        call    sext12                  ; bits 11-8 from D's low nibble
        shld    FLIM
        ; cur = the memory, read as a number
        lhld    TN
        lxi     d,T1
        xra     a
        call    load
        lhld    FLIM
        lxi     d,T2
        call    itof
        lxi     h,T1
        lxi     d,T2
        call    FCMP
        jc      THROW
        mov     c,a
        lda     FSTEP + 1
        ora     a
        mov     a,c
        jm      sn_neg
        cpi     0FFh                    ; step > 0: done if cur >= limit
        jnz     sn_end
        jmp     sn_step
sn_neg: cpi     1                       ; step < 0: done if cur <= limit
        jnz     sn_end
sn_step:
        lhld    FSTEP
        lxi     d,T2
        call    itof
        lxi     h,T1
        lxi     d,T2
        call    FADD
        jc      THROW
        lxi     h,T1
        call    store
        lhld    FE
        mov     e,m
        inx     h
        mov     d,m
        xchg
        ret
sn_end: lda     NFOR
        dcr     a
        sta     NFOR
        lhld    GP
        ret

; The value at DE = the integer HL (signed).
itof:   push    d
        xra     a
        sta     NEG
        mov     a,h
        ora     a
        jp      if1
        call    neghl
        mvi     a,1
        sta     NEG
if1:    lxi     d,NUMTXT
        call    decdig
        lxi     h,NUMTXT
it2:    call    cmphd
        jz      it3
        mov     a,m
        adi     '0'
        mov     m,a
        inx     h
        jmp     it2
it3:    xra     a
        stax    d
        pop     h
        push    h
        lxi     d,NUMTXT
        call    FVAL
        pop     h
        lda     NEG
        ora     a
        rz
        jmp     FNEG

; INPUT ["prompt" ,|;] v, ...: each typed line is evaluated as an
; expression; a string variable takes the text as typed unless it starts
; with a quote. An error in the typed line shows with no line number and
; INPUT waits again (BC10). ENTER alone skips the rest of the line.
st_input:
        lxi     d,0
        mvi     c,0
        xra     a
        sta     PSEP
        mov     a,m
        cpi     C_QT
        jnz     in1
        call    string_at
        mov     a,m
        cpi     C_COM
        jz      in0
        cpi     C_SEMI
        jnz     in1
in0:    sta     PSEP
        inx     h
in1:    xchg
        shld    PROMPT
        mov     a,c
        sta     SLEN
        xchg
        call    target
        shld    GP
in_get: lhld    PROMPT
        xchg
        lda     SLEN
        mov     c,a
        lda     PSEP
        mov     b,a
        call    GETLN
        cpi     2
        jnz     in_g2
        lhld    HERE                    ; break: CONT asks again
        jmp     brk_at
in_g2:
        cpi     1
        jz      in_skip
        lda     TS
        ora     a
        jz      in_ev
        lda     TEXT
        cpi     C_QT
        jz      in_ev
        ; the text as typed, 7 characters
        lxi     h,T1
        call    zero8
        mvi     m,STR_MARK
        inx     h
        lxi     d,TEXT
        mvi     b,7
in2:    ldax    d
        ora     a
        jz      in3
        mov     m,a
        inx     h
        inx     d
        dcr     b
        jnz     in2
in3:    lxi     h,T1
        jmp     in_st
in_ev:  lxi     h,in_eval
        call    CATCH
        jnc     in_ok
        lxi     h,0
        call    show_err
        jmp     in_get
in_ok:  lxi     h,VSTK
in_st:  call    store
        lhld    GP
        mov     a,m
        cpi     C_COM
        rnz
        inx     h
        jmp     st_input
in_skip:
        lhld    GP
        jmp     to_eol
in_eval:
        lxi     d,TEXT
        lxi     h,INBUF
        mvi     c,80
        call    TOKENIZE
        lxi     h,INBUF
        call    EXPR
        mov     a,m
        ora     a
        jnz     err1
        jmp     typeck

; USING "mask" sets the format, USING alone cancels it (BC03); in PRINT
; a `;` follows.
using_: mov     a,m
        cpi     C_QT
        jnz     us_none
        call    string_at
        push    h
        call    parsemask
        pop     h
        jmp     us_semi
us_none:
        xra     a
        sta     MASKON
us_semi:
        mov     a,m
        cpi     C_SEMI
        rnz
        inx     h
        ret

; The mask, C characters at DE, for FUSING (reference.using): the number
; of characters before the point, after it, a point, floating if it ends
; in ^ (all trailing ^ dropped first). An empty mask is none.
parsemask:
        mov     a,c
        sta     MASKON
        ora     a
        rz
        mvi     b,0                     ; floating
        mov     l,c
        mvi     h,0
        dad     d
pm1:    mov     a,c
        ora     a
        jz      pm2
        dcx     h
        mov     a,m
        cpi     C_POW
        jnz     pm2
        mvi     b,2
        dcr     c
        jmp     pm1
pm2:    mov     a,b
        sta     MASKA
        mvi     b,0
pm3:    mov     a,b
        cmp     c
        jz      pm_np
        ldax    d
        cpi     C_DOT
        jz      pm_p
        inx     d
        inr     b
        jmp     pm3
pm_np:  mov     a,b
        sta     MASKB
        xra     a
        sta     MASKC
        ret
pm_p:   mov     a,b
        sta     MASKB
        mov     a,c
        sub     b
        dcr     a
        sta     MASKC
        lda     MASKA
        ori     1
        sta     MASKA
        ret

; PRINT and PAUSE (kind in B): one item, a number right-justified or a
; string left-justified; `,` puts two items in 12-column halves; `;`
; joins from the left.
print_: mov     a,b
        sta     PKIND
        mov     a,m
        cpi     T_USING
        jnz     pr0
        inx     h
        call    using_
pr0:    mov     a,m
        ora     a
        jz      pr_blank
        cpi     C_COL
        jnz     pr1
pr_blank:
        push    h
        call    dclear
        lda     PKIND
        call    show
        pop     h
        jmp     pr_hook
pr1:    xra     a
        sta     NITEM
        sta     SEPN
        sta     SEPC
        sta     LSEP
pr_item:
        lda     LSEP                    ; after `;` a variable or a string
        cpi     C_SEMI                  ; (BC14, BC22)
        jnz     pr2
        mov     a,m
        cpi     C_QT
        jz      pr2
        call    isletter
        jnc     err1
pr2:    call    EXPR
        push    h
        lda     NITEM
        mov     l,a
        mvi     h,0
        dad     h
        dad     h
        dad     h
        lxi     d,ITEMS
        dad     d
        lxi     d,VSTK
        call    cp8
        lda     NITEM
        inr     a
        sta     NITEM
        pop     h
        mov     a,m
        cpi     C_COM
        jz      pr3
        cpi     C_SEMI
        jnz     pr_out
pr3:    mov     b,a
        lda     SEPC
        ora     a
        jnz     err1                    ; `,` takes two items (BC24, BC28)
        mov     a,b
        sta     LSEP
        cpi     C_COM
        jnz     pr4
        sta     SEPC
pr4:    lda     SEPN
        inr     a
        sta     SEPN
        inx     h
        jmp     pr_item
pr_out: push    h
        lda     NITEM
        dcr     a
        jnz     pr_two
        lxi     h,ITEMS                 ; one item
        mvi     a,1
        call    showv
        jmp     pr_show
pr_two: lda     SEPN
        dcr     a
        jnz     pr_join
        lda     SEPC
        ora     a
        jz      pr_join
        call    dclear                  ; two halves
        lxi     h,ITEMS
        call    half
        lxi     h,DBUF + 12
        shld    DP
        mvi     a,12
        sta     DREM
        lxi     h,ITEMS + 8
        call    half
        jmp     pr_show
pr_join:
        call    dclear
        lxi     h,ITEMS
pj1:    push    h
        mvi     a,1
        call    vtext
        call    dputs
        pop     h
        lxi     d,8
        dad     d
        lda     NITEM
        dcr     a
        sta     NITEM
        jnz     pj1
pr_show:
        lda     PKIND
        call    show
        pop     h
pr_hook:
        rnc                             ; on: HL after the statement
        ora     a
        jz      brk_at                  ; break: CONT goes on after it
        sta     LBLCH                   ; a reservable key: its label
        push    h
        lxi     h,LBLV
        mvi     m,STR_LIT
        inx     h
        mvi     m,LBLCH & 0FFh
        inx     h
        mvi     m,LBLCH >> 8
        inx     h
        mvi     m,1
        pop     h
        lxi     h,LBLV
        jmp     find

; One item of PRINT x, y at DP, in 12 columns (reference.half): a
; string left-justified, cut; a number right-justified, losing a digit
; while longer than 11 without its sign: the one before the E if it is a
; digit after the point, else the last if it is (the regular expression
; (.*\..*?)\d(E.*)?$), else it stays and is cut.
half:   mov     a,m
        ani     7Fh
        push    psw
        mvi     a,1
        call    vtext
        pop     psw
        jz      hf_num
        mov     a,c
        cpi     13
        jc      dputs
        mvi     c,12
        jmp     dputs
hf_num: xchg                            ; HL = text, C = length
hf1:    mov     a,m
        cpi     C_MIN
        mov     a,c
        jnz     hf2
        dcr     a
hf2:    cpi     12
        jc      hf_put
        mvi     a,0FFh                  ; where the point and the E are
        sta     HPT
        sta     HEX
        push    h
        mvi     b,0
hf3:    mov     a,b
        cmp     c
        jz      hf4
        mov     a,m
        cpi     C_DOT
        jnz     hf3a
        mov     a,b
        sta     HPT
hf3a:   mov     a,m
        cpi     C_EXP
        jnz     hf3b
        mov     a,b
        sta     HEX
hf3b:   inx     h
        inr     b
        jmp     hf3
hf4:    pop     h
        lda     HPT
        cpi     0FFh
        jz      hf_put
        lda     HEX
        cpi     0FFh
        jz      hf5
        dcr     a
        call    hf_try
        jc      hf_drop
hf5:    mov     a,c
        dcr     a
        call    hf_try
        jnc     hf_put
hf_drop:
        push    h
        mov     e,a
        mvi     d,0
        dad     d
        mov     b,a
hfd1:   inr     b
        mov     a,b
        cmp     c
        jnc     hfd2
        inx     h
        mov     a,m
        dcx     h
        mov     m,a
        inx     h
        jmp     hfd1
hfd2:   pop     h
        dcr     c
        jmp     hf1
; CY if position A of the text at HL is after the point and a digit; A kept.
hf_try: mov     b,a
        lda     HPT
        cmp     b
        mov     a,b
        rnc
        push    h
        mov     e,a
        mvi     d,0
        dad     d
        mov     a,m
        pop     h
        call    isdigit
        mov     a,b
        ret
hf_put: xchg                            ; DE = text, C = length: the
        mov     a,c                     ; first 12, right-justified
        cpi     13
        jc      hp1
        mvi     c,12
hp1:    mvi     a,12
        sub     c
        mov     b,a
hp2:    mov     a,b
        ora     a
        jz      dputs
        mvi     a,C_SP
        call    dput
        dcr     b
        jmp     hp2

; ================================================================ RUN mode

; A line typed in RUN mode (reference.command).
command:
        lxi     d,TEXT
        lxi     h,INBUF
        mvi     c,80
        call    TOKENIZE
        lda     INBUF
        ora     a
        rz
        lxi     h,INBUF + 1
        cpi     T_NEW
        jz      BNEW
        cpi     T_CLEAR
        jz      do_clear
        cpi     T_MEM
        jz      cm_mem
        cpi     T_LIST
        jz      cm_list
        cpi     T_RUN
        jz      cm_run
        cpi     T_CONT
        jz      cm_cont
        cpi     T_DEBUG
        jz      cm_debug
        cpi     T_DEGREE
        mvi     b,0
        jz      st_mode
        cpi     T_RADIAN
        mvi     b,1
        jz      st_mode
        cpi     T_GRAD
        mvi     b,2
        jz      st_mode
        call    tapeop
        inr     b
        dcr     b
        jnz     cm_tape
        lxi     h,INBUF
        call    is_assign
        jnc     cm_expr
        lxi     h,INBUF
        call    assign
        mov     a,m
        ora     a
        jnz     err1
        lhld    TN                      ; show what the memory now holds
        call    celladdr
        jmp     cm_show
cm_expr:
        lxi     h,INBUF
        call    EXPR
        mov     a,m
        ora     a
        jnz     err1
        lxi     h,VSTK
cm_show:
        xra     a
        call    showv
        xra     a
        jmp     show

cm_mem: call    dclear                  ; 1424STEPS 178MEMORIES (UB03)
        lhld    PLEN
        xchg
        lxi     h,AREA
        call    subde
        push    h
        call    dputn
        lxi     d,S_STEPS
        mvi     c,6
        call    dputs
        pop     h
        mvi     b,3
cmm1:   mov     a,h
        ora     a
        rar
        mov     h,a
        mov     a,l
        rar
        mov     l,a
        dcr     b
        jnz     cmm1
        call    dputn
        lxi     d,S_MEMS
        mvi     c,8
        call    dputs
        xra     a
        jmp     show

cm_list:
        mov     a,m
        ora     a
        lxi     d,0
        jz      cl0
        call    EXPR
        lxi     h,VSTK
        call    find
        xchg
cl0:    xchg
        shld    LSTART
        lxi     h,PROG
cl1:    call    cmp_pend
        rnc
        push    h
        inx     h
        inx     h
        xchg
        lhld    LSTART
        mov     a,h
        ora     l
        jz      cl2
        xchg
        push    h
        call    cmphd                   ; body >= start?
        pop     h
        jc      cl3
        xchg
cl2:    pop     h
        push    h
        call    list_line
        jnc     cl3
        pop     h                       ; the hook stops the listing
        ret
cl3:    pop     h
        call    nextl
        jmp     cl1

; LIST form of the line at HL: `10:` then the body, each keyword
; followed by one space (UB04).
list_line:
        shld    LLINE
        push    h
        call    dclear
        pop     h
        push    h
        call    linenum
        call    dputn
        mvi     a,C_COL
        call    dput
        pop     h
        inx     h
        inx     h
ll1:    mov     a,m
        ora     a
        jz      ll9
        push    h
        cpi     T_GE
        jz      ll_ge
        cpi     T_LE
        jz      ll_le
        cpi     T_NE
        jz      ll_ne
        cpi     80h
        jc      ll_c
        call    kwname
        call    dputs
        mvi     a,C_SP
ll_c:   call    dput
ll_n:   pop     h
        inx     h
        jmp     ll1
ll_ge:  mvi     a,C_GT
        mvi     c,C_EQ
        jmp     ll_2
ll_le:  mvi     a,C_LT
        mvi     c,C_EQ
        jmp     ll_2
ll_ne:  mvi     a,C_LT
        mvi     c,C_GT
ll_2:   call    dput
        mov     a,c
        call    dput
        jmp     ll_n
ll9:    mvi     a,3
        jmp     show

; DE = the name of keyword token A, C = its length.
kwname: lxi     h,KWTAB
kn1:    mov     b,m
        inx     h
        mov     c,m
        inx     h
        cmp     b
        jz      kn2
        mov     e,c
        mvi     d,0
        dad     d
        jmp     kn1
kn2:    xchg
        ret

; CONT: on from a break (STOP, BREAK, a PRINT or INPUT broken), the
; stacks as they were. Nothing to continue: nothing done. (manual p.72)
cm_cont:
        lda     DBGNEXT                 ; ↓ asks for one more line (DEBUG)
        sta     DBG
        xra     a
        sta     DBGNEXT
        lda     CONTOK
        ora     a
        rz
        lhld    CONTP                   ; after STOP or a PRINT: past its
        mov     a,m                     ; : or to the next line
        cpi     C_COL
        jz      cc_col
        ora     a
        jnz     run_from
        inx     h
        call    cmp_pend
        rnc                             ; that was the last line
        inx     h
        inx     h
        jmp     run_from
cc_col: inx     h
        jmp     run_from

; A tape statement typed; CHAIN runs the program it loaded.
cm_tape:
        mov     a,b
        cpi     TP_CHAIN
        jnz     tape_
        call    tape_
        mov     a,h
        ora     l
        rz
        jmp     run_from

; DEBUG [n]: RUN, stopping between lines (manual pp.37, 72).
cm_debug:
        mvi     a,1
        jmp     cr0

; RUN [n]: keeps the variables and USING (BC33), empties the stacks.
cm_run: xra     a
cr0:    sta     DBG
        push    h                       ; a new run: no line run yet
        lxi     h,0
        shld    DBGL
        pop     h
        xra     a
        sta     NGOS
        sta     NFOR
        mov     a,m
        ora     a
        jz      cr1
        call    EXPR
        lxi     h,VSTK
        call    find
        jmp     run_from
cr1:    lhld    PLEN
        mov     a,h
        ora     l
        rz
        lxi     h,PROG + 2
        jmp     run_from

; CY if the line at HL starts with a target and `=`.
is_assign:
        mov     a,m
        call    isletter
        rnc
        mov     c,a
        inx     h
        mov     a,m
        cpi     C_DOL
        jnz     ia1
        inx     h
ia1:    mov     a,c
        cpi     C_A
        jnz     ia9
        mov     a,m
        cpi     C_LP
        jnz     ia9
        mvi     b,0
ia2:    mov     a,m
        ora     a
        jz      ia9
        cpi     C_LP
        jnz     ia3
        inr     b
ia3:    cpi     C_RP
        jnz     ia4
        dcr     b
ia4:    inx     h
        mov     a,b
        ora     a
        jnz     ia2
ia9:    mov     a,m
        cpi     C_EQ
        stc
        rz
        ora     a
        ret

; ================================================================ tables

FNTAB:  dw      FSIN, FCOS, FTAN, FASN, FACS, FATN, FEXP, FLN, FLOG
        dw      FINT, FABS, FSGN, FDEG, FDMS

        charset 'A','Z',51h
        charset ' ',' ',11h
S_BREAK: db     "BREAK AT "
S_STEPS: db     "STEPS "
S_MEMS: db      "MEMORIES"

; Keywords in reference.KEYWORDS order (which decides abbreviations):
; token, length, name.
KWTAB:  db      0DCh,5,"AREAD"
        db      0AAh,3,"ABS"
        db      0A3h,3,"ASN"
        db      0A4h,3,"ACS"
        db      0A5h,3,"ATN"
        db      0DBh,4,"BEEP"
        db      0B4h,4,"CONT"
        db      0C5h,5,"CLEAR"
        db      0B7h,5,"CLOAD"
        db      0B6h,5,"CSAVE"
        db      0D9h,5,"CHAIN"
        db      0A1h,3,"COS"
        db      0B5h,5,"DEBUG"
        db      0C4h,6,"DEGREE"
        db      0ACh,3,"DEG"
        db      0ADh,3,"DMS"
        db      0D4h,3,"END"
        db      0A6h,3,"EXP"
        db      0D1h,3,"FOR"
        db      0D7h,4,"GOTO"
        db      0D8h,5,"GOSUB"
        db      0C0h,4,"GRAD"
        db      0C2h,5,"INPUT"
        db      0D0h,2,"IF"
        db      0A9h,3,"INT"
        db      0B3h,4,"LIST"
        db      0D2h,3,"LET"
        db      0A7h,2,"LN"
        db      0A8h,3,"LOG"
        db      0B2h,3,"MEM"
        db      0D5h,4,"NEXT"
        db      0B1h,3,"NEW"
        db      0C1h,5,"PRINT"
        db      0DAh,5,"PAUSE"
        db      0B0h,3,"RUN"
        db      0DEh,6,"RETURN"
        db      0C3h,6,"RADIAN"
        db      0D3h,3,"REM"
        db      0D6h,4,"STOP"
        db      091h,4,"STEP"
        db      0A0h,3,"SIN"
        db      0ABh,3,"SGN"
        db      092h,4,"THEN"
        db      0A2h,3,"TAN"
        db      090h,2,"TO"
        db      0DDh,5,"USING"
        db      0
        charset
