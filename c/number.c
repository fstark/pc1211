/* The PC-1211's numbers: math/reference.py in C (number.h). Each function
 * keeps the reference's name and steps; the comments say where C has to
 * compute differently, which is where Python leaned on integers wider
 * than 64 bits (c/Design.md section 2). */
#include "number.h"

#define TEN11 100000000000ULL
#define TEN12 1000000000000ULL
#define TEN14 100000000000000ULL

static const uint64_t P10[20] = {
    1ULL, 10ULL, 100ULL, 1000ULL, 10000ULL, 100000ULL, 1000000ULL,
    10000000ULL, 100000000ULL, 1000000000ULL, 10000000000ULL,
    100000000000ULL, 1000000000000ULL, 10000000000000ULL,
    100000000000000ULL, 1000000000000000ULL, 10000000000000000ULL,
    100000000000000000ULL, 1000000000000000000ULL,
    10000000000000000000ULL,
};

const num NUM_ZERO = {false, 0, 0};
const num NUM_ONE = {false, 0, TEN11};
const num NUM_PI = {false, 0, 314159265359ULL};              /* MD01 */

static const num LOG10E = {false, -1, 434294481903ULL};       /* $FC60 */
static const num R2D = {false, 1, 572957795131ULL};           /* 180/pi */
static const num GRAD_K = {false, -1, 900000000000ULL};       /* 0.9 */
static const num NINETY = {false, 1, 900000000000ULL};
static const num ONE80 = {false, 2, 180000000000ULL};
static const num HUNDRED = {false, 2, TEN11};
static const num SIXTY = {false, 1, 600000000000ULL};

/* AUX_CONST $FBE9: log10(1+10^-k)*10^k for k = 0..11, log10 e, then
   atan(10^-k) in degrees *10^(k-1) for k = 0..5, then 180/pi. */
static const uint64_t TABLE[20] = {
    301029995664ULL, 413926851582ULL, 432137378264ULL, 434077479319ULL,
    434272768627ULL, 434292310445ULL, 434294264756ULL, 434294460189ULL,
    434294479732ULL, 434294481686ULL, 434294481882ULL, 434294481901ULL,
    434294481903ULL,
    450000000000ULL, 571059313750ULL, 572938697683ULL, 572957604145ULL,
    572957793221ULL, 572957795111ULL, 572957795131ULL,
};

static num mk(bool n, int e, uint64_t m)
{
    num x;
    x.neg = n;
    x.exp = (int16_t)e;
    x.man = m;
    return x;
}

static bool same(num x, num y)
{
    return x.neg == y.neg && x.exp == y.exp && x.man == y.man;
}

num num_neg(num x)
{
    return x.man ? mk(!x.neg, x.exp, x.man) : NUM_ZERO;
}

num num_abs(num x)
{
    return mk(false, x.exp, x.man);
}

/* ------------------------------------------------------------ number basics */

/* Window w to a number: shift right while above 12 digits (truncating),
   left while the leading digit is 0. Exponent >= 100 is error 1, <= -100
   gives 0 (Numbers.md section 6). */
static int normalize(num *r, bool n, int e, uint64_t w)
{
    if (w == 0) {
        *r = NUM_ZERO;
        return 0;
    }
    while (w >= TEN12) {
        w /= 10;
        e++;
    }
    while (w < TEN11) {
        w *= 10;
        e--;
    }
    if (e >= 100)
        return 1;
    *r = e <= -100 ? NUM_ZERO : mk(n, e, w);
    return 0;
}

/* Shift a window right k digits, truncating. */
static uint64_t shr(uint64_t w, int k)
{
    return k < 14 ? w / P10[k] : 0;
}

/* Shift a window left one digit; the top digit of the 14 is lost. */
static uint64_t shl(uint64_t w)
{
    return (w * 10) % TEN14;
}

/* (a - b) mod 10^14, a and b windows: Python's %, never negative. */
static uint64_t wsub(uint64_t a, uint64_t b)
{
    return a >= b ? a - b : a + TEN14 - b;
}

