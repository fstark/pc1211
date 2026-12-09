/* The PC-1211's machine layer: pc1211-portal's machine/machine.asm in C,
 * as a state machine (pc1211.h). Routines keep machine.asm's names; where
 * the 8085 loops waiting (getkey, the key repeat, PRINT's and PAUSE's
 * waits, INPUT's editor, ↑ held), m->state says so and the next call to
 * pc1211_run goes on. */
#include "pc1211.h"

enum {
    K_ENTER = 0xF0, K_CL, K_MODE, K_SHIFT, K_UP, K_DOWN, K_LEFT, K_RIGHT,
    K_ON, K_OFF, K_DEL, K_INS,
    M_DEF = 0, M_RUN, M_PRO, M_RES,
    DS_PROMPT = 0, DS_EDIT, DS_RESULT, DS_ERROR, DS_LINE, DS_SHOWN,
    DS_RESVIEW,
    EDMAX = PC1211_EDMAX, FRAME = 0xFF, C_FRAME = 0x4D, C_PROMPT = 0x32,
    C_QMARK = 0x13, C_SP = 0x11, C_COL = 0x1D, C_QT = 0x12, C_0 = 0x40,
    C_GT = 0x32, C_LT = 0x33, C_EQ = 0x34, C_PLUS = 0x35, C_MIN = 0x36,
    C_MUL = 0x37, C_DIV = 0x38, C_A = 0x51, C_SEMI = 0x1C,
    T_GE = 0x82, T_LE, T_NE, T_NEW = 0xB1,
    FK_PROG = 0x80, FK_RES = 0x81, FK_DATA = 0x8F, E_TAPE = 5,
    RESMEM = BASIC_RESERVE, RESEND = BASIC_PROG,
};

/* Where the machine waits. */
enum { S_KEY, S_REPEAT, S_RUN, S_PRINT, S_PAUSE, S_INPUT, S_VIEW };

/* Second functions: key, then what SHFT + key gives (Machine.md
   section 2). */
static const uint8_t SHTAB[] = {
    0x61, 0x14, 0x67, 0x12, 0x55, 0x15, 0x62, 0x18, 0x64, 0x16,
    0x69, 0x17, 0x65, 0x13, 0x59, 0x1D, 0x5F, 0x1B, 0x60, 0x1C,
    K_UP, 0x19, 0x1A, 0x39, 0x30, 0x33, 0x31, 0x32,
    K_LEFT, K_DEL, K_RIGHT, K_INS, 0,
};
/* The reservable keys: A S D F G H J K L = Z X C V B N M SPC. */
static const uint8_t RESKEYS[] = {
    0x51, 0x63, 0x54, 0x56, 0x57, 0x58, 0x5A, 0x5B, 0x5C, 0x34,
    0x6A, 0x68, 0x53, 0x66, 0x52, 0x5E, 0x5D, 0x11, 0,
};

static void render(pc1211 *m);
static void do_cmd(pc1211 *m, const uint8_t *codes, int n);
static void m_key(pc1211 *m, uint8_t k);
static void after_basic(pc1211 *m, int st);

/* ------------------------------------------------------------- helpers */

static uint8_t *ram(pc1211 *m) { return m->b.ram; }
static int pend(const pc1211 *m) { return BASIC_PROG + m->b.plen; }

static int decdig(uint8_t *out, int v)  /* digits as codes: their count */
{
    char d[6];
    int n = 0, i;
    do {
        d[n++] = (char)(v % 10);
        v /= 10;
    } while (v);
    for (i = 0; i < n; i++)
        out[i] = (uint8_t)(C_0 + d[n - 1 - i]);
    return n;
}

static int celladdr(int n)
{
    if (n <= 22)
        return BASIC_AV + (n - 1) * 8;
    if (n <= 26)
        return BASIC_WZ + (n - 23) * 8;
    return BASIC_TOP - 8 * (n - 26);
}

/* ------------------------------------------------------------ display */

static uint8_t annu(const pc1211 *m)
{
    return (uint8_t)(m->shiftf | (1 << (m->b.mode + 1)) | (1 << (m->mmode + 4)));
}

static void reshow(pc1211 *m)
{
    if (m->host && m->host->show)
        m->host->show(m->host->ctx, m->mcells, annu(m), m->mcure, m->mcurk);
}

/* Show the 24 cells with cursor e (-1: none), kind c (kept for reshow). */
static void mshow(pc1211 *m, const uint8_t *cells, int e, int c)
{
    int i;
    for (i = 0; i < 24; i++)
        m->mcells[i] = cells[i];
    m->mcure = (int8_t)e;
    m->mcurk = (uint8_t)c;
    reshow(m);
}

static void show_prompt(pc1211 *m)
{
    uint8_t c[24];
    int i;
    m->dstate = DS_PROMPT;
    m->resk = 0;
    c[0] = C_PROMPT;
    for (i = 1; i < 24; i++)
        c[i] = C_SP;
    mshow(m, c, -1, 0);
}

