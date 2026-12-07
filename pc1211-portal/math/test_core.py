#!/usr/bin/env python3
"""The 8085 numeric core (core.asm) against pc1211's reference
(math/reference.py).

    python3 pc1211-portal/math/test_core.py           all tests
    python3 pc1211-portal/math/test_core.py -v        with names

The core is assembled with asl and run in portal's 8085 emulator
(emu/). Each routine is called on many operands, special and random,
and its result compared with reference.py bit for bit in the layout of
math/Core.md.
"""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import paths                                # noqa: E402
paths.use(paths.PC1211_MATH, paths.EMU)

import reference as ref                     # noqa: E402
from asm import assemble                     # noqa: E402
from cpu import CPU, F_CY, F_S, F_Z                    # noqa: E402

EXP_BIAS = 128
SIGN_NEG = 0x80
STACK = 0xF000
# Operands end exactly on a page boundary, to catch a routine that steps
# a pointer across one (math/Core.md, Placement).
X_PAGE_END, Y_PAGE_END = 0x8300, 0x8100


# ------------------------------------------------------------ the formats

class Val:
    """A value, 8 bytes (math/Core.md): type and sign, exponent, 12 digits."""
    size = 8

    @staticmethod
    def encode(x):
        n, e, m = x
        if m == 0:
            return bytes(8)
        return bytes([SIGN_NEG if n else 0, e + EXP_BIAS]) + bytes.fromhex("%012d" % m)

    @staticmethod
    def decode(b):
        """8 bytes -> reference number; ValueError if not a canonical number."""
        b = bytes(b)
        if b[0] & ~SIGN_NEG & 0xFF:
            raise ValueError("type bits set in %s" % b.hex())
        digits = b[2:].hex()
        if not digits.isdigit():
            raise ValueError("bad BCD in %s" % b.hex())
        m = int(digits)
        if m == 0:
            if b[0] or b[1]:
                raise ValueError("non-canonical zero %s" % b.hex())
            return ref.ZERO
        if m < ref.TEN11:
            raise ValueError("not normalised: %s" % b.hex())
        e = b[1] - EXP_BIAS
        if not -99 <= e <= 99:
            raise ValueError("exponent out of range: %s" % b.hex())
        return (bool(b[0]), e, m)


def show(x):
    return ref.fmt12(x) if isinstance(x, tuple) else str(x)


# ------------------------------------------------------------ operands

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


# ------------------------------------------------------------ the core

class Core:
    """The assembled core in an emulated 8085."""
    _image = None

    def __init__(self):
        if Core._image is None:
            Core._image = assemble(os.path.join(HERE, "test_main.asm"))
        self.img = Core._image
        self.cpu = CPU()
        self.img.load_into(self.cpu)

    def call(self, name, x, y=None, **regs):
        """Run routine name with HL -> x and DE -> y. Returns (result,
        T-states, Y bytes after the call): result is the number at HL, or
        ref.Err when the routine sets CY, with the bytes at HL in x_after."""
        cpu = self.cpu
        xa, ya = X_PAGE_END - 8, Y_PAGE_END - 8
        cpu.load(xa, Val.encode(x))
        if y is not None:
            cpu.load(ya, Val.encode(y))
        cpu.hl, cpu.de, cpu.sp = xa, ya, STACK
        for k, v in regs.items():
            setattr(cpu, k, v)
        t = cpu.call(self.img.sym[name.upper()], max_cycles=10 ** 8)
        y_after = cpu.read(ya, 8) if y is not None else None
        if cpu.flag(F_CY):
            err = ref.Err(cpu.a)
            err.x_after = cpu.read(xa, 8)
            return err, t, y_after
        return Val.decode(cpu.read(xa, 8)), t, y_after


def expected(fn, *args):
    try:
        return fn(*args)
    except ref.Err as e:
        return e


def same(a, b):
    if isinstance(a, ref.Err) or isinstance(b, ref.Err):
        return isinstance(a, ref.Err) and isinstance(b, ref.Err) and a.code == b.code
    return a == b


