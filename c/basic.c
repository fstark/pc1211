/* The PC-1211's language: basic/reference.py in C (basic.h). The reference's
 * functions keep their names and steps; Python's exceptions are error
 * codes returned up the calls (TRY), as a freestanding build has no
 * setjmp. */
#include "basic.h"

#define TRY(x) do { int e_ = (x); if (e_) return e_; } while (0)

/* Inside: a run broken (basic.asm's K_BRK), CONT's state set. */
#define BREAK_RUN (-4)

enum {
    PROG = BASIC_PROG, TOP = BASIC_TOP, WZ = BASIC_WZ, STACKS = BASIC_STACKS,
    INBUF = BASIC_INBUF, INBUF_SIZE = BASIC_INBUF_SIZE, AV = BASIC_AV,
    MEM_SIZE = BASIC_MEM_SIZE, AREA = BASIC_AREA,
    GOSUB_STK = STACKS, GOSUB_ENTRY = 2, FOR_STK = STACKS + 8, FOR_ENTRY = 6,
    DEPTH = 4, COLS = 24, EOL = 0, STR_MARK = 1,
    DATA_STAGES = 9, FUNC_STAGES = 16, STACK_ERR = 1,
};

/* The PC-1211's codes (basic/reference.py's CHARS). */
enum {
    C_SPC = 0x11, C_QUOTE = 0x12, C_QM = 0x13, C_HASH = 0x15, C_DOLLAR = 0x18,
    C_PI = 0x19, C_SQR = 0x1A, C_COMMA = 0x1B, C_SEMI = 0x1C, C_COLON = 0x1D,
    C_LP = 0x30, C_RP = 0x31, C_GT = 0x32, C_LT = 0x33, C_EQ = 0x34,
    C_PLUS = 0x35, C_MINUS = 0x36, C_STAR = 0x37, C_SLASH = 0x38,
    C_HAT = 0x39, C_0 = 0x40, C_DOT = 0x4A, C_EXPM = 0x4B, C_A = 0x51,
};

/* The keywords' codes. */
enum {
    T_TO = 0x90, T_STEP, T_THEN,
    T_GE = 0x82, T_LE, T_NE,
    T_SIN = 0xA0, T_COS, T_TAN, T_ASN, T_ACS, T_ATN, T_EXP, T_LN, T_LOG,
    T_INT, T_ABS, T_SGN, T_DEG, T_DMS,
    T_RUN = 0xB0, T_NEW, T_MEM, T_LIST, T_CONT, T_DEBUG, T_CSAVE, T_CLOAD,
    T_GRAD = 0xC0, T_PRINT, T_INPUT, T_RADIAN, T_DEGREE, T_CLEAR,
    T_IF = 0xD0, T_FOR, T_LET, T_REM, T_END, T_NEXT, T_STOP, T_GOTO, T_GOSUB,
    T_CHAIN, T_PAUSE, T_BEEP, T_AREAD, T_USING, T_RETURN,
};

/* KEYWORDS, in the reference's order: abbreviations take the first that
   starts with the letters typed. */
static const struct { const char *name; uint8_t code; } KEYWORDS[] = {
    {"AREAD", T_AREAD}, {"ABS", T_ABS}, {"ASN", T_ASN}, {"ACS", T_ACS},
    {"ATN", T_ATN}, {"BEEP", T_BEEP}, {"CONT", T_CONT}, {"CLEAR", T_CLEAR},
    {"CLOAD", T_CLOAD}, {"CSAVE", T_CSAVE}, {"CHAIN", T_CHAIN},
    {"COS", T_COS}, {"DEBUG", T_DEBUG}, {"DEGREE", T_DEGREE},
    {"DEG", T_DEG}, {"DMS", T_DMS}, {"END", T_END}, {"EXP", T_EXP},
    {"FOR", T_FOR}, {"GOTO", T_GOTO}, {"GOSUB", T_GOSUB}, {"GRAD", T_GRAD},
    {"INPUT", T_INPUT}, {"IF", T_IF}, {"INT", T_INT}, {"LIST", T_LIST},
    {"LET", T_LET}, {"LN", T_LN}, {"LOG", T_LOG}, {"MEM", T_MEM},
    {"NEXT", T_NEXT}, {"NEW", T_NEW}, {"PRINT", T_PRINT},
    {"PAUSE", T_PAUSE}, {"RUN", T_RUN}, {"RETURN", T_RETURN},
    {"RADIAN", T_RADIAN}, {"REM", T_REM}, {"STOP", T_STOP},
    {"STEP", T_STEP}, {"SIN", T_SIN}, {"SGN", T_SGN}, {"THEN", T_THEN},
    {"TAN", T_TAN}, {"TO", T_TO}, {"USING", T_USING},
};
#define NKEYWORDS ((int)(sizeof KEYWORDS / sizeof KEYWORDS[0]))

static bool is_letter(uint8_t b) { return b >= 0x51 && b <= 0x6A; }
static bool is_digit(uint8_t b) { return b >= 0x40 && b <= 0x49; }

static bool is_function(uint8_t b)
{
    return (b >= T_SIN && b <= T_DMS) || b == C_SQR;
}

/* What a function costs (BASIC_COST_). INT ABS SGN DEG DMS: an
   operator's (not measured). */
static uint32_t function_cost(uint8_t b)
{
    if (b == C_SQR)
        return BASIC_COST_SQR;
    if (b >= T_SIN && b <= T_ATN)
        return BASIC_COST_TRIG;
    if (b >= T_EXP && b <= T_LOG)
        return BASIC_COST_LOG;
    return BASIC_COST_OPERATOR;
}

static int function_of(uint8_t b)       /* number.h's NUM_ functions */
{
    static const uint8_t F[] = {
        NUM_SIN, NUM_COS, NUM_TAN, NUM_ASN, NUM_ACS, NUM_ATN, NUM_EXP,
        NUM_LN, NUM_LOG, NUM_INT, NUM_ABS, NUM_SGN, NUM_DEG_, NUM_DMS,
    };
    return b == C_SQR ? NUM_SQR : F[b - T_SIN];
}

static const char *name_of(uint8_t code)
{
    int i;
    if (code == T_GE) return ">=";
    if (code == T_LE) return "<=";
    if (code == T_NE) return "<>";
    for (i = 0; i < NKEYWORDS; i++)
        if (KEYWORDS[i].code == code)
            return KEYWORDS[i].name;
    return "?";
}

/* ASCII to the PC-1211's codes, for the texts this file writes: digits,
   letters, `.` `-` `:` and space; 'E' the exponent marker when exp. */
static uint8_t code_of(char c, bool exp)
{
    if (c >= '0' && c <= '9') return (uint8_t)(C_0 + (c - '0'));
    if (c == 'E' && exp) return C_EXPM;
    if (c >= 'A' && c <= 'Z') return (uint8_t)(C_A + (c - 'A'));
    switch (c) {
    case '.': return C_DOT;
    case '-': return C_MINUS;
    case ':': return C_COLON;
    case '#': return C_HASH;
    case '^': return C_HAT;
    default: return C_SPC;
    }
}

/* ----------------------------------------------------------------- text */

/* A display under construction: codes. */
typedef struct line {
    uint8_t c[160];
    int n;
} line;

static void put(line *l, uint8_t code)
{
    if (l->n < (int)sizeof l->c)
        l->c[l->n++] = code;
}

static void put_ascii(line *l, const char *s, bool exp)
{
    for (; *s; s++)
        put(l, code_of(*s, exp));
}

static void put_int(line *l, int k)
{
    char d[8];
    int n = 0;
    if (k < 0) {
        put(l, C_MINUS);
        k = -k;
    }
    do {
        d[n++] = (char)('0' + k % 10);
        k /= 10;
    } while (k);
    while (n)
        put(l, code_of(d[--n], false));
}

static void pad_to(line *l, int cols)       /* ljust */
{
    while (l->n < cols)
        put(l, C_SPC);
}

static int emit(basic *b, int kind, const line *l)
{
    return b->out ? b->out(b->ctx, kind, l->c, l->n) : BASIC_GO;
}