static void show_mdisp(pc1211 *m) { mshow(m, m->mdisp, -1, 0); }
static void show_dbuf(pc1211 *m) { mshow(m, m->dbuf, -1, 0); }

static void keep_dbuf(pc1211 *m)
{
    int i;
    for (i = 0; i < 24; i++)
        m->mdisp[i] = m->dbuf[i];
    m->shown = 1;
}

/* Step s as shown, at e: its columns. */
static int expand(uint8_t s, uint8_t *e)
{
    if (s == FRAME) {
        e[0] = C_FRAME;
        return 1;
    }
    if (s == T_GE || s == T_LE || s == T_NE) {
        e[0] = s == T_GE ? C_GT : C_LT;
        e[1] = s == T_NE ? C_GT : C_EQ;
        return 2;
    }
    if (s >= 0x80) {
        const char *nm = basic_keyword(s);
        int n = 0;
        for (; nm[n]; n++)
            e[n] = (uint8_t)(C_A + (nm[n] - 'A'));
        e[n] = C_SP;
        return n + 1;
    }
    e[0] = s;
    return 1;
}

/* The window's 24 columns from first, cols of them there. */
static void window(pc1211 *m, int first, int cols)
{
    int i, n = cols < 0 || cols >= 24 ? 24 : cols;
    for (i = 0; i < 24; i++)
        m->rcells[i] = i < n ? m->exbuf[(first + i) % sizeof m->exbuf] : C_SP;
}

/* render: the buffer as the display shows it: INPUT's message, then each
   step, a keyword as its name and a space; the window follows the
   cursor. */
static void render(pc1211 *m)
{
    int col = 0, c, e, kind;
    uint8_t *ex = m->exbuf;
    m->curc = 0;
    if (m->inwait) {                    /* INPUT before a key: its prompt */
        if (m->promptl) {
            for (c = 0; c < m->promptl; c++)
                ex[c] = ram(m)[m->promptp + c];
            m->totc = m->promptl;
        } else {
            ex[0] = C_QMARK;
            m->totc = 1;
        }
        m->scrl = 0;
        m->curc = 0;
        window(m, 0, m->totc);
        mshow(m, m->rcells, -1, 0);
        return;
    }
    if (m->prefl) {                     /* the message before the text */
        for (c = 0; c < m->prefl; c++)
            ex[c] = m->prefp[c];
        col = m->prefl;
    }
    for (c = 0;; c++) {
        if (m->edcur == c)
            m->curc = (uint16_t)col;
        if (m->edlen == c)
            break;
        if (m->lngap && m->lngap == c) {    /* a recalled line: the space */
            ex[col++] = C_SP;               /* where LIST shows the colon */
            if (m->edcur == c)
                m->curc = (uint16_t)col;
        }
        col += expand(m->text[c], ex + col);
    }
    m->totc = (uint16_t)col;
    if (m->ghost) {                     /* a key past the limit: shown at */
        ex[col] = m->ghost;             /* the cursor */
        m->totc = (uint16_t)(col + 1);
    }
    if (m->scrl > m->curc)              /* the window: the cursor in view */
        m->scrl = m->curc;
    else if ((uint16_t)(m->scrl + 23) < m->curc)
        m->scrl = (uint16_t)(m->curc - 23);
    window(m, m->scrl, (int)(uint16_t)(m->totc - m->scrl) >= 256 ? 24 :
                       (uint16_t)(m->totc - m->scrl));
    if (m->nocur) {
        mshow(m, m->rcells, -1, 0);
        return;
    }
    e = (uint8_t)(m->curc - m->scrl);
    kind = 0;                           /* at the end: underscore */
    if (m->ghost)
        kind = 1;                       /* on a key past the limit: block */
    else if (m->edcur != m->edlen)
        kind = m->text[m->edcur] == FRAME ? 2 : 1;
    mshow(m, m->rcells, e, kind);
}

/* ------------------------------------------------------------- editor */

static void clr_edit(pc1211 *m)
{
    m->nocur = m->lngap = m->edlen = m->edcur = m->ghost = 0;
    m->prefl = m->inwait = 0;
    m->scrl = 0;
    m->dstate = DS_PROMPT;
}

/* ed_put: b at the cursor: over the step there, or at the end; past the
   limit it only shows under the cursor. */
static void ed_put(pc1211 *m, uint8_t b)
{
    uint8_t c = m->edcur;
    m->inwait = 0;                      /* INPUT: the prompt goes */
    if (m->edlen != c) {
        m->text[c] = b;
        m->edcur = (uint8_t)(c + 1);
        return;
    }
    if (m->edlen >= EDMAX) {            /* full: shown, not kept */
        m->ghost = b;
        return;
    }
    m->text[c] = b;
    m->text[c + 1] = 0;
    m->edlen = m->edcur = (uint8_t)(c + 1);
    m->ghost = 0;
}

static void lr_ed(pc1211 *m, uint8_t k)
{
    m->ghost = 0;
    if (k == K_LEFT) {
        if (m->edcur)
            m->edcur--;
    } else if (m->edlen != m->edcur) {
        m->edcur++;
    }
    render(m);
}

