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

sys.path.insert(0, os.path.join(HERE, '..', 'machine'))
import keys as KEYS                         # noqa: E402  the key scripts

name = 'c'


class Err(Exception):
    """A machine error; code is the number the display shows."""
    def __init__(self, code=1):
        super().__init__(code)
        self.code = code


class Num(ctypes.Structure):
    _fields_ = [('neg', ctypes.c_bool), ('exp', ctypes.c_int16),
                ('man', ctypes.c_uint64)]


MEM_SIZE = 1536 + 80 + 22 * 8
OUT_FN = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_int,
                          ctypes.POINTER(ctypes.c_uint8), ctypes.c_int)
TAPE_FN = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_int,
                           ctypes.POINTER(ctypes.c_uint8), ctypes.c_int)
BEEP_FN = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_int32)
U8P = ctypes.POINTER(ctypes.c_uint8)
SHOW_FN = ctypes.CFUNCTYPE(None, ctypes.c_void_p, U8P, ctypes.c_uint8,
                           ctypes.c_int, ctypes.c_int)
HBEEP_FN = ctypes.CFUNCTYPE(None, ctypes.c_void_p)
LOAD_FN = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, U8P, U8P,
                           ctypes.c_uint16, ctypes.POINTER(ctypes.c_uint16))
SAVE_FN = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, U8P, U8P,
                           ctypes.c_uint16)
REMOVE_FN = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, U8P)


class Host(ctypes.Structure):
    """pc1211.h's pc1211_host."""
    _fields_ = [('ctx', ctypes.c_void_p), ('show', SHOW_FN),
                ('beep', HBEEP_FN), ('load', LOAD_FN), ('save', SAVE_FN),
                ('remove', REMOVE_FN)]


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
    B = ctypes.c_void_p                 # basic.h's struct, opaque here
    u8p = ctypes.POINTER(ctypes.c_uint8)
    sig.update({
        'basic_size': (ctypes.c_uint, []),
        'basic_init': (None, [B]), 'basic_new': (None, [B]),
        'basic_enter': (i, [B, u8p, i]), 'basic_command': (i, [B, u8p, i]),
        'basic_input': (i, [B, u8p, i]),
        'basic_load_program': (None, [B, u8p, ctypes.c_uint16]),
        'basic_ram': (u8p, [B]), 'basic_get': (i, [B, i]),
        'basic_set': (None, [B, i, ctypes.c_int32]),
        'basic_hooks': (None, [B, OUT_FN, TAPE_FN, BEEP_FN, ctypes.c_void_p]),
        'pc1211_size': (ctypes.c_size_t, []),
        'pc1211_power_on': (None, [B, ctypes.POINTER(Host)]),
        'pc1211_key': (None, [B, ctypes.c_uint32, ctypes.c_uint8, ctypes.c_bool]),
        'pc1211_run': (i, [B, ctypes.c_uint32, ctypes.c_uint32,
                           ctypes.POINTER(ctypes.c_uint32)]),
        'pc1211_ram': (u8p, [B]), 'pc1211_state': (i, [B]),
    })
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


# ------------------------------------------------------------ the language

WAIT_INPUT, NOT_YET = -1, -2
MODES_OF = {0: 'DEG', 1: 'RAD', 2: 'GRAD'}
B = side_by_side.B                          # basic/reference.py: the codes


def _codes(text):
    """Text typed: the PC-1211's codes, as a ctypes array, and its length."""
    k = side_by_side.keys(text)
    return (ctypes.c_uint8 * max(1, len(k)))(*k), len(k)