int num_literal(num *r, const char *t, int n)
{
    /* Numbers.md section 3: 10 significant digits kept, the weight of the
       whole input retained; of the exponent the last 2 digits; a point
       after the first ignored; EXP with no digits the exponent 0;
       anything else error 1. */
    int i = 0, nfp = 0, nkept = 0, ndigits = 0, ex = 0;
    bool point = false, started = false, exneg = false;
    uint64_t kept = 0;
    for (; i < n && t[i] != 'E'; i++) {
        char c = t[i];
        if (c == '.') {
            point = true;
            continue;
        }
        if (c < '0' || c > '9')
            return 1;
        if (point)
            nfp++;
        if (!started && c == '0')
            continue;                   /* a leading zero */
        started = true;
        ndigits++;
        if (nkept < 10) {
            kept = kept * 10 + (uint64_t)(c - '0');
            nkept++;
        }
    }
    if (i < n) {                        /* E, a sign, digits */
        i++;
        if (i < n && (t[i] == '-' || t[i] == '+'))
            exneg = t[i++] == '-';
        for (; i < n; i++) {
            if (t[i] < '0' || t[i] > '9')
                return 1;
            ex = (ex % 10) * 10 + (t[i] - '0');     /* the last 2 digits */
        }
        if (exneg)
            ex = -ex;
    }
    if (!ndigits) {
        *r = NUM_ZERO;
        return 0;
    }
    return normalize(r, false, ex - nfp + ndigits - nkept + 11, kept);
}

int num_from_int(num *r, int32_t k)
{
    if (!k) {
        *r = NUM_ZERO;
        return 0;
    }
    return normalize(r, k < 0, 11, (uint64_t)(k < 0 ? -(int64_t)k : k));
}

int num_round10(num *r, num x)
{
    uint64_t m;
    int e = x.exp;
    if (x.man == 0) {
        *r = NUM_ZERO;
        return 0;
    }
    m = (x.man + 50) / 100;
    if (m >= 10000000000ULL) {
        m /= 10;
        e++;
    }
    if (e >= 100)
        return 1;
    *r = mk(x.neg, e, m * 100);
    return 0;
}

/* Decimal digits of v, at least width, into out: their count. */
static int digits(char *out, uint64_t v, int width)
{
    char tmp[20];
    int n = 0, i;
    do {
        tmp[n++] = (char)('0' + v % 10);
        v /= 10;
    } while (v);
    while (n < width)
        tmp[n++] = '0';
    for (i = 0; i < n; i++)
        out[i] = tmp[n - 1 - i];
    return n;
}

static int exponent(char *out, int e)
{
    out[0] = e < 0 ? '-' : ' ';
    if (e < 0)
        e = -e;
    out[1] = (char)('0' + e / 10);
    out[2] = (char)('0' + e % 10);
    return 3;
}

int num_display(char *out, int *len, num x)
{
    /* 10 digits rounded; fixed notation when the digits fit in 10 places,
       else mantissa and a two-digit exponent (section 7). */
    char d[12];
    int nd, k = 0, i, e, err;
    num v;
    if ((err = num_round10(&v, x)))
        return err;
    if (v.man == 0) {
        out[0] = '0';
        out[1] = '.';
        *len = 2;
        return 0;
    }
    e = v.exp;
    nd = digits(d, v.man / 100, 0);
    while (nd > 1 && d[nd - 1] == '0')
        nd--;                                       /* rstrip('0') */
    if (v.neg)
        out[k++] = '-';
    if (e >= 0 && e <= 9) {
        for (i = 0; i <= e; i++)
            out[k++] = i < nd ? d[i] : '0';
        out[k++] = '.';
        for (i = e + 1; i < nd; i++)
            out[k++] = d[i];
    } else if (e < 0 && nd - e <= 10) {
        out[k++] = '0';
        out[k++] = '.';
        for (i = 0; i < -e - 1; i++)
            out[k++] = '0';
        for (i = 0; i < nd; i++)
            out[k++] = d[i];
    } else {
        out[k++] = d[0];
        out[k++] = '.';
        for (i = 1; i < nd; i++)
            out[k++] = d[i];
        out[k++] = 'E';
        k += exponent(out + k, e);
    }
    *len = k;
    return 0;
}

int num_fmt12(char *out, num x)
{
    char d[12];
    int k = 0, i, e = x.exp;
    if (x.man == 0) {
        out[0] = '0';
        return 1;
    }
    digits(d, x.man, 12);
    if (x.neg)
        out[k++] = '-';
    out[k++] = d[0];
    out[k++] = '.';
    for (i = 1; i < 12; i++)
        out[k++] = d[i];
    out[k++] = 'E';
    out[k++] = e < 0 ? '-' : '+';
    if (e < 0)
        e = -e;
    if (e >= 100)
        out[k++] = (char)('0' + e / 100);
    out[k++] = (char)('0' + e / 10 % 10);
    out[k++] = (char)('0' + e % 10);
    return k;
}