/* m_ins: an empty step (a frame) at the cursor; at the limit the last
   step is lost (UB08). */
static void m_ins(pc1211 *m)
{
    int c;
    if (m->dstate != DS_EDIT || m->edcur == m->edlen)
        return;
    if (m->edlen >= EDMAX)
        m->edlen--;
    for (c = m->edlen; c != m->edcur; c--)
        m->text[c] = m->text[c - 1];
    m->text[m->edcur] = FRAME;
    m->edlen++;
    m->text[m->edlen] = 0;
    render(m);
}

/* m_del: the step at the cursor goes. */
static void m_del(pc1211 *m)
{
    int i;
    if (m->dstate != DS_EDIT)
        return;
    if (m->edcur != m->edlen) {
        m->edlen--;
        for (i = m->edcur; i < (int)sizeof m->text - 1; i++) {
            m->text[i] = m->text[i + 1];
            if (!m->text[i])
                break;
        }
    }
    render(m);
}

/* ed_done: the buffer, frames removed and 0-terminated, ready for basic. */
static void ed_done(pc1211 *m)
{
    int i, k = 0;
    for (i = 0; i < m->edlen; i++)
        if (m->text[i] != FRAME)
            m->text[k++] = m->text[i];
    m->text[k] = 0;
    m->edlen = (uint8_t)k;
}

/* --------------------------------------------------------------- keys */

/* shifted: the key after SHFT: its second function (*res false), or, a
   reservable key, itself (*res true). */
static uint8_t shifted(uint8_t k, bool *res)
{
    int i;
    *res = false;
    for (i = 0; SHTAB[i]; i += 2)
        if (SHTAB[i] == k)
            return SHTAB[i + 1];
    for (i = 0; RESKEYS[i]; i++)
        if (RESKEYS[i] == k) {
            *res = true;
            return k;
        }
    return k;
}

/* ------------------------------------------------------------ RESERVE */

/* reslabel: the label code of reservable key k (E0H on, F0H skipped). */
static uint8_t reslabel(uint8_t k)
{
    int i = 0;
    while (RESKEYS[i] != k)
        i++;
    return (uint8_t)(0xE0 + i >= 0xF0 ? 0xE0 + i + 1 : 0xE0 + i);
}

static int res_find(pc1211 *m, uint8_t label)      /* -1: none */
{
    int i;
    for (i = RESMEM; i != RESEND; i++) {
        if (!ram(m)[i])
            return -1;
        if (ram(m)[i] == label)
            return i;
    }
    return -1;
}

static int res_end(pc1211 *m, int i)
{
    for (i++; i != RESEND; i++)
        if (!ram(m)[i] || ram(m)[i] >= 0xE0)
            break;
    return i;
}

static int res_used(pc1211 *m)
{
    int i;
    for (i = RESMEM; i != RESEND && ram(m)[i]; i++)
        ;
    return i;
}

/* res_select: SHFT + a reservable key in RESERVE: "A:" and its steps
   (manual p.44); nothing reserved: the cursor after "A:". */
static void res_select(pc1211 *m, uint8_t k)
{
    int at, end, i;
    clr_edit(m);
    m->rpfx[0] = k;
    m->rpfx[1] = C_COL;
    m->prefp = m->rpfx;
    m->prefl = 2;
    m->resk = reslabel(k);
    at = res_find(m, m->resk);
    if (at < 0) {
        m->dstate = DS_EDIT;
        render(m);
        return;
    }
    end = res_end(m, at);
    m->edlen = 0;
    for (i = at + 1; i != end; i++)
        m->text[m->edlen++] = ram(m)[i];
    m->text[m->edlen] = 0;
    m->nocur = 1;
    m->dstate = DS_RESVIEW;
    render(m);
}

/* ed_step: a step typed by a reserve program: over a frame at the cursor,
   at the end, or else in a new step at the cursor. */
static void ed_step(pc1211 *m, uint8_t s)
{
    int c = m->edcur, k;
    if (m->edlen == c || m->text[c] == FRAME) {
        ed_put(m, s);
        return;
    }
    if (m->edlen >= EDMAX)
        return;
    for (k = m->edlen; k >= c; k--)
        m->text[k + 1] = m->text[k];
    m->text[c] = s;
    m->edlen++;
    m->edcur++;
}

/* res_type: SHFT + a reservable key in RUN or PRO: its steps typed at the
   cursor (p.43). */
static void res_type(pc1211 *m, uint8_t k)
{
    int at = res_find(m, reslabel(k)), end, i;
    if (at < 0)
        return;
    end = res_end(m, at);
    if (m->dstate != DS_EDIT) {
        clr_edit(m);
        m->dstate = DS_EDIT;
    }
    for (i = at + 1; i != end; i++)
        ed_step(m, ram(m)[i]);
    render(m);
}

static void show_err(pc1211 *m, int code)
{
    basic_show_error(&m->b, code, 0);       /* through the hook: kept */
}

/* en_res: ENTER in RESERVE: a key's steps stored (no spaces, keywords one
   step); otherwise NEW clears the reserve memory, other lines are
   commands. */
