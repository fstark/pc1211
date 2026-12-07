/* The PC-1211's numbers: math/reference.py in C, result for result.
 *
 * A number is the reference's (neg, exp, man): man a 12-digit integer,
 * 10^11 <= man < 10^12, the value man x 10^(exp-11); zero is
 * {false, 0, 0}. In memory it is 8 bytes as math/Cells.md lays them out
 * (num_to_cell, num_from_cell). Rules: math/Numbers.md, math/Functions.md.
 *
 * Every operation that can fail returns the PC-1211's error code (1 for
 * most, 6 for USING's overflow) and leaves its result alone; 0 is no
 * error. C99, freestanding: no libc (c/Design.md section 1).
 */
#ifndef PC1211_NUMBER_H
#define PC1211_NUMBER_H

#include <stdbool.h>
#include <stdint.h>

typedef struct num {
    bool neg;
    int16_t exp;
    uint64_t man;
} num;

/* The angle mode, for the circular functions. */
enum { NUM_DEG, NUM_RAD, NUM_GRAD };

/* The functions, in the order of math/reference.py's FUNCS. */
enum {
    NUM_SIN, NUM_COS, NUM_TAN, NUM_ASN, NUM_ACS, NUM_ATN, NUM_LN, NUM_LOG,
    NUM_EXP, NUM_DEG_, NUM_DMS, NUM_INT, NUM_SGN, NUM_ABS, NUM_SQR,
    NUM_FUNCS
};

extern const num NUM_ZERO, NUM_ONE, NUM_PI;

num  num_neg(num x);
num  num_abs(num x);

/* A typed number, as ASCII ('E' the EXP key): Numbers.md section 3. */
int  num_literal(num *r, const char *text, int n);
int  num_from_int(num *r, int32_t k);

/* Rounded to 10 digits: what a memory holds and the display shows. */
int  num_round10(num *r, num x);

/* The display's text, ASCII ('E' the exponent): its length, at most 17.
   The 12 digits for messages (fmt12): at most 19. */
int  num_display(char *out, int *len, num x);
int  num_fmt12(char *out, num x);

int  num_add(num *r, num x, num y);
int  num_sub(num *r, num x, num y);
int  num_mul(num *r, num x, num y);
int  num_div(num *r, num x, num y);
int  num_compare(int *r, num x, num y);       /* -1, 0, 1 */
int  num_power(num *r, num x, num y);

/* Number to integer (an index, a line number, a count): rounded to 10
   digits, truncated; saturated at +-10000, past every use's limit. */
int  num_to_int(int32_t *r, num x);

/* A function of math/reference.py's FUNCS, in the angle mode. */
int  num_function(num *r, int fn, int mode, num x);

/* USING: the text of x under mask (ASCII '#', '.', '^'), its length; out
   holds NUM_USING_MAX characters (a mask is a string of a line, at most
   80 steps). */
#define NUM_USING_MAX 128
int  num_using(char *out, int *len, num x, const char *mask, int masklen);

/* A memory's 8 bytes (math/Cells.md), and back (a number cell only). */
void num_to_cell(uint8_t cell[8], num x);
num  num_from_cell(const uint8_t cell[8]);

/* The function engines, exposed for the tests (math/reference.py's
   names): windows are 14-digit integers. */
void     num_pseudo_divide(uint8_t qs[13], uint64_t r, int k0, bool logmode);
uint64_t num_engine(uint64_t r, int k0, bool logmode);
void     num_rotate(uint64_t *xw, uint64_t *yw, uint64_t r, int k0);

#endif