class CoreTest(unittest.TestCase):
    core = None

    @classmethod
    def setUpClass(cls):
        cls.core = Core()

    def check(self, name, fn, cases, binary=False, keep_on_error=False, **regs):
        """Compare routine name with reference fn on every case: a case is
        x, or (x, y) when binary. With keep_on_error, X must be unchanged
        when the routine fails. Fails with the first mismatches; returns
        the slowest call (T-states, operands)."""
        bad, slowest = [], (0, None)
        for case in cases:
            args = case if binary else (case,)
            want = expected(fn, *args)
            try:
                got, t, y_after = self.core.call(name, *args, **regs)
            except ValueError as e:
                bad.append("%s: %s" % (", ".join(map(show, args)), e))
                continue
            if binary and y_after != Val.encode(args[1]):
                bad.append("%s: Y changed" % ", ".join(map(show, args)))
            elif (keep_on_error and isinstance(got, ref.Err)
                  and got.x_after != Val.encode(args[0])):
                bad.append("%s: X changed on error" % ", ".join(map(show, args)))
            elif not same(got, want):
                bad.append("%s: got %s, want %s" % (", ".join(map(show, args)),
                                                     show(got), show(want)))
            slowest = max(slowest, (t, args), key=lambda s: s[0])
        if bad:
            self.fail("%s: %d of %d wrong\n  %s" % (name, len(bad), len(cases),
                                                    "\n  ".join(bad[:10])))
        return slowest


# ------------------------------------------------------------ tests

class Layout(unittest.TestCase):
    def test_round_trip(self):
        for x in operands(5000):
            self.assertEqual(Val.decode(Val.encode(x)), x)

    def test_examples(self):
        self.assertEqual(Val.encode(ref.ZERO).hex(), "0000000000000000")
        self.assertEqual(Val.encode(ref.ONE).hex(), "0080100000000000")
        self.assertEqual(Val.encode(ref.neg(ref.literal("1.5E-99"))).hex(),
                         "801d150000000000")

    def test_rejects(self):
        for bad in ("0080000000000000",     # zero with an exponent
                    "8000000000000000",     # signed zero
                    "00800a0000000000",     # bad BCD
                    "0080010000000000",     # not normalised
                    "0180100000000000",     # not a number
                    "00e4100000000000"):    # exponent 100
            with self.assertRaises(ValueError, msg=bad):
                Val.decode(bytes.fromhex(bad))


# Values whose rounding carries through all 10 digits, at exponent 99
# (error 1) and below.
NINES = [(n, e, 999999999950 + k) for n in (False, True)
         for e in (-99, -1, 0, 98, 99) for k in (-1, 0, 49)]


class Simple(CoreTest):
    def test_fmov(self):
        self.check("FMOV", lambda x, y: y,
                   list(zip(operands(500), operands(500, seed=7))), binary=True)

    def test_fneg(self):
        self.check("FNEG", ref.neg, operands(2000))

    def test_fabs(self):
        self.check("FABS", ref.absv, operands(2000))

    def test_fround(self):
        self.check("FROUND", ref.round10, operands(2000) + NINES, keep_on_error=True)

    def test_fst(self):
        # On error the memory keeps its old value (MA99).
        five = ref.from_int(5)
        self.check("FST", lambda x, y: ref.round10(y),
                   [(five, y) for y in operands(2000) + NINES],
                   binary=True, keep_on_error=True)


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


class AddSub(CoreTest):
    def test_fadd(self):
        t, args = self.check("FADD", ref.add, add_pairs(4000), binary=True)
        print("\n  FADD slowest: %d T-states (%s)" % (t, ", ".join(map(show, args))))

    def test_fsub(self):
        t, args = self.check("FSUB", ref.sub, add_pairs(4000, seed=86), binary=True)
        print("\n  FSUB slowest: %d T-states (%s)" % (t, ", ".join(map(show, args))))

    def test_add_bug_cases(self):
        # The corpus readings that pin the add bug, as reference.add sees them.
        third3 = ref.mul(ref.div(ref.ONE, ref.from_int(3)), ref.from_int(3))
        lit = ref.literal
        x4 = ref.add(ref.ONE, lit("4E-10"))                          # 1.0000000004
        cases = [(ref.ONE, ref.neg(third3)),                         # MA46
                 (ref.from_int(90), ref.neg(lit("0.00256234515718"))),
                 (ref.neg(x4), lit("30")),                           # MA101
                 (x4, lit("30")),                                    # MA103
                 (ref.neg(x4), ref.div(lit("700"), lit("9"))),       # MA107
                 (ref.neg(x4), ref.div(lit("800"), lit("9"))),       # MA106
                 (ref.div(lit("100"), lit("9")), ref.neg(third3)),   # MA111
                 (ref.ONE, lit("1E11")),                             # MA110
                 (lit("1E-20"), ref.div(lit("2"), lit("3")))]        # MA115
        self.check("FADD", ref.add, cases, binary=True)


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