static void en_res(pc1211 *m)
{
    uint8_t tok[BASIC_INBUF_SIZE * 2];
    int n = 0, i, at, old = 0, used, need;
    if (basic_tokenize(m->text, m->edlen, tok, sizeof tok, &n))
        n = 0;
    if (!m->resk) {
        if (n && tok[0] == T_NEW) {
            for (i = RESMEM; i < RESEND; i++)
                ram(m)[i] = 0;
            show_prompt(m);
            return;
        }
        do_cmd(m, m->text, m->edlen);
        return;
    }
    at = res_find(m, m->resk);
    if (at >= 0)
        old = res_end(m, at) - at;
    used = res_used(m) - RESMEM - old;
    need = n ? n + 1 : 0;
    if (((used + need) & 0xFF) >= 49) {
        show_err(m, 4);
        show_mdisp(m);
        return;
    }
    if (at >= 0) {                      /* the old entry out */
        int end = res_end(m, at), d = at;
        for (i = end; i != RESEND; i++)
            ram(m)[d++] = ram(m)[i];
        while (d != RESEND)
            ram(m)[d++] = 0;
    }
    if (n) {                            /* the new one at the end */
        int u = res_used(m);
        ram(m)[u++] = m->resk;
        for (i = 0; i < n && u < RESEND; i++)
            ram(m)[u++] = tok[i];
    }
    res_select(m, m->rpfx[0]);          /* shown again, no cursor */
}

/* ------------------------------------------------------------- recall */

/* load_line: the program line at lp into the buffer: its number's
   digits, a space shown after them (display only), its steps; the
   cursor after the number. */
static void load_line(pc1211 *m, int lp)
{
    int n, i = lp + 2;
    clr_edit(m);
    m->dstate = DS_EDIT;
    n = decdig(m->text, basic_line_number(&m->b, lp));
    m->edcur = m->lngap = (uint8_t)n;
    while ((m->text[n] = ram(m)[i]) != 0 && n < (int)sizeof m->text - 1) {
        n++;
        i++;
    }
    m->edlen = (uint8_t)n;
}

/* m_play: playback, the line last run, as steps; the cursor on its first
   step, or after an error on the step where it was met. */
static void m_play(pc1211 *m)
{
    int prev = m->dstate, n = 0;
    unsigned d;
    if (!m->playok)
        return;
    clr_edit(m);
    m->dstate = DS_EDIT;
    while ((m->text[n] = ram(m)[BASIC_INBUF + n]) != 0 && n < EDMAX + 2)
        n++;
    m->edlen = (uint8_t)n;
    if (prev == DS_ERROR) {
        d = (uint16_t)(m->b.errp - BASIC_INBUF);
        if (d < 256 && (int)(d & 0xFF) < n)
            m->edcur = (uint8_t)d;
    }
    render(m);
}

/* view_at: while ↑ is held, the program line holding at, the cursor on
   it (manual pp.75, 93); back: what to do when it is let go. False if
   there was none to show. */
static bool view_at(pc1211 *m, int at, int back)
{
    int lp = BASIC_PROG, c;
    if (at >= pend(m) || at < BASIC_PROG)
        return false;
    for (;;) {
        int next = basic_next_line(&m->b, lp);
        if (at <= next - 1)
            break;
        lp = next;
    }
    load_line(m, lp);
    c = (m->lngap + (uint8_t)(at - (lp + 2))) & 0xFF;
    if (m->edlen < c)
        c = m->edlen;
    m->edcur = (uint8_t)c;
    render(m);
    m->state = S_VIEW;
    m->view_back = (uint8_t)back;
    return true;
}

static void show_line(pc1211 *m, int lp)
{
    m->shown = 0;
    basic_list_line(&m->b, lp);         /* through the hook */
    show_mdisp(m);
}

static int lastline(pc1211 *m)
{
    int lp = BASIC_PROG, next;
    for (;;) {
        next = basic_next_line(&m->b, lp);
        if (next >= pend(m))
            return lp;
        lp = next;
    }
}

/* m_ud: PRO: ↓ the next line, ↑ the previous; with no line shown, ↓ the
   first and ↑ the last. RUN, DEF: ↑ held shows the line of the error or
   where a break stopped; ↓ after a break runs one more line. */
static void m_ud(pc1211 *m, uint8_t k)
{
    static const uint8_t CONT[] = {0x53, 0x5F, 0x5E, 0x64};
    if (m->mmode == M_RES)
        return;
    if (m->mmode != M_PRO) {
        if (k == K_DOWN) {
            if (!m->b.contok)
                return;
            m->b.dbgnext = true;
            do_cmd(m, CONT, 4);
            return;
        }
        if (m->dstate == DS_ERROR)
            view_at(m, m->b.errp, 0);
        else if (m->b.contok)
            view_at(m, m->b.viewp, 0);
        return;
    }
    if (!m->b.plen)
        return;
    if (m->dstate != DS_LINE) {
        show_line(m, k == K_DOWN ? BASIC_PROG : lastline(m));
        return;
    }
    if (k == K_DOWN) {
        int next = basic_next_line(&m->b, m->pline);
        if (next < pend(m))
            show_line(m, next);
        return;
    }
    if (m->pline != BASIC_PROG) {
        int lp = BASIC_PROG, next;
        for (;;) {
            next = basic_next_line(&m->b, lp);
            if (next == m->pline)
                break;
            lp = next;
        }
        show_line(m, lp);
    }
}

