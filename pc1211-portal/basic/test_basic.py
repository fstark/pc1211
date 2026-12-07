#!/usr/bin/env python3
"""The 8085 basic layer (basic.asm) against pc1211's reference
(basic/reference.py).

    python3 pc1211-portal/basic/test_basic.py          corpora, then the side-by-side run
    python3 pc1211-portal/basic/test_basic.py -v       also list every matching reading
    python3 pc1211-portal/basic/test_basic.py --strict an entry not yet replayed fails too

Emu is the 8085 build behind reference.Basic's interface (enter, command,
new, keys, budget, mode, plen), so the corpus replay and the programs of
pc1211's basic/programs/check.py run on it unchanged. The side-by-side
run types every line of the three corpora and every book program into
both and compares, after each line, the displays and the PC-1211 RAM
image byte for byte: program, memories, W-Z, A-V (not the stacks, whose
return addresses are 8085 addresses here, nor the input buffer).
"""
import glob
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import paths                                # noqa: E402
paths.use(paths.EMU)

from asm import assemble                    # noqa: E402
from cpu import CPU                         # noqa: E402

_spec = importlib.util.spec_from_file_location(
    'basic_reference', os.path.join(paths.PC1211_BASIC, 'reference.py'))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)
M = B.M
STACK = 0xF000
MODES = ['DEG', 'RAD', 'GRAD']
SHOWN = B.SHOWN


def keys(text):
    """What the keyboard sends for a line written as text: the PC-1211's
    codes, with the corpus's spelling of the EXP key (an E after digits,
    before a digit or a sign; ᴇ with no mantissa) turned into the marker,
    as reference.tokenize reads it. Outside numbers nothing changes:
    keywords are typed letter by letter."""
    s = ''.join(c.upper() if c.isascii() else c for c in text)
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == '"':
            j = s.find('"', i + 1)
            j = len(s) if j < 0 else j + 1
            out += [B.CODE[ch] for ch in s[i:j]]
            i = j
            continue
        if c == B.EXP_KEY:
            out.append(B.EXPM)
            i += 1
            continue
        if c.isdigit() or c == '.':
            m = re.match(r'[0-9.]*(?:E[+-]?[0-9]+)?', s[i:])
            out += [B.EXPM if ch == 'E' else B.CODE[ch] for ch in m.group(0)]
            i += m.end()
            continue
        if c.isalpha() and c.isascii():
            # a keyword's letters as typed; REM keeps the rest as typed
            pre, j = B.letters(s, i)
            if not (j < len(s) and s[j] == '.' and any(
                    w.startswith(pre) for w in B.KEYWORDS)):
                best = max(((w, B.keyword_end(s, i, w)) for w in B.KEYWORDS),
                           key=lambda m: (m[1] is not None, len(m[0])))
                if best[1] is not None:
                    w, j = best
                    out += [B.CODE[ch] for ch in s[i:j]]
                    i = j
                    if w == 'REM':
                        out += [B.CODE[ch] for ch in s[i:]]
                        break
                    continue
        if c not in B.CODE:
            raise B.Err(1)
        out.append(B.CODE[c])
        i += 1
    return out