class MulDiv(CoreTest):
    def test_fmul(self):
        t, args = self.check("FMUL", ref.mul, muldiv_pairs(4000), binary=True)
        print("\n  FMUL slowest: %d T-states (%s)" % (t, ", ".join(map(show, args))))

    def test_fdiv(self):
        t, args = self.check("FDIV", ref.div, muldiv_pairs(4000, seed=49), binary=True)
        print("\n  FDIV slowest: %d T-states (%s)" % (t, ", ".join(map(show, args))))


TEXT_ADDR = 0x8400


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


class Display(CoreTest):
    def test_fdisp(self):
        cpu, bad = self.core.cpu, []
        slowest = 0
        for x in display_numbers(3000):
            want = expected(ref.display, x)
            cpu.load(Y_PAGE_END - 8, Val.encode(x))
            cpu.load(TEXT_ADDR, b"\xAA" * 20)
            cpu.hl, cpu.de, cpu.sp = TEXT_ADDR, Y_PAGE_END - 8, STACK
            t = cpu.call(self.core.img.sym["FDISP"], max_cycles=10 ** 7)
            slowest = max(slowest, t)
            if cpu.flag(F_CY):
                got = ref.Err(cpu.a)
            else:
                raw = cpu.read(TEXT_ADDR, 20)
                got = raw[:raw.index(0)].decode("ascii") if 0 in raw else raw
                if cpu.b != len(got):
                    bad.append("%s: length %d for %r" % (show(x), cpu.b, got))
            if cpu.read(Y_PAGE_END - 8, 8) != Val.encode(x):
                bad.append("%s: number changed" % show(x))
            if not same(got, want):
                bad.append("%s: got %r, want %r" % (show(x), got, want))
        if bad:
            self.fail("FDISP: %d wrong\n  %s" % (len(bad), "\n  ".join(bad[:10])))
        print("\n  FDISP slowest: %d T-states" % slowest)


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


def to_int_clamped(x):
    k = ref.to_int(x)
    return max(-10000, min(10000, k))


class CompareInt(CoreTest):
    def test_fcmp(self):
        cpu, bad = self.core.cpu, []
        pairs = add_pairs(3000, seed=90) + [(x, x) for x in specials()]
        for x, y in pairs:
            want = expected(ref.compare, x, y)
            cpu.load(X_PAGE_END - 8, Val.encode(x))
            cpu.load(Y_PAGE_END - 8, Val.encode(y))
            cpu.hl, cpu.de, cpu.sp = X_PAGE_END - 8, Y_PAGE_END - 8, STACK
            cpu.call(self.core.img.sym["FCMP"], max_cycles=10 ** 7)
            if cpu.flag(F_CY):
                got = ref.Err(cpu.a)
            else:
                got = {0: 0, 1: 1, 0xFF: -1}.get(cpu.a, "A=%02X" % cpu.a)
                flags_ok = (cpu.flag(F_Z) == (got == 0)) and (cpu.flag(F_S) == (got == -1))
                if not flags_ok:
                    bad.append("%s, %s: flags %02X for %s" % (show(x), show(y), cpu.f, got))
            if (cpu.read(X_PAGE_END - 8, 8) != Val.encode(x)
                    or cpu.read(Y_PAGE_END - 8, 8) != Val.encode(y)):
                bad.append("%s, %s: an operand changed" % (show(x), show(y)))
            if not same(got, want):
                bad.append("%s, %s: got %s, want %s" % (show(x), show(y), got, want))
        if bad:
            self.fail("FCMP: %d wrong\n  %s" % (len(bad), "\n  ".join(bad[:10])))

    def test_fint(self):
        self.check("FINT", ref.int_, int_numbers(1000))

    def test_fsgn(self):
        self.check("FSGN", ref.sgn, int_numbers(300))

    def test_ftoi(self):
        cpu, bad = self.core.cpu, []
        for x in int_numbers(1000) + [ref.literal("2.9"), ref.literal("1.5")]:
            want = expected(to_int_clamped, x)
            cpu.load(Y_PAGE_END - 8, Val.encode(x))
            cpu.de, cpu.sp = Y_PAGE_END - 8, STACK
            cpu.call(self.core.img.sym["FTOI"], max_cycles=10 ** 7)
            if cpu.flag(F_CY):
                got = ref.Err(cpu.a)
            else:
                got = cpu.hl - 0x10000 if cpu.hl & 0x8000 else cpu.hl
            if not same(got, want):
                bad.append("%s: got %s, want %s" % (show(x), got, want))
        if bad:
            self.fail("FTOI: %d wrong\n  %s" % (len(bad), "\n  ".join(bad[:10])))