static void m_lr(pc1211 *m, uint8_t k)
{
    switch (m->dstate) {
    case DS_EDIT:
        lr_ed(m, k);
        break;
    case DS_RESVIEW:                    /* RESERVE: the cursor comes in */
        m->nocur = 0;
        m->edcur = 0;
        m->dstate = DS_EDIT;
        render(m);
        break;
    case DS_RESULT: case DS_ERROR:
        m_play(m);
        break;
    case DS_LINE:
        load_line(m, m->pline);
        render(m);
        break;
    }
}

/* m_char: a character typed; + - * / after a result: the result first. */
static void m_char(pc1211 *m, uint8_t b)
{
    int i;
    if (m->dstate == DS_RESVIEW) {      /* RESERVE: typing over the steps */
        m->nocur = 0;
        m->edcur = 0;
        m->dstate = DS_EDIT;
    } else if (m->dstate != DS_EDIT) {
        bool chain = m->dstate == DS_RESULT &&
                     (b == C_PLUS || b == C_MIN || b == C_MUL || b == C_DIV) &&
                     m->mdisp[23] != C_SP;
        clr_edit(m);
        m->dstate = DS_EDIT;
        if (chain) {
            for (i = 0; m->mdisp[i] == C_SP; i++)
                ;
            for (; i < 24; i++)
                ed_put(m, m->mdisp[i]);
        }
    }
    ed_put(m, b);
    render(m);
}

/* ard_take: what the display shows, for AREAD: the line typed, or a
   result. */
static void ard_take(pc1211 *m)
{
    int i, n = 0;
    m->b.ardok = false;
    if (m->dstate == DS_EDIT) {
        if (!m->edlen)
            return;
        for (i = 0; i < m->edlen; i++)
            if (m->text[i] != FRAME)
                m->b.ardtxt[n++] = m->text[i];
    } else if (m->dstate == DS_RESULT) {
        for (i = 0; i < 24 && m->mdisp[i] == C_SP; i++)
            ;
        for (; i < 24; i++)
            m->b.ardtxt[n++] = m->mdisp[i];
    } else {
        return;
    }
    m->b.ardlen = (uint8_t)n;
    m->b.ardok = true;
}

/* m_reskey: a reservable key with SHFT: RESERVE, its steps; DEF, run its
   label; RUN and PRO, type its steps. */
static void m_reskey(pc1211 *m, uint8_t k)
{
    uint8_t run[6];
    if (m->mmode == M_RES) {
        res_select(m, k);
        return;
    }
    if (m->mmode != M_DEF) {
        res_type(m, k);
        return;
    }
    ard_take(m);                        /* AREAD takes what is shown */
    run[0] = 0x62;                      /* RUN "x" */
    run[1] = 0x65;
    run[2] = 0x5E;
    run[3] = C_QT;
    run[4] = k;
    run[5] = C_QT;
    do_cmd(m, run, 6);
}

/* ---------------------------------------------------------------- ENTER */

static void cmd_done(pc1211 *m)
{
    m->state = S_KEY;
    m->playok = 1;
    if (m->b.bstat == 2) {              /* broken: BREAK AT n, unless */
        if (!m->shown) {                /* something says more */
            static const char S[] = "BREAK AT ";
            int i, n = 0;
            for (i = 0; S[i]; i++)
                m->dbuf[n++] = S[i] == ' ' ? C_SP : (uint8_t)(C_A + (S[i] - 'A'));
            n += decdig(m->dbuf + n, basic_line_of(&m->b, m->b.contp));
            while (n < 24)
                m->dbuf[n++] = C_SP;
            keep_dbuf(m);
            m->dstate = DS_SHOWN;
        }
        show_mdisp(m);
        return;
    }
    if (m->shown)
        show_mdisp(m);
    else
        show_prompt(m);
}

static void do_cmd(pc1211 *m, const uint8_t *codes, int n)
{
    m->shown = 0;
    m->dstate = DS_PROMPT;
    after_basic(m, basic_command(&m->b, codes, n));
}

/* PRO: a numbered line is stored and shown; anything else a command. */
static void en_pro(pc1211 *m)
{
    int i = 0, err;
    while (m->text[i] == C_SP)
        i++;
    if (!(m->text[i] >= C_0 && m->text[i] <= C_0 + 9)) {
        do_cmd(m, m->text, m->edlen);
        return;
    }
    err = basic_enter(&m->b, m->text, m->edlen);
    if (err > 0) {
        m->shown = 0;
        show_err(m, err);
        show_mdisp(m);
        return;
    }
    if (!m->b.entered_len)
        show_prompt(m);
    else
        show_line(m, m->b.entered_at);
}