/* show_string: s[:24].ljust(24) */
static void emit_string(basic *b, const uint8_t *s, int n)
{
    line l;
    int i;
    l.n = 0;
    for (i = 0; i < n && i < COLS; i++)
        put(&l, s[i]);
    pad_to(&l, COLS);
    emit(b, BASIC_RESULT, &l);
}

static int emit_line(basic *b, int kind, line *l)  /* show_string */
{
    if (l->n > COLS)
        l->n = COLS;
    pad_to(l, COLS);
    return emit(b, kind, l);
}

/* show_error: code in column 8, 16 dots; in a program `nn:` first. */
static void emit_error(basic *b, int code, int lineno)
{
    line l;
    int i;
    l.n = 0;
    if (lineno) {
        put_int(&l, lineno);
        put(&l, C_COLON);
    }
    pad_to(&l, 7);
    put_int(&l, code);
    for (i = 0; i < 16; i++)
        put(&l, C_DOT);
    if (l.n > COLS)
        l.n = COLS;
    emit(b, BASIC_ERROR, &l);
}

/* ------------------------------------------------------------- values */

typedef struct val {
    bool str;
    num n;
    uint8_t len;
    uint8_t s[INBUF_SIZE];
} val;

static void set_num(val *v, num n)
{
    v->str = false;
    v->n = n;
}

static void set_str(val *v, const uint8_t *s, int n)
{
    int i;
    v->str = true;
    if (n > INBUF_SIZE)
        n = INBUF_SIZE;
    for (i = 0; i < n; i++)
        v->s[i] = s[i];
    v->len = (uint8_t)n;
}

static int numv(const val *v)       /* num(): a string is error 1 */
{
    return v->str ? 1 : 0;
}

/* -------------------------------------------------------------- memory */

static uint16_t get16(const basic *b, int a)
{
    return (uint16_t)(b->ram[a] << 8 | b->ram[a + 1]);
}

static void put16(basic *b, int a, int v)
{
    b->ram[a] = (uint8_t)(v >> 8);
    b->ram[a + 1] = (uint8_t)v;
}

static int bcd(uint8_t x) { return (x >> 4) * 10 + (x & 15); }

static int index_eol(const basic *b, int p)
{
    while (b->ram[p] != EOL)
        p++;
    return p;
}

/* cell: the offset of memory n; error 4 when it would reach into the
   program (manual p.49). */
static int cell(const basic *b, int n, int *off)
{
    if (n >= 1 && n <= 22) {
        *off = AV + (n - 1) * 8;
        return 0;
    }
    if (n >= 23 && n <= 26) {
        *off = WZ + (n - 23) * 8;
        return 0;
    }
    if (n >= 27) {
        long o = TOP - 8L * (n - 26);
        if (o >= PROG + b->plen) {
            *off = (int)o;
            return 0;
        }
    }
    return 4;
}

static int load(const basic *b, int n, bool want_str, val *v)
{
    int o, i;
    bool any = false, is_str;
    const uint8_t *c;
    TRY(cell(b, n, &o));
    c = b->ram + o;
    for (i = 0; i < 8; i++)
        any |= c[i] != 0;
    if (!any) {                     /* a cleared cell reads as 0 or "" */
        if (want_str)
            set_str(v, c, 0);
        else
            set_num(v, NUM_ZERO);
        return 0;
    }
    is_str = (c[0] & 0x7F) != 0;
    if (is_str != want_str)
        return 1;                   /* UB02 */
    if (is_str) {
        int k = 0;
        while (k < 7 && c[1 + k])
            k++;
        set_str(v, c + 1, k);
    } else {
        set_num(v, num_from_cell(c));
    }
    return 0;
}

/* store: v into memory n; v becomes what is kept (7 characters, a number
   rounded to 10 digits). */
static int store(basic *b, int n, val *v)
{
    int o, i;
    TRY(cell(b, n, &o));
    if (v->str) {
        if (v->len > 7)
            v->len = 7;
        b->ram[o] = STR_MARK;
        for (i = 0; i < 7; i++)
            b->ram[o + 1 + i] = i < v->len ? v->s[i] : 0;
        return 0;
    }
    TRY(num_round10(&v->n, v->n));
    num_to_cell(b->ram + o, v->n);
    return 0;
}

static void clear(basic *b)
{
    int i;
    for (i = AV; i < MEM_SIZE; i++)
        b->ram[i] = 0;
    for (i = PROG + b->plen; i < STACKS; i++)
        b->ram[i] = 0;
}

void basic_new(basic *b)
{
    int i;
    b->contok = false;
    b->plen = 0;
    for (i = PROG; i < STACKS; i++)
        b->ram[i] = 0;
    for (i = AV; i < MEM_SIZE; i++)
        b->ram[i] = 0;
}

void basic_init(basic *b)
{
    unsigned i;
    for (i = 0; i < sizeof *b; i++)
        ((uint8_t *)b)[i] = 0;
    b->mode = NUM_DEG;
    b->masklen = -1;
}

unsigned basic_size(void)
{
    return sizeof(basic);
}

void basic_load_program(basic *b, const uint8_t *body, uint16_t n)
{
    uint16_t i;
    basic_new(b);
    for (i = 0; i < n && PROG + i < STACKS; i++)
        b->ram[PROG + i] = body[i];
    b->plen = n;
}

/* ------------------------------------------------------------- program */

/* lines(): the line at p: its number, body and EOL. p is a line's start
   (its 2 number bytes). */
static int line_at(const basic *b, int p, int *body, int *eol)
{
    *body = p + 2;
    *eol = index_eol(b, p + 2);
    return bcd(b->ram[p] & 0x0F) * 100 + bcd(b->ram[p + 1]);
}

static int line_of(const basic *b, int at)
{
    int p = PROG, end = PROG + b->plen, bd, e, n;
    while (p < end) {
        n = line_at(b, p, &bd, &e);
        if (bd <= at && at <= e)
            return n;
        p = e + 1;
    }
    return 0;
}

/* string_at: a literal at p (on its quote): where its text is, its
   length, where after. */
static int string_at(const basic *b, int p, int *len)
{
    int q = p + 1;
    while (b->ram[q] != C_QUOTE && b->ram[q] != EOL)
        q++;
    *len = q - p - 1;
    return b->ram[q] == C_QUOTE ? q + 1 : q;
}

static bool same7(const uint8_t *a, int na, const uint8_t *c, int nc)
{
    int i;
    if (na > 7) na = 7;
    if (nc > 7) nc = 7;
    if (na != nc)
        return false;
    for (i = 0; i < na; i++)
        if (a[i] != c[i])
            return false;
    return true;
}

/* find: the body of the line a value names, a number 1-999 or a label's
   first 7 characters; error 2 if none (manual pp.61-62). */
static int find(const basic *b, const val *v, int *body)
{
    int32_t k = 0;
    int p = PROG, end = PROG + b->plen, bd, e, n;
    if (!v->str) {
        TRY(num_to_int(&k, v->n));
        if (k < 1 || k > 999)
            return 2;
    }
    while (p < end) {
        n = line_at(b, p, &bd, &e);
        if (v->str) {
            if (b->ram[bd] == C_QUOTE) {
                int len;
                string_at(b, bd, &len);
                if (same7(b->ram + bd + 1, len, v->s, v->len)) {
                    *body = bd;
                    return 0;
                }
            }
        } else if (n == k) {
            *body = bd;
            return 0;
        }
        p = e + 1;
    }
    return 2;
}

/* ------------------------------------------------------------ tokenizer */

/* keyword_end: index after keyword w typed at i, spaces allowed inside,
   or -1. */
static int keyword_end(const uint8_t *s, int n, int i, const char *w)
{
    for (; *w; w++) {
        while (i < n && s[i] == C_SPC)
            i++;
        if (i >= n || s[i] != C_A + (*w - 'A'))
            return -1;
        i++;
    }
    return i;
}

/* tokenize: codes as typed to the stored bytes (basic/reference.py's
   tokenize, on codes: spaces dropped outside strings and inside keywords,
   keywords longest first or by a period abbreviation, REM keeping the
   rest, <= >= <> one step each). */
