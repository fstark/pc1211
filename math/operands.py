"""Operands for testing a number implementation against math/reference.py:
special values, random numbers biased towards what arithmetic gets
wrong, pairs for add and multiply, numbers around the display's and
INT's boundaries, function arguments, typed literals, USING masks and
the function engines' inputs. Shared by every implementation's number
test (c/Design.md section 7): pc1211-portal's math/test_core.py for the
8085, math/test_numbers.py for C.

Numbers are the reference's (neg, exp, man) tuples.
"""
import importlib.util
import os
import random

# math/reference.py by its file: basic/ has a reference.py too
_spec = importlib.util.spec_from_file_location(
    'math_reference', os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   'reference.py'))
ref = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ref)


def specials():
    """Values the corpus shows to matter: zero, ones, the 12-digit results
    of 1/3*3 and 2/3*3, the extremes, and 10-digit memory values."""
    one, two, three = ref.ONE, ref.from_int(2), ref.from_int(3)
    third = ref.div(one, three)
    vals = [
        ref.ZERO, one, two, ref.from_int(10), ref.from_int(9),
        third, ref.mul(third, three),                         # 0.999999999999
        ref.mul(ref.div(two, three), three),                  # 1.99999999999
        ref.literal("0.5"), ref.literal("1E-99"), ref.literal("1.5E-99"),
        ref.literal("1E99"), (False, 99, 999999999999),       # largest 12-digit
        ref.literal("9999999999"), ref.literal("1E11"), ref.literal("1E12"),
        ref.literal("0.0000000001"), ref.PI,
    ]
    return vals + [ref.neg(v) for v in vals if v[2]]


def random_number(rnd):
    """A random number, biased towards the cases arithmetic gets wrong:
    runs of 9s and 0s, short mantissas, exponents near 0 and near +-99."""
    kind = rnd.random()
    if kind < 0.05:
        return ref.ZERO
    if kind < 0.25:
        digits = "".join(rnd.choice("09") for _ in range(12))
    elif kind < 0.45:
        digits = "%010d00" % rnd.randrange(10 ** 10)          # a memory value
    elif kind < 0.55:
        digits = str(rnd.randrange(1, 10)) + "0" * 11
    else:
        digits = "%012d" % rnd.randrange(10 ** 12)
    digits = digits.lstrip("0")
    if not digits:
        digits = "1"
    m = int(digits.ljust(12, "0"))
    r = rnd.random()
    if r < 0.4:
        e = rnd.randint(-3, 3)
    elif r < 0.55:
        e = rnd.choice([-99, -98, 98, 99])
    else:
        e = rnd.randint(-99, 99)
    return (rnd.random() < 0.5, e, m)


def operands(n, seed=1211):
    rnd = random.Random(seed)
    return specials() + [random_number(rnd) for _ in range(n)]


NINES = [(n, e, 999999999950 + k) for n in (False, True)
         for e in (-99, -1, 0, 98, 99) for k in (-1, 0, 49)]