/* ----------------------------------------------------------- arithmetic */

int num_add(num *r, num x, num y)
{
    /* Numbers.md section 5, with the PC-1211's alignment rule: see
       math/reference.py's add. */
    uint64_t xm = x.man, ym = y.man;
    int d, e;
    if (xm == 0) {
        *r = y;
        return 0;
    }
    if (ym == 0) {
        *r = x;
        return 0;
    }
    d = x.exp - y.exp;
    if (d) {
        bool x_smaller = d < 0;
        bool zone = x_smaller != ((x.exp < 0) != (y.exp < 0));
        bool too_far = zone && ((ym % 10 >= 8) != x_smaller);
        if (x_smaller)
            xm = shr(xm, -d);
        else
            ym = shr(ym, d);
        if (too_far) {
            xm -= xm % 10;
            ym -= ym % 10;
        }
    }
    e = x.exp > y.exp ? x.exp : y.exp;
    if (x.neg == y.neg)
        return normalize(r, x.neg, e, xm + ym);
    if (xm >= ym)
        return normalize(r, x.neg, e, xm - ym);
    return normalize(r, y.neg, e, ym - xm);
}

int num_sub(num *r, num x, num y)
{
    return num_add(r, x, num_neg(y));
}

int num_mul(num *r, num x, num y)
{
    /* The exact product truncated to 12 digits. It has 22 or 23 digits:
       C forms it as hi x 10^12 + lo from 6-digit halves, where Python
       multiplies whole. */
    uint64_t a1, a0, b1, b0, mid, lo, hi;
    int e;
    if (x.man == 0 || y.man == 0) {
        *r = NUM_ZERO;
        return 0;
    }
    a1 = x.man / 1000000;
    a0 = x.man % 1000000;
    b1 = y.man / 1000000;
    b0 = y.man % 1000000;
    mid = a1 * b0 + a0 * b1;
    lo = a0 * b0 + (mid % 1000000) * 1000000;
    hi = a1 * b1 + mid / 1000000 + lo / TEN12;
    lo %= TEN12;
    e = x.exp + y.exp;
    if (hi >= TEN11) {                  /* p >= 10^23: p / 10^12 */
        e++;
        return normalize(r, x.neg != y.neg, e, hi);
    }
    return normalize(r, x.neg != y.neg, e, hi * 10 + lo / TEN11);
}

int num_div(num *r, num x, num y)
{
    /* The exact quotient truncated to 12 digits: x * 10^12 // y, which C
       does as long division, a digit at a time. Divide by 0 is error 1. */
    uint64_t rem, q;
    int i;
    if (y.man == 0)
        return 1;
    if (x.man == 0) {
        *r = NUM_ZERO;
        return 0;
    }
    q = x.man / y.man;
    rem = x.man % y.man;
    for (i = 0; i < 12; i++) {
        rem *= 10;
        q = q * 10 + rem / y.man;
        rem %= y.man;
    }
    return normalize(r, x.neg != y.neg, x.exp - y.exp - 1, q);
}

static int recip(num *r, num x)
{
    return num_div(r, NUM_ONE, x);
}

int num_compare(int *r, num x, num y)
{
    /* -1, 0 or 1 on all 12 digits (ME04): by subtracting. */
    num d;
    int err;
    if (same(x, y)) {
        *r = 0;
        return 0;
    }
    if ((err = num_sub(&d, x, y)))
        return err;
    *r = d.neg ? -1 : 1;
    return 0;
}

int num_to_int(int32_t *r, num x)
{
    /* Rounded to 10 digits, then truncated (ME05, ME06). Python makes an
       integer of any size; C stops at 10000, which no use reaches. */
    num v;
    int err;
    uint64_t k;
    if ((err = num_round10(&v, x)))
        return err;
    if (v.man == 0 || v.exp < 0) {
        *r = 0;
        return 0;
    }
    k = v.exp <= 4 ? v.man / P10[11 - v.exp] : 10000;
    if (k > 10000)
        k = 10000;
    *r = v.neg ? -(int32_t)k : (int32_t)k;
    return 0;
}

/* ------------------------------------------------- the function engines */

static int table_index(int k, bool logmode)
{
    if (logmode)
        return k < 12 ? k : 12;
    return k + 13 < 19 ? k + 13 : 19;
}

