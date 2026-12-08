/* The PC-1211's language: basic/reference.py in C (c/Design.md).
 *
 * The RAM image is the reference's byte for byte (basic/Language.md
 * section 1, math/Cells.md): the program from PROG, the flexible memories
 * down from TOP, W-Z, the GOSUB and FOR stacks, the input buffer, A-V.
 * Text comes in as the PC-1211's codes, as typed: keywords letter by
 * letter, the exponent marker, spaces (0x11). Displays go out through a
 * callback, as codes, with their kind.
 *
 * A run goes statement by statement and returns when it ends or waits:
 * for a line typed at INPUT (basic_input goes on), for the machine after
 * a PRINT or a PAUSE (basic_resume), or, for the tools, when it has run
 * its statements' budget (the tools' limit; the machine's slices count
 * work units, below). With hooks that never wait nor break, it is the
 * reference exactly; the machine layer (machine.c) uses them as the 8085
 * version's machine layer uses basic.asm's (pc1211-portal's
 * basic/basic.asm: CONT, DEBUG, breaks, what ↑ shows, AREAD).
 */
#ifndef PC1211_BASIC_H
#define PC1211_BASIC_H

#include <stdbool.h>
#include <stdint.h>
#include "number.h"

/* The memory map (basic/reference.py). */
#define BASIC_RESERVE 0
#define BASIC_PROG 48
#define BASIC_TOP 1472
#define BASIC_WZ 1472
#define BASIC_STACKS 1504
#define BASIC_INBUF 1536
#define BASIC_INBUF_SIZE 80
#define BASIC_AV (BASIC_INBUF + BASIC_INBUF_SIZE)
#define BASIC_MEM_SIZE (BASIC_AV + 22 * 8)
#define BASIC_AREA (BASIC_TOP - BASIC_PROG)

/* What basic_command, basic_input and basic_resume return (basic_enter:
   0, an error code or BASIC_NOT_YET). */
enum {
    BASIC_DONE = 0,                 /* the run is over */
    BASIC_WAIT_INPUT = -1,          /* INPUT waits for a line */
    BASIC_NOT_YET = -2,             /* a statement of the machine layer */
    BASIC_WAIT_SHOW = -3,           /* a PRINT or PAUSE shown: basic_resume */
    BASIC_SLICE = -5,               /* the slice spent: basic_continue */
};

/* A slice's work units: milliseconds of the PC-1211's time, from the
   timing readings (machine/Oracle_Machine.md, UB07 and UB09; c/Design.md
   section 6). A choice: it imitates the speed, not the machine. */
enum {
    BASIC_COST_STATEMENT = 70,      /* any statement but these (UB09 a) */
    BASIC_COST_NEXT = 240,          /* NEXT (UB07) */
    BASIC_COST_IF = 110,            /* IF, its THEN's jump included (f) */
    BASIC_COST_PRINT = 250,         /* PRINT, PAUSE: the display; PAUSE's
                                       0.85 s is the machine's (g) */
    BASIC_COST_OPERAND = 10,        /* a number, variable, π, string (b) */
    BASIC_COST_OPERATOR = 20,       /* + - * / comparisons, negation (b) */
    BASIC_COST_TRIG = 590,          /* SIN COS TAN ASN ACS ATN (c) */
    BASIC_COST_LOG = 110,           /* LOG LN EXP (d) */
    BASIC_COST_SQR = 90,            /* √ (e) */
    BASIC_COST_POWER = 240,         /* ^: LN, EXP and a product */
};

/* The kinds of display (basic.asm's DISP). */
enum { BASIC_RESULT, BASIC_PRINT, BASIC_PAUSE, BASIC_LIST, BASIC_BREAK,
       BASIC_ERROR };

/* What the display hook answers: go on; for PRINT and PAUSE, wait (the
   run returns BASIC_WAIT_SHOW) or break; for LIST, stop listing. */
enum { BASIC_GO = 0, BASIC_WAIT = 1, BASIC_STOP = 2 };

/* The tape statements, as the reference numbers them. */
enum { BASIC_CSAVE = 1, BASIC_CLOAD, BASIC_CLOAD_V, BASIC_CHAIN,
       BASIC_PRINT_H, BASIC_INPUT_H };

/* A display: n codes (24 but for a long USING text), of a kind. */
typedef int basic_out_fn(void *ctx, int kind, const uint8_t *codes, int n);
/* A tape statement for the machine layer: 0, or the error to show. */
typedef int basic_tape_fn(void *ctx, int op, const uint8_t name[7], int cell);
/* BEEP n. */
typedef void basic_beep_fn(void *ctx, int32_t n);

