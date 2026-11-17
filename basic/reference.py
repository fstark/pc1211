#!/usr/bin/env python3
"""Reference implementation of the PC-1211 BASIC layer.

    python3 basic/reference.py           replay the corpora
    python3 basic/reference.py -v        also list every matching reading

Rules: basic/Language.md. Numbers are math/reference.py's, untouched: this
file never looks inside a number except to store it in a cell.

The machine is modelled with the structures the 8085 version will have:
the service manual's RAM map as bytes (program lines as one-byte tokens,
8-byte cells), and an evaluator with an explicit data stack and function
stack. The replay feeds the corpora line by line as typed on the machine
and compares every display.
"""

import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    'math_reference', os.path.join(HERE, '..', 'math', 'reference.py'))
M = importlib.util.module_from_spec(_spec)          # math/reference.py
_spec.loader.exec_module(M)
Err = M.Err

# ---------------------------------------------------------------- memory map
# Main RAM (service manual p.7): reserve program, the shared area (program
# up from PROG, flexible memories A(27).. down from TOP), W-Z, the stacks.
# A-V live in a separate 176-byte block (display-chip RAM, p.8).
RESERVE, PROG, TOP, WZ, STACKS, RAM_SIZE = 0, 48, 1472, 1472, 1504, 1536
AREA = TOP - PROG                         # 1424 steps

EOL = 0x0D                                # end of a stored line
STR_MARK = 0x01                           # byte 0 of a string cell

# ---------------------------------------------------------------- keywords
# One step each. The order matters only for period abbreviations: an
# abbreviation takes the first keyword in this order that starts with the
# typed letters (Language.md, section 2). It reproduces the manual's table
# (pp.98-102), e.g. D. DEBUG, DEG. DEGREE, IN. INPUT, CO. CONT, T. THEN.
KEYWORDS = [
    'AREAD', 'ABS', 'ASN', 'ACS', 'ATN',
    'BEEP',
    'CONT', 'CLEAR', 'CLOAD', 'CSAVE', 'CHAIN', 'COS',
    'DEBUG', 'DEGREE', 'DEG', 'DMS',
    'END', 'EXP',
    'FOR',
    'GOTO', 'GOSUB', 'GRAD',
    'INPUT', 'IF', 'INT',
    'LIST', 'LET', 'LN', 'LOG',
    'MEM',
    'NEXT', 'NEW',
    'PRINT', 'PAUSE',
    'RUN', 'RETURN', 'RADIAN', 'REM',
    'STOP', 'STEP', 'SIN', 'SGN',
    'THEN', 'TAN', 'TO',
    'USING',
]
TOK = {w: 0x80 + i for i, w in enumerate(KEYWORDS)}
# The machine's own characters outside 20H-5FH, one step each.
PI, SQR, EXPM = 0x7D, 0x7E, 0x7F         # π, √, the exponent marker
TOK['√'] = SQR
NAME = {v: k for k, v in TOK.items()}
FUNCTIONS = {TOK[f] for f in ('SIN', 'COS', 'TAN', 'ASN', 'ACS', 'ATN',
                              'LN', 'LOG', 'EXP', 'DEG', 'DMS', 'INT',
                              'ABS', 'SGN', '√')}


def tokenize(text):
    """A typed line (no line number) to its stored bytes, without EOL.
    Spaces outside strings are dropped, inside keywords too (BB11, BD07);
    keywords are taken longest first, or as a period abbreviation; letters,
    digits and signs are stored as characters, one step each (UB03)."""
    out, i = [], 0
    s = ''.join(c.upper() if c.isascii() else c for c in text)   # π stays π
    while i < len(s):
        c = s[i]
        if c == ' ':
            i += 1
            continue
        if c == '"':
            j = s.find('"', i + 1)
            j = len(s) if j < 0 else j + 1
            out += [ord(ch) for ch in s[i:j]]
            i = j
            continue
        if c == 'π':
            out.append(PI)
            i += 1
            continue
        if c == '√':
            out.append(SQR)
            i += 1
            continue
        if c.isdigit() or c == '.':
            m = re.match(r'[0-9.]*(?:E[+-]?[0-9]+)?', s[i:])
            for ch in m.group(0):
                out.append(EXPM if ch == 'E' else ord(ch))
            i += m.end()
            continue
        if c.isalpha():
            # letters ending in a period are an abbreviation: the first
            # keyword in table order that starts with them (P. and PR. are
            # PRINT, DEG. is DEGREE, not the function DEG)
            pre, j = letters(s, i)
            if j < len(s) and s[j] == '.':
                ab = next((w for w in KEYWORDS if w.startswith(pre)), None)
                if ab:
                    out.append(TOK[ab])
                    i = j + 1
                    continue
            # else the longest keyword; spaces inside it do not count (BD07)
            best = max(((w, keyword_end(s, i, w)) for w in KEYWORDS),
                       key=lambda m: (m[1] is not None, len(m[0])))
            if best[1] is not None:
                w, i = best
                out.append(TOK[w])
                if w == 'REM':
                    out += [ord(ch) for ch in s[i:]]
                    break
                continue
        out.append(ord(c))
        i += 1
    return out