class Emu:
    """The 8085 build, with reference.Basic's interface."""
    _image = None

    def __init__(self):
        if Emu._image is None:
            Emu._image = assemble(os.path.join(HERE, 'test_main.asm'),
                                  [paths.MATH])
        self.img = Emu._image
        self.sym = self.img.sym
        self.cpu = CPU(in_port=self._in, out_port=self._out)
        self.img.load_into(self.cpu)
        self.keys = []
        self.budget = None
        self.out_of_time = False
        self.out = []
        self.cycles = 0
        self.tape = None                # as reference.Basic.tape
        self._tape_result = 0xFF
        self._call('BINIT')

    def _call(self, name, what=''):
        try:
            self.cycles += self.cpu.call(self.sym[name],
                                         max_cycles=4 * 10**9, sp=STACK)
        except RuntimeError as ex:
            raise RuntimeError('%s %r: %s, in %s' % (
                name, what, ex, self.where(self.cpu.pc))) from None

    def where(self, pc):
        """The label at or before pc, and the distance."""
        best = max(((a, n) for n, a in self.sym.items()
                    if a <= pc and 0x1000 <= a < 0x8000), default=(0, '?'))
        return '%s+%d' % (best[1], pc - best[0])

    # -- state, as reference.Basic names it
    @property
    def mode(self):
        return MODES[self.cpu.mem[self.sym['MODE']]]

    @mode.setter
    def mode(self, m):
        self.cpu.mem[self.sym['MODE']] = MODES.index(m)

    @property
    def plen(self):
        return self.cpu.read16(self.sym['PLEN'])

    @property
    def ram(self):
        return bytearray(self.cpu.read(self.sym['IMG'], B.MEM_SIZE))

    # -- the hooks
    def _out(self, port, a):
        if port == 0xF0:
            raw = self.cpu.read(self.cpu.hl, 24)
            self.out.append(''.join(SHOWN.get(b, '?') for b in raw))
        elif port == 0xF3:              # TAPE: K_NI unless self.tape
            self._tape_result = 0xFF
            if self.tape:
                name = B.decode(bytes(self.cpu.read(self.cpu.de, 7))
                                .rstrip(b'\0'))
                try:
                    self.tape(a, name, self.cpu.hl)
                    self._tape_result = 0
                except B.Err as ex:
                    self._tape_result = ex.code

    def _in(self, port):
        if port == 0xF3:
            return self._tape_result
        if port == 0xF1:
            if not self.keys:
                return 2
            typed = self.keys.pop(0)
            if typed is None:
                return 1
            self._text(typed)
            return 0
        if port == 0xF2:
            self.count += 1
            if self.budget and self.count > self.budget:
                self.out_of_time = True
                return 1
            return 0
        return 0xFF

    def _text(self, text):
        k = keys(text)
        if len(k) > 127:
            raise B.Err(1)
        self.cpu.load(self.sym['TEXT'], bytes(k + [0]))

    # -- reference.Basic's interface
    def new(self):
        self._call('BNEW')

    def load_program(self, body):
        self.new()
        self.cpu.load(self.sym['IMG'] + B.PROG, bytes(body))
        self.cpu.write16(self.sym['PLEN'], len(body))

    def enter(self, text):
        self._text(text)
        self._call('BENTER', text)
        if self.cpu.flag(1):
            raise B.Err(self.cpu.a)

    def command(self, text):
        self.out, self.count = [], 0
        self._text(text)
        self._call('BCMD', text)
        if self.cpu.mem[self.sym['BSTAT']] == 1:
            raise NotImplementedError(text)
        return self.out


# ------------------------------------------------------------ side by side

def image(ram):
    """The compared part of the RAM image."""
    return bytes(ram[:B.STACKS]) + bytes(ram[B.AV:B.MEM_SIZE])


def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return None


def step(ref, emu, what, arg, keys_=()):
    """Do one thing to both; a description of the first difference, or
    None."""
    results = []
    for m in (ref, emu):
        m.keys = list(keys_)
        try:
            if what == 'enter':
                m.enter(arg)
                results.append(('ok', None))
            elif what == 'new':
                m.new()
                results.append(('ok', None))
            else:
                results.append(('out', m.command(arg)))
        except B.Err as ex:
            results.append(('err', ex.code))
        except NotImplementedError:
            results.append(('todo', None))
    if results[0] != results[1]:
        return '%s %r:\n  ref %r\n  8085 %r' % (what, arg, results[0],
                                                 results[1])
    a, b = image(ref.ram), image(emu.ram)
    if a != b:
        i = first_diff(a, b)
        off = i if i < B.STACKS else i - B.STACKS + B.AV
        return '%s %r: RAM differs at %d: ref %s, 8085 %s' % (
            what, arg, off, a[i:i + 8].hex(), b[i:i + 8].hex())
    if ref.mode != emu.mode:
        return '%s %r: mode ref %s, 8085 %s' % (what, arg, ref.mode, emu.mode)
    return None


def side_by_side_corpus(path):
    """Every line of a corpus typed into both machines."""
    with open(path, encoding='utf-8') as f:
        text = f.read()
    ref, emu = B.Basic(), Emu()
    ref.budget = emu.budget = 20000     # an endless loop typed (UC03)
    n = bad = 0
    for tid, lines in M.entries(text):
        if any(re.match(r'^\d+ ?\S', ln) for ln in lines):
            for m in (ref, emu):
                m.new()
        for k, ln in enumerate(lines):
            if ln.startswith('> ') or re.fullmatch(
                    r'(RUN|LIST)( \S+)?|NEW|CLEAR|MEM', ln.strip()):
                d = step(ref, emu, 'command', ln.lstrip('> ').strip(),
                         B.typed_after(lines, k))
            elif re.match(r'^\d+ ?\S', ln):
                d = step(ref, emu, 'enter', ln)
            elif ln.startswith('(') and 'NEW' in ln:
                d = step(ref, emu, 'new', None)
            else:
                continue
            n += 1
            if d:
                bad += 1
                print('%s %s' % (tid, d))
    print('%-18s %d lines side by side, %d differ' % (
        os.path.basename(path), n, bad))
    return bad