static int tokenize(const uint8_t *s, int n, uint8_t *out, int max, int *outn)
{
    int i = 0, k = 0, j;
#define OUT(x) do { if (k >= max) return 1; out[k++] = (x); } while (0)
    while (i < n) {
        uint8_t c = s[i];
        if (c == C_SPC) {
            i++;
            continue;
        }
        if (c == C_QUOTE) {
            j = i + 1;
            while (j < n && s[j] != C_QUOTE)
                j++;
            j = j < n ? j + 1 : n;
            for (; i < j; i++)
                OUT(s[i]);
            continue;
        }
        if (is_letter(c)) {
            /* letters(): the letters from i, spaces skipped */
            int e = i, np = 0, w;
            uint8_t pre[INBUF_SIZE];
            while (e < n && (is_letter(s[e]) || s[e] == C_SPC)) {
                if (s[e] != C_SPC)
                    pre[np++] = s[e];
                e++;
            }
            while (e > i && s[e - 1] == C_SPC)
                e--;
            if (e < n && s[e] == C_DOT) {           /* an abbreviation */
                for (w = 0; w < NKEYWORDS; w++) {
                    const char *nm = KEYWORDS[w].name;
                    int t = 0;
                    while (t < np && nm[t] && pre[t] == C_A + (nm[t] - 'A'))
                        t++;
                    if (t == np)
                        break;
                }
                if (w < NKEYWORDS) {
                    OUT(KEYWORDS[w].code);
                    i = e + 1;
                    continue;
                }
            }
            {                                       /* the longest keyword */
                int best = -1, bend = 0, blen = 0;
                for (w = 0; w < NKEYWORDS; w++) {
                    int end = keyword_end(s, n, i, KEYWORDS[w].name);
                    int len = 0;
                    while (KEYWORDS[w].name[len])
                        len++;
                    if (end >= 0 && len > blen) {
                        best = w;
                        bend = end;
                        blen = len;
                    }
                }
                if (best >= 0) {
                    OUT(KEYWORDS[best].code);
                    i = bend;
                    if (KEYWORDS[best].code == T_REM) {
                        for (; i < n; i++)
                            OUT(s[i]);
                        break;
                    }
                    continue;
                }
            }
        }
        if (c == C_LT || c == C_GT) {               /* <= >= <> */
            j = i + 1;
            while (j < n && s[j] == C_SPC)
                j++;
            if (j < n) {
                uint8_t t = 0;
                if (c == C_GT && s[j] == C_EQ) t = T_GE;
                if (c == C_LT && s[j] == C_EQ) t = T_LE;
                if (c == C_LT && s[j] == C_GT) t = T_NE;
                if (t) {
                    OUT(t);
                    i = j + 1;
                    continue;
                }
            }
        }
        OUT(c);
        i++;
    }
#undef OUT
    *outn = k;
    return 0;
}

/* to_buffer: a tokenized line into the input buffer (80 steps). */
static int to_buffer(basic *b, const uint8_t *body, int n)
{
    int i;
    if (n + 1 > INBUF_SIZE)
        return 1;
    for (i = 0; i < n; i++)
        b->ram[INBUF + i] = body[i];
    b->ram[INBUF + n] = EOL;
    return 0;
}

/* ------------------------------------------------------------ evaluator */

/* Priorities, manual p.27 (higher binds tighter); -1 for none. */
enum { P_NONE = -1, P_REL, P_ADD, P_MUL, P_NEG, P_POW, P_FN, P_IMP, P_POW3 };
enum { K_NEG, K_FN, K_LP, K_AIDX, K_BIN, K_IMP };
/* binary operators */
enum { O_ADD, O_SUB, O_MUL, O_DIV, O_POW, O_EQ, O_LT, O_GT, O_LE, O_GE, O_NE };

typedef struct op {
    uint8_t kind;
    int8_t prio;
    uint8_t arg;
} op;

static int binop_at(const basic *b, int p, int *o)
{
    switch (b->ram[p]) {
    case T_GE: *o = O_GE; return 1;
    case T_LE: *o = O_LE; return 1;
    case T_NE: *o = O_NE; return 1;
    case C_PLUS: *o = O_ADD; return 1;
    case C_MINUS: *o = O_SUB; return 1;
    case C_STAR: *o = O_MUL; return 1;
    case C_SLASH: *o = O_DIV; return 1;
    case C_HAT: *o = O_POW; return 1;
    case C_EQ: *o = O_EQ; return 1;
    case C_LT: *o = O_LT; return 1;
    case C_GT: *o = O_GT; return 1;
    }
    return 0;
}

static int binary(int o, const val *a, const val *c, bool condition, val *r)
{
    if (o >= O_EQ) {
        int cmp, t = 0;
        if (a->str || c->str) {
            /* two strings, `=`, in an IF condition only (BC09, BC12, BC18) */
            if (!(a->str && c->str) || o != O_EQ || !condition)
                return 1;
            cmp = same7(a->s, a->len, c->s, c->len) ? 0 : 1;
        } else {
            TRY(num_compare(&cmp, a->n, c->n));
        }
        switch (o) {
        case O_EQ: t = cmp == 0; break;
        case O_NE: t = cmp != 0; break;
        case O_LT: t = cmp < 0; break;
        case O_GT: t = cmp > 0; break;
        case O_LE: t = cmp <= 0; break;
        case O_GE: t = cmp >= 0; break;
        }
        set_num(r, t ? NUM_ONE : NUM_ZERO);
        return 0;
    }
    TRY(numv(a));
    TRY(numv(c));
    r->str = false;
    switch (o) {
    case O_ADD: return num_add(&r->n, a->n, c->n);
    case O_SUB: return num_sub(&r->n, a->n, c->n);
    case O_MUL: return num_mul(&r->n, a->n, c->n);
    case O_DIV: return num_div(&r->n, a->n, c->n);
    default: return num_power(&r->n, a->n, c->n);
    }
}

typedef struct evaluator {
    val vals[DATA_STAGES + 1];
    int nv;
    op ops[FUNC_STAGES + 1];
    int no;
} evaluator;

static int push_val(evaluator *E, const val *v)
{
    E->vals[E->nv++] = *v;
    return E->nv > DATA_STAGES ? STACK_ERR : 0;
}

static int push_op(evaluator *E, int kind, int prio, int arg)
{
    E->ops[E->no].kind = (uint8_t)kind;
    E->ops[E->no].prio = (int8_t)prio;
    E->ops[E->no].arg = (uint8_t)arg;
    E->no++;
    return E->no > FUNC_STAGES - 1 ? STACK_ERR : 0;
}

static int reduce_one(basic *b, evaluator *E, bool condition)
{
    op o = E->ops[--E->no];
    val *top = &E->vals[E->nv - 1];
    if (o.kind == K_NEG) {
        b->cost += BASIC_COST_OPERATOR;
        TRY(numv(top));
        top->n = num_neg(top->n);
        return 0;
    }
    if (o.kind == K_FN) {
        b->cost += function_cost(o.arg);
        TRY(numv(top));
        return num_function(&top->n, function_of(o.arg), b->mode, top->n);
    }
    {
        val r;
        b->cost += o.arg == O_POW ? BASIC_COST_POWER : BASIC_COST_OPERATOR;
        E->nv--;
        TRY(binary(o.arg, &E->vals[E->nv - 1], &E->vals[E->nv], condition, &r));
        E->vals[E->nv - 1] = r;
        return 0;
    }
}

static int reduce_to(basic *b, evaluator *E, int prio, bool right, bool cond)
{
    while (E->no && E->ops[E->no - 1].prio != P_NONE &&
           (right ? E->ops[E->no - 1].prio > prio
                  : E->ops[E->no - 1].prio >= prio))
        TRY(reduce_one(b, E, cond));
    return 0;
}

static int expr(basic *b, int p, bool condition, val *out, int *pend);

/* A(k), A$(k): the index on the value stack becomes the memory. */
static int index_memory(basic *b, evaluator *E, bool s)
{
    int32_t k;
    val v;
    val *top = &E->vals[--E->nv];
    TRY(numv(top));
    TRY(num_to_int(&k, top->n));
    TRY(load(b, (int)k, s, &v));
    return push_val(E, &v);
}