class Basic:
    """basic.c behind reference.Basic's interface. Its display hook never
    waits nor breaks: a run is the reference's."""

    def __init__(self):
        self._mem = ctypes.create_string_buffer(_lib.basic_size())
        self._b = ctypes.cast(self._mem, ctypes.c_void_p)
        _lib.basic_init(self._b)
        self.keys = []
        self.out = []
        self._out_fn = OUT_FN(self._show)
        self._tape = None
        self._tape_fn = TAPE_FN(self._tape_call)
        self._hooks()

    def _hooks(self):
        _lib.basic_hooks(self._b, self._out_fn,
                         self._tape_fn if self._tape else TAPE_FN(),
                         BEEP_FN(), None)

    # -- the struct's fields
    @property
    def mode(self):
        return MODES_OF[_lib.basic_get(self._b, 0)]

    @mode.setter
    def mode(self, m):
        _lib.basic_set(self._b, 0, MODES[m])

    @property
    def plen(self):
        return _lib.basic_get(self._b, 1)

    @property
    def ram(self):
        return bytearray(ctypes.string_at(_lib.basic_ram(self._b), MEM_SIZE))

    @property
    def budget(self):
        return self._budget if hasattr(self, '_budget') else None

    @budget.setter
    def budget(self, n):
        self._budget = n
        _lib.basic_set(self._b, 1, n or 0)

    @property
    def out_of_time(self):
        return bool(_lib.basic_get(self._b, 2))

    @property
    def tape(self):
        return self._tape

    @tape.setter
    def tape(self, fn):
        """The machine layer's tape: fn(operation, name, cell), raising an
        error with its code; None: not written (NotImplementedError)."""
        self._tape = fn
        self._hooks()

    # -- the callbacks
    def _show(self, ctx, kind, codes, n):
        self.out.append(''.join(B.SHOWN.get(codes[i], '?') for i in range(n)))
        return 0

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
        _lib.basic_new(self._b)

    def load_program(self, body):
        body = bytes(body)
        _lib.basic_load_program(self._b,
                                (ctypes.c_uint8 * max(1, len(body)))(*body),
                                len(body))

    def enter(self, text):
        codes, n = _codes(text)
        st = _lib.basic_enter(self._b, codes, n)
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
        st = _lib.basic_command(self._b, codes, n)
        while st == WAIT_INPUT and self.keys:
            typed = self.keys.pop(0)
            if typed is None:
                st = _lib.basic_input(self._b, None, -1)
            else:
                codes, n = _codes(typed)
                st = _lib.basic_input(self._b, codes, n)
        if st == NOT_YET:
            raise NotImplementedError(text)
        return self.out


# ------------------------------------------------------------ the machine

WAIT_KEY, WAIT_TIME, BUSY = 0, 1, 2
S_KEY, S_REPEAT, S_RUN, S_PRINT, S_PAUSE, S_INPUT, S_VIEW = range(7)
TAKES_KEYS = (S_KEY, S_PRINT, S_INPUT)  # the 8085 waits at getkey
K_ON = 0xF8
PER_MS = 20000                          # work units a millisecond, for run()


