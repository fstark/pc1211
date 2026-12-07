"""The C version from Python, through libpc1211 (ctypes): an implementation
for pc1211's tools and tests (basic/impl.py, `PC1211_IMPL=c`).

    import pc1211_c
    N = pc1211_c.Numbers()
    N.add((False, 0, 10**11), (False, 0, 10**11))   # (False, 0, 2*10**11)

Numbers takes and gives the reference's (neg, exp, man) tuples and raises
Err with the PC-1211's error code, as math/reference.py does. Basic has
basic/reference.py's interface (enter, command, new, load_program, keys,
budget, mode, plen, ram, out_of_time, tape): text is typed as the
PC-1211's codes (basic/side_by_side.py's keys), displays come back as
text. The library is rebuilt with make when a source is newer (to the
nanosecond).
"""
import ctypes
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, 'libpc1211.dylib' if sys.platform == 'darwin'
                   else 'libpc1211.so')
sys.path.insert(0, os.path.join(HERE, '..', 'basic'))
import side_by_side                         # noqa: E402  keys(), the codes

name = 'c'
Machine = None                  # the machine layer: step 2.3


class Err(Exception):
    """A machine error; code is the number the display shows."""
    def __init__(self, code=1):
        super().__init__(code)
        self.code = code


class Num(ctypes.Structure):
    _fields_ = [('neg', ctypes.c_bool), ('exp', ctypes.c_int16),
                ('man', ctypes.c_uint64)]


MEM_SIZE = 1536 + 80 + 22 * 8
OUT_FN = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint8),
                          ctypes.c_int)
TAPE_FN = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_int,
                           ctypes.POINTER(ctypes.c_uint8), ctypes.c_int)


class BasicStruct(ctypes.Structure):
    """basic.h's struct basic, field for field."""
    _fields_ = [('ram', ctypes.c_uint8 * MEM_SIZE), ('mode', ctypes.c_uint8),
                ('plen', ctypes.c_uint16), ('mask', ctypes.c_uint8 * 80),
                ('masklen', ctypes.c_int8), ('gosubs', ctypes.c_uint8),
                ('fors', ctypes.c_uint8), ('debug', ctypes.c_bool),
                ('budget', ctypes.c_uint32), ('out_of_time', ctypes.c_bool),
                ('running', ctypes.c_bool), ('run_p', ctypes.c_uint16),
                ('input_p', ctypes.c_uint16), ('last_line', ctypes.c_int16),
                ('count', ctypes.c_uint32), ('out', OUT_FN),
                ('tape', TAPE_FN), ('ctx', ctypes.c_void_p)]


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
    B = ctypes.POINTER(BasicStruct)
    u8p = ctypes.POINTER(ctypes.c_uint8)
    sig.update({
        'basic_size': (ctypes.c_uint, []),
        'basic_init': (None, [B]), 'basic_new': (None, [B]),
        'basic_enter': (i, [B, u8p, i]), 'basic_command': (i, [B, u8p, i]),
        'basic_input': (i, [B, u8p, i]),
        'basic_load_program': (None, [B, u8p, ctypes.c_uint16]),
    })
    for fn, (res, args) in sig.items():
        f = getattr(lib, fn)
        f.restype, f.argtypes = res, args
    if lib.basic_size() != ctypes.sizeof(BasicStruct):
        raise RuntimeError('pc1211_c.BasicStruct is not basic.h\'s struct basic')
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


# ------------------------------------------------------------ the language

WAIT_INPUT, NOT_YET = -1, -2
MODES_OF = {0: 'DEG', 1: 'RAD', 2: 'GRAD'}
B = side_by_side.B                          # basic/reference.py: the codes


def _codes(text):
    """Text typed: the PC-1211's codes, as a ctypes array, and its length."""
    k = side_by_side.keys(text)
    return (ctypes.c_uint8 * max(1, len(k)))(*k), len(k)


class Basic:
    """basic.c behind reference.Basic's interface."""

    def __init__(self):
        self._b = BasicStruct()
        _lib.basic_init(ctypes.byref(self._b))
        self.keys = []
        self.out = []
        self._out_fn = OUT_FN(self._show)
        self._b.out = self._out_fn
        self._tape = None
        self._tape_fn = TAPE_FN(self._tape_call)

    # -- the struct's fields
    @property
    def mode(self):
        return MODES_OF[self._b.mode]

    @mode.setter
    def mode(self, m):
        self._b.mode = MODES[m]

    @property
    def plen(self):
        return self._b.plen

    @property
    def ram(self):
        return bytearray(self._b.ram)

    @property
    def budget(self):
        return self._b.budget or None

    @budget.setter
    def budget(self, n):
        self._b.budget = n or 0

    @property
    def out_of_time(self):
        return self._b.out_of_time

    @property
    def tape(self):
        return self._tape

    @tape.setter
    def tape(self, fn):
        """The machine layer's tape: fn(operation, name, cell), raising an
        error with its code; None: not written (NotImplementedError)."""
        self._tape = fn
        self._b.tape = self._tape_fn if fn else TAPE_FN()

    # -- the callbacks
    def _show(self, ctx, codes, n):
        self.out.append(''.join(B.SHOWN.get(codes[i], '?') for i in range(n)))

    def _tape_call(self, ctx, op, name, cell):
        raw = bytes(name[i] for i in range(7)).rstrip(b'\0')
        try:
            self._tape(op, B.decode(raw), cell)
        except Exception as ex:                 # a PC-1211 error
            if not isinstance(getattr(ex, 'code', None), int):
                raise
            return ex.code
        return 0

    # -- reference.Basic's interface
    def new(self):
        _lib.basic_new(ctypes.byref(self._b))

    def load_program(self, body):
        body = bytes(body)
        _lib.basic_load_program(ctypes.byref(self._b),
                                (ctypes.c_uint8 * max(1, len(body)))(*body),
                                len(body))

    def enter(self, text):
        codes, n = _codes(text)
        st = _lib.basic_enter(ctypes.byref(self._b), codes, n)
        if st == NOT_YET:
            raise NotImplementedError(text)
        if st:
            raise Err(st)

    def command(self, text):
        """The displays of a line typed in RUN mode; INPUT takes the lines
        of self.keys (None: ENTER alone), and with none left the run stops,
        as the reference's does."""
        self.out = []
        codes, n = _codes(text)
        st = _lib.basic_command(ctypes.byref(self._b), codes, n)
        while st == WAIT_INPUT and self.keys:
            typed = self.keys.pop(0)
            if typed is None:
                st = _lib.basic_input(ctypes.byref(self._b), None, -1)
            else:
                codes, n = _codes(typed)
                st = _lib.basic_input(ctypes.byref(self._b), codes, n)
        if st == NOT_YET:
            raise NotImplementedError(text)
        return self.out