static void m_enter(pc1211 *m)
{
    if (m->dstate != DS_RESVIEW && m->dstate != DS_EDIT)
        return;                         /* ENTER on a display: nothing */
    ed_done(m);
    if (m->mmode == M_PRO)
        en_pro(m);
    else if (m->mmode == M_RES)
        en_res(m);
    else
        do_cmd(m, m->text, m->edlen);
}

static void m_ca(pc1211 *m)             /* ON: everything cleared */
{
    m->shiftf = 0;
    clr_edit(m);
    show_prompt(m);
}

/* m_key: one key. */
static void m_key(pc1211 *m, uint8_t k)
{
    if (k == K_SHIFT) {
        m->shiftf ^= 1;
        reshow(m);
        return;
    }
    if (k == K_MODE) {
        m->mmode = (uint8_t)((m->mmode + 1) & 3);
        m_ca(m);
        return;
    }
    if (k == K_ON) {
        m_ca(m);
        return;
    }
    if (k == K_OFF)
        return;
    if (m->shiftf) {
        bool res;
        m->shiftf = 0;
        k = shifted(k, &res);
        if (res) {
            m_reskey(m, k);
            return;
        }
    }
    switch (k) {
    case K_ENTER: m_enter(m); return;
    case K_CL: clr_edit(m); show_prompt(m); return;
    case K_LEFT: case K_RIGHT: m_lr(m, k); return;
    case K_UP: case K_DOWN: m_ud(m, k); return;
    case K_INS: m_ins(m); return;
    case K_DEL: m_del(m); return;
    }
    if (k >= 0xF0)
        return;                         /* nothing else of the specials */
    m_char(m, k);
}

/* ---------------------------------------------------------- INPUT, GETLN */

/* gl_new: INPUT's line, afresh: after `;` the text follows the message,
   else `?` or the message shows until a key. */
static void gl_new(pc1211 *m)
{
    clr_edit(m);
    m->dstate = DS_EDIT;
    if (m->psepm == C_SEMI) {
        m->prefp = ram(m) + m->promptp;
        m->prefl = m->promptl;
    } else {
        m->inwait = 1;
    }
    render(m);
}

static void getln(pc1211 *m)
{
    m->promptp = m->b.prompt_p;
    m->promptl = m->b.prompt_len;
    m->psepm = m->b.prompt_sep;
    m->state = S_INPUT;
    gl_new(m);
}

static void gl_key(pc1211 *m, uint8_t k)
{
    switch (k) {
    case K_ENTER:
        if (!m->edlen) {
            after_basic(m, basic_input(&m->b, 0, -1));
        } else {
            ed_done(m);
            after_basic(m, basic_input(&m->b, m->text, m->edlen));
        }
        return;
    case K_ON:
        after_basic(m, basic_input_break(&m->b));
        return;
    case K_CL:
        gl_new(m);
        return;
    case K_MODE: case K_UP: case K_DOWN:
        return;
    case K_SHIFT:
        m->shiftf ^= 1;
        reshow(m);
        return;
    }
    if (m->shiftf) {
        bool res;
        m->shiftf = 0;
        k = shifted(k, &res);
        if (res)
            return;
    }
    if (k == K_LEFT || k == K_RIGHT)
        lr_ed(m, k);
    else if (k == K_INS)
        m_ins(m);
    else if (k == K_DEL)
        m_del(m);
    else if (k < 0xF0) {
        ed_put(m, k);
        render(m);
    }
}

/* ---------------------------------------------------- PRINT and PAUSE */

/* PRINT: shown until ENTER; ON breaks; ↓ goes on, debugging; ↑ held shows
   the line being run; in DEF mode a reservable key jumps to its label;
   any other key stops the run there, nothing more shown (CONT goes on
   after the PRINT), and is taken as at the prompt (Machine.md section 6). */
static void pr_key(pc1211 *m, uint8_t k)
{
    bool res;
    uint8_t s;
    switch (k) {
    case K_ENTER:
        after_basic(m, basic_resume(&m->b, BASIC_GO));
        return;
    case K_DOWN:
        m->b.dbg = true;
        after_basic(m, basic_resume(&m->b, BASIC_GO));
        return;
    case K_UP:
        if (!view_at(m, m->b.here, 1))
            show_dbuf(m);
        return;
    case K_ON:
        after_basic(m, basic_resume(&m->b, BASIC_STOP));
        return;
    case K_SHIFT:
        m->shiftf ^= 1;
        reshow(m);
        return;
    }
    if (m->shiftf && m->mmode == M_DEF) {
        s = shifted(k, &res);
        if (res) {
            m->shiftf = 0;
            reshow(m);
            after_basic(m, basic_resume(&m->b, s));
            return;
        }
    }
    keep_dbuf(m);                       /* the PRINT kept as what basic */
    m->dstate = DS_SHOWN;               /* showed: no BREAK AT */
    after_basic(m, basic_resume(&m->b, BASIC_STOP));
    m_key(m, k);
}