def side_by_side_programs():
    """Every book program loaded and run in both, as check.py runs it."""
    spec = importlib.util.spec_from_file_location(
        'check', os.path.join(paths.PROGRAMS, 'check.py'))
    C = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(C)
    files = sorted(f for f in glob.glob(os.path.join(paths.PROGRAMS, '*',
                                                     '*.bas'))
                   if os.path.basename(f) != 'driver.bas')
    bad = 0
    for path in files:
        here = os.path.dirname(path)
        lines, meta = C.parse(path)
        ref, emu = B.Basic(), Emu()
        d = None
        for m in (ref, emu):
            m.mode = meta['mode']
            m.budget = C.BUDGET
        first = ['driver.bas'] if meta['driver'] else []
        for f in first + meta['uses']:
            for ln in C.parse(os.path.join(here, f))[0]:
                d = d or step(ref, emu, 'enter', ln)
        for ln in lines:
            d = d or step(ref, emu, 'enter', ln)
        d = d or step(ref, emu, 'command', 'RUN', meta['keys'])
        if d:
            bad += 1
            print('%s: %s' % (os.path.relpath(path, paths.PC1211_BASIC), d))
    print('%d programs side by side, %d differ' % (len(files), bad))
    return bad


def side_by_side_tape():
    """The tape statements parsed alike: both machines get a tape that
    records its calls (and fails on the name ERR, error 5), and the
    calls, displays and RAM are compared."""
    cases = [
        (['10 A=1'], 'CSAVE "PROG-1"'), ([], 'CSAVE "ABCDEFGHI"'),
        ([], 'CSAVE 5'), ([], 'CSAVE'), ([], 'CLOAD "X"'),
        ([], 'CLOAD? "X"'), ([], 'CLOAD "X":A=2'), ([], 'CLOAD "X" 3'),
        ([], 'A$="NAME":CSAVE A$'), ([], 'CSAVE "ERR"'),
        ([], 'PRINT #"D"'), ([], 'PRINT# "D";A(5)'), ([], 'INPUT#"D";Z'),
        ([], 'INPUT #"D";B$'), ([], 'PRINT #"D";A(300)'),
        ([], 'PRINT #"D";5'), ([], 'INPUT #"ERR"'),
        (['10 A=1:CHAIN "P"', '20 PRINT 2'], 'RUN'),
        (['10 CHAIN "P",20', '20 PRINT 2'], 'RUN'),
        (['10 "L" PRINT 1:END', '20 CHAIN "P","L"'], 'RUN 20'),
        (['10 B$="L":CHAIN "P",B$', '20 "L" PRINT 3'], 'RUN'),
        (['10 CHAIN "P",99'], 'RUN'), (['10 CSAVE "X"'], 'RUN'),
        (['10 CLOAD? "X"'], 'RUN'), (['10 PRINT #"D";C:PRINT 1'], 'RUN'),
        (['10 INPUT #"ERR"'], 'RUN'), (['10 PRINT 1'], 'CHAIN "P"'),
        (['10 PRINT 1', '20 PRINT 2'], 'CHAIN "P",20'),
    ]
    bad = 0
    for lines, cmd in cases:
        ref, emu = B.Basic(), Emu()
        calls = {}
        for m in (ref, emu):
            log = calls[id(m)] = []

            def tape(op, name, cell, log=log):
                log.append((op, name, cell))
                if name == 'ERR':
                    raise B.Err(5)
            m.tape = tape
            m.budget = 2000
        d = None
        for ln in lines:
            d = d or step(ref, emu, 'enter', ln)
        d = d or step(ref, emu, 'command', cmd)
        if not d and calls[id(ref)] != calls[id(emu)]:
            d = 'calls: ref %r, 8085 %r' % (calls[id(ref)], calls[id(emu)])
        if d:
            bad += 1
            print('tape %r: %s' % (cmd, d))
    print('%d tape statements side by side, %d differ' % (len(cases), bad))
    return bad


# ------------------------------------------------------------ random lines

ATOMS = ['1', '2', '0', '2.5', '.5', '1E5', '1E-3', '3E99', '99999', '123456',
         'A', 'B', 'C', 'W', 'A$', 'B$', 'A(27)', 'A$(28)', 'A(I)', 'I',
         'π', '"AB"', '"X"', '""', '"ABCDEFGHIJ"']