class Machine:
    """machine.c behind machine/test_machine.py's interface. Keys are fed
    as pc1211-portal's 8085 machine feeds them: when the machine waits for
    one (ON also while it runs or pauses); a key held for some time is let
    go then, in the machine's time; with nothing to do, it is idle."""

    def __init__(self):
        self._mem = ctypes.create_string_buffer(_lib.pc1211_size())
        self._m = ctypes.cast(self._mem, ctypes.c_void_p)
        self.now = 0
        self.queue = []
        self.beeps = 0
        self.files = {}                 # (kind, name): bytes; None: none
        self.cells, self.cursor, self.annun = ' ' * 24, None, set()
        self._up = None                 # (time, code) a timed hold ends
        self.max_slices = 100           # of 10^7 units, before giving up
        self.per_ms = PER_MS            # 1: the PC-1211's own speed
        self._held = None               # a key held until {-}
        self._fns = (SHOW_FN(self._show), HBEEP_FN(self._beep),
                     LOAD_FN(self._load), SAVE_FN(self._save),
                     REMOVE_FN(self._remove))
        self._host = Host(None, *self._fns)
        _lib.pc1211_power_on(self._m, ctypes.byref(self._host))

    # -- the host
    def _show(self, ctx, cells, annun, col, kind):
        self.cells = ''.join(KEYS.SHOWN.get(cells[i], '?') for i in range(24))
        self.cursor = None if col < 0 else (col, KEYS.CURSORS[kind])
        self.annun = {n for i, n in enumerate(KEYS.ANNUNCIATORS)
                      if annun >> i & 1}

    def _beep(self, ctx):
        self.beeps += 1

    def _key(self, header):
        raw = bytes(header[i] for i in range(8))
        return (raw[0], KEYS.B.decode(raw[1:].rstrip(b'\0')))

    def _load(self, ctx, header, to, size, length):
        if self.files is None:
            return 0xFF
        data = self.files.get(self._key(header))
        if data is None:
            return 1
        if len(data) > size:
            return 2
        for i, b in enumerate(data):
            to[i] = b
        length[0] = len(data)
        return 0

    def _save(self, ctx, header, data, n):
        if self.files is None:
            return 0xFF
        self.files[self._key(header)] = bytes(data[i] for i in range(n))
        return 0

    def _remove(self, ctx, header):
        if self.files is None:
            return 0xFF
        self.files.pop(self._key(header), None)
        return 0

    # -- keys and time
    def _down(self, code, hold):
        _lib.pc1211_key(self._m, self.now, code, True)
        if hold is None:
            _lib.pc1211_key(self._m, self.now, code, False)
        elif hold == 'held':
            self._held = code
        else:
            self._up = (self.now + hold, code)

    def _let_go(self, code):
        _lib.pc1211_key(self._m, self.now, code, False)
        self._held = None
        self._up = None

    def _settle(self, until=None):
        """Run, feeding keys, until the machine is idle (or until the time
        `until`, running)."""
        wake = ctypes.c_uint32()
        spent = 0
        for _ in range(10 ** 6):
            # ON is given at once: the 8085 machine reads it while it runs
            if self.queue and self.queue[0][0] == K_ON:
                self._down(*self.queue.pop(0))
            st = _lib.pc1211_run(self._m, self.now, 10 ** 7 if until is None
                                 else self.per_ms, ctypes.byref(wake))
            state = _lib.pc1211_state(self._m)
            head = self.queue[0] if self.queue else None
            if head is not None and head[0] == 'release':
                self.queue.pop(0)
                if self._held is not None:
                    self._let_go(self._held)
                continue
            if st == BUSY:
                spent += 1
                if until is None and spent > self.max_slices:
                    raise RuntimeError('the machine does not settle')
                if until is not None:
                    self.now += 1
                    if self.now >= until:
                        return
                continue
            if st == WAIT_KEY:
                if state in TAKES_KEYS and head is not None:
                    self._down(*self.queue.pop(0))
                    continue
                if self._up is not None:            # a timed hold ends
                    self.now = max(self.now, self._up[0])
                    self._let_go(self._up[1])
                    continue
                if until is not None and self.now < until:
                    self.now = until
                return
            # WAIT_TIME: a PAUSE, a key repeating
            if state == S_PAUSE and head is not None and head[0] == K_ON:
                self._down(*self.queue.pop(0))
                continue
            t = wake.value
            if self._up is not None and self._up[0] <= t:
                self.now = max(self.now, self._up[0])
                self._let_go(self._up[1])
                continue
            if state == S_REPEAT and self._held is not None:
                return                              # held: idle
            if until is not None and t >= until:
                self.now = max(self.now, until)
                return
            self.now = max(self.now, t)
        raise RuntimeError('the machine does not settle')

    # -- the machine interface
    def press(self, script):
        self.queue += KEYS.key_codes(script)
        self._settle()
        return self.cells

    def type(self, script):
        self.queue += KEYS.key_codes(script)

    def run(self, ms):
        self._settle(self.now + ms)

    @property
    def text(self):
        return self.cells.rstrip()

    @property
    def ram(self):
        return bytearray(ctypes.string_at(_lib.pc1211_ram(self._m), MEM_SIZE))
