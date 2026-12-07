"""The C version from Python, through libpc1211 (ctypes): an implementation
for pc1211's tools and tests (basic/impl.py, `PC1211_IMPL=c`).

    import pc1211_c
    N = pc1211_c.Numbers()
    N.add((False, 0, 10**11), (False, 0, 10**11))   # (False, 0, 2*10**11)

Numbers takes and gives the reference's (neg, exp, man) tuples and raises
Err with the PC-1211's error code, as math/reference.py does. The
library is rebuilt with make when a source is newer (to the nanosecond).
"""
import ctypes
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, 'libpc1211.dylib' if sys.platform == 'darwin'
                   else 'libpc1211.so')
name = 'c'
Basic = None                    # the language: PLAN.md step 2.2
Machine = None                  # the machine layer: step 2.3


class Err(Exception):
    """A machine error; code is the number the display shows."""
    def __init__(self, code=1):
        super().__init__(code)
        self.code = code


class Num(ctypes.Structure):
    _fields_ = [('neg', ctypes.c_bool), ('exp', ctypes.c_int16),
                ('man', ctypes.c_uint64)]


def _load():
    srcs = [f for f in os.listdir(HERE) if f.endswith(('.c', '.h'))]
    if not os.path.exists(LIB) or any(
            os.path.getmtime(os.path.join(HERE, s)) > os.path.getmtime(LIB)
            for s in srcs):
        # -B: macOS's make compares times to the second, and a source
        # changed in the second the library was built would be missed
        subprocess.run(['make', '-s', '-B', '-C', HERE], check=True)
    lib = ctypes.CDLL(LIB)
    N, P = Num, ctypes.POINTER(Num)
    i, c = ctypes.c_int, ctypes.c_char_p
    pi = ctypes.POINTER(ctypes.c_int)
    u64 = ctypes.c_uint64
    sig = {
        'num_literal': (i, [P, c, i]),
        'num_from_int': (i, [P, ctypes.c_int32]),
        'num_round10': (i, [P, N]),
        'num_display': (i, [c, pi, N]),
        'num_fmt12': (i, [c, N]),
        'num_add': (i, [P, N, N]), 'num_sub': (i, [P, N, N]),
        'num_mul': (i, [P, N, N]), 'num_div': (i, [P, N, N]),
        'num_compare': (i, [pi, N, N]),
        'num_power': (i, [P, N, N]),
        'num_to_int': (i, [ctypes.POINTER(ctypes.c_int32), N]),
        'num_function': (i, [P, i, i, N]),
        'num_using': (i, [c, pi, N, c, i]),
        'num_to_cell': (None, [ctypes.POINTER(ctypes.c_uint8), N]),
        'num_from_cell': (N, [ctypes.POINTER(ctypes.c_uint8)]),
        'num_pseudo_divide': (None, [ctypes.POINTER(ctypes.c_uint8), u64, i,
                                     ctypes.c_bool]),
        'num_engine': (u64, [u64, i, ctypes.c_bool]),
        'num_rotate': (None, [ctypes.POINTER(u64), ctypes.POINTER(u64), u64,
                              i]),
    }
    for fn, (res, args) in sig.items():
        f = getattr(lib, fn)
        f.restype, f.argtypes = res, args
    return lib


_lib = _load()

FUNCS = ['SIN', 'COS', 'TAN', 'ASN', 'ACS', 'ATN', 'LN', 'LOG', 'EXP',
         'DEG', 'DMS', 'INT', 'SGN', 'ABS', '√']
MODES = {'DEG': 0, 'RAD': 1, 'GRAD': 2}


def _num(x):
    return Num(x[0], x[1], x[2])


def _tuple(n):
    return (bool(n.neg), n.exp, n.man)


def _check(err):
    if err:
        raise Err(err)


class Numbers:
    """math/reference.py's number operations, done by the C version."""

    def literal(self, txt):
        b = txt.upper().replace('ᴇ', 'E').encode('ascii')
        r = Num()
        _check(_lib.num_literal(ctypes.byref(r), b, len(b)))
        return _tuple(r)

    def from_int(self, k):
        r = Num()
        _check(_lib.num_from_int(ctypes.byref(r), k))
        return _tuple(r)

    def round10(self, x):
        r = Num()
        _check(_lib.num_round10(ctypes.byref(r), _num(x)))
        return _tuple(r)

    def display(self, x):
        buf, n = ctypes.create_string_buffer(32), ctypes.c_int()
        _check(_lib.num_display(buf, ctypes.byref(n), _num(x)))
        return buf.raw[:n.value].decode('ascii')

    def fmt12(self, x):
        buf = ctypes.create_string_buffer(32)
        n = _lib.num_fmt12(buf, _num(x))
        return buf.raw[:n].decode('ascii')

    def _two(self, fn, x, y):
        r = Num()
        _check(fn(ctypes.byref(r), _num(x), _num(y)))
        return _tuple(r)

    def add(self, x, y):
        return self._two(_lib.num_add, x, y)

    def sub(self, x, y):
        return self._two(_lib.num_sub, x, y)

    def mul(self, x, y):
        return self._two(_lib.num_mul, x, y)

    def div(self, x, y):
        return self._two(_lib.num_div, x, y)

    def power(self, x, y):
        return self._two(_lib.num_power, x, y)

    def compare(self, x, y):
        r = ctypes.c_int()
        _check(_lib.num_compare(ctypes.byref(r), _num(x), _num(y)))
        return r.value

    def to_int(self, x):
        r = ctypes.c_int32()
        _check(_lib.num_to_int(ctypes.byref(r), _num(x)))
        return r.value

    def function(self, fn, x, mode='DEG'):
        """fn: a name of math/reference.py's FUNCS."""
        r = Num()
        _check(_lib.num_function(ctypes.byref(r), FUNCS.index(fn),
                                 MODES[mode], _num(x)))
        return _tuple(r)

    def using(self, x, mask):
        buf, n = ctypes.create_string_buffer(128), ctypes.c_int()
        m = mask.encode('ascii')
        _check(_lib.num_using(buf, ctypes.byref(n), _num(x), m, len(m)))
        return buf.raw[:n.value].decode('ascii')

    def to_cell(self, x):
        cell = (ctypes.c_uint8 * 8)()
        _lib.num_to_cell(cell, _num(x))
        return bytes(cell)

    def from_cell(self, cell):
        return _tuple(_lib.num_from_cell((ctypes.c_uint8 * 8)(*cell)))

    def pseudo_divide(self, r, k0, logmode):
        qs = (ctypes.c_uint8 * 13)()
        _lib.num_pseudo_divide(qs, r, k0, logmode)
        return list(qs)

    def engine(self, r, k0, logmode):
        return _lib.num_engine(r, k0, logmode)

    def rotate(self, r, k0):
        xw, yw = ctypes.c_uint64(), ctypes.c_uint64()
        _lib.num_rotate(ctypes.byref(xw), ctypes.byref(yw), r, k0)
        return xw.value, yw.value