/* The pseudo-multiplication update is skipped from k = 13 (log tables)
   or k = 7 (atan tables): $F28F..$F29E. */
static bool mult_limit(int k, bool logmode)
{
    return k < (logmode ? 13 : 7);
}

void num_pseudo_divide(uint8_t qs[13], uint64_t r, int k0, bool logmode)
{
    /* $F233..$F282: 13 steps, count subtractions of table[k] from the
       remainder, remainder x10; the final remainder is discarded. */
    int j;
    for (j = 0; j < 13; j++) {
        uint64_t t = TABLE[table_index(k0 + j, logmode)];
        uint8_t q = 0;
        while (r >= t) {
            r -= t;
            q++;
        }
        qs[j] = q;
        if (j < 12)
            r = shl(r);
    }
}

static int ten_power(num *r, num x)
{
    /* $F1D4: see math/reference.py's ten_power. */
    bool n = x.neg;
    int e = x.man ? x.exp : 0, k0, j, i, err;
    uint64_t m = x.man, w, ipart, rem, p;
    uint8_t qs[13];
    num res;
    if (e == 0) {
        w = shl(m);
        k0 = 0;
    } else if (e < 0) {
        w = m;
        k0 = -e - 1;
    } else if (e == 1) {
        w = (m * 100) % TEN14;
        k0 = 0;
    } else {
        if (n) {
            *r = NUM_ZERO;
            return 0;
        }
        return 1;
    }
    ipart = w / TEN12;
    rem = w % TEN12;
    num_pseudo_divide(qs, rem, k0, true);
    p = TEN12;
    for (j = 12; j >= 0; j--) {
        int k = k0 + j;
        for (i = 0; i < qs[j]; i++)
            if (mult_limit(k, true))
                p = (p + shr(p, k)) % TEN14;
    }
    if ((err = normalize(&res, false, (int)ipart, shr(p, 1))))
        return err;
    if (n)
        return recip(r, res);
    *r = res;
    return 0;
}

static int exp_(num *r, num x)
{
    /* $F1CB: 10^(x * 0.434294481903), the product truncated (MC45). */
    num p;
    int err;
    if ((err = num_mul(&p, x, LOG10E)))
        return err;
    return ten_power(r, p);
}

uint64_t num_engine(uint64_t r, int k0, bool logmode)
{
    /* $F2EC..$F382: see math/reference.py's engine. */
    uint64_t p = TEN11, s = 0;
    uint8_t qs[13];
    int j;
    for (j = 0; j < 13; j++) {
        int k = k0 + j;
        uint8_t q = 0;
        while (r >= p) {
            uint64_t z = logmode ? p : r;
            r -= p;
            q++;
            if (mult_limit(k, logmode))
                p = (p + shr(z, logmode ? k : 2 * k)) % TEN14;
        }
        qs[j] = q;
        if (j < 12)
            r = shl(r);
    }
    for (j = 12; j >= 0; j--) {
        s = (s + qs[j] * TABLE[table_index(k0 + j, logmode)]) % TEN14;
        if (j > 0)
            s = shr(s, 1);
    }
    return s;
}

static int log_(num *r, num x, bool natural)
{
    /* $F165 LOG, $F161 LN: see math/reference.py's log_. */
    num v = x, mm1, l10m, ei, res;
    bool inv;
    int k0, err;
    if (x.man == 0 || x.neg)
        return 1;
    inv = x.exp < 0;
    if (inv && (err = recip(&v, x)))
        return err;
    if ((err = normalize(&mm1, false, 0, v.man - TEN11)))
        return err;
    k0 = mm1.man ? -mm1.exp : 0;
    if ((err = normalize(&l10m, false, -k0 - 1, num_engine(mm1.man, k0, true))))
        return err;
    if ((err = num_from_int(&ei, v.exp)) || (err = num_add(&res, ei, l10m)))
        return err;
    if (inv)
        res = num_neg(res);
    if (natural)
        return num_div(r, res, LOG10E);
    *r = res;
    return 0;
}

int num_power(num *r, num x, num y)
{
    /* $F89C: 10^(y * LOG x). A zero base gives 0 whatever the exponent
       (MB03, MB04, MB16), a negative base is error 1 (MB01, MB02). */
    num l, p;
    int err;
    if (x.man == 0) {
        *r = NUM_ZERO;
        return 0;
    }
    if (x.neg)
        return 1;
    if (y.man == 0) {
        *r = NUM_ONE;
        return 0;
    }
    if ((err = log_(&l, x, false)) || (err = num_mul(&p, l, y)))
        return err;
    return ten_power(r, p);
}