/* operand: a number, string, π or variable at p; A( and A$( push their
   marker, *got false: the index is an expression. The error pointer
   moves as basic.asm's: a number, π or string is checked for room on the
   value stack first, at its start; a variable after its name. */
static int operand(basic *b, evaluator *E, int p, val *v, bool *got, int *q)
{
    const uint8_t *r = b->ram;
    uint8_t c = r[p];
    *got = true;
    b->cost += BASIC_COST_OPERAND;
    if ((c == C_PI || c == C_QUOTE || is_digit(c) || c == C_DOT ||
         c == C_EXPM) && E->nv >= DATA_STAGES)
        return STACK_ERR;
    if (c == C_PI) {
        set_num(v, NUM_PI);
        *q = p + 1;
        b->ep = (uint16_t)*q;
        return 0;
    }
    if (c == C_QUOTE) {
        int len;
        *q = string_at(b, p, &len);
        b->ep = (uint16_t)*q;
        set_str(v, r + p + 1, len);
        return 0;
    }
    if (is_digit(c) || c == C_DOT || c == C_EXPM) {
        char txt[INBUF_SIZE + 2];
        int n = 0, i = p;
        if (c == C_EXPM)            /* no mantissa: 1 (the book's E-9) */
            txt[n++] = '1';
        while (is_digit(r[i]) || r[i] == C_DOT || r[i] == C_EXPM ||
               ((r[i] == C_MINUS || r[i] == C_PLUS) && r[i - 1] == C_EXPM)) {
            uint8_t d = r[i];
            txt[n++] = d == C_EXPM ? 'E' : d == C_DOT ? '.' :
                       d == C_MINUS ? '-' : d == C_PLUS ? '+' :
                       (char)('0' + (d - C_0));
            i++;
        }
        *q = i;
        b->ep = (uint16_t)i;
        v->str = false;
        return num_literal(&v->n, txt, n);
    }
    if (is_letter(c)) {
        bool s = r[p + 1] == C_DOLLAR;
        int at = p + 1 + s;
        if (c == C_A && r[at] == C_LP) {
            *got = false;
            *q = at + 1;
            b->ep = (uint16_t)*q;
            return push_op(E, K_AIDX, P_NONE, s);
        }
        *q = at;
        b->ep = (uint16_t)at;
        if (E->nv >= DATA_STAGES)       /* no room: not read */
            return STACK_ERR;
        return load(b, c - 0x50, s, v);
    }
    return 1;
}

static bool terminator(uint8_t c)
{
    return c == C_COLON || c == C_COMMA || c == C_SEMI || c == EOL ||
           c == T_THEN || c == T_TO || c == T_STEP;
}

/* expr: the expression at p; *pend left on its terminator (the caller
   checks it). Two stacks, as the manual's trace (p.28). */
static int expr(basic *b, int p, bool condition, val *out, int *pend)
{
    evaluator E;
    const uint8_t *r = b->ram;
    bool expect = true;
    E.nv = E.no = 0;
    for (;;) {
        uint8_t c = r[p];
        int o;
        b->ep = (uint16_t)p;            /* the token looked at */
        if (expect) {
            if (c == C_MINUS || c == C_PLUS) {
                if (c == C_MINUS)
                    TRY(push_op(&E, K_NEG, P_NEG, 0));
                p++;
            } else if (is_function(c)) {
                TRY(push_op(&E, K_FN, P_FN, c));
                p++;
            } else if (c == C_LP) {
                TRY(push_op(&E, K_LP, P_NONE, 0));
                p++;
            } else {
                val v;
                bool got;
                TRY(operand(b, &E, p, &v, &got, &p));
                if (got) {
                    TRY(push_val(&E, &v));
                    expect = false;
                }
            }
            continue;
        }
        /* after an operand */
        if (c == C_RP) {
            op top;
            while (E.no && E.ops[E.no - 1].prio != P_NONE)
                TRY(reduce_one(b, &E, condition));
            if (!E.no)                  /* not ours: the caller's */
                break;
            top = E.ops[--E.no];
            p++;
            b->ep = (uint16_t)p;
            if (top.kind == K_AIDX)
                TRY(index_memory(b, &E, top.arg));
            continue;
        }
        if (binop_at(b, p, &o)) {
            int pr;
            if (o == O_POW) {
                bool three = E.no && (E.ops[E.no - 1].kind == K_IMP ||
                                      E.ops[E.no - 1].prio == P_POW3);
                pr = three ? P_POW3 : P_POW;
                TRY(reduce_to(b, &E, pr, true, condition));
            } else {
                pr = (o == O_ADD || o == O_SUB) ? P_ADD :
                     (o == O_MUL || o == O_DIV) ? P_MUL : P_REL;
                TRY(reduce_to(b, &E, pr, false, condition));
            }
            TRY(push_op(&E, K_BIN, pr, o));
            p++;
            expect = true;
            continue;
        }
        if (c == C_PI || is_letter(c)) {
            /* implicit multiplication: only before a variable or π */
            TRY(reduce_to(b, &E, P_IMP, false, condition));
            TRY(push_op(&E, K_IMP, P_IMP, O_MUL));
            expect = true;
            continue;
        }
        if (terminator(c) || (c >= 0x80 && !is_function(c)))
            break;
        return 1;                       /* a number, ( or a function */
    }
    b->ep = (uint16_t)p;
    if (expect)
        return 1;
    while (E.no) {                      /* the end closes what is open */
        op top;
        if (E.ops[E.no - 1].prio != P_NONE) {
            TRY(reduce_one(b, &E, condition));
            continue;
        }
        top = E.ops[--E.no];
        if (top.kind == K_AIDX)
            TRY(index_memory(b, &E, top.arg));
    }
    *out = E.vals[0];
    *pend = p;
    return 0;
}

/* ------------------------------------------------------------ statements */

/* target: an assignment target at p: its memory, whether a string, p
   after. */
static int target(basic *b, int p, int *n, bool *s, int *q)
{
    const uint8_t *r = b->ram;
    uint8_t c = r[p];
    int at;
    if (!is_letter(c))
        return 1;
    *s = r[p + 1] == C_DOLLAR;
    at = p + 1 + *s;
    if (c == C_A && r[at] == C_LP) {
        val v;
        int32_t k;
        TRY(expr(b, at + 1, false, &v, &at));
        if (r[at] != C_RP)
            return 1;
        TRY(numv(&v));
        TRY(num_to_int(&k, v.n));
        *n = (int)k;
        *q = at + 1;
        return 0;
    }
    *n = c - 0x50;
    *q = at;
    return 0;
}

static int assign(basic *b, int p, val *v, int *q)
{
    int n;
    bool s;
    TRY(target(b, p, &n, &s, &p));
    if (b->ram[p] != C_EQ)
        return 1;
    TRY(expr(b, p + 1, false, v, q));
    if (v->str != s)
        return 1;                       /* manual p.47 */
    return store(b, n, v);
}

static int let(basic *b, int p, int *next)
{
    val v;
    for (;;) {
        TRY(assign(b, p, &v, &p));
        if (b->ram[p] != C_COMMA) {
            *next = p;
            return 0;
        }
        p++;
    }
}

/* text: a number for PRINT or PAUSE, under USING, as codes. */
static int text(basic *b, const val *v, line *l)
{
    l->n = 0;
    if (v->str) {
        int i;
        for (i = 0; i < v->len; i++)
            put(l, v->s[i]);
        return 0;
    }
    {
        char t[NUM_USING_MAX];
        int n, i;
        if (b->masklen > 0) {
            char m[INBUF_SIZE];
            for (i = 0; i < b->masklen; i++)
                m[i] = (char)b->mask[i];
            TRY(num_using(t, &n, v->n, m, b->masklen));
        } else {
            TRY(num_display(t, &n, v->n));
        }
        for (i = 0; i < n; i++)
            put(l, code_of(t[i], true));
    }
    return 0;
}