class Aliasing(CoreTest):
    """X op X with HL = DE: the four operations read both operands before
    writing X (math/Core.md, calling convention)."""

    def test_same_address(self):
        cpu, bad = self.core.cpu, []
        a = X_PAGE_END - 8
        for x in operands(300, seed=5):
            for name, fn in (("FADD", ref.add), ("FSUB", ref.sub),
                             ("FMUL", ref.mul), ("FDIV", ref.div)):
                want = expected(fn, x, x)
                cpu.load(a, Val.encode(x))
                cpu.hl = cpu.de = a
                cpu.sp = STACK
                cpu.call(self.core.img.sym[name], max_cycles=10 ** 7)
                got = ref.Err(cpu.a) if cpu.flag(F_CY) else Val.decode(cpu.read(a, 8))
                if not same(got, want):
                    bad.append("%s %s: got %s, want %s" % (name, show(x), show(got), show(want)))
        if bad:
            self.fail("%d wrong\n  %s" % (len(bad), "\n  ".join(bad[:10])))


def wenc(w):
    """A window (an int below 10^14) as 7 bytes."""
    return bytes.fromhex("%014d" % w)


def wdec(b):
    return int(bytes(b).hex())


W_A, W_B = 0x8300 - 7, 0x8100 - 7          # windows end on a page boundary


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


class Placement(CoreTest):
    def test_rom_constants_within_a_page(self):
        """Values are read with INR E / INR L: a constant crossing a page
        boundary would be read wrapped (math/Core.md, Placement)."""
        sym = self.core.img.sym
        for name, size in (("ONE", 8), ("LOG10E", 8), ("NINETY", 8), ("ONE80", 8),
                           ("R2D", 8), ("GRADK", 8), ("AY360", 8), ("A90", 7), ("A45", 7),
                           ("PI", 8), ("HUNDRED", 8), ("SIXTY", 8),
                           ("TABLE", 140)):
            a = sym[name]
            self.assertEqual(a >> 8, (a + size - 1) >> 8, "%s at %04X crosses a page" % (name, a))


class Toolkit(CoreTest):
    def go(self, name, wa=None, wb=None, **regs):
        cpu = self.core.cpu
        if wa is not None:
            cpu.load(W_A, wenc(wa))
        if wb is not None:
            cpu.load(W_B, wenc(wb))
        cpu.hl, cpu.de, cpu.sp = W_A, W_B, STACK
        for k, v in regs.items():
            setattr(cpu, k, v)
        return cpu.call(self.core.img.sym[name], max_cycles=10 ** 8)

    def test_wcmp_bcd_subn(self):
        rnd = random.Random(31)
        cpu, bad = self.core.cpu, []
        for _ in range(3000):
            a = rnd.randrange(10 ** 14)
            b = rnd.choice([rnd.randrange(10 ** 14), a, a + rnd.randint(-5, 5)]) % 10 ** 14
            self.go("WCMP", a, b)
            if cpu.flag(F_CY) != (a < b) or cpu.flag(F_Z) != (a == b):
                bad.append("wcmp %d %d: flags %02X" % (a, b, cpu.f))
            self.go("BCD_SUBN", a, b, c=7)
            got = wdec(cpu.read(W_A, 7))
            if got != (a - b) % 10 ** 14 or cpu.flag(F_CY) != (a >= b):
                bad.append("sub %d %d: got %d, CY %d" % (a, b, got, cpu.flag(F_CY)))
        if bad:
            self.fail("%d wrong\n  %s" % (len(bad), "\n  ".join(bad[:10])))

    def test_pdiv(self):
        cpu, bad = self.core.cpu, []
        qbuf = self.core.img.sym["QBUF"]
        for logmode in (True, False):
            for r, k0 in engine_inputs(600, seed=41 + logmode):
                want = ref.pseudo_divide(r, k0, logmode)
                self.go("PDIV", r, a=k0, b=0 if logmode else 1)
                got = list(cpu.read(qbuf, 13))
                if got != want:
                    bad.append("%s r=%d k0=%d: got %s, want %s" % (
                        "log" if logmode else "atan", r, k0, got, want))
        if bad:
            self.fail("%d wrong\n  %s" % (len(bad), "\n  ".join(bad[:10])))

    def test_engine(self):
        cpu, bad, slowest = self.core.cpu, [], 0
        ws = self.core.img.sym["WS"]
        for logmode in (True, False):
            for r, k0 in engine_inputs(600, seed=51 + logmode):
                want = ref.engine(r, k0, logmode)
                t = self.go("ENGINE", r, a=k0, b=0 if logmode else 1)
                slowest = max(slowest, t)
                got = wdec(cpu.read(ws, 7))
                if got != want:
                    bad.append("%s r=%d k0=%d: got %d, want %d" % (
                        "log" if logmode else "atan", r, k0, got, want))
        if bad:
            self.fail("%d wrong\n  %s" % (len(bad), "\n  ".join(bad[:10])))
        print("\n  ENGINE slowest: %d T-states" % slowest)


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