/* The language's display hook (basic.asm's DISP). */
static int m_out(void *ctx, int kind, const uint8_t *codes, int n)
{
    pc1211 *m = (pc1211 *)ctx;
    int i;
    for (i = 0; i < 24; i++)
        m->dbuf[i] = i < n ? codes[i] : C_SP;
    switch (kind) {
    case BASIC_PRINT:
        if (m->b.dbg) {                 /* DEBUG: a PRINT stops the run, */
            keep_dbuf(m);               /* its display shown (p.37) */
            m->dstate = DS_SHOWN;
            return BASIC_STOP;
        }
        show_dbuf(m);
        m->state = S_PRINT;
        return BASIC_WAIT;
    case BASIC_PAUSE:
        show_dbuf(m);
        m->t0 = m->now;
        m->state = S_PAUSE;
        return BASIC_WAIT;
    case BASIC_LIST:                    /* one line; ↑ ↓ for the others */
        keep_dbuf(m);
        m->pline = m->b.lline;
        m->dstate = DS_LINE;
        return BASIC_STOP;
    }
    keep_dbuf(m);
    m->dstate = kind == BASIC_RESULT ? DS_RESULT :
                kind == BASIC_BREAK ? DS_SHOWN : DS_ERROR;
    return BASIC_GO;
}

static void m_beep(void *ctx, int32_t n)
{
    pc1211 *m = (pc1211 *)ctx;
    while (n-- > 0)
        if (m->host && m->host->beep)
            m->host->beep(m->host->ctx);
}

/* What the language answered: wait where it says, or the command is
   done. */
static void after_basic(pc1211 *m, int st)
{
    switch (st) {
    case BASIC_WAIT_INPUT:
        getln(m);
        return;
    case BASIC_WAIT_SHOW:
        return;                         /* m_out set the state */
    case BASIC_SLICE:
        m->state = S_RUN;
        return;
    }
    cmd_done(m);
}

/* --------------------------------------------------------------- tape */

static int tp_err(int a)
{
    return a == PC1211_NO_FILES ? BASIC_NOT_YET : E_TAPE;
}

static int tp_load(pc1211 *m, uint16_t *len)
{
    int a;
    if (!m->host || !m->host->load)
        return BASIC_NOT_YET;
    a = m->host->load(m->host->ctx, m->fhdr, m->tbuf, sizeof m->tbuf, len);
    return a ? tp_err(a) : 0;
}

static int tp_save(pc1211 *m, const uint8_t *from, uint16_t n)
{
    int a;
    if (!m->host || !m->host->save || !m->host->remove)
        return BASIC_NOT_YET;
    a = n ? m->host->save(m->host->ctx, m->fhdr, from, n)
          : m->host->remove(m->host->ctx, m->fhdr);
    return a ? tp_err(a) : 0;
}

/* basic's tape hook: the host keeps the files by kind and name; a file
   loads into tbuf first, so a failed load changes nothing (Machine.md
   section 10). */
static int m_tape(void *ctx, int op, const uint8_t name[7], int cell)
{
    pc1211 *m = (pc1211 *)ctx;
    uint8_t *r = ram(m);
    int i, area, err;
    uint16_t n, len;
    for (i = 0; i < 7; i++)
        m->fhdr[1 + i] = name[i];
    if (op >= BASIC_PRINT_H) {          /* the memories, as they are */
        int last = 26 + (BASIC_AREA - m->b.plen) / 8, k;
        m->fhdr[0] = FK_DATA;
        if (op == BASIC_PRINT_H) {
            n = 0;
            for (k = cell;; k++) {
                for (i = 0; i < 8; i++)
                    m->tbuf[n++] = r[celladdr(k) + i];
                if (k == last || n + 8 > (int)sizeof m->tbuf)
                    break;
            }
            return tp_save(m, m->tbuf, n);
        }
        if ((err = tp_load(m, &len)))
            return err;
        for (k = cell, n = 0; len - n >= 8; k++) {
            for (i = 0; i < 8; i++)
                r[celladdr(k) + i] = m->tbuf[n++];
            if (k == last)
                break;
        }
        return 0;
    }
    if (op != BASIC_CHAIN && m->mmode == M_RES) {  /* the reserve programs */
        m->fhdr[0] = FK_RES;
        area = RESMEM;
        n = r[RESMEM] ? 48 : 0;
    } else {
        m->fhdr[0] = FK_PROG;
        area = BASIC_PROG;
        n = m->b.plen;
    }
    if (op == BASIC_CSAVE)
        return tp_save(m, r + area, n);
    if (op == BASIC_CLOAD_V) {          /* the file equal to the area */
        if (!n)
            return 0;
        if ((err = tp_load(m, &len)))
            return err;
        if (len != n)
            return E_TAPE;
        for (i = 0; i < n; i++)
            if (m->tbuf[i] != r[area + i])
                return E_TAPE;
        return 0;
    }
    if ((err = tp_load(m, &len)))       /* CLOAD, CHAIN */
        return err;
    if (m->fhdr[0] == FK_RES) {
        if (len > 48)
            return E_TAPE;
        for (i = 0; i < 48; i++)
            r[RESMEM + i] = 0;
    } else {
        if (len > BASIC_AREA)
            return E_TAPE;
        for (i = len; i < m->b.plen; i++)   /* the old one's tail cleared */
            r[BASIC_PROG + i] = 0;
        m->b.plen = len;
        m->b.contok = false;
    }
    for (i = 0; i < len; i++)
        r[area + i] = m->tbuf[i];
    return 0;
}