/* USING "mask" sets the format of numbers, USING alone cancels it. */
static int using_(basic *b, int p)
{
    const uint8_t *r = b->ram;
    if (r[p] == C_QUOTE) {
        int len, i;
        int q = string_at(b, p, &len);
        for (i = 0; i < len && i < INBUF_SIZE; i++) {
            uint8_t c = r[p + 1 + i];
            b->mask[i] = c == C_HASH ? '#' : c == C_DOT ? '.' :
                         c == C_HAT ? '^' : 'x';
        }
        b->masklen = (int8_t)len;
        p = q;
    } else {
        b->masklen = -1;
    }
    if (r[p] == C_SEMI)
        p++;
    return p;
}

/* half: one item of PRINT x, y in its 12 columns. */
static void half(const val *v, line *t, line *out)
{
    int i;
    if (v->str) {
        for (i = 0; i < 12; i++)
            put(out, i < t->n ? t->c[i] : C_SPC);
        return;
    }
    for (;;) {                      /* drop the mantissa's last digit */
        int body = t->n - (t->n && t->c[0] == C_MINUS);
        int e = 0, d, dot = -1;
        if (body <= 11)
            break;
        while (e < t->n && t->c[e] != C_EXPM)
            e++;
        d = e - 1;
        for (i = 0; i < d; i++)
            if (t->c[i] == C_DOT)
                dot = i;
        if (d < 0 || !is_digit(t->c[d]) || dot < 0)
            break;
        for (i = d; i + 1 < t->n; i++)
            t->c[i] = t->c[i + 1];
        t->n--;
    }
    if (t->n > 12)
        t->n = 12;
    for (i = t->n; i < 12; i++)
        put(out, C_SPC);
    for (i = 0; i < t->n; i++)
        put(out, t->c[i]);
}

/* brk_at: the run breaks, CONT goes on at p; ↑ shows the statement. */
static int brk_at(basic *b, int p)
{
    b->contp = (uint16_t)p;
    b->viewp = b->here;
    b->contok = true;
    return BREAK_RUN;
}

/* A PRINT or PAUSE shown: the hook goes on, waits (the machine's PRINT
   and PAUSE) or breaks (ON, or DEBUG). */
static int shown(basic *b, int kind, line *l, bool cut, int p, int *next)
{
    int how = cut ? emit_line(b, kind, l) : emit(b, kind, l);
    *next = p;
    if (how == BASIC_WAIT) {
        b->show_p = (uint16_t)p;
        return BASIC_WAIT_SHOW;
    }
    if (how == BASIC_STOP)
        return brk_at(b, p);
    return 0;
}

/* PRINT and PAUSE: one display (manual pp.56-58; BC01, BC02). */
static int print_(basic *b, int kind, int p, int *next)
{
    const uint8_t *r = b->ram;
    val items[INBUF_SIZE / 2];
    char seps[INBUF_SIZE / 2];
    int ni = 0, ns = 0, i;
    line l;
    l.n = 0;
    if (r[p] == T_USING)
        p = using_(b, p + 1);
    if (r[p] == C_COLON || r[p] == EOL) {
        pad_to(&l, COLS);
        return shown(b, kind, &l, false, p, next);
    }
    for (;;) {
        bool comma = false;
        if (ns && seps[ns - 1] == ';' && !(is_letter(r[p]) || r[p] == C_QUOTE))
            return 1;               /* after `;` a variable or a string */
        TRY(expr(b, p, false, &items[ni], &p));
        ni++;
        if (r[p] == C_COMMA || r[p] == C_SEMI) {
            for (i = 0; i < ns; i++)
                comma |= seps[i] == ',';
            if (comma)
                return 1;           /* `,` takes two items (BC24) */
            seps[ns++] = r[p] == C_COMMA ? ',' : ';';
            p++;
            if (ni >= (int)(sizeof items / sizeof items[0]))
                return 1;
            continue;
        }
        break;
    }
    if (ni == 1) {
        TRY(text(b, &items[0], &l));
        if (items[0].str) {
            if (l.n > COLS)
                l.n = COLS;
            pad_to(&l, COLS);
        } else if (l.n < COLS) {
            line t = l;
            l.n = 0;
            for (i = t.n; i < COLS; i++)
                put(&l, C_SPC);
            for (i = 0; i < t.n; i++)
                put(&l, t.c[i]);
        }
        return shown(b, kind, &l, false, p, next);
    } else if (ns == 1 && seps[0] == ',') {
        line t;
        for (i = 0; i < 2; i++) {
            TRY(text(b, &items[i], &t));
            half(&items[i], &t, &l);
        }
        return shown(b, kind, &l, false, p, next);
    }
    for (i = 0; i < ni; i++) {
        line t;
        int k;
        TRY(text(b, &items[i], &t));
        for (k = 0; k < t.n; k++)
            put(&l, t.c[k]);
    }
    return shown(b, kind, &l, true, p, next);
}

/* The tape statement whose keyword is at p: its operation (0: none), p
   after it and its `?` or `#`. */
static int tape_op(const basic *b, int p, int *q)
{
    const uint8_t *r = b->ram;
    *q = p + 1;
    if (r[p] == T_CSAVE) return BASIC_CSAVE;
    if (r[p] == T_CHAIN) return BASIC_CHAIN;
    if (r[p] == T_CLOAD) {
        if (r[p + 1] == C_QM) {
            *q = p + 2;
            return BASIC_CLOAD_V;
        }
        return BASIC_CLOAD;
    }
    if ((r[p] == T_PRINT || r[p] == T_INPUT) && r[p + 1] == C_HASH) {
        *q = p + 2;
        return r[p] == T_PRINT ? BASIC_PRINT_H : BASIC_INPUT_H;
    }
    *q = p;
    return 0;
}

/* tape_: CSAVE, CLOAD, CLOAD? "name"; CHAIN "name" [, line or label];
   PRINT#, INPUT# "name" [; v]. *next: where to go on, -1 to stop. */
static int tape_(basic *b, int op, int p, int *next)
{
    const uint8_t *r = b->ram;
    val v, t;
    bool has_target = false;
    int c = 1, i;
    uint8_t name[7];
    TRY(expr(b, p, false, &v, &p));
    if (!v.str)
        return 1;
    if (op == BASIC_CHAIN && r[p] == C_COMMA) {
        TRY(expr(b, p + 1, false, &t, &p));
        has_target = true;
    } else if ((op == BASIC_PRINT_H || op == BASIC_INPUT_H) && r[p] == C_SEMI) {
        bool s;
        int o;
        TRY(target(b, p + 1, &c, &s, &p));
        TRY(cell(b, c, &o));
    }
    if (r[p] != C_COLON && r[p] != EOL)
        return 1;
    if (!b->tape)
        return BASIC_NOT_YET;
    for (i = 0; i < 7; i++)
        name[i] = i < v.len ? v.s[i] : 0;
    TRY(b->tape(b->ctx, op, name, c));
    if (op != BASIC_CHAIN) {
        *next = p;
        return 0;
    }
    b->gosubs = b->fors = 0;
    if (has_target)
        return find(b, &t, next);
    *next = b->plen ? PROG + 2 : -1;
    return 0;
}

static int loop_int(const val *v, int32_t *k)
{
    TRY(numv(v));
    TRY(num_to_int(k, v->n));
    if (*k > 999 || *k < -999)
        return 1;
    return 0;
}

static int sign12(int x)
{
    return x & 0x800 ? x - 0x1000 : x;
}

/* FOR v = a TO b [STEP c] (manual p.66, BC04). */
static int for_(basic *b, int p, int *next)
{
    uint8_t *r = b->ram;
    int n, e;
    bool s;
    val v, lim, step;
    int32_t l, st;
    TRY(target(b, p, &n, &s, &p));
    if (s || r[p] != C_EQ)
        return 1;
    TRY(expr(b, p + 1, false, &v, &p));
    if (r[p] != T_TO)
        return 1;
    TRY(expr(b, p + 1, false, &lim, &p));
    set_num(&step, NUM_ONE);
    if (r[p] == T_STEP)
        TRY(expr(b, p + 1, false, &step, &p));
    TRY(loop_int(&lim, &l));
    TRY(loop_int(&step, &st));
    if (st == 0)
        return 1;
    if (b->fors == DEPTH)
        return 3;
    TRY(numv(&v));
    TRY(store(b, n, &v));
    e = FOR_STK + FOR_ENTRY * b->fors;
    put16(b, e, p);
    r[e + 2] = (uint8_t)n;
    {
        uint32_t x = ((uint32_t)(l & 0xFFF) << 12) | (uint32_t)(st & 0xFFF);
        r[e + 3] = (uint8_t)(x >> 16);
        r[e + 4] = (uint8_t)(x >> 8);
        r[e + 5] = (uint8_t)x;
    }
    b->fors++;
    *next = p;
    return 0;
}

