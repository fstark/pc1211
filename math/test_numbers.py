#!/usr/bin/env python3
"""A number implementation against math/reference.py, operation by
operation (c/Design.md section 7).

    python3 math/test_numbers.py            the C version (the default here)
    python3 math/test_numbers.py -v         with names
    PC1211_IMPL=... python3 math/test_numbers.py

The implementation (basic/impl.py) must have Numbers. Every operation is
compared with the reference on the operands of math/operands.py, the
8085 version's test's too: results, and errors by their code. Then the
math test list replays with the reference's arithmetic routed to the
implementation, inside the expressions and the functions.
"""
import contextlib
import io
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'basic'))   # impl.py
sys.path.insert(0, HERE)                    # this reference.py, before basic's

import reference as ref                     # noqa: E402
import impl                                 # noqa: E402
from operands import (specials, operands, add_pairs, muldiv_pairs,  # noqa: E402
                      display_numbers, int_numbers, engine_inputs,
                      function_inputs, literal_texts, using_masks)

IMPL = impl.load(os.environ.get('PC1211_IMPL') or 'c')
COUNTS = {}
if getattr(IMPL, 'Numbers', None) is None:
    sys.exit('math/test_numbers.py: %s has no numbers' % IMPL.name)
N = IMPL.Numbers()


def outcome(fn, *args):
    """A result, or ('error', code): the reference's and the
    implementation's errors alike."""
    try:
        return fn(*args)
    except ref.Err as ex:
        return ('error', ex.code)
    except IMPL.Err as ex:
        return ('error', ex.code)


def show(x):
    return ref.fmt12(x) if isinstance(x, tuple) and len(x) == 3 and \
        isinstance(x[2], int) else repr(x)


class Compare(unittest.TestCase):
    def check(self, what, want_fn, got_fn, cases):
        bad = []
        for args in cases:
            want, got = outcome(want_fn, *args), outcome(got_fn, *args)
            if want != got:
                bad.append('%s(%s): want %s, got %s' % (
                    what, ', '.join(show(a) for a in args), show(want),
                    show(got)))
        if bad:
            self.fail('%s: %d of %d differ\n  %s' % (
                what, len(bad), len(cases), '\n  '.join(bad[:10])))
        COUNTS[what.split(' ')[0]] = COUNTS.get(what.split(' ')[0], 0) + len(cases)
        return len(cases)


class Basics(Compare):
    def test_literal(self):
        texts = literal_texts(3000, 41) + ['1..2', '1.2.3', '1ᴇ', '1ᴇ-',
                                           '1E2.5', '1E2E3', '.', '..']
        self.check('literal', ref.literal, N.literal, [(t,) for t in texts])

    def test_from_int(self):
        ks = list(range(-1000, 1001)) + [99999, -99999, 10 ** 9, -10 ** 9]
        self.check('from_int', ref.from_int, N.from_int, [(k,) for k in ks])

    def test_round10_display(self):
        xs = [(x,) for x in display_numbers(2000, 7)]
        self.check('round10', ref.round10, N.round10, xs)
        self.check('display', ref.display, N.display, xs)
        self.check('fmt12', ref.fmt12, N.fmt12, xs)

    def test_cells(self):
        def cell(x):
            neg, e, m = x
            return bytes(8) if m == 0 else (
                bytes([0x80 if neg else 0, e + 128]) + bytes.fromhex('%012d' % m))
        xs = [(ref.round10(x),) for x in operands(3000, 5)
              if outcome(ref.round10, x)[0] != 'error']
        self.check('to_cell', cell, N.to_cell, xs)
        self.check('from_cell', lambda x: x, lambda x: N.from_cell(cell(x)), xs)