class Functions(CoreTest):
    def test_f10x(self):
        xs = function_inputs(71, 1500, -99, 2) + [ref.literal(v) for v in
              ("99.9999999", "100", "99", "0.5", "2.5", "1")]
        xs += [ref.neg(x) for x in xs[-6:]]
        t, args = self.check("F10X", ref.ten_power, xs, keep_on_error=True)
        print("\n  F10X slowest: %d T-states (%s)" % (t, show(args[0])))

    def test_fexp(self):
        xs = function_inputs(72, 800, -99, 2) + [ref.literal(v) for v in
              ("230", "231", "1", "10", "0.001", "0.5")]
        xs += [ref.neg(x) for x in xs[-6:]]
        t, args = self.check("FEXP", ref.exp_, xs, keep_on_error=True)
        print("\n  FEXP slowest: %d T-states (%s)" % (t, show(args[0])))

    def test_flog_fln(self):
        xs = function_inputs(73, 800) + [ref.literal(v) for v in
              ("1", "2", "10", "1000", "1E99", "1E-99", "1.000000001", "0.999999999", "1.5")]
        xs += [ref.neg(ref.ONE)]
        t, args = self.check("FLOG", lambda x: ref.log_(x, False), xs, keep_on_error=True)
        print("\n  FLOG slowest: %d T-states (%s)" % (t, show(args[0])))
        self.check("FLN", lambda x: ref.log_(x, True), xs, keep_on_error=True)

    def test_arc(self):
        rnd = random.Random(75)
        unit = [ref.ZERO, ref.ONE, ref.literal("0.5"), ref.literal("0.999999999"),
                ref.literal("1E-99"), (False, -1, 999999999999)]
        for _ in range(500):
            unit.append((False, rnd.randint(-12, -1), rnd.randrange(10 ** 11, 10 ** 12)))
        unit += [ref.neg(x) for x in unit if x[2]]
        over = [ref.literal("1.000000001"), ref.literal("2"), ref.neg(ref.literal("1.5"))]
        wide = function_inputs(76, 600) + [ref.literal(v) for v in ("1", "100", "1E99", "22360.67975")]
        wide += [ref.neg(x) for x in wide[-4:]]
        for b, mode in enumerate(("DEG", "RAD", "GRAD")):
            some = (lambda xs: xs) if mode == "DEG" else (lambda xs: xs[::5])
            t, args = self.check("FATN", lambda x: ref.from_degrees(ref.arc(x, "atn"), mode),
                                 some(wide), keep_on_error=True, b=b)
            if mode == "DEG":
                print("\n  FATN slowest: %d T-states (%s)" % (t, show(args[0])))
            t, args = self.check("FASN", lambda x: ref.from_degrees(ref.arc(x, "asn"), mode),
                                 some(unit) + over, keep_on_error=True, b=b)
            if mode == "DEG":
                print("\n  FASN slowest: %d T-states (%s)" % (t, show(args[0])))
            self.check("FACS", lambda x: ref.from_degrees(ref.arc(x, "acs"), mode),
                       some(unit) + over, keep_on_error=True, b=b)

    def test_trig(self):
        rnd = random.Random(77)
        lit = ref.literal
        xs = [ref.ZERO] + [lit(v) for v in (
            "30", "1", "60", "45", "90", "180", "270", "360", "720", "135", "225", "315",
            "720000001", "420.69", "89", "0.001", "1E-99", "999999999", "1E10", "44.9999999999")]
        xs.append(ref.div(lit("1000"), ref.from_int(3)))          # MC18, 12 digits
        for _ in range(600):
            xs.append((rnd.random() < 0.5, rnd.randint(-12, 9), rnd.randrange(10 ** 11, 10 ** 12)))
        for k in range(-8, 9):                                     # near the octant edges
            xs.append((False, 1, 450000000000 + k))
            xs.append((False, 1, 900000000000 + k))
        xs += [ref.neg(x) for x in xs[1:25]]
        for b, mode in enumerate(("DEG", "RAD", "GRAD")):
            some = xs if mode == "DEG" else xs[:60] + xs[60::6]
            for fn, routine in (("sin", "FSIN"), ("cos", "FCOS"), ("tan", "FTAN")):
                t, args = self.check(routine, lambda x: ref.trig(ref.to_degrees(x, mode), fn),
                                     some, keep_on_error=True, b=b)
                if mode == "DEG":
                    print("\n  %s slowest: %d T-states (%s)" % (routine, t, show(args[0])))

    def test_deg_dms(self):
        lit = ref.literal
        xs = function_inputs(78, 800, -12, 9) + [lit(v) for v in (
            "12.345", "0.999999999", "1.5", "12.345678", "1.6", "1.0060", "359.5959", "1E99")]
        xs += [ref.neg(x) for x in xs[-8:]]
        t, args = self.check("FDEG", ref.deg_, xs, keep_on_error=True)
        print("\n  FDEG slowest: %d T-states (%s)" % (t, show(args[0])))
        self.check("FDMS", ref.dms_, xs, keep_on_error=True)

    def test_fpi(self):
        self.check("FPI", lambda x: ref.PI, [ref.ZERO, ref.ONE])

    def test_fpwr(self):
        rnd = random.Random(74)
        pairs = []
        for _ in range(500):
            x = (False, rnd.randint(-5, 5), rnd.randrange(10 ** 11, 10 ** 12))
            y = (rnd.random() < 0.5, rnd.randint(-3, 1), rnd.randrange(10 ** 11, 10 ** 12))
            pairs.append((x, y))
        lit = ref.literal
        pairs += [(lit("2"), lit("10")), (lit("1.1"), lit("100")), (lit("10"), lit("2.5")),
                  (lit("4"), lit("2")), (lit("3"), lit("16")), (lit("2"), lit("0.5")),
                  (ref.ZERO, ref.ZERO), (ref.ZERO, ref.neg(ref.ONE)), (ref.neg(lit("2")), lit("2")),
                  (lit("7"), ref.ZERO), (lit("10"), lit("100")), (lit("10"), ref.neg(lit("99")))]
        t, args = self.check("FPWR", ref.power, pairs, binary=True, keep_on_error=True)
        print("\n  FPWR slowest: %d T-states (%s)" % (t, ", ".join(map(show, args))))

    def test_fsqr(self):
        xs = operands(3000, seed=61) + [ref.from_int(k) for k in (2, 3, 4, 10, 99, 100)]
        xs += [ref.literal("1E99"), ref.literal("1E-99"), (False, 99, 999999999999),
               (False, -99, 999999999999), (False, 0, 999999999999)]
        t, args = self.check("FSQR", ref.sqr, xs, keep_on_error=True)
        print("\n  FSQR slowest: %d T-states (%s)" % (t, show(args[0])))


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