OPS = ['+', '-', '*', '/', '^', '=', '<', '>', '<=', '>=', '<>']
FUNCS = ['SIN', 'COS', 'TAN', 'ASN', 'ACS', 'ATN', 'LOG', 'LN', 'EXP', 'INT',
         'ABS', 'SGN', 'DEG', 'DMS', '√']


def rand_expr(rnd, depth=0):
    """Mostly well formed, sometimes not: an operand missing, a stray
    parenthesis, a function with no parenthesis, implicit products."""
    r = rnd.random()
    if depth > 3 or r < 0.35:
        t = rnd.choice(ATOMS)
    elif r < 0.55:
        t = rand_expr(rnd, depth + 1) + rnd.choice(OPS) + rand_expr(rnd, depth + 1)
    elif r < 0.65:
        t = '(' + rand_expr(rnd, depth + 1) + rnd.choice([')', ')', ''])
    elif r < 0.75:
        t = rnd.choice(FUNCS) + rnd.choice(['', ' ', '(']) + rand_expr(rnd, depth + 1)
    elif r < 0.82:
        t = rnd.choice(['-', '+']) + rand_expr(rnd, depth + 1)
    elif r < 0.9:
        t = rnd.choice(['A', 'B', '2', 'π']) + rnd.choice(['A', 'B', 'π', 'C'])
    else:
        t = rand_expr(rnd, depth + 1) + rnd.choice(['', ')', ',', '1', '(', '"'])
    return t


def rand_statement(rnd, nlines):
    e = lambda: rand_expr(rnd)
    line = lambda: str(rnd.choice(range(10, 10 * nlines + 20, 10)))
    var = lambda: rnd.choice(['A', 'B', 'C', 'A$', 'B$', 'A(30)', 'A$(31)', 'W'])
    forms = [
        lambda: var() + '=' + e(),
        lambda: 'LET ' + var() + '=' + e() + ',' + var() + '=' + e(),
        lambda: 'PRINT ' + e(),
        lambda: 'PRINT ' + e() + rnd.choice([',', ';']) + e(),
        lambda: 'PRINT ' + e() + ';' + rnd.choice(['A', 'B$', '"Z"', '1']) + ';' + rnd.choice(['C', '"Q"', '2']),
        lambda: 'PAUSE ' + e(),
        lambda: 'PRINT',
        lambda: 'IF ' + e() + ' PRINT ' + e(),
        lambda: 'IF ' + e() + rnd.choice([' THEN ', ' GOTO ']) + line(),
        lambda: 'IF A$="AB" LET B=' + e(),
        lambda: 'GOTO ' + line(),
        lambda: 'GOSUB ' + line(),
        lambda: 'RETURN',
        lambda: 'FOR I=' + e() + ' TO ' + rnd.choice(['3', '2.9', '0', '-2', '999', '1000', 'A']) + rnd.choice(['', ' STEP 1', ' STEP -1', ' STEP 0', ' STEP 2.5']),
        lambda: 'NEXT ' + rnd.choice(['I', 'J', '']),
        lambda: 'USING "' + rnd.choice(['###.##', '##', '#.##^', '####.', '']) + '"',
        lambda: 'USING',
        lambda: 'PRINT USING "##.#";' + e(),
        lambda: 'INPUT ' + rnd.choice(['A', 'A$', '"N=";B', '"S",B$', 'A,B']),
        lambda: rnd.choice(['END', 'STOP', 'CLEAR', 'BEEP 1', 'REM HI 1E5', 'RADIAN', 'DEGREE', 'GRAD']),
        lambda: '"' + rnd.choice(['L', 'AB']) + '"' + rnd.choice([':', ' ']) + 'PRINT ' + e(),
        lambda: rnd.choice(['P.', 'PR.', 'P RINT ', 'IN.', 'G.', 'GOS.', 'R.']) + e(),
    ]
    return rnd.choice(forms)()