/* NEXT v: tests before it steps (BC05, BC11). */
static int next_(basic *b, int p, int *next)
{
    uint8_t *r = b->ram;
    int n = 0, e, lim, step, c;
    bool s, named = false;
    uint32_t x;
    val cur, sum;
    num fl, fs;
    if (is_letter(r[p])) {
        TRY(target(b, p, &n, &s, &p));
        named = true;
    }
    if (!b->fors)
        return 3;
    e = FOR_STK + FOR_ENTRY * (b->fors - 1);
    if (named && r[e + 2] != n)
        return 4;
    x = (uint32_t)r[e + 3] << 16 | (uint32_t)r[e + 4] << 8 | r[e + 5];
    lim = sign12((int)(x >> 12));
    step = sign12((int)(x & 0xFFF));
    n = r[e + 2];
    TRY(load(b, n, false, &cur));
    TRY(num_from_int(&fl, lim));
    TRY(num_compare(&c, cur.n, fl));
    if (step > 0 ? c >= 0 : c <= 0) {
        b->fors--;
        *next = p;
        return 0;
    }
    TRY(num_from_int(&fs, step));
    sum.str = false;
    TRY(num_add(&sum.n, cur.n, fs));
    TRY(store(b, n, &sum));
    *next = get16(b, e);
    return 0;
}

/* evaluate: a line typed at INPUT, from the input buffer. */
static int evaluate(basic *b, const uint8_t *codes, int n, val *v)
{
    uint8_t body[INBUF_SIZE * 2];
    int k, p;
    TRY(tokenize(codes, n, body, sizeof body, &k));
    TRY(to_buffer(b, body, k));
    TRY(expr(b, INBUF, false, v, &p));
    if (b->ram[p] != EOL)
        return 1;
    return 0;
}

/* input_: INPUT [message ,|;] v, ... from the group at p (a message, a
   target): each typed line evaluated, a string target taking the text as
   typed unless it starts with a quote; an error in it shows with no line
   number and INPUT waits again (BC10); ENTER alone skips the rest
   (manual pp.54-56). With no line given it waits: BASIC_WAIT_INPUT,
   b->input_p the group to go on from. */
static int input_(basic *b, int p, const uint8_t *typed, int ntyped,
                  bool given, int *next)
{
    const uint8_t *r = b->ram;
    for (;;) {
        int group = p, n;
        bool s;
        val v;
        b->prompt_p = 0;                /* the message, for the machine */
        b->prompt_len = 0;
        b->prompt_sep = 0;
        if (r[p] == C_QUOTE) {
            int len;
            b->prompt_p = (uint16_t)(p + 1);
            p = string_at(b, p, &len);
            b->prompt_len = (uint8_t)len;
            if (r[p] == C_COMMA || r[p] == C_SEMI)
                b->prompt_sep = r[p++];
        }
        TRY(target(b, p, &n, &s, &p));
        if (!given) {
            b->input_p = (uint16_t)group;
            return BASIC_WAIT_INPUT;
        }
        given = false;
        if (ntyped < 0) {
            *next = index_eol(b, p);
            return 0;
        }
        if (s && (ntyped == 0 || typed[0] != C_QUOTE)) {
            set_str(&v, typed, ntyped);
        } else {
            int err = evaluate(b, typed, ntyped, &v);
            if (!err && v.str != s)
                err = 1;
            if (err) {
                b->errp = b->ep;
                emit_error(b, err, 0);      /* no line (BC10) */
                b->input_p = (uint16_t)group;
                return BASIC_WAIT_INPUT;
            }
        }
        TRY(store(b, n, &v));
        if (r[p] != C_COMMA) {
            *next = p;
            return 0;
        }
        p++;
    }
}

/* AREAD v: in a program a DEF key started, as its first statement, v
   takes what the display showed (ardtxt): a number or expression, or for
   a string the text (manual p.70). Anywhere else it does nothing. */
static int aread(basic *b, int p, int *next)
{
    int n, q, k;
    bool s;
    val v;
    uint8_t body[INBUF_SIZE * 2];
    TRY(target(b, p, &n, &s, next));
    if (!b->ardok)
        return 0;
    b->ardok = false;
    if (s) {
        set_str(&v, b->ardtxt, b->ardlen < 7 ? b->ardlen : 7);
        return store(b, n, &v);
    }
    TRY(tokenize(b->ardtxt, b->ardlen, body, sizeof body, &k));
    TRY(to_buffer(b, body, k));
    TRY(expr(b, INBUF, false, &v, &q));
    if (b->ram[q] != EOL || v.str)
        return 1;
    return store(b, n, &v);
}

/* statement: one statement at p; *next where to go on (the `:` or EOL
   after it, the body of a line jumped to), -1 to stop. */
static int statement(basic *b, int p, int *next)
{
    const uint8_t *r = b->ram;
    for (;;) {                          /* IF loops back to its statement */
        uint8_t c;
        int op, q;
        val v;
        if (r[p] == C_QUOTE) {          /* a label heads the line */
            int len;
            p = string_at(b, p, &len);
            if (r[p] == C_COLON || r[p] == EOL) {
                *next = p;
                return 0;
            }
        }
        c = r[p];
        b->cost += c == T_NEXT ? BASIC_COST_NEXT : c == T_IF ? BASIC_COST_IF :
                   c == T_PRINT || c == T_PAUSE ? BASIC_COST_PRINT :
                   BASIC_COST_STATEMENT;
        if (c != T_AREAD)               /* AREAD only as the first statement */
            b->ardok = false;           /* of a DEF key's program */
        if (c == T_LET)
            return let(b, p + 1, next);
        op = tape_op(b, p, &q);
        if (op == BASIC_CSAVE || op == BASIC_CLOAD || op == BASIC_CLOAD_V)
            return 1;                   /* typed only (manual pp.77-79) */
        if (op)
            return tape_(b, op, q, next);
        switch (c) {
        case T_REM:
            *next = index_eol(b, p);
            return 0;
        case T_PRINT: case T_PAUSE:
            return print_(b, c == T_PAUSE ? BASIC_PAUSE : BASIC_PRINT, p + 1,
                          next);
        case T_USING:
            *next = using_(b, p + 1);
            return 0;
        case T_END:
            *next = -1;
            return 0;
        case T_STOP: {                  /* manual p.70: CONT goes on after it */
            line l;
            b->contp = (uint16_t)(p + 1);
            b->contok = true;
            b->viewp = b->here;
            l.n = 0;
            put_ascii(&l, "BREAK AT ", false);
            put_int(&l, line_of(b, p));
            emit_line(b, BASIC_BREAK, &l);
            *next = -1;
            return 0;
        }
        case T_GOTO:
            TRY(expr(b, p + 1, false, &v, &p));
            return find(b, &v, next);
        case T_GOSUB: {
            int t;
            TRY(expr(b, p + 1, false, &v, &p));
            TRY(find(b, &v, &t));
            if (b->gosubs == DEPTH)
                return 3;
            put16(b, GOSUB_STK + GOSUB_ENTRY * b->gosubs, p);
            b->gosubs++;
            *next = t;
            return 0;
        }
        case T_RETURN:
            if (!b->gosubs)
                return 3;
            b->gosubs--;
            *next = get16(b, GOSUB_STK + GOSUB_ENTRY * b->gosubs);
            return 0;
        case T_IF: {                    /* manual pp.62-63 */
            bool t;
            TRY(expr(b, p + 1, true, &v, &p));
            t = v.str ? v.len != 0 : (!v.n.neg && v.n.man != 0);
            if (!t) {
                *next = index_eol(b, p);
                return 0;
            }
            if (r[p] == T_THEN) {
                TRY(expr(b, p + 1, false, &v, &p));
                return find(b, &v, next);
            }
            continue;                   /* the statement after it */
        }
        case T_FOR:
            return for_(b, p + 1, next);
        case T_NEXT:
            return next_(b, p + 1, next);
        case T_INPUT:
            return input_(b, p + 1, 0, 0, false, next);
        case T_DEGREE: case T_RADIAN: case T_GRAD:
            b->mode = c == T_DEGREE ? NUM_DEG : c == T_RADIAN ? NUM_RAD : NUM_GRAD;
            *next = p + 1;
            return 0;
        case T_CLEAR:
            clear(b);
            *next = p + 1;
            return 0;
        case T_AREAD:
            return aread(b, p + 1, next);
        case T_BEEP:                    /* the sound is the machine's */
            TRY(expr(b, p + 1, false, &v, next));
            if (b->beep) {
                int32_t k;
                TRY(numv(&v));
                TRY(num_to_int(&k, v.n));
                if (k > 0)
                    b->beep(b->ctx, k);
            }
            return 0;
        }
        if (c >= 0x80)
            return BASIC_NOT_YET;
        return let(b, p, next);
    }
}