def letters(s, i):
    """The letters from i, spaces skipped: (letters, index after)."""
    t = ''
    while i < len(s) and (s[i].isalpha() and s[i].isascii() or s[i] == ' '):
        t += s[i].strip()
        i += 1
    while i > 0 and s[i - 1] == ' ':
        i -= 1
    return t, i


def keyword_end(s, i, w):
    """Index after keyword w typed at i, spaces allowed inside, or None."""
    for ch in w:
        while i < len(s) and s[i] == ' ':
            i += 1
        if i >= len(s) or s[i] != ch:
            return None
        i += 1
    return i


def detokenize(body):
    """LIST form of stored bytes: a keyword is followed by one space and
    never preceded by one (UB04)."""
    t = ''
    for b in body:
        if b == PI:
            t += 'π'
        elif b == SQR:
            t += '√'
        elif b == EXPM:
            t += 'E'
        elif b >= 0x80:
            t += NAME[b] + ' '
        else:
            t += chr(b)
    return t


# ---------------------------------------------------------------- display

COLS = 24


def show_number(x):
    return M.display(x).rjust(COLS)


def show_string(s):
    return s[:COLS].ljust(COLS)


def show_error(code, line=None):
    """Code in column 8, then 16 dots; in a program `nn:` first (UB01)."""
    head = ('%d:' % line if line else '').ljust(7)
    return (head + str(code) + '.' * 16)[:COLS]


def show(v):
    return show_string(v) if isinstance(v, str) else show_number(v)


# ---------------------------------------------------------------- evaluator
# Priorities, manual p.27 (higher binds tighter). '(' and the A( marker
# have none: nothing reduces past them.
P_REL, P_ADD, P_MUL, P_NEG, P_POW, P_FN, P_IMP, P_POW3 = range(8)
DATA_STAGES = 10         # values, the current one included (BD01, BD02);
                         # the service manual's 8 stages plus, presumably,
                         # the two working registers
FUNC_STAGES = 16         # 15 for parentheses: one stage is the bottom
STACK_ERR = 1            # error code on overflow: open (Language.md)
TERMINATORS = {ord(':'), ord(','), ord(';'), EOL, TOK['THEN'], TOK['TO'],
               TOK['STEP']}