static int sqr(num *r, num x)
{
    /* $F0E9: digit-by-digit subtraction of odd numbers, 12 root digits,
       the exact root truncated. Negative is error 1 (MD12). */
    uint64_t rem, odd = TEN11, z = 0;
    int e = x.exp, p;
    if (x.neg)
        return 1;
    if (x.man == 0) {
        *r = NUM_ZERO;
        return 0;
    }
    rem = (e & 1) ? shl(x.man) : x.man;
    e = e >= 0 ? e / 2 : -((1 - e) / 2);    /* Python's e >> 1: floor */
    for (p = 11; p >= 0; p--) {
        uint64_t d = 0;
        while (rem >= odd) {
            rem -= odd;
            odd += 2 * P10[p];
            d++;
        }
        z += d * P10[p];
        if (p == 0)
            break;
        odd = odd - P10[p] + P10[p - 1];
        rem = shl(rem);
    }
    return normalize(r, false, e, z);
}

/* ----------------------------------------------------- circular functions */

void num_rotate(uint64_t *xr, uint64_t *yr, uint64_t r, int k0)
{
    /* $F233 with the atan tables, then the rotation: see
       math/reference.py's rotate. */
    uint8_t qs[13];
    uint64_t xw = TEN12, yw = 0;
    int j, i;
    num_pseudo_divide(qs, r, k0, false);
    for (j = 12; j >= 0; j--) {
        int k = k0 + j;
        for (i = 0; i < qs[j]; i++) {
            uint64_t z = yw;
            yw = (yw + xw) % TEN14;
            if (mult_limit(k, false))
                xw = wsub(xw, shr(z, 2 * k));
        }
        if (j > 0)
            yw = shr(yw, 1);
    }
    *xr = xw;
    *yr = yw;
}

enum { F_SIN, F_COS, F_TAN };

static int trig(num *r, num x, int fn)
{
    /* $F3A2 SIN, $F391 COS, $F39E TAN, on an angle in degrees: see
       math/reference.py's trig. */
    bool n = fn == F_COS ? false : x.neg, flip;
    int e = x.exp, oct_ = fn == F_COS ? 1 : 0, te, err;
    uint64_t m = x.man, xw, yw;
    num th, t, a, b, c, res;
    if (m != 0 && e >= 0) {
        uint64_t ax = m, ay = 360 * TEN11;
        int q = 0;
        if (e >= 10)
            return 1;
        for (;;) {
            while (ax >= ay)
                ax -= ay;
            e--;
            if (e < 0)
                break;
            ax *= 10;
        }
        while (ax >= 90 * TEN11) {
            ax -= 90 * TEN11;
            q++;
        }
        q = (q + oct_) & 0xFF;
        oct_ = q | ((q << 4) & 0xFF);
        if (ax >= 45 * TEN11) {
            ax = 90 * TEN11 - ax;
            oct_ = (oct_ + 1) & 0xFF;
        }
        if ((err = normalize(&th, false, 0, ax)))
            return err;
    } else {
        th = m ? mk(false, e, m) : NUM_ZERO;
    }
    te = th.man ? th.exp : 0;
    num_rotate(&xw, &yw, th.man, 1 - te);
    if ((err = normalize(&a, false, te - 1, yw)) ||
        (err = normalize(&b, false, 0, xw)) || (err = num_div(&t, a, b)))
        return err;
    t = t.man ? mk(n, t.exp, t.man) : NUM_ZERO;
    if (fn == F_TAN) {
        if ((oct_ & 1) && (err = recip(&t, t)))
            return err;
        flip = (oct_ & 0x10) != 0;
    } else {
        if ((err = num_mul(&a, t, t)) || (err = num_add(&b, a, NUM_ONE)) ||
            (err = sqr(&c, b)))
            return err;
        if ((err = num_div(&res, (oct_ & 1) ? NUM_ONE : num_abs(t), c)))
            return err;
        t = res.man ? mk(t.neg, res.exp, res.man) : NUM_ZERO;
        flip = (oct_ & 0x20) != 0;
    }
    *r = flip ? num_neg(t) : t;
    return 0;
}