/* ---------------------------------------------------------------- runs */

/* After a statement (err its result, next where to go on): BASIC_DONE
   when the run is over, BASIC_WAIT_INPUT, BASIC_NOT_YET, or 1 to go on
   (b->run_p set). */
static int after(basic *b, int err, int next, int here)
{
    const uint8_t *r = b->ram;
    if (err == BASIC_WAIT_INPUT || err == BASIC_WAIT_SHOW)
        return err;
    b->running = false;
    if (err == BASIC_NOT_YET)
        return BASIC_NOT_YET;
    if (err == BREAK_RUN) {
        b->errp = b->ep;
        b->bstat = 2;
        return BASIC_DONE;
    }
    if (err) {
        b->errp = b->ep;
        emit_error(b, err, line_of(b, here));
        return BASIC_DONE;
    }
    if (next < 0)
        return BASIC_DONE;
    /* ↑ after DEBUG: after the statement, or the statement jumping */
    b->lastp = (uint16_t)(r[next] == C_COLON || r[next] == EOL ? next : here);
    if (r[next] == C_COLON) {
        next++;
    } else if (r[next] == EOL) {
        if (next + 1 >= PROG + b->plen)
            return BASIC_DONE;
        next += 3;                      /* EOL, the next line's number */
    }                                   /* else the body of a line jumped to */
    b->running = true;
    b->run_p = (uint16_t)next;
    return 1;
}

/* run_from: statements until the program's end, END, an error, a wait
   or the budget. */
static int run(basic *b)
{
    for (;;) {
        int p = b->run_p, next = -1, err, st;
        if (b->sliced) {                /* the machine's slices of work */
            uint32_t d = b->debt < b->slice ? b->debt : b->slice;
            b->debt -= d;               /* an overrun paid first */
            b->slice -= d;
            if (!b->slice)
                return BASIC_SLICE;
        }
        b->here = (uint16_t)p;
        b->count++;
        if (b->budget && b->count > b->budget) {
            b->out_of_time = true;
            b->running = false;
            return BASIC_DONE;
        }
        if (b->brk) {                   /* ON (BRKCHK): CONT runs this one */
            b->brk = false;
            b->contp = b->viewp = (uint16_t)p;
            b->contok = true;
            b->bstat = 2;
            b->running = false;
            return BASIC_DONE;
        }
        if (b->dbg) {                   /* leaving a line: its number */
            int l = line_of(b, p);
            if (b->dbgl && l != b->dbgl) {
                line out;
                out.n = 0;
                put_int(&out, b->dbgl);
                put(&out, C_COLON);
                emit_line(b, BASIC_BREAK, &out);
                b->dbgl = 0;
                b->viewp = b->lastp;    /* ↑ shows where it stopped */
                b->contp = (uint16_t)p;
                b->contok = true;
                b->bstat = 2;
                b->running = false;
                return BASIC_DONE;
            }
            b->dbgl = (int16_t)l;
        }
        b->input_p = 0;
        b->cost = 0;
        err = statement(b, p, &next);
        if (b->sliced) {                /* its cost, from the slice */
            if (b->cost <= b->slice) {
                b->slice -= b->cost;
            } else {
                b->debt += b->cost - b->slice;
                b->slice = 0;
            }
        }
        st = after(b, err, next, p);
        if (st == BASIC_WAIT_INPUT || st == BASIC_WAIT_SHOW)
            b->run_p = (uint16_t)p;     /* the statement's start: its line */
        if (st != 1)
            return st;
    }
}

static int run_from(basic *b, int p)
{
    b->running = true;
    b->run_p = (uint16_t)p;
    b->count = 0;
    b->contok = false;
    return run(b);
}

/* After a PRINT or PAUSE the hook made wait: go on, break (CONT goes on
   after it), or jump to the line labelled with the key `how` (DEF mode:
   a reservable key's code). */
int basic_resume(basic *b, int how)
{
    int st, next = b->show_p;
    if (!b->running)
        return BASIC_DONE;
    b->here = b->run_p;
    if (how == BASIC_STOP) {
        st = after(b, brk_at(b, next), next, b->here);
    } else if (how != BASIC_GO) {
        val label;
        uint8_t c = (uint8_t)how;
        int err;
        set_str(&label, &c, 1);
        /* find sets next: called first, not as after's argument beside
           next (C leaves their order open: gcc read next first) */
        err = find(b, &label, &next);
        st = after(b, err, next, b->here);
    } else {
        st = after(b, 0, next, b->here);
    }
    if (st != 1)
        return st;
    return run(b);
}

int basic_continue(basic *b)
{
    return b->running ? run(b) : BASIC_DONE;
}

/* ON while INPUT waits: the run breaks, and CONT asks again. */
int basic_input_break(basic *b)
{
    if (!b->running || !b->input_p)
        return BASIC_DONE;
    b->here = b->run_p;
    return after(b, brk_at(b, b->here), -1, b->here);
}

int basic_input(basic *b, const uint8_t *codes, int n)
{
    int next = -1, err, st, here = b->run_p;
    if (!b->running || !b->input_p)
        return BASIC_DONE;
    b->here = (uint16_t)here;
    err = input_(b, b->input_p, codes, n, true, &next);
    st = after(b, err, next, here);
    if (st == BASIC_WAIT_INPUT)
        b->run_p = (uint16_t)here;
    if (st != 1)
        return st;
    return run(b);
}

/* --------------------------------------------------------- PRO mode */

int basic_enter(basic *b, const uint8_t *codes, int n)
{
    /* A program line: insert, replace or delete, moving the lines after
       it (manual p.33). */
    uint8_t body[INBUF_SIZE * 2];
    int i = 0, num = 0, k, at, old = 0, end, len, p, bd, e;
    while (i < n && codes[i] == C_SPC)
        i++;
    if (i >= n || !is_digit(codes[i]))
        return 1;
    while (i < n && is_digit(codes[i])) {
        num = num * 10 + (codes[i] - C_0);
        if (num > 1000)
            num = 1000;
        i++;
    }
    TRY(tokenize(codes + i, n - i, body, sizeof body, &k));
    for (i = 0; i < k && i < INBUF_SIZE - 1; i++)   /* the body in the input */
        b->ram[INBUF + i] = body[i];                /* buffer, as basic.asm's */
    b->ram[INBUF + i] = EOL;                        /* (playback shows it) */
    if (num < 1 || num > 999 || k + 3 > INBUF_SIZE)
        return 1;
    len = k ? k + 3 : 0;
    at = PROG + b->plen;
    for (p = PROG; p < PROG + b->plen; p = e + 1) {
        int ln = line_at(b, p, &bd, &e);
        if (ln >= num) {
            at = p;
            old = ln == num ? e + 1 - at : 0;
            break;
        }
    }
    if (b->plen - old + len > AREA)
        return 4;
    end = PROG + b->plen;
    if (len > old) {                    /* make room, from the end */
        for (i = end - 1; i >= at + old; i--)
            b->ram[i + len - old] = b->ram[i];
    } else if (len < old) {             /* the bytes left past the end */
        for (i = at + old; i < end; i++)    /* stay, as the reference's */
            b->ram[i + len - old] = b->ram[i];
    }
    if (len) {
        b->ram[at] = (uint8_t)(0xE0 | num / 100);
        b->ram[at + 1] = (uint8_t)((num / 10 % 10) << 4 | num % 10);
        for (i = 0; i < k; i++)
            b->ram[at + 2 + i] = body[i];
        b->ram[at + 2 + k] = EOL;
    }
    b->plen = (uint16_t)(b->plen + len - old);
    b->entered_at = (uint16_t)at;
    b->entered_len = (uint8_t)len;
    return 0;
}

