/* The PC-1211's language: basic/reference.py in C (c/Design.md).
 *
 * The RAM image is the reference's byte for byte (basic/Language.md
 * section 1, math/Cells.md): the program from PROG, the flexible memories
 * down from TOP, W-Z, the GOSUB and FOR stacks, the input buffer, A-V.
 * Text comes in as the PC-1211's codes, as typed: keywords letter by
 * letter, the exponent marker, spaces (0x11). Displays go out through a
 * callback, as codes.
 *
 * A run goes statement by statement and returns when it ends or waits:
 * for a line typed at INPUT (basic_input goes on), or, for the tools,
 * when it has run its statements' budget.
 */
#ifndef PC1211_BASIC_H
#define PC1211_BASIC_H

#include <stdbool.h>
#include <stdint.h>
#include "number.h"

/* The memory map (basic/reference.py). */
#define BASIC_PROG 48
#define BASIC_TOP 1472
#define BASIC_WZ 1472
#define BASIC_STACKS 1504
#define BASIC_INBUF 1536
#define BASIC_INBUF_SIZE 80
#define BASIC_AV (BASIC_INBUF + BASIC_INBUF_SIZE)
#define BASIC_MEM_SIZE (BASIC_AV + 22 * 8)
#define BASIC_AREA (BASIC_TOP - BASIC_PROG)

/* What basic_command, basic_input and basic_enter return besides an
   error code (basic_enter) or nothing (0: the run is over). */
enum {
    BASIC_DONE = 0,
    BASIC_WAIT_INPUT = -1,          /* INPUT waits for a line */
    BASIC_NOT_YET = -2,             /* a statement of the machine layer */
};

/* The tape statements, as the reference numbers them. */
enum { BASIC_CSAVE = 1, BASIC_CLOAD, BASIC_CLOAD_V, BASIC_CHAIN,
       BASIC_PRINT_H, BASIC_INPUT_H };

/* A display: n codes (24 but for a long USING text). */
typedef void basic_out_fn(void *ctx, const uint8_t *codes, int n);
/* A tape statement for the machine layer: 0, or the error to show. */
typedef int basic_tape_fn(void *ctx, int op, const uint8_t name[7], int cell);

typedef struct basic {
    uint8_t ram[BASIC_MEM_SIZE];
    uint8_t mode;                   /* NUM_DEG, NUM_RAD, NUM_GRAD */
    uint16_t plen;                  /* program bytes from PROG */
    uint8_t mask[BASIC_INBUF_SIZE]; /* USING's mask, ASCII */
    int8_t masklen;                 /* -1: none */
    uint8_t gosubs, fors;           /* the stacks' depths */
    bool debug;                     /* DEBUG: stop leaving a line */
    uint32_t budget;                /* statements per run (0: no limit) */
    bool out_of_time;               /* the budget stopped the last run */
    /* the run */
    bool running;
    uint16_t run_p;                 /* the next statement */
    uint16_t input_p;               /* INPUT waits before its target here */
    int16_t last_line;              /* DEBUG: the line being run */
    uint32_t count;                 /* statements run */
    /* the host */
    basic_out_fn *out;
    basic_tape_fn *tape;            /* NULL: the tape is not written */
    void *ctx;
} basic;

void     basic_init(basic *b);      /* power on: all cleared, DEG */
void     basic_new(basic *b);
int      basic_enter(basic *b, const uint8_t *codes, int n);
int      basic_command(basic *b, const uint8_t *codes, int n);
int      basic_input(basic *b, const uint8_t *codes, int n);  /* n < 0: ENTER alone */
void     basic_load_program(basic *b, const uint8_t *body, uint16_t n);
unsigned basic_size(void);

#endif