static int atan_engine(num *r, num t)
{
    /* $F2EC with the arctangent tables, on t = (+, e, m) with e < 0. */
    return normalize(r, false, t.exp + 1, num_engine(t.man, -t.exp, false));
}

enum { F_ASN, F_ACS, F_ATN };

static int arc(num *r, num x, int fn)
{
    /* $F49A ASN, $F492 ACS, $F496 ATN, in degrees: see math/reference.py's
       arc. */
    num ax = num_abs(x), t, res, c, a, b, inv;
    bool has_t = true;
    int cmp, err;
    if (fn == F_ATN) {
        t = ax;
    } else {
        num nu, de;
        if ((err = num_compare(&cmp, ax, NUM_ONE)))
            return err;
        if (cmp > 0)
            return 1;
        if ((err = num_mul(&a, ax, ax)) || (err = num_sub(&b, NUM_ONE, a)) ||
            (err = sqr(&c, b)))
            return err;
        nu = fn == F_ACS ? c : ax;
        de = fn == F_ACS ? ax : c;
        if (de.man) {
            if ((err = num_div(&t, nu, de)))
                return err;
        } else {
            has_t = false;
        }
    }
    if (!has_t) {
        res = NINETY;
    } else if (t.man == 0) {
        res = NUM_ZERO;
    } else if (t.exp >= 0) {
        if ((err = recip(&inv, t)) || (err = atan_engine(&a, inv)) ||
            (err = num_sub(&res, NINETY, a)))
            return err;
    } else if ((err = atan_engine(&res, t))) {
        return err;
    }
    if (x.neg) {
        res = num_neg(res);
        if (fn == F_ACS && (err = num_add(&res, ONE80, res)))
            return err;
    }
    *r = res;
    return 0;
}

/* -------------------------------------------------- INT, SGN, DEG and DMS */

static int int_(num *r, num x)
{
    /* The largest integer <= x, on all 12 digits (MD14, MD15). */
    uint64_t unit, q;
    if (x.man == 0 || x.exp >= 11) {
        *r = x;
        return 0;
    }
    if (x.exp < 0) {
        *r = x.neg ? num_neg(NUM_ONE) : NUM_ZERO;
        return 0;
    }
    unit = P10[11 - x.exp];
    q = x.man - x.man % unit;
    if (x.neg && q != x.man)
        q += unit;
    return normalize(r, x.neg, x.exp, q);
}

static num sgn(num x)
{
    return x.man == 0 ? NUM_ZERO : (x.neg ? num_neg(NUM_ONE) : NUM_ONE);
}

/* DEG and DMS: the same steps, the two constants exchanged. */
static int sexagesimal(num *r, num x, num first, num second)
{
    num a = num_abs(x), d, f, mm, ss, t, u, v, w;
    int err;
    if ((err = int_(&d, a)) || (err = num_sub(&t, a, d)) ||
        (err = num_mul(&f, t, first)) || (err = int_(&mm, f)) ||
        (err = num_sub(&t, f, mm)) || (err = num_mul(&ss, t, first)) ||
        (err = num_div(&u, ss, second)) || (err = num_add(&v, mm, u)) ||
        (err = num_div(&w, v, second)) || (err = num_add(&t, w, d)))
        return err;
    *r = x.neg ? num_neg(t) : t;
    return 0;
}

int num_function(num *r, int fn, int mode, num x)
{
    num a;
    int err;
    switch (fn) {
    case NUM_SIN: case NUM_COS: case NUM_TAN:
        /* RAD multiplies by 180/pi, GRAD by 0.9 ($F85A) */
        if (mode != NUM_DEG &&
            (err = num_mul(&x, x, mode == NUM_RAD ? R2D : GRAD_K)))
            return err;
        return trig(r, x, fn == NUM_SIN ? F_SIN : fn == NUM_COS ? F_COS : F_TAN);
    case NUM_ASN: case NUM_ACS: case NUM_ATN:
        if ((err = arc(&a, x, fn == NUM_ASN ? F_ASN : fn == NUM_ACS ? F_ACS : F_ATN)))
            return err;
        if (mode == NUM_DEG) {
            *r = a;
            return 0;
        }
        return num_div(r, a, mode == NUM_RAD ? R2D : GRAD_K);
    case NUM_LN: return log_(r, x, true);
    case NUM_LOG: return log_(r, x, false);
    case NUM_EXP: return exp_(r, x);
    case NUM_DEG_: return sexagesimal(r, x, HUNDRED, SIXTY);   /* deg_ */
    case NUM_DMS: return sexagesimal(r, x, SIXTY, HUNDRED);    /* dms_ */
    case NUM_INT: return int_(r, x);
    case NUM_SGN: *r = sgn(x); return 0;
    case NUM_ABS: *r = num_abs(x); return 0;
    case NUM_SQR: return sqr(r, x);
    }
    return 1;
}