class Basic:
    """The PC-1211: RAM, angle mode, the program and its execution."""

    def __init__(self):
        self.ram = bytearray(RAM_SIZE)
        self.av = bytearray(22 * 8)
        self.mode = 'DEG'
        self.plen = 0                    # program bytes from PROG

    # ------------------------------------------------------------ cells
    def cell(self, n):
        """(buffer, offset) of memory n: 1-22 A-V, 23-26 W-Z, 27.. the
        flexible memories growing down from TOP. Error 4 when the cell
        would reach into the program (manual p.49)."""
        if 1 <= n <= 22:
            return self.av, (n - 1) * 8
        if 23 <= n <= 26:
            return self.ram, WZ + (n - 23) * 8
        if n >= 27:
            off = TOP - 8 * (n - 26)
            if off >= PROG + self.plen:
                return self.ram, off
        raise Err(4)

    def load(self, n, want_str):
        buf, o = self.cell(n)
        c = buf[o:o + 8]
        if not any(c):                   # a cleared cell reads as 0 or ""
            return '' if want_str else M.ZERO
        is_str = c[0] & 0x7F != 0
        if is_str != want_str:
            raise Err(1)                 # UB02
        if is_str:
            return bytes(c[1:]).split(b'\0')[0].decode('latin-1')
        neg, e = c[0] & 0x80 != 0, c[1] - 128
        man = int(c[2:8].hex())
        return (neg, e, man)

    def store(self, n, v):
        buf, o = self.cell(n)
        if isinstance(v, str):
            raw = v[:7].encode('latin-1')
            buf[o:o + 8] = bytes([STR_MARK]) + raw.ljust(7, b'\0')
            return v[:7]
        v = M.round10(v)
        neg, e, man = v
        if man == 0:
            buf[o:o + 8] = bytes(8)
        else:
            buf[o:o + 8] = (bytes([0x80 if neg else 0, e + 128])
                            + bytes.fromhex('%012d' % man))
        return v

    def clear(self):
        self.av[:] = bytes(len(self.av))
        self.ram[PROG + self.plen:STACKS] = bytes(STACKS - PROG - self.plen)

    def new(self):
        self.plen = 0
        self.ram[PROG:STACKS] = bytes(STACKS - PROG)
        self.av[:] = bytes(len(self.av))

    # ------------------------------------------------------------ program
    def lines(self):
        """(number, offset of the body, offset of the EOL) of each line."""
        p, end = PROG, PROG + self.plen
        while p < end:
            num = self.ram[p] << 8 | self.ram[p + 1]
            q = self.ram.index(EOL, p + 2)
            yield num, p + 2, q
            p = q + 1

    def enter(self, text):
        """A program line typed in PRO mode: insert, replace or delete,
        moving the lines after it (manual p.33)."""
        m = re.match(r'\s*(\d+)(.*)', text)
        num, body = int(m.group(1)), tokenize(m.group(2))
        if not 1 <= num <= 999:
            raise Err(1)
        new = bytes([num >> 8, num & 0xFF] + body + [EOL]) if body else b''
        at, old = PROG + self.plen, 0
        for n, b, e in self.lines():
            if n >= num:
                at = b - 2
                old = e + 1 - at if n == num else 0
                break
        if self.plen - old + len(new) > AREA:
            raise Err(4)
        end = PROG + self.plen
        tail = bytes(self.ram[at + old:end])
        self.ram[at:at + len(new) + len(tail)] = new + tail
        self.plen += len(new) - old

    def find(self, target):
        """Body offset of a line number, or of a label line `"AB"`."""
        for n, b, e in self.lines():
            if isinstance(target, str):
                if self.ram[b] == ord('"') and \
                        self.string_at(b)[0] == target:
                    return b
            elif n == target:
                return b
        raise Err(2)

    def line_of(self, p):
        for n, b, e in self.lines():
            if b <= p <= e:
                return n
        return None

    def string_at(self, p):
        """A string literal at p (on the opening quote): text, next p."""
        q = p + 1
        while self.ram[q] not in (ord('"'), EOL):
            q += 1
        txt = bytes(self.ram[p + 1:q]).decode('latin-1')
        return txt, q + 1 if self.ram[q] == ord('"') else q

    # ------------------------------------------------------------ evaluator
    def expr(self, p):
        """Evaluate the expression at p. Returns (value, p after it): p
        is left on a terminator (`:` `,` `;` EOL, a statement keyword or an
        unmatched `)`); the caller checks it is one it accepts.

        Two stacks, as the manual's trace (p.28): values, and operators,
        functions, unary signs and parentheses with their priority."""
        vals, ops = [], []
        r = self.ram

        def push_val(v):
            vals.append(v)
            if len(vals) > DATA_STAGES:
                raise Err(STACK_ERR)

        def push_op(kind, prio, arg=None):
            ops.append((kind, prio, arg))
            if len(ops) > FUNC_STAGES - 1:
                raise Err(STACK_ERR)

        def reduce_one():
            kind, _, arg = ops.pop()
            if kind == 'neg':
                vals[-1] = M.neg(num(vals[-1]))
            elif kind == 'fn':
                vals[-1] = M.FUNCS[NAME[arg]](self, num(vals[-1]))
            else:
                b = vals.pop()
                vals[-1] = binary(arg, vals[-1], b)

        def reduce_to(prio, right=False):
            while ops and ops[-1][1] is not None and \
                    (ops[-1][1] > prio if right else ops[-1][1] >= prio):
                reduce_one()

        expect = True
        while True:
            b = r[p]
            if expect:
                if b in (ord('-'), ord('+')):
                    if b == ord('-'):
                        push_op('neg', P_NEG)
                    p += 1
                elif b in FUNCTIONS:
                    push_op('fn', P_FN, b)
                    p += 1
                elif b == ord('('):
                    push_op('(', None)
                    p += 1
                else:
                    v, p = self.operand(p, push_op)
                    if v is not None:
                        push_val(v)
                        expect = False
                continue
            # after an operand
            if b == ord(')'):
                while ops and ops[-1][1] is not None:
                    reduce_one()
                if not ops:              # not ours: the caller's
                    break
                kind, _, arg = ops.pop()
                p += 1
                if kind == 'A(':
                    k = M.to_int(num(vals.pop()))
                    push_val(self.load(k, arg))
                continue
            op = binop_at(r, p)
            if op:
                txt, n = op
                if txt == '^':
                    top = ops[-1] if ops else None
                    pr = P_POW3 if top and (top[0] == 'imp' or
                                            top[1] == P_POW3) else P_POW
                    reduce_to(pr, right=True)
                else:
                    pr = {'+': P_ADD, '-': P_ADD, '*': P_MUL, '/': P_MUL}.get(
                        txt, P_REL)
                    reduce_to(pr)
                push_op('bin', pr, txt)
                p += n
                expect = True
                continue
            if b == PI or (chr(b).isalpha() and b < 0x80):
                # implicit multiplication: only before a variable or π (BB)
                reduce_to(P_IMP)
                push_op('bin', P_IMP, '*')
                ops[-1] = ('imp', P_IMP, '*')
                expect = True
                continue
            if b in TERMINATORS or b >= 0x80 and b not in FUNCTIONS:
                break
            raise Err(1)                 # a number, ( or a function (BB08..19)
        if expect:
            raise Err(1)
        while ops:                       # the end closes what is open (BD05)
            if ops[-1][1] is not None:
                reduce_one()
                continue
            kind, _, arg = ops.pop()
            if kind == 'A(':
                k = M.to_int(num(vals.pop()))
                push_val(self.load(k, arg))
        return vals[0], p

    def operand(self, p, push_op):
        """A number, string, π or variable at p. A( and A$( push their
        marker and return None: the index is an expression."""
        r = self.ram
        b = r[p]
        if b == PI:
            return M.PI, p + 1
        if b == ord('"'):
            return self.string_at(p)
        if chr(b).isdigit() or b == ord('.'):
            q, txt = p, ''
            while chr(r[q]).isdigit() or r[q] in (ord('.'), EXPM) or \
                    (r[q] in (ord('-'), ord('+')) and r[q - 1] == EXPM):
                txt += 'E' if r[q] == EXPM else chr(r[q])
                q += 1
            return M.literal(txt), q
        if b < 0x80 and chr(b).isalpha():
            s = r[p + 1] == ord('$')
            q = p + 1 + s
            if b == ord('A') and r[q] == ord('('):
                push_op('A(', None, s)
                return None, q + 1
            return self.load(b - 64, s), q
        raise Err(1)

    # ------------------------------------------------------------ statements
    def target(self, p):
        """An assignment target at p: (cell number, is string, p after)."""
        r = self.ram
        b = r[p]
        if not (b < 0x80 and chr(b).isalpha()):
            raise Err(1)
        s = r[p + 1] == ord('$')
        q = p + 1 + s
        if b == ord('A') and r[q] == ord('('):
            v, q = self.expr(q + 1)
            if r[q] != ord(')'):
                raise Err(1)
            return M.to_int(num(v)), s, q + 1
        return b - 64, s, q

    def assign(self, p):
        n, s, p = self.target(p)
        if self.ram[p] != ord('='):
            raise Err(1)
        v, p = self.expr(p + 1)
        if isinstance(v, str) != s:
            raise Err(1)                 # manual p.47
        return self.store(n, v), p

    def statement(self, p, out):
        """One statement at p. Returns (p after it, jump): jump is None,
        'END', or the body offset to continue at."""
        r = self.ram
        b = r[p]
        if b == TOK['LET']:
            b, p = r[p + 1], p + 1
        if b == TOK['REM']:
            return self.ram.index(EOL, p), None
        if b == TOK['PRINT']:
            return self.print_(p + 1, out)
        if b in (TOK['END'], TOK['STOP']):
            return p + 1, 'END'
        if b == TOK['GOTO']:
            v, p = self.expr(p + 1)
            return p, self.find(v if isinstance(v, str) else M.to_int(v))
        if b in (TOK['DEGREE'], TOK['RADIAN'], TOK['GRAD']):
            self.mode = {TOK['DEGREE']: 'DEG', TOK['RADIAN']: 'RAD',
                         TOK['GRAD']: 'GRAD'}[b]
            return p + 1, None
        if b == TOK['CLEAR']:
            self.clear()
            return p + 1, None
        if b >= 0x80:
            raise NotImplementedError(NAME[b])
        _, p = self.assign(p)
        return p, None

    def print_(self, p, out):
        """PRINT: one display. `,` splits it into two 12-column halves,
        `;` joins (layout rules: BC01, BC02, not read yet)."""
        items, seps = [], []
        while True:
            v, p = self.expr(p)
            items.append(v)
            if self.ram[p] in (ord(','), ord(';')):
                seps.append(chr(self.ram[p]))
                p += 1
                continue
            break
        if seps == [','] and len(items) == 2:
            half = [(M.display(v).rjust(12) if not isinstance(v, str)
                     else v[:12].ljust(12)) for v in items]
            out.append(half[0] + half[1])
        elif len(items) == 1:
            out.append(show(items[0]))
        else:
            out.append(show_string(''.join(
                v if isinstance(v, str) else M.display(v) for v in items)))
        return p, None

    def run_from(self, p, out):
        """Execute from body offset p until the end of the program, END,
        or an error (shown with its line, and the run stops)."""
        r = self.ram
        if r[p] == ord('"'):             # a label
            _, p = self.string_at(p)
        try:
            while p < PROG + self.plen:
                p, jump = self.statement(p, out)
                if jump == 'END':
                    return
                if jump is not None:
                    p = jump
                elif r[p] == ord(':'):
                    p += 1
                    continue
                elif r[p] == EOL:
                    p += 1
                    if p >= PROG + self.plen:
                        return
                    p += 2               # line number
                else:
                    raise Err(1)
                if r[p] == ord('"'):
                    _, p = self.string_at(p)
        except Err as ex:
            out.append(show_error(ex.code, self.line_of(p)))

    # ------------------------------------------------------------ RUN mode
    def command(self, text):
        """A line typed in RUN mode after `>`: the displays it produces."""
        out = []
        body = tokenize(text)
        if not body:
            return out
        buf = bytes(body + [EOL])
        b = body[0]
        try:
            if b == TOK['NEW']:
                self.new()
            elif b == TOK['CLEAR']:
                self.clear()
            elif b == TOK['MEM']:
                steps = AREA - self.plen
                out.append(show_string('%dSTEPS %dMEMORIES'
                                       % (steps, steps // 8)))
            elif b == TOK['LIST']:
                for n, bb, e in self.lines():
                    out.append(show_string('%d:' % n + detokenize(
                        self.ram[bb:e])))
            elif b == TOK['RUN']:
                lines = list(self.lines())
                if lines:
                    self.run_from(lines[0][1], out)
            elif b in (TOK['DEGREE'], TOK['RADIAN'], TOK['GRAD']):
                self.mode = {TOK['DEGREE']: 'DEG', TOK['RADIAN']: 'RAD',
                             TOK['GRAD']: 'GRAD'}[b]
            else:
                out.append(self.calculate(buf))
        except Err as ex:
            out.append(show_error(ex.code))
        return out

    def calculate(self, buf):
        """An expression or an assignment typed in RUN mode: the display.
        It is evaluated from the input buffer, placed here at the top of
        main RAM's stack page for want of a modelled buffer chip."""
        base = STACKS - len(buf)
        keep = bytes(self.ram[base:STACKS])
        self.ram[base:STACKS] = buf
        try:
            if self.is_assignment(base):
                v, p = self.assign(base)
            else:
                v, p = self.expr(base)
            if self.ram[p] != EOL:
                raise Err(1)
            return show(v)
        finally:
            self.ram[base:STACKS] = keep

    def is_assignment(self, p):
        """Whether the line at p starts with a target and `=`."""
        r = self.ram
        b = r[p]
        if not (b < 0x80 and chr(b).isalpha()):
            return False
        q = p + 1 + (r[p + 1] == ord('$'))
        if b == ord('A') and r[q] == ord('('):
            depth = 0
            while r[q] != EOL:
                depth += (r[q] == ord('(')) - (r[q] == ord(')'))
                q += 1
                if depth == 0:
                    break
        return r[q] == ord('=')


def num(v):
    if isinstance(v, str):
        raise Err(1)
    return v


def binop_at(r, p):
    """The binary operator at p, as (text, steps), or None."""
    c = chr(r[p]) if r[p] < 0x80 else ''
    if c in ('<', '>') and chr(r[p + 1]) in '=>' and c + chr(r[p + 1]) in \
            ('<=', '>=', '<>'):
        return c + chr(r[p + 1]), 2
    if c and c in '+-*/^=<>':
        return c, 1
    return None


def binary(op, a, b):
    if op in ('=', '<>', '<', '>', '<=', '>='):
        if isinstance(a, str) or isinstance(b, str):
            if not (isinstance(a, str) and isinstance(b, str)) or \
                    op not in ('=', '<>'):
                raise Err(1)
            c = 0 if a == b else 1
        else:
            c = M.compare(a, b)
        t = {'=': c == 0, '<>': c != 0, '<': c < 0, '>': c > 0,
             '<=': c <= 0, '>=': c >= 0}[op]
        return M.ONE if t else M.ZERO
    a, b = num(a), num(b)
    return {'+': M.add, '-': M.sub, '*': M.mul, '/': M.div,
            '^': M.power}[op](a, b)


# ------------------------------------------------------------ corpus replay

SKIP = {
    'UA01': 'power-on annunciators: machine layer',
    'UA02': 'angle mode after NEW: machine layer',
}


def unread(recorded):
    """An empty reading, bars included. An entry whose readings are all
    empty is still to be done; inside a read entry, an empty display
    between bars is a reading (UB05, B$ after CLEAR)."""
    return not recorded.strip().strip('|').strip()


def same(ours, recorded):
    """Full 24 columns when the reading has bars, else as math compares."""
    t = recorded.strip()
    if t.startswith('|') and t.endswith('|'):
        return ours == t[1:-1]
    return M.same(ours.strip(), recorded)


def replay(path, programs=True, verbose=False):
    """Replay one corpus on a machine kept across its entries (later
    entries reuse earlier memories, as on the real machine). An entry that
    types program lines starts with NEW. Returns (match, differ, todo)."""
    with open(path, encoding='utf-8') as f:
        text = f.read()
    m = Basic()
    ok = bad = todo = 0
    name = os.path.basename(path)
    for tid, lines in M.entries(text):
        if tid in SKIP:
            continue
        prog = [ln for ln in lines if re.match(r'^\d+ ?\S', ln)]
        if prog and not programs:
            continue
        if all(unread(ln[1:]) for ln in lines if ln.startswith('=')):
            continue                    # nothing read yet
        if prog:
            m.new()
        queue, cmd, shown = [], None, False
        try:
            for ln in lines:
                if ln.startswith('> '):
                    cmd = ln[2:].strip()
                    queue = m.command(cmd)
                    shown = bool(queue)
                elif re.match(r'^\d+ ?\S', ln):
                    m.enter(ln)
                elif re.fullmatch(r'(RUN|NEW|LIST|CLEAR|MEM)', ln.strip()):
                    cmd = ln.strip()
                    queue = m.command(cmd)
                    shown = bool(queue)
                elif ln.startswith('(') and 'NEW' in ln:
                    m.new()
                elif ln.startswith('='):
                    rec = ln[1:].strip()
                    got = queue.pop(0) if queue else None
                    if not rec or not shown:
                        continue        # unread, or a note on a command
                                        # that leaves no display (MC07)
                    if got is not None and same(got, rec):
                        ok += 1
                        if verbose:
                            print('%-5s %-30s |%s|' % (tid, cmd, got))
                    else:
                        bad += 1
                        print('%-5s %-30s machine %s\n%37s ours    %s' % (
                            tid, cmd, rec, '',
                            '|%s|' % got if got is not None else '(none)'))
        except NotImplementedError as ex:
            todo += 1
            if verbose:
                print('%-5s not yet: %s' % (tid, ex))
    print('%-18s %d match, %d differ, %d entries not yet' %
          (name, ok, bad, todo))
    return ok, bad, todo


if __name__ == '__main__':
    v = '-v' in sys.argv
    root = os.path.join(HERE, '..')
    bad = 0
    bad += replay(os.path.join(root, 'basic', 'Oracle_Basic.md'),
                  verbose=v)[1]
    bad += replay(os.path.join(root, 'machine', 'Oracle_Machine.md'),
                  verbose=v)[1]
    # the math corpus's typed lines through the real tokenizer and
    # evaluator (its programs need statements not written yet)
    bad += replay(os.path.join(root, 'math', 'Oracle_Math.md'),
                  programs=False, verbose=v)[1]
    sys.exit(1 if bad else 0)