def random_run(seed, n_cmd=400, n_prog=150):
    import random
    rnd = random.Random(seed)
    bad = 0
    ref, emu = B.Basic(), Emu()
    for _ in range(n_cmd):
        cmd = rnd.choice([rand_expr(rnd), rnd.choice(['A', 'B$', 'A(30)', 'A$(31)']) + '=' + rand_expr(rnd)])
        d = step_safe(ref, emu, 'command', cmd)
        if d:
            bad += 1
            print(d)
    for _ in range(n_prog):
        ref, emu = B.Basic(), Emu()
        nlines = rnd.randint(1, 6)
        nums = sorted(rnd.sample(range(10, 10 * nlines + 20, 10), nlines))
        prog = []
        for ln in nums:
            body = ':'.join(rand_statement(rnd, nlines)
                            for _ in range(rnd.randint(1, 3)))
            prog.append('%d %s' % (ln, body))
        typed = [rnd.choice(['1+2', '"X"', 'HELLO WORLD', '5', '', 'A*2'])
                 for _ in range(4)]
        typed = [t if t else None for t in typed]
        d = None
        for m in (ref, emu):
            m.budget = 300
        for ln in prog:
            d = d or step_safe(ref, emu, 'enter', ln)
        for cmd in ['RUN', 'LIST', 'MEM', 'A', 'RUN ' + str(nums[-1])]:
            d = d or step_safe(ref, emu, 'command', cmd, typed)
        if d:
            bad += 1
            print('program:\n  ' + '\n  '.join(prog) + '\n' + d)
    print('random lines (seed %d): %d commands, %d programs, %d differ' % (
        seed, n_cmd, n_prog, bad))
    return bad


def random_edits(seed, rounds=60):
    """Program editing and typing: lines replaced and deleted, spaces
    sprinkled into keywords, lines near the 80-step limit, the program
    area filled to error 4, every abbreviation of every keyword."""
    import random
    rnd = random.Random(seed)
    bad = 0

    def spaced(t):
        return ''.join(c + (' ' if rnd.random() < 0.15 else '') for c in t)

    def report(d):
        nonlocal bad
        if d:
            bad += 1
            print(d)

    for _ in range(rounds):
        ref, emu = B.Basic(), Emu()
        for _ in range(40):
            n = rnd.choice(range(5, 80, 5))
            r = rnd.random()
            if r < 0.2:
                text = str(n)                                 # delete
            elif r < 0.3:
                text = str(n) + ' ' + ':'.join(['A=1'] * rnd.randint(15, 22))
            else:
                text = str(n) + ' ' + spaced(rand_statement(rnd, 8))
            report(step_safe(ref, emu, 'enter', text))
        for cmd in ['MEM', 'LIST', 'LIST 40', 'CLEAR', 'A(150)=5', 'A(200)=1']:
            report(step_safe(ref, emu, 'command', cmd))
    ref, emu = B.Basic(), Emu()                               # fill up
    for n in range(1, 40):
        report(step_safe(ref, emu, 'enter', '%d PRINT "%s"' % (
            n * 10, 'ABCDEFGHIJ' * 7)))
    report(step_safe(ref, emu, 'command', 'MEM'))
    report(step_safe(ref, emu, 'command', 'A(28)=1'))
    ref, emu = B.Basic(), Emu()                               # abbreviations
    for w in B.KEYWORDS:
        for k in range(1, len(w) + 1):
            report(step_safe(ref, emu, 'enter', '10 %s.A' % w[:k]))
            report(step_safe(ref, emu, 'command', 'LIST'))
            report(step_safe(ref, emu, 'command', '%s.' % w[:k]))
    print('random edits (seed %d): %d rounds, %d differ' % (seed, rounds,
                                                            bad))
    return bad


def step_safe(ref, emu, what, arg, keys_=()):
    """step, unless the reference itself cannot read the line (a Python
    exception: a malformed number literal)."""
    try:
        return step(ref, emu, what, arg, keys_)
    except (AttributeError, KeyError, IndexError, ValueError, TypeError):
        return None


if __name__ == '__main__':
    # --strict: an entry not yet replayed fails too, not only a difference
    v = '-v' in sys.argv
    strict = '--strict' in sys.argv
    bad = 0
    oracle_math = paths.ORACLES[2]
    corpora = paths.ORACLES[:2]
    B.Basic, Ref = Emu, B.Basic            # the replay builds an Emu
    try:
        for c, programs in [(c, True) for c in corpora] + [
                (oracle_math, False)]:
            _, differ, todo = B.replay(c, programs=programs, verbose=v)
            bad += differ + (todo if strict else 0)
    finally:
        B.Basic = Ref
    for c in corpora + [oracle_math]:
        bad += side_by_side_corpus(c)
    bad += side_by_side_programs()
    bad += side_by_side_tape()
    bad += random_run(1211)
    bad += random_edits(1211)
    sys.exit(1 if bad else 0)