typedef struct basic {
    uint8_t ram[BASIC_MEM_SIZE];
    uint8_t mode;                   /* NUM_DEG, NUM_RAD, NUM_GRAD */
    uint16_t plen;                  /* program bytes from PROG */
    uint8_t mask[BASIC_INBUF_SIZE]; /* USING's mask, ASCII */
    int8_t masklen;                 /* -1: none */
    uint8_t gosubs, fors;           /* the stacks' depths */
    uint32_t budget;                /* statements per run (0: no limit) */
    bool out_of_time;               /* the budget stopped the last run */
    /* the run */
    bool running;
    uint16_t run_p;                 /* the next statement */
    uint16_t here;                  /* the statement running */
    uint16_t input_p;               /* INPUT waits before its target here */
    uint16_t show_p;                /* after the PRINT or PAUSE shown */
    uint32_t count;                 /* statements run */
    bool sliced;                    /* runs go in slices of `slice` */
    uint32_t slice;                 /* units left in this one */
    uint32_t cost;                  /* the statement running: its units */
    uint32_t debt;                  /* units a slice overran: the next
                                       slices pay them first */
    /* what the machine layer reads (basic.asm's names) */
    uint8_t bstat;                  /* 2: the last run was broken */
    bool brk;                       /* ON pressed: the run breaks */
    uint16_t contp;                 /* where CONT goes on */
    bool contok;                    /* CONT can go on */
    uint16_t viewp;                 /* what ↑ shows after a break */
    uint16_t lastp;                 /* after the statement last run */
    uint16_t ep;                    /* the evaluator's pointer */
    uint16_t errp;                  /* where the last error was met */
    uint16_t lline;                 /* the line LIST showed last */
    bool dbg, dbgnext;              /* DEBUG: stop leaving a line */
    int16_t dbgl;                   /* DEBUG: the line being run */
    bool ardok;                     /* AREAD takes ardtxt */
    uint8_t ardtxt[BASIC_INBUF_SIZE];
    uint8_t ardlen;
    uint16_t entered_at;            /* basic_enter: where the line went */
    uint8_t entered_len;            /* its length, 0: deleted */
    uint16_t prompt_p;              /* INPUT waiting: its message */
    uint8_t prompt_len;
    uint8_t prompt_sep;             /* the code after it (, or ;), or 0 */
    /* the host */
    basic_out_fn *out;
    basic_tape_fn *tape;            /* NULL: the tape is not written */
    basic_beep_fn *beep;            /* NULL: BEEP only evaluates */
    void *ctx;
} basic;

void     basic_init(basic *b);      /* power on: all cleared, DEG */
void     basic_new(basic *b);
int      basic_enter(basic *b, const uint8_t *codes, int n);
int      basic_command(basic *b, const uint8_t *codes, int n);
int      basic_input(basic *b, const uint8_t *codes, int n);  /* n < 0: ENTER alone */
int      basic_input_break(basic *b);   /* ON at INPUT: CONT asks again */
int      basic_continue(basic *b);      /* after BASIC_SLICE */
int      basic_resume(basic *b, int how);   /* after BASIC_WAIT_SHOW: BASIC_GO,
                                       BASIC_STOP (break), or a label */
void     basic_load_program(basic *b, const uint8_t *body, uint16_t n);
unsigned basic_size(void);

/* For the machine layer. */
int      basic_tokenize(const uint8_t *s, int n, uint8_t *out, int max, int *outn);
int      basic_line_number(const basic *b, int line);    /* at its start */
int      basic_line_of(const basic *b, int at);           /* 0: none */
int      basic_next_line(const basic *b, int line);
void     basic_list_line(basic *b, int line);             /* kind LIST */
void     basic_show_error(basic *b, int code, int lineno);
const char *basic_keyword(uint8_t token);                 /* its name */

/* For bindings that cannot see the struct: the RAM; mode (0), PLEN (1),
   out_of_time (2); set the mode (0), the budget (1); the hooks. */
uint8_t *basic_ram(basic *b);
int      basic_get(const basic *b, int what);
void     basic_set(basic *b, int what, int32_t v);
void     basic_hooks(basic *b, basic_out_fn *out, basic_tape_fn *tape,
                     basic_beep_fn *beep, void *ctx);

#endif