/* --------------------------------------------------------- RUN mode */

/* is_assignment: whether the line at p starts with a target and `=`. */
static bool is_assignment(const basic *b, int p)
{
    const uint8_t *r = b->ram;
    int q;
    if (!is_letter(r[p]))
        return false;
    q = p + 1 + (r[p + 1] == C_DOLLAR);
    if (r[p] == C_A && r[q] == C_LP) {
        int depth = 0;
        while (r[q] != EOL) {
            depth += (r[q] == C_LP) - (r[q] == C_RP);
            q++;
            if (depth == 0)
                break;
        }
    }
    return r[q] == C_EQ;
}

/* detokenize: the LIST form of a line's bytes into l. */
static void detokenize(const basic *b, int from, int to, line *l)
{
    int i;
    for (i = from; i < to; i++) {
        uint8_t c = b->ram[i];
        if (c == T_GE || c == T_LE || c == T_NE) {
            const char *nm = name_of(c);
            put(l, nm[0] == '>' ? C_GT : C_LT);
            put(l, nm[1] == '=' ? C_EQ : C_GT);
        } else if (c >= 0x80) {
            put_ascii(l, name_of(c), false);
            put(l, C_SPC);
        } else {
            put(l, c);
        }
    }
}

/* list_line: the LIST form of the line starting at lp, `10:` then the
   body (kind LIST); the hook's answer. */
static int list_line(basic *b, int lp)
{
    int bd, e, n = line_at(b, lp, &bd, &e);
    line l;
    b->lline = (uint16_t)lp;
    l.n = 0;
    put_int(&l, n);
    put(&l, C_COLON);
    detokenize(b, bd, e, &l);
    return emit_line(b, BASIC_LIST, &l);
}

static void show(basic *b, const val *v, int *err)
{
    line l;
    l.n = 0;
    if (v->str) {
        emit_string(b, v->s, v->len);
        return;
    }
    {
        char t[24];
        int n, i;
        if ((*err = num_display(t, &n, v->n)))
            return;
        for (i = n; i < COLS; i++)
            put(&l, C_SPC);
        for (i = 0; i < n; i++)
            put(&l, code_of(t[i], true));
        emit(b, BASIC_RESULT, &l);
    }
}

static int command(basic *b, const uint8_t *body, int k)
{
    uint8_t *r = b->ram;
    uint8_t c;
    int p = INBUF + 1, op, q, start;
    val v;
    TRY(to_buffer(b, body, k));
    c = r[INBUF];
    if (c == T_NEW) {
        basic_new(b);
    } else if (c == T_CLEAR) {
        clear(b);
    } else if (c == T_MEM) {
        line l;
        int steps = AREA - b->plen;
        l.n = 0;
        put_int(&l, steps);
        put_ascii(&l, "STEPS ", false);
        put_int(&l, steps / 8);
        put_ascii(&l, "MEMORIES", false);
        emit_line(b, BASIC_RESULT, &l);
    } else if (c == T_LIST) {
        int bd, e, s = -1, lp;
        if (r[p] != EOL) {
            TRY(expr(b, p, false, &v, &q));
            TRY(find(b, &v, &s));
        }
        for (lp = PROG; lp < PROG + b->plen; lp = e + 1) {
            line_at(b, lp, &bd, &e);
            if ((s < 0 || bd >= s) && list_line(b, lp) == BASIC_STOP)
                break;                  /* the hook stops the listing */
        }
    } else if (c == T_RUN || c == T_DEBUG) {
        /* RUN keeps the variables and USING (BC33), resets the stacks;
           DEBUG stops leaving the first line. */
        b->dbg = c == T_DEBUG;
        b->dbgl = 0;                    /* a new run: no line run yet */
        b->gosubs = b->fors = 0;
        if (r[p] != EOL) {
            TRY(expr(b, p, false, &v, &q));
            TRY(find(b, &v, &start));
        } else {
            start = b->plen ? PROG + 2 : -1;
        }
        if (start >= 0)
            return run_from(b, start);
    } else if (c == T_DEGREE || c == T_RADIAN || c == T_GRAD) {
        b->mode = c == T_DEGREE ? NUM_DEG : c == T_RADIAN ? NUM_RAD : NUM_GRAD;
    } else if (c == T_CONT) {
        /* on from a break (STOP, BREAK, a PRINT or INPUT broken), the
           stacks as they were; nothing to continue: nothing (p.72) */
        b->dbg = b->dbgnext;            /* ↓ asks for one more line */
        b->dbgnext = false;
        if (b->contok) {
            int at = b->contp;          /* after STOP or a PRINT: past */
            if (r[at] == C_COLON)       /* its : or to the next line */
                return run_from(b, at + 1);
            if (r[at] != EOL)
                return run_from(b, at);
            if (at + 1 >= PROG + b->plen)
                return BASIC_DONE;      /* that was the last line */
            return run_from(b, at + 3);
        }
    } else if ((op = tape_op(b, INBUF, &q)) != 0) {
        TRY(tape_(b, op, q, &start));
        if (op == BASIC_CHAIN && start >= 0)
            return run_from(b, start);
    } else {
        int err = 0;
        if (is_assignment(b, INBUF))
            TRY(assign(b, INBUF, &v, &q));
        else
            TRY(expr(b, INBUF, false, &v, &q));
        if (r[q] != EOL)
            return 1;
        show(b, &v, &err);
        return err;
    }
    return BASIC_DONE;
}

int basic_command(basic *b, const uint8_t *codes, int n)
{
    /* A line typed in RUN mode: its displays. An error shows, with no
       line number (a run's errors show their line). */
    uint8_t body[INBUF_SIZE * 2];
    int k, st;
    b->running = false;
    b->input_p = 0;
    b->bstat = 0;
    if (tokenize(codes, n, body, sizeof body, &k))
        k = sizeof body;                /* too long: error 1 below */
    if (!k)
        return BASIC_DONE;
    st = command(b, body, k);
    if (st > 0) {
        b->errp = b->ep;
        emit_error(b, st, 0);
        return BASIC_DONE;
    }
    return st;
}

/* ------------------------------------------------- for the machine layer */

int basic_tokenize(const uint8_t *s, int n, uint8_t *out, int max, int *outn)
{
    return tokenize(s, n, out, max, outn);
}

int basic_line_number(const basic *b, int lp)
{
    int bd, e;
    return line_at(b, lp, &bd, &e);
}

int basic_line_of(const basic *b, int at)
{
    return line_of(b, at);
}

int basic_next_line(const basic *b, int lp)
{
    return index_eol(b, lp + 2) + 1;
}

void basic_list_line(basic *b, int lp)
{
    list_line(b, lp);
}

void basic_show_error(basic *b, int code, int lineno)
{
    emit_error(b, code, lineno);
}

const char *basic_keyword(uint8_t token)
{
    return name_of(token);
}

/* ------------------------------------- for bindings that cannot see it */

uint8_t *basic_ram(basic *b) { return b->ram; }
int basic_get(const basic *b, int what)
{
    switch (what) {
    case 0: return b->mode;
    case 1: return b->plen;
    case 2: return b->out_of_time;
    }
    return 0;
}
void basic_set(basic *b, int what, int32_t v)
{
    switch (what) {
    case 0: b->mode = (uint8_t)v; break;
    case 1: b->budget = (uint32_t)v; break;
    }
}
void basic_hooks(basic *b, basic_out_fn *out, basic_tape_fn *tape,
                 basic_beep_fn *beep, void *ctx)
{
    b->out = out;
    b->tape = tape;
    b->beep = beep;
    b->ctx = ctx;
}