/* ------------------------------------------------------------- the API */

void pc1211_power_on(pc1211 *m, const pc1211_host *host)
{
    unsigned i;
    for (i = 0; i < sizeof *m; i++)
        ((uint8_t *)m)[i] = 0;
    m->host = host;
    basic_init(&m->b);
    basic_hooks(&m->b, m_out, m_tape, m_beep, m);
    m->b.sliced = true;
    m->mmode = M_RUN;
    clr_edit(m);
    show_prompt(m);
}

void pc1211_key(pc1211 *m, uint32_t now, uint8_t code, bool down)
{
    m->now = now;
    if (!down) {
        if (m->held && m->held_code == code)
            m->held = false;
        return;
    }
    if (m->nkeys < sizeof m->keyq)
        m->keyq[m->nkeys++] = code;
    m->held_code = code;
    m->held = true;
    m->held_since = now;
}

static int take_key(pc1211 *m)
{
    int k, i;
    if (!m->nkeys)
        return -1;
    k = m->keyq[0];
    for (i = 1; i < m->nkeys; i++)
        m->keyq[i - 1] = m->keyq[i];
    m->nkeys--;
    return k;
}

/* key_rep: held ◀ ▶ (editing) and ↑ ↓ (PRO) run: after about a second,
   ten a second (manual pp.25, 32). */
static void key_rep(pc1211 *m)
{
    uint8_t k = m->rkey;
    if (!m->held || m->held_code != k)
        return;
    if (k == K_LEFT || k == K_RIGHT) {
        if (m->dstate != DS_EDIT)
            return;
    } else if (k == K_UP || k == K_DOWN) {
        if (m->mmode != M_PRO)
            return;
    } else {
        return;
    }
    m->state = S_REPEAT;
    m->t0 = m->now;
    m->delay = 1000;
}

int pc1211_run(pc1211 *m, uint32_t now, uint32_t budget, uint32_t *wake)
{
    m->now = now;
    for (;;) {
        int k;
        /* a run a key starts goes first to S_RUN, which takes the keys
           waiting (ON) before its first statement, as BRKCHK would */
        m->b.slice = 0;
        switch (m->state) {
        case S_KEY:
            if ((k = take_key(m)) < 0)
                return PC1211_WAIT_KEY;
            m->rkey = m->shiftf ? 0 : (uint8_t)k;
            m_key(m, (uint8_t)k);
            if (m->state == S_KEY)
                key_rep(m);
            break;
        case S_REPEAT:
            if (!m->held) {
                m->state = S_KEY;
                break;
            }
            if (now - m->t0 < m->delay) {
                *wake = m->t0 + m->delay;
                return PC1211_WAIT_TIME;
            }
            m->state = S_KEY;
            m_key(m, m->rkey);
            if (m->state == S_KEY) {
                m->state = S_REPEAT;
                m->t0 = now;
                m->delay = 100;
            }
            break;
        case S_RUN:
            while ((k = take_key(m)) >= 0)  /* BRKCHK: ON breaks, the */
                if (k == K_ON)              /* other keys are lost */
                    m->b.brk = true;
            if (!budget)
                return PC1211_BUSY;
            m->b.slice = budget;
            m->state = S_KEY;
            after_basic(m, basic_continue(&m->b));
            budget = m->b.slice;
            break;
        case S_PRINT:
            if ((k = take_key(m)) < 0)
                return PC1211_WAIT_KEY;
            pr_key(m, (uint8_t)k);
            break;
        case S_PAUSE:
            while ((k = take_key(m)) >= 0)
                if (k == K_ON) {
                    m->state = S_KEY;
                    after_basic(m, basic_resume(&m->b, BASIC_STOP));
                    break;
                }
            if (m->state != S_PAUSE)
                break;
            if (now - m->t0 < 850) {
                *wake = m->t0 + 850;
                return PC1211_WAIT_TIME;
            }
            m->state = S_KEY;
            after_basic(m, basic_resume(&m->b, BASIC_GO));
            break;
        case S_INPUT:
            if ((k = take_key(m)) < 0)
                return PC1211_WAIT_KEY;
            gl_key(m, (uint8_t)k);
            break;
        case S_VIEW:
            if (m->held)
                return PC1211_WAIT_KEY;     /* until ↑ is let go */
            if (m->view_back) {             /* back to the PRINT */
                m->state = S_PRINT;
                show_dbuf(m);
            } else {                        /* the prompt (p.75) */
                m->state = S_KEY;
                clr_edit(m);
                show_prompt(m);
            }
            break;
        }
    }
}

size_t pc1211_size(void) { return sizeof(pc1211); }
uint8_t *pc1211_ram(pc1211 *m) { return m->b.ram; }
int pc1211_state(const pc1211 *m) { return m->state; }