/* ------------------------------------------------------------------ USING */

int num_using(char *out, int *len, num x, const char *mask, int masklen)
{
    /* math/reference.py's using. The fixed format's digits: Python forms
       m * 10^nd and shifts it by 11 - e, past 64 bits; C writes m's
       digits and zeros, or m shifted once, which is the same text. */
    num v;
    int err, k = 0, i, nip = 0, nfp = 0, nd, t, ns;
    bool point = false, floating, kzero = true;
    int end = masklen;
    char s[NUM_USING_MAX], d[12];
    if ((err = num_round10(&v, x)))
        return err;
    while (end > 0 && mask[end - 1] == '^')
        end--;                          /* mask.rstrip('^') */
    floating = end < masklen;
    for (i = 0; i < end; i++) {
        if (mask[i] == '.' && !point)
            point = true;
        else if (point)
            nfp++;
        else
            nip++;
    }
    nd = nfp < 9 ? nfp : 9;             /* at most 9 decimals (ME10) */
    if (floating) {
        int e = v.man ? v.exp : 0;
        digits(d, v.man, 12);
        if (v.neg)
            out[k++] = '-';
        out[k++] = d[0];
        if (point)
            out[k++] = '.';
        for (i = 1; i < 1 + nd; i++)
            out[k++] = d[i];
        out[k++] = 'E';
        k += exponent(out + k, e);
        *len = k;
        return 0;
    }
    /* the digits of k = m * 10^nd // 10^(11 - e): t = nd - 11 + e */
    t = nd - 11 + v.exp;
    if (v.man == 0) {
        ns = 0;
    } else if (t >= 0) {
        if (12 + t - nd > nip - 1)
            return 6;                   /* more whole digits than the mask */
        ns = digits(s, v.man, 0);
        for (i = 0; i < t; i++)
            s[ns++] = '0';
    } else {
        uint64_t q = -t < 20 ? v.man / P10[-t] : 0;
        ns = q ? digits(s, q, 0) : 0;
    }
    if (ns == 0)
        s[ns++] = '0';
    {                                   /* rjust(nd + 1, '0') */
        int pad = nd + 1 - ns;
        if (pad > 0) {
            for (i = ns - 1; i >= 0; i--)
                s[i + pad] = s[i];
            for (i = 0; i < pad; i++)
                s[i] = '0';
            ns += pad;
        }
    }
    if (ns - nd > nip - 1)
        return 6;
    for (i = 0; i < ns; i++)
        if (s[i] != '0')
            kzero = false;
    /* the sign when k is not 0; right-justified to the mask */
    for (i = (v.neg && !kzero) + ns + point; i < masklen; i++)
        out[k++] = ' ';
    if (v.neg && !kzero)
        out[k++] = '-';
    for (i = 0; i < ns - nd; i++)
        out[k++] = s[i];
    if (point)
        out[k++] = '.';
    for (i = ns - nd; i < ns; i++)
        out[k++] = s[i];
    *len = k;
    return 0;
}

/* ---------------------------------------------------------------- cells */

void num_to_cell(uint8_t cell[8], num x)
{
    char d[12];
    int i;
    if (x.man == 0) {
        for (i = 0; i < 8; i++)
            cell[i] = 0;
        return;
    }
    cell[0] = x.neg ? 0x80 : 0;
    cell[1] = (uint8_t)(x.exp + 128);
    digits(d, x.man, 12);
    for (i = 0; i < 6; i++)
        cell[2 + i] = (uint8_t)((d[2 * i] - '0') << 4 | (d[2 * i + 1] - '0'));
}

num num_from_cell(const uint8_t cell[8])
{
    uint64_t m = 0;
    int i;
    for (i = 0; i < 6; i++)
        m = m * 100 + (uint64_t)((cell[2 + i] >> 4) * 10 + (cell[2 + i] & 15));
    if (m == 0)
        return NUM_ZERO;
    return mk(cell[0] & 0x80, cell[1] - 128, m);
}