class Arithmetic(Compare):
    def test_add_sub(self):
        pairs = add_pairs(4000)
        self.check('add', ref.add, N.add, pairs)
        self.check('sub', ref.sub, N.sub, pairs)

    def test_mul_div(self):
        pairs = muldiv_pairs(4000)
        self.check('mul', ref.mul, N.mul, pairs)
        self.check('div', ref.div, N.div, pairs)

    def test_compare_to_int(self):
        xs = int_numbers(1500, 11)
        pairs = list(zip(xs, xs[1:] + xs[:1])) + [(x, x) for x in xs[:200]]
        self.check('compare', ref.compare, N.compare, pairs)

        def clamped(x):
            return max(-10000, min(10000, ref.to_int(x)))
        self.check('to_int', clamped, N.to_int, [(x,) for x in xs])

    def test_power(self):
        xs = function_inputs(31, 600, -20, 20)
        ys = function_inputs(32, 600, -3, 3)
        self.check('power', ref.power, N.power, list(zip(xs, ys)))


class Functions(Compare):
    def test_functions(self):
        """Every function of FUNCS, the circular ones in each mode."""
        n = 0
        for fn in ref.FUNCS:
            modes = (['DEG', 'RAD', 'GRAD'] if fn in
                     ('SIN', 'COS', 'TAN', 'ASN', 'ACS', 'ATN') else ['DEG'])
            for mode in modes:
                state = type('S', (), {'mode': mode})()
                xs = function_inputs(hash((fn, mode)) & 0xFFFF, 400) + \
                    function_inputs(7, 200, -12, 12) + specials()
                n += self.check(
                    '%s (%s)' % (fn, mode),
                    lambda x, f=fn, s=state: ref.FUNCS[f](s, x),
                    lambda x, f=fn, m=mode: N.function(f, x, m),
                    [(x,) for x in xs])

    def test_engines(self):
        ins = engine_inputs(3000, 3)
        for logmode in (True, False):
            self.check('pseudo_divide', lambda r, k: ref.pseudo_divide(r, k, logmode),
                       lambda r, k: N.pseudo_divide(r, k, logmode), ins)
            self.check('engine', lambda r, k: ref.engine(r, k, logmode),
                       lambda r, k: N.engine(r, k, logmode), ins)
        self.check('rotate', ref.rotate, N.rotate, ins)


class Using(Compare):
    def test_using(self):
        xs = display_numbers(300, 23)[:160] + [ref.ZERO,
                                                ref.literal('123.4567891')]
        cases = [(x, mask) for mask in using_masks() for x in xs]
        cases += [(ref.literal('123456.789'), '#######.#########'),
                  (ref.literal('1E50'), '#' * 60 + '.##'),
                  (ref.neg(ref.literal('1E-50')), '##.##')]
        self.check('using', ref.using, N.using, cases)


class Corpus(unittest.TestCase):
    """math/Oracle_Math.md replayed by the reference, its operations done
    by the implementation: the parser is the reference's, every number,
    every operation and every function the implementation's."""

    def test_replay(self):
        def routed(fn):
            def run(*args):
                try:
                    return fn(*args)
                except IMPL.Err as ex:
                    raise ref.Err(ex.code)
            return run
        names = {'literal': N.literal, 'add': N.add, 'sub': N.sub,
                 'mul': N.mul, 'div': N.div, 'round10': N.round10,
                 'display': N.display, 'compare': N.compare,
                 'to_int': N.to_int, 'using': N.using, 'power': N.power}
        saved = {k: getattr(ref, k) for k in names}
        saved_funcs = dict(ref.FUNCS)
        try:
            for k, fn in names.items():
                setattr(ref, k, routed(fn))
            for f in ref.FUNCS:
                ref.FUNCS[f] = (lambda s, x, f=f: routed(N.function)(f, x, s.mode))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                bad = ref.replay(os.path.join(HERE, 'Oracle_Math.md'))
        finally:
            for k, fn in saved.items():
                setattr(ref, k, fn)
            ref.FUNCS.clear()
            ref.FUNCS.update(saved_funcs)
        self.assertEqual(bad, 0, out.getvalue()[-2000:])


if __name__ == '__main__':
    r = unittest.main(exit=False)
    print('  %s: %s' % (IMPL.name, ', '.join('%s %d' % kv for kv in COUNTS.items())))
    sys.exit(not r.result.wasSuccessful())
