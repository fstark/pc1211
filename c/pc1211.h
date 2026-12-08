/* The PC-1211, in C: the machine (c/Design.md section 4).
 *
 *     pc1211 m;                        anywhere: static, on a stack...
 *     pc1211_power_on(&m, &host);
 *     pc1211_key(&m, now_ms, code, true);         a key down (and up)
 *     st = pc1211_run(&m, now_ms, budget, &wake); a slice of work:
 *                                      budget in ms of the PC-1211's time
 *
 * The machine layer of machine/Machine.md over basic.c and number.c: keys,
 * modes, the line editor, displays, running and stopping programs,
 * RESERVE, the tape on the host's files. It is the 8085 version's
 * machine.asm (pc1211-portal) as a state machine: where the 8085 waits
 * in a loop (for a key, for time, for a key to be let go), this returns,
 * and the next call goes on.
 */
#ifndef PC1211_H
#define PC1211_H

#include <stddef.h>
#include <stdbool.h>
#include <stdint.h>
#include "basic.h"

/* The keys' codes (Machine.md section 2): the characters' own codes,
   and these. */
enum {
    PC1211_ENTER = 0xF0, PC1211_CL, PC1211_MODE, PC1211_SHIFT, PC1211_UP,
    PC1211_DOWN, PC1211_LEFT, PC1211_RIGHT, PC1211_ON, PC1211_OFF,
};

/* What the host's file routines answer (Machine.md section 1). */
enum { PC1211_OK = 0, PC1211_NO_FILE = 1, PC1211_FAILED = 2,
       PC1211_NO_FILES = 0xFF };

typedef struct pc1211_host {        /* machine/Machine.md section 1 */
    void *ctx;
    /* the display: 24 cells (codes), the annunciators (bits: SHFT DEG
       RAD GRAD DEF RUN PRO RESERVE), the cursor's column (-1: none) and
       kind (0 underscore, 1 block, 2 insertion frame); the host blinks */
    void (*show)(void *ctx, const uint8_t cells[24], uint8_t annunciators,
                 int cursor_column, int cursor_kind);
    void (*beep)(void *ctx);        /* starts a beep, returns at once */
    /* the files, by header (a kind, then 7 name codes) */
    int (*load)(void *ctx, const uint8_t header[8], uint8_t *to,
                uint16_t size, uint16_t *length);
    int (*save)(void *ctx, const uint8_t header[8], const uint8_t *from,
                uint16_t length);
    int (*remove)(void *ctx, const uint8_t header[8]);
} pc1211_host;

/* What pc1211_run answers. */
enum {
    PC1211_WAIT_KEY = 0,            /* nothing to do before a key (or a
                                       key let go) */
    PC1211_WAIT_TIME = 1,           /* nothing before *wake (or a key) */
    PC1211_BUSY = 2,                /* the budget spent: call again */
};

#define PC1211_EDMAX 78             /* steps a line takes (section 5) */

typedef struct pc1211 {
    basic b;                        /* the language, the RAM image */
    const pc1211_host *host;
    uint32_t now;
    /* keys: those pressed and not yet taken, the one held */
    uint8_t keyq[16];
    uint8_t nkeys;
    uint8_t held_code;
    bool held;
    uint32_t held_since;
    /* where the machine waits (machine.asm's loops) */
    uint8_t state;
    uint8_t view_back;              /* after ↑ is let go: the prompt or PRINT */
    uint32_t t0;                    /* PAUSE, key repeat */
    uint16_t delay;
    uint8_t rkey;                   /* the key that may repeat */
    /* machine.asm's MRAM */
    uint8_t mmode, shiftf, dstate, edlen, edcur, ghost;
    int8_t mcure;
    uint8_t mcurk, shown, playok, prefl, inwait, psepm, lngap, nocur;
    uint8_t resk;
    uint8_t rpfx[2];
    const uint8_t *prefp;
    uint16_t pline, scrl, promptp, curc, totc;
    uint8_t promptl;
    uint8_t text[PC1211_EDMAX + 4]; /* the line being edited, 0-ended */
    uint8_t exbuf[640];             /* it expanded */
    uint8_t rcells[24], mcells[24], mdisp[24], dbuf[24];
    /* the tape */
    uint8_t fhdr[8];
    uint8_t tbuf[2048];             /* a file loaded before it is copied */
} pc1211;

void     pc1211_power_on(pc1211 *m, const pc1211_host *host);
void     pc1211_key(pc1211 *m, uint32_t now_ms, uint8_t code, bool down);
int      pc1211_run(pc1211 *m, uint32_t now_ms, uint32_t budget,
                    uint32_t *wake_ms);
size_t   pc1211_size(void);
uint8_t *pc1211_ram(pc1211 *m);    /* the RAM image, the reference's layout */
int      pc1211_state(const pc1211 *m); /* where it waits, for the tests */

#endif