class Input(CoreTest):
    def test_fval(self):
        cpu, bad = self.core.cpu, []
        xa = X_PAGE_END - 8
        for txt in literal_texts(4000, seed=81):
            want = expected(ref.literal, txt)
            old = (False, 0, 500000000000)
            cpu.load(xa, Val.encode(old))
            cpu.load(TEXT_ADDR, txt.encode("ascii") + b":X")
            cpu.hl, cpu.de, cpu.sp = xa, TEXT_ADDR, STACK
            cpu.call(self.core.img.sym["FVAL"], max_cycles=10 ** 7)
            if cpu.flag(F_CY):
                got = ref.Err(cpu.a)
                if cpu.read(xa, 8) != Val.encode(old):
                    bad.append("%r: X changed on error" % txt)
            else:
                got = Val.decode(cpu.read(xa, 8))
            if cpu.de != TEXT_ADDR + len(txt):
                bad.append("%r: DE stopped at +%d" % (txt, cpu.de - TEXT_ADDR))
            if not same(got, want):
                bad.append("%r: got %s, want %s" % (txt, show(got), show(want)))
        if bad:
            self.fail("FVAL: %d wrong\n  %s" % (len(bad), "\n  ".join(bad[:10])))


def mask_text(ip, nd, point, flt):
    return "#" * ip + ("." if point else "") + "#" * nd + ("^" if flt else "")