def add_pairs(n, seed=85):
    """Operand pairs for add and subtract: every special against every
    special, random pairs, and pairs built for the hard cases: each
    exponent gap from -13 to 13 with Y ending in any digit or in 8 or 9
    (the add bug, Numbers.md section 5: either operand the smaller one,
    exponents of the same sign or not, the smaller one vanishing or not),
    cancellation, overflow and underflow."""
    rnd = random.Random(seed)
    sp = specials()
    pairs = [(x, y) for x in sp for y in sp]
    for _ in range(n):
        pairs.append((random_number(rnd), random_number(rnd)))
    for _ in range(n):
        x = random_number(rnd)
        if not x[2]:
            continue
        d = rnd.randint(-13, 13)
        ye = max(-99, min(99, x[1] - d))
        m = rnd.randrange(10 ** 11, 10 ** 12)
        if rnd.random() < 0.5:
            m = m // 10 * 10 + rnd.choice((8, 9))
        pairs.append((x, (rnd.random() < 0.5, ye, m)))
    for _ in range(n // 4):
        # The bug's boundary: eX in 0..3, eY in -4..-1.
        x = (rnd.random() < 0.5, rnd.randint(0, 3), rnd.randrange(10 ** 11, 10 ** 12))
        m = rnd.randrange(10 ** 10, 10 ** 11) * 10 + rnd.choice((7, 8, 9))
        pairs.append((x, (rnd.random() < 0.5, rnd.randint(-4, -1), m)))
    for _ in range(n // 4):
        # Cancellation: Y within a few units of X, either sign.
        x = random_number(rnd)
        if not x[2]:
            continue
        m = min(10 ** 12 - 1, max(10 ** 11, x[2] + rnd.randint(-3, 3)))
        pairs.append((x, (not x[0] if rnd.random() < 0.7 else x[0], x[1], m)))
    big = (False, 99, 999999999999)
    tiny = (False, -99, 100000000001)
    pairs += [(big, big), (big, ref.ONE), (ref.neg(big), ref.neg(big)),
              (tiny, ref.neg((False, -99, 100000000000))),
              ((False, -98, 100000000000), (True, -99, 999999999999))]
    return pairs


def muldiv_pairs(n, seed=48):
    """Operand pairs for multiply and divide: specials against specials,
    random pairs, mantissas near 1 and near 10 (the 23/24-digit product
    and the dropped first quotient digit), exponents at the extremes."""
    rnd = random.Random(seed)
    sp = specials()
    pairs = [(x, y) for x in sp for y in sp]
    for _ in range(n):
        pairs.append((random_number(rnd), random_number(rnd)))
    for _ in range(n // 2):
        def edge():
            m = rnd.choice([10 ** 11 + rnd.randrange(1000), 10 ** 12 - 1 - rnd.randrange(1000),
                            rnd.randrange(10 ** 11, 10 ** 12)])
            e = rnd.choice([rnd.randint(-99, 99), rnd.randint(-99, -45), rnd.randint(45, 99)])
            return (rnd.random() < 0.5, e, m)
        pairs.append((edge(), edge()))
    # sqrt(10) neighbourhood: products just under and over 10.
    r10 = 316227766016
    for k in range(-3, 4):
        pairs.append(((False, 0, r10 + k), (False, 0, r10)))
        pairs.append(((False, 0, r10 + k), (True, 0, r10 - k)))
    one, two, three = ref.ONE, ref.from_int(2), ref.from_int(3)
    pairs += [(two, three), (ref.from_int(5), ref.from_int(9)),     # MA48, MA49
              (ref.div(two, three), three),                          # MA50
              (ref.literal("1E-99"), ref.from_int(10)),              # MA30
              (ref.literal("1E99"), ref.literal("9.999999999")),     # MA27
              (ref.literal("1E50"), ref.literal("1E49")),            # MA32
              (one, ref.ZERO), (ref.ZERO, ref.ZERO)]
    return pairs


def display_numbers(n, seed=7):
    """Numbers around every boundary of the display rule: each exponent
    from -12 to 11 with 1 to 10 significant digits, digits that round
    up across 10 digits (into floating format, MA53, MA54), halves."""
    rnd = random.Random(seed)
    xs = specials() + operands(n, seed)
    for e in range(-12, 12):
        for d in range(1, 11):
            digits = str(rnd.randint(1, 9)) + "".join(rnd.choice("0123456789") for _ in range(d - 2))
            if d > 1:
                digits += str(rnd.randint(1, 9))
            xs.append((rnd.random() < 0.5, e, int(digits.ljust(12, "0"))))
        for tail in (0, 49, 50, 99):
            xs.append((False, e, 999999999900 + tail))
            xs.append((True, e, 100000000000 + tail))
    xs += [(False, 99, 999999999950), (True, 99, 999999999949), ref.literal("1E-99")]
    return xs


def int_numbers(n, seed=11):
    """Numbers for INT, SGN and to-integer: every exponent from -2 to 12,
    fractions that are 0, small, or all nines, both signs."""
    rnd = random.Random(seed)
    xs = specials() + operands(n, seed)
    for e in range(-2, 13):
        for _ in range(40):
            keep = min(12, max(1, e + 1))
            head = str(rnd.randint(1, 9)) + "".join(rnd.choice("09") if rnd.random() < 0.5
                                                    else rnd.choice("0123456789")
                                                    for _ in range(keep - 1))
            tail = rnd.choice(["", "0" * 11, "9" * 11, "0" * 10 + "1", "5",
                               "".join(rnd.choice("0123456789") for _ in range(11))])
            digits = (head + tail)[:12].ljust(12, "0")
            xs.append((rnd.random() < 0.5, e, int(digits)))
        xs.append((True, e, 999999999999))
        xs.append((False, e, 999999999950))
    return xs


def engine_inputs(n, seed):
    """(r, k0) pairs: the mantissas the functions hand the loops (12
    digits), smaller remainders, and every k0 from 0 to 20 plus a few far
    levels where every step has shifted out."""
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        r = rnd.choice([rnd.randrange(10 ** 11, 10 ** 12), rnd.randrange(10 ** 12),
                        rnd.randrange(10 ** 6)])
        k0 = rnd.choice(list(range(21)) + [30, 50, 98])
        out.append((r, k0))
    return out


def function_inputs(seed, n, lo=-99, hi=99):
    """Numbers with exponents in lo..hi, mantissas random, near 1 and near
    10, both signs, plus zero."""
    rnd = random.Random(seed)
    xs = [ref.ZERO]
    for _ in range(n):
        m = rnd.choice([rnd.randrange(10 ** 11, 10 ** 12), 10 ** 11 + rnd.randrange(10 ** rnd.randint(0, 6)),
                        10 ** 12 - 1 - rnd.randrange(10 ** rnd.randint(0, 6))])
        xs.append((rnd.random() < 0.5, rnd.randint(lo, hi), m))
    return xs


def literal_texts(n, seed):
    """Typed numbers: integers, fractions, leading and trailing zeros,
    more than 10 digits, exponents of 1 to 4 digits with and without a
    sign, the manual's examples."""
    rnd = random.Random(seed)
    digits = lambda k: "".join(rnd.choice("0123456789") for _ in range(k))
    out = ["0", "0.", ".5", "5.", "0.000", "0E5", "3E123", "4E-3210", "0.00001234567E24",
           "1234567890.5", "1.23456789012", "12345678901", "9.999999999E99", "1E100",
           "10E99", "1E-99", "0.1E-99", "99999999999E-110", "000123", "1E+5",
           "1..2", "1.2.3", "1E", "1E-", "..5", "1..2E1", "0..0001"]  # MA116-MA119
    for _ in range(n):
        ip = rnd.choice(["", "0", digits(rnd.randint(1, 3)), digits(rnd.randint(4, 14)), "000" + digits(2)])
        fp = rnd.choice([None, "", digits(rnd.randint(1, 4)), "0000" + digits(rnd.randint(1, 8)),
                         digits(rnd.randint(9, 15))])
        txt = ip + ("." + fp if fp is not None else "")
        if not any(ch.isdigit() for ch in txt):
            txt += "7"
        if rnd.random() < 0.5:
            txt += "E" + rnd.choice(["", "-", "+"]) + digits(rnd.randint(1, 4))
        out.append(txt)
    return out


def mask_text(ip, nd, point, flt):
    return "#" * ip + ("." if point else "") + "#" * nd + ("^" if flt else "")


def using_masks():
    """USING masks: every fixed one up to 12 places before and after the
    point, with and without it; floating ones up to 3 before."""
    masks = []
    for ip in range(0, 13):
        for nd in range(0, 13):
            masks.append(mask_text(ip, nd, nd > 0, False))
            if nd == 0:
                masks.append(mask_text(ip, 0, True, False))
    for ip in range(0, 4):
        for nd in range(0, 13):
            masks.append(mask_text(ip, nd, True, True))
        masks.append(mask_text(ip, 0, False, True))
    return masks