def mask_args(mask):
    """A USING mask as basic will hand it to FUSING: B, C, flags."""
    flt = mask.endswith("^")
    ip, point, fp = mask.rstrip("^").partition(".")
    return len(ip), len(fp), (1 if point else 0) | (2 if flt else 0)


class Using(CoreTest):
    def run_using(self, x, mask):
        cpu = self.core.cpu
        b, c, flags = mask_args(mask)
        cpu.load(Y_PAGE_END - 8, Val.encode(x))
        cpu.load(TEXT_ADDR, b"\xAA" * 40)
        cpu.hl, cpu.de, cpu.sp = TEXT_ADDR, Y_PAGE_END - 8, STACK
        cpu.b, cpu.c, cpu.a = b, c, flags
        t = cpu.call(self.core.img.sym["FUSING"], max_cycles=10 ** 7)
        if cpu.flag(F_CY):
            return ref.Err(cpu.a), t
        raw = cpu.read(TEXT_ADDR, 40)
        txt = raw[:raw.index(0)].decode("ascii") if 0 in raw else repr(raw)
        if cpu.b != len(txt):
            return "length %d for %r" % (cpu.b, txt), t
        return txt, t

    def test_fusing(self):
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
        rnd = random.Random(23)
        xs = display_numbers(400, seed=23)
        bad, slowest, n = [], 0, 0
        for mask in masks:
            for x in rnd.sample(xs, 60) + [ref.ZERO, ref.literal("123.4567891")]:
                want = expected(ref.using, x, mask)
                got, t = self.run_using(x, mask)
                n += 1
                slowest = max(slowest, t)
                if not same_text(got, want):
                    bad.append("%s under %s: got %r, want %r" % (show(x), mask, got, want))
        if bad:
            self.fail("FUSING: %d of %d wrong\n  %s" % (len(bad), n, "\n  ".join(bad[:10])))
        print("\n  FUSING: %d cases, slowest %d T-states" % (n, slowest))


def same_text(a, b):
    """Exact text, padding included; errors by code."""
    if isinstance(a, ref.Err) or isinstance(b, ref.Err):
        return isinstance(a, ref.Err) and isinstance(b, ref.Err) and a.code == b.code
    return a == b


class Corpus(CoreTest):
    def value(self, txt):
        cpu = self.core.cpu
        # ᴇ, the EXP key where no digit follows, is FVAL's E too
        cpu.load(TEXT_ADDR, txt.upper().replace("ᴇ", "E").encode("ascii") + b"\0")
        cpu.hl, cpu.de, cpu.sp = X_PAGE_END - 8, TEXT_ADDR, STACK
        cpu.call(self.core.img.sym["FVAL"], max_cycles=10 ** 7)
        if cpu.flag(F_CY):
            raise ref.Err(cpu.a)
        return Val.decode(cpu.read(X_PAGE_END - 8, 8))

    def compare(self, x, y):
        cpu = self.core.cpu
        cpu.load(X_PAGE_END - 8, Val.encode(x))
        cpu.load(Y_PAGE_END - 8, Val.encode(y))
        cpu.hl, cpu.de, cpu.sp = X_PAGE_END - 8, Y_PAGE_END - 8, STACK
        cpu.call(self.core.img.sym["FCMP"], max_cycles=10 ** 7)
        if cpu.flag(F_CY):
            raise ref.Err(cpu.a)
        return {0: 0, 1: 1, 0xFF: -1}[cpu.a]

    def to_int(self, x):
        cpu = self.core.cpu
        cpu.load(Y_PAGE_END - 8, Val.encode(x))
        cpu.de, cpu.sp = Y_PAGE_END - 8, STACK
        cpu.call(self.core.img.sym["FTOI"], max_cycles=10 ** 7)
        if cpu.flag(F_CY):
            raise ref.Err(cpu.a)
        return cpu.hl - 0x10000 if cpu.hl & 0x8000 else cpu.hl

    def display(self, x):
        cpu = self.core.cpu
        cpu.load(Y_PAGE_END - 8, Val.encode(x))
        cpu.hl, cpu.de, cpu.sp = TEXT_ADDR, Y_PAGE_END - 8, STACK
        cpu.call(self.core.img.sym["FDISP"], max_cycles=10 ** 7)
        if cpu.flag(F_CY):
            raise ref.Err(cpu.a)
        raw = cpu.read(TEXT_ADDR, 20)
        return raw[:raw.index(0)].decode("ascii")

    """Replay math/Oracle_Math.md with reference.py's arithmetic routed to
    the 8085: add, sub, mul, div, round10, neg and abs run in the
    emulator, inside the expressions and inside the function algorithms.
    The parsing, the display formatting and the window primitives of the
    functions are still Python."""

    ROUTED = {"add": "FADD", "sub": "FSUB", "mul": "FMUL", "div": "FDIV",
              "round10": "FROUND", "neg": "FNEG", "absv": "FABS",
              "display": "FDISP", "int_": "FINT", "sgn": "FSGN",
              "compare": "FCMP", "to_int": "FTOI", "using": "FUSING",
              "sqr": "FSQR", "ten_power": "F10X", "exp_": "FEXP",
              "log_": "FLOG", "power": "FPWR", "literal": "FVAL"}
    ANGLE = {"SIN": "FSIN", "COS": "FCOS", "TAN": "FTAN",
             "ASN": "FASN", "ACS": "FACS", "ATN": "FATN",
             "DEG": "FDEG", "DMS": "FDMS"}

    def test_replay(self):
        import contextlib
        import io
        calls = {name: 0 for name in self.ROUTED.values()}

        def routed(name):
            def run(x, y=None):
                calls[name] += 1
                if name == "FDISP":
                    return self.display(x)
                if name == "FCMP":
                    return self.compare(x, y)
                if name == "FTOI":
                    return self.to_int(x)
                if name == "FVAL":
                    return self.value(x)
                if name == "FUSING":
                    got, _ = Using.run_using(self, x, y)
                    if isinstance(got, ref.Err):
                        raise got
                    return got
                routine = name
                if name == "FLOG":              # log_(x, natural)
                    routine, y = ("FLN" if y else "FLOG"), None
                got, _, _ = self.core.call(routine, x, y)
                if isinstance(got, ref.Err):
                    raise got
                return got
            return run

        saved = {fn: getattr(ref, fn) for fn in self.ROUTED}
        saved_funcs = dict(ref.FUNCS)
        saved_pi = ref.PI
        ref.PI = self.core.call("FPI", ref.ZERO)[0]          # the pi key reads the 8085's constant
        for word, routine in self.ANGLE.items():
            calls[routine] = 0

            def angle(s, x, routine=routine):
                calls[routine] += 1
                got, _, _ = self.core.call(routine, x, b={"DEG": 0, "RAD": 1, "GRAD": 2}[s.mode])
                if isinstance(got, ref.Err):
                    raise got
                return got
            ref.FUNCS[word] = angle
        out = io.StringIO()
        try:
            for fn, name in self.ROUTED.items():
                setattr(ref, fn, routed(name))
            with contextlib.redirect_stdout(out):
                bad = ref.replay(paths.ORACLES[2])
        finally:
            for fn, f in saved.items():
                setattr(ref, fn, f)
            ref.FUNCS.clear()
            ref.FUNCS.update(saved_funcs)
            ref.PI = saved_pi
        print("\n  corpus on the 8085: %s; calls %s" % (
            out.getvalue().strip().splitlines()[-1],
            ", ".join("%s %d" % kv for kv in calls.items())))
        self.assertEqual(bad, 0, out.getvalue())


if __name__ == "__main__":
    unittest.main()
