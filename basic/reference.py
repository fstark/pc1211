#!/usr/bin/env python3
"""Reference implementation of the PC-1211 BASIC layer.

    python3 basic/reference.py           replay the corpora
    python3 basic/reference.py -v        also list every matching reading
    python3 basic/reference.py --strict  an entry not yet replayed fails too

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
# up from PROG, flexible memories A(27).. down from TOP), W-Z, the GOSUB
# and FOR stacks. Above it, standing for the display chips' RAM (p.8): the
# 80-step input buffer and A-V. One address space, so the evaluator reads
# a typed line and a program line alike.
RESERVE, PROG, TOP, WZ, STACKS, RAM_SIZE = 0, 48, 1472, 1472, 1504, 1536
AREA = TOP - PROG                         # 1424 steps
GOSUB_STK, GOSUB_ENTRY = STACKS, 2        # 4 return addresses
FOR_STK, FOR_ENTRY = STACKS + 8, 6        # 4 loops (layout: for_)
DEPTH = 4
INBUF, INBUF_SIZE = RAM_SIZE, 80
AV = INBUF + INBUF_SIZE                   # A-V, 22 cells
MEM_SIZE = AV + 22 * 8

EOL = 0x00                                # end of a stored line
STR_MARK = 0x01                           # byte 0 of a string cell

# ---------------------------------------------------------------- characters
# The PC-1211's own codes, as its tape files carry them (wav2bin's CodeOld
# table, shared with the later "old BASIC" pockets; docs/wav2bin.c). A
# line number is E0H plus the hundreds, then the tens and units in BCD (the
# real tapes in basic/programs/tape); a line ends in 00H.
CHARS = {0x11: ' ', 0x12: '"', 0x13: '?', 0x14: '!', 0x15: '#', 0x16: '%',
         0x17: '¥', 0x18: '$', 0x19: 'π', 0x1A: '√', 0x1B: ',', 0x1C: ';',
         0x1D: ':', 0x1E: '@', 0x1F: '&',
         0x30: '(', 0x31: ')', 0x32: '>', 0x33: '<', 0x34: '=', 0x35: '+',
         0x36: '-', 0x37: '*', 0x38: '/', 0x39: '^',
         0x4A: '.', 0x4C: '█', 0x4D: '~', 0x4E: '_'}
CHARS.update({0x40 + i: str(i) for i in range(10)})
CHARS.update({0x51 + i: chr(65 + i) for i in range(26)})
CODE = {c: b for b, c in CHARS.items()}
PI, SQR, EXPM = 0x19, 0x1A, 0x4B          # π, √, the exponent marker
# A display's codes as text: the characters, the exponent marker as E.
SHOWN = dict(CHARS)
SHOWN[EXPM] = 'E'
# In text, an E right after digits and before digits is the exponent
# marker (`1E8`); elsewhere E is the letter (`2E` is 2 times E). The EXP
# key anywhere else is written ᴇ: `ᴇ-9` is 1E-9, `1ᴇ` is 1 then EXP.
EXP_KEY = 'ᴇ'


def is_letter(b):
    return 0x51 <= b <= 0x6A


def is_digit(b):
    return 0x40 <= b <= 0x49


def decode(raw):
    return ''.join(CHARS.get(b, '?') for b in raw)


def encode(text):
    return bytes(CODE[c] for c in text)


# ---------------------------------------------------------------- keywords
# One step each, at the codes of the tape files. The order of the list
# matters only for period abbreviations: an abbreviation takes the first
# keyword in this order that starts with the typed letters (Language.md,
# section 2). It reproduces the manual's table (pp.98-102), e.g. D. DEBUG,
# DEG. DEGREE, IN. INPUT, CO. CONT, T. THEN.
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
_CODES = {
    0x90: 'TO', 0x91: 'STEP', 0x92: 'THEN',
    0xA0: 'SIN', 0xA1: 'COS', 0xA2: 'TAN', 0xA3: 'ASN', 0xA4: 'ACS',
    0xA5: 'ATN', 0xA6: 'EXP', 0xA7: 'LN', 0xA8: 'LOG', 0xA9: 'INT',
    0xAA: 'ABS', 0xAB: 'SGN', 0xAC: 'DEG', 0xAD: 'DMS',
    0xB0: 'RUN', 0xB1: 'NEW', 0xB2: 'MEM', 0xB3: 'LIST', 0xB4: 'CONT',
    0xB5: 'DEBUG', 0xB6: 'CSAVE', 0xB7: 'CLOAD',
    0xC0: 'GRAD', 0xC1: 'PRINT', 0xC2: 'INPUT', 0xC3: 'RADIAN',
    0xC4: 'DEGREE', 0xC5: 'CLEAR',
    0xD0: 'IF', 0xD1: 'FOR', 0xD2: 'LET', 0xD3: 'REM', 0xD4: 'END',
    0xD5: 'NEXT', 0xD6: 'STOP', 0xD7: 'GOTO', 0xD8: 'GOSUB', 0xD9: 'CHAIN',
    0xDA: 'PAUSE', 0xDB: 'BEEP', 0xDC: 'AREAD', 0xDD: 'USING',
    0xDE: 'RETURN',
}
TOK = {w: b for b, w in _CODES.items()}
assert sorted(TOK) == sorted(KEYWORDS)
# The tape statements (manual pp.77-83) as the operations basic hands to
# the machine layer, which saves and loads (machine/Machine.md section 10).
CSAVE, CLOAD, CLOAD_V, CHAIN, PRINT_H, INPUT_H = 1, 2, 3, 4, 5, 6
RELATIONS = {'>=': 0x82, '<=': 0x83, '<>': 0x84}     # one step each
TOK.update(RELATIONS)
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
            out += list(encode(s[i:j]))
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
        if c == EXP_KEY:                 # the EXP key typed first: 1E..
            out.append(EXPM)
            i += 1
            continue
        if c.isdigit() or c == '.':
            m = re.match(r'[0-9.]*(?:E[+-]?[0-9]+)?', s[i:])
            for ch in m.group(0):
                out.append(EXPM if ch == 'E' else CODE[ch])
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
                    out += list(encode(s[i:]))
                    break
                continue
        if c in '<>':                    # <= >= <> are one step each
            j = i + 1
            while j < len(s) and s[j] == ' ':
                j += 1
            if j < len(s) and c + s[j] in RELATIONS:
                out.append(RELATIONS[c + s[j]])
                i = j + 1
                continue
        if c not in CODE:
            raise Err(1)
        out.append(CODE[c])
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
        elif b in RELATIONS.values():
            t += NAME[b]
        elif b >= 0x80:
            t += NAME[b] + ' '
        else:
            t += CHARS[b]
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
DATA_STAGES = 9          # values, the current one included (BD01, BD02):
                         # the service manual's 8 stages and the value
                         # being built
FUNC_STAGES = 16         # 15 parentheses (BD03, BD04): one stage is the bottom
STACK_ERR = 1            # error code on overflow (BD02, BD04)
TERMINATORS = {CODE[':'], CODE[','], CODE[';'], EOL, TOK['THEN'], TOK['TO'],
               TOK['STEP']}


class Basic:
    """The PC-1211: RAM, angle mode, the program and its execution."""

    def __init__(self):
        self.ram = bytearray(MEM_SIZE)
        self.mode = 'DEG'
        self.plen = 0                    # program bytes from PROG
        self.mask = None                 # the USING mask, None for none
        self.gosubs = self.fors = 0      # stack depths
        self.keys = []                   # lines typed at INPUT (replay)
        self.budget = None               # statements per RUN, for tools
        self.out_of_time = False
        self.debug = False               # DEBUG: stop leaving a line
        self.tape = None                 # the machine layer's tape: a
        # function (operation, name, cell) raising Err; None: not written

    # ------------------------------------------------------------ cells
    def cell(self, n):
        """(buffer, offset) of memory n: 1-22 A-V, 23-26 W-Z, 27.. the
        flexible memories growing down from TOP. Error 4 when the cell
        would reach into the program (manual p.49)."""
        if 1 <= n <= 22:
            return self.ram, AV + (n - 1) * 8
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
            return decode(bytes(c[1:]).split(b'\0')[0])
        neg, e = c[0] & 0x80 != 0, c[1] - 128
        man = int(c[2:8].hex())
        return (neg, e, man)

    def store(self, n, v):
        buf, o = self.cell(n)
        if isinstance(v, str):
            raw = encode(v[:7])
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
        self.ram[AV:MEM_SIZE] = bytes(MEM_SIZE - AV)
        self.ram[PROG + self.plen:STACKS] = bytes(STACKS - PROG - self.plen)

    def new(self):
        self.plen = 0
        self.ram[PROG:STACKS] = bytes(STACKS - PROG)
        self.ram[AV:MEM_SIZE] = bytes(MEM_SIZE - AV)

    def load_program(self, body):
        """NEW, then the program memory holds body, a program's bytes
        with its end mark, as CLOAD leaves it (machine/tape.py)."""
        self.new()
        self.ram[PROG:PROG + len(body)] = bytes(body)
        self.plen = len(body)

    # ------------------------------------------------------------ program
    def lines(self):
        """(number, offset of the body, offset of the EOL) of each line."""
        p, end = PROG, PROG + self.plen
        while p < end:
            num = bcd(self.ram[p] & 0x0F) * 100 + bcd(self.ram[p + 1])
            q = self.ram.index(EOL, p + 2)
            yield num, p + 2, q
            p = q + 1

    def enter(self, text):
        """A program line typed in PRO mode: insert, replace or delete,
        moving the lines after it (manual p.33)."""
        m = re.match(r'\s*(\d+)(.*)', text)
        num, body = int(m.group(1)), tokenize(m.group(2))
        if not 1 <= num <= 999 or len(body) + 3 > INBUF_SIZE:
            raise Err(1)
        new = bytes([0xE0 | num // 100, num // 10 % 10 << 4 | num % 10] + body
                    + [EOL]) if body else b''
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

    def find(self, v):
        """Body offset of the line a GOTO, GOSUB, RUN or LIST value names:
        a line number 1-999, or a string naming a label (`"AB"` heading a
        line), first 7 characters. Error 2 if there is none (manual
        pp.61-62)."""
        if not isinstance(v, str):
            v = M.to_int(v)
            if not 1 <= v <= 999:
                raise Err(2)
        for n, b, e in self.lines():
            if isinstance(v, str):
                if self.ram[b] == CODE['"'] and \
                        self.string_at(b)[0][:7] == v[:7]:
                    return b
            elif n == v:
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
        while self.ram[q] not in (CODE['"'], EOL):
            q += 1
        txt = decode(self.ram[p + 1:q])
        return txt, q + 1 if self.ram[q] == CODE['"'] else q

    # ------------------------------------------------------------ evaluator
    def expr(self, p, condition=False):
        """Evaluate the expression at p. Returns (value, p after it): p
        is left on a terminator (`:` `,` `;` EOL, a statement keyword or an
        unmatched `)`); the caller checks it is one it accepts. Strings
        compare only in an IF condition (BC09, BC12).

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
                vals[-1] = binary(arg, vals[-1], b, condition)

        def reduce_to(prio, right=False):
            while ops and ops[-1][1] is not None and \
                    (ops[-1][1] > prio if right else ops[-1][1] >= prio):
                reduce_one()

        expect = True
        while True:
            b = r[p]
            if expect:
                if b in (CODE['-'], CODE['+']):
                    if b == CODE['-']:
                        push_op('neg', P_NEG)
                    p += 1
                elif b in FUNCTIONS:
                    push_op('fn', P_FN, b)
                    p += 1
                elif b == CODE['(']:
                    push_op('(', None)
                    p += 1
                else:
                    v, p = self.operand(p, push_op)
                    if v is not None:
                        push_val(v)
                        expect = False
                continue
            # after an operand
            if b == CODE[')']:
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
            if b == PI or is_letter(b):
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
        while ops:                       # the end closes what is open (BD05, BD06)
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
        if b == CODE['"']:
            return self.string_at(p)
        if is_digit(b) or b in (CODE['.'], EXPM):
            q, txt = p, ''
            while is_digit(r[q]) or r[q] in (CODE['.'], EXPM) or \
                    (r[q] in (CODE['-'], CODE['+']) and r[q - 1] == EXPM):
                txt += 'E' if r[q] == EXPM else CHARS[r[q]]
                q += 1
            if txt.startswith('E'):      # no mantissa: 1 (the book's E-9,
                txt = '1' + txt          # E26, E10)
            return M.literal(txt), q
        if is_letter(b):
            s = r[p + 1] == CODE['$']
            q = p + 1 + s
            if b == CODE['A'] and r[q] == CODE['(']:
                push_op('A(', None, s)
                return None, q + 1
            return self.load(b - 0x50, s), q
        raise Err(1)

    # ------------------------------------------------------------ statements
    def target(self, p):
        """An assignment target at p: (cell number, is string, p after)."""
        r = self.ram
        b = r[p]
        if not is_letter(b):
            raise Err(1)
        s = r[p + 1] == CODE['$']
        q = p + 1 + s
        if b == CODE['A'] and r[q] == CODE['(']:
            v, q = self.expr(q + 1)
            if r[q] != CODE[')']:
                raise Err(1)
            return M.to_int(num(v)), s, q + 1
        return b - 0x50, s, q

    def assign(self, p):
        n, s, p = self.target(p)
        if self.ram[p] != CODE['=']:
            raise Err(1)
        v, p = self.expr(p + 1)
        if isinstance(v, str) != s:
            raise Err(1)                 # manual p.47
        return self.store(n, v), p

    def statement(self, p, out):
        """One statement at p. Returns where to go on: the `:` or EOL
        after it, the body of a line jumped to, or None to stop."""
        r = self.ram
        if r[p] == CODE['"']:             # a label heads the line; `:` may
            _, p = self.string_at(p)     # follow it, or nothing (BC25)
            if r[p] in (CODE[':'], EOL):
                return p
        b = r[p]
        if b == TOK['LET']:
            return self.let(p + 1)
        op, q = self.tape_op(p)
        if op in (CSAVE, CLOAD, CLOAD_V):
            raise Err(1)                 # typed only (manual pp.77-79)
        if op:
            return self.tape_(op, q)
        if b == TOK['REM']:
            return r.index(EOL, p)
        if b in (TOK['PRINT'], TOK['PAUSE']):
            return self.print_(p + 1, out)
        if b == TOK['USING']:
            return self.using_(p + 1)
        if b == TOK['END']:
            return None
        if b == TOK['STOP']:             # manual p.70; CONT is machine's
            out.append(show_string('BREAK AT %d' % self.line_of(p)))
            return None
        if b == TOK['GOTO']:
            v, p = self.expr(p + 1)
            return self.find(v)
        if b == TOK['GOSUB']:
            v, p = self.expr(p + 1)
            target = self.find(v)
            if self.gosubs == DEPTH:
                raise Err(3)
            put16(r, GOSUB_STK + GOSUB_ENTRY * self.gosubs, p)
            self.gosubs += 1
            return target
        if b == TOK['RETURN']:
            if not self.gosubs:
                raise Err(3)
            self.gosubs -= 1
            return get16(r, GOSUB_STK + GOSUB_ENTRY * self.gosubs)
        if b == TOK['IF']:
            return self.if_(p + 1, out)
        if b == TOK['FOR']:
            return self.for_(p + 1)
        if b == TOK['NEXT']:
            return self.next_(p + 1)
        if b == TOK['INPUT']:
            return self.input_(p + 1, out)
        if b in (TOK['DEGREE'], TOK['RADIAN'], TOK['GRAD']):
            self.mode = {TOK['DEGREE']: 'DEG', TOK['RADIAN']: 'RAD',
                         TOK['GRAD']: 'GRAD'}[b]
            return p + 1
        if b == TOK['CLEAR']:
            self.clear()
            return p + 1
        if b == TOK['AREAD']:            # takes a DEF key's display: the
            _, _, p = self.target(p + 1)  # replay has none (machine layer)
            return p
        if b == TOK['BEEP']:             # the sound is the machine layer's
            _, p = self.expr(p + 1)
            return p
        if b >= 0x80:
            raise NotImplementedError(NAME[b])
        return self.let(p)

    def tape_op(self, p):
        """The tape statement whose keyword is at p: (operation, p after
        it and its `?` or `#`), or (None, p)."""
        r = self.ram
        b = r[p]
        if b == TOK['CSAVE']:
            return CSAVE, p + 1
        if b == TOK['CHAIN']:
            return CHAIN, p + 1
        if b == TOK['CLOAD']:
            if r[p + 1] == CODE['?']:
                return CLOAD_V, p + 2
            return CLOAD, p + 1
        if b in (TOK['PRINT'], TOK['INPUT']) and r[p + 1] == CODE['#']:
            return (PRINT_H if b == TOK['PRINT'] else INPUT_H), p + 2
        return None, p

    def tape_(self, op, p):
        """CSAVE, CLOAD, CLOAD? "name"; CHAIN "name" [, line or label];
        PRINT#, INPUT# "name" [; v]. The name is a string, its first 7
        characters kept; v names the first memory (A or A$ by default,
        error 4 past the memories). The machine layer does the rest
        (self.tape). CHAIN runs the program loaded from its start or the
        line named, the stacks emptied as RUN does. Returns where to go on,
        as statement does."""
        r = self.ram
        v, p = self.expr(p)
        if not isinstance(v, str):
            raise Err(1)
        cell, target = 1, None
        if op == CHAIN and r[p] == CODE[',']:
            target, p = self.expr(p + 1)
        elif op in (PRINT_H, INPUT_H) and r[p] == CODE[';']:
            cell, _, p = self.target(p + 1)
            self.cell(cell)
        if r[p] not in (CODE[':'], EOL):
            raise Err(1)
        if self.tape is None:
            raise NotImplementedError('tape')
        self.tape(op, v[:7], cell)
        if op != CHAIN:
            return p
        self.gosubs = self.fors = 0
        if target is not None:
            return self.find(target)
        return PROG + 2 if self.plen else None

    def let(self, p):
        """Assignments, several separated by commas (manual p.53)."""
        while True:
            _, p = self.assign(p)
            if self.ram[p] != CODE[',']:
                return p
            p += 1

    def if_(self, p, out):
        """IF: a number is true when > 0, a string when not empty; false
        goes to the next line. THEN n is GOTO n (manual pp.62-63). The
        statements after the condition need LET: `IF A B=1` reads AB=1
        as the condition."""
        v, p = self.expr(p, condition=True)
        true = v != '' if isinstance(v, str) else (not v[0] and v[2] != 0)
        if not true:
            return self.ram.index(EOL, p)
        if self.ram[p] == TOK['THEN']:
            v, p = self.expr(p + 1)
            return self.find(v)
        return self.statement(p, out)

    def for_(self, p):
        """FOR v = a TO b [STEP c]: the limit and the step are kept as
        integers, at most 3 digits; step 0 is error 1 (manual p.66,
        BC04). An entry: where to loop back (2 bytes), the cell (1), limit
        and step as two 12-bit signed numbers (3)."""
        r = self.ram
        n, s, p = self.target(p)
        if s or r[p] != CODE['=']:
            raise Err(1)
        v, p = self.expr(p + 1)
        if r[p] != TOK['TO']:
            raise Err(1)
        lim, p = self.expr(p + 1)
        step = M.ONE
        if r[p] == TOK['STEP']:
            step, p = self.expr(p + 1)
        lim, step = loop_int(lim), loop_int(step)
        if step == 0:
            raise Err(1)
        if self.fors == DEPTH:
            raise Err(3)
        self.store(n, num(v))
        e = FOR_STK + FOR_ENTRY * self.fors
        put16(r, e, p)
        r[e + 2] = n
        r[e + 3:e + 6] = (((lim & 0xFFF) << 12) | (step & 0xFFF)).to_bytes(3, 'big')
        self.fors += 1
        return p

    def next_(self, p):
        """NEXT v: the innermost loop must be v's (else error 4; none at
        all is error 3). NEXT tests before it steps: if the variable has
        reached the limit the loop ends, else the step is added and the
        body runs again, even past the limit: FOR I=1 TO 3 leaves 3 (BC05),
        FOR I=1 TO 4 STEP 2 runs with 1, 3, 5 and leaves 5 (BC11). The body
        runs at least once (BC04)."""
        r = self.ram
        n = None
        if is_letter(r[p]):
            n, s, p = self.target(p)
        if not self.fors:
            raise Err(3)
        e = FOR_STK + FOR_ENTRY * (self.fors - 1)
        if n is not None and r[e + 2] != n:
            raise Err(4)
        x = int.from_bytes(r[e + 3:e + 6], 'big')
        lim, step = sign12(x >> 12), sign12(x & 0xFFF)
        n = r[e + 2]
        cur = self.load(n, False)
        c = M.compare(cur, M.from_int(lim))
        if c >= 0 if step > 0 else c <= 0:
            self.fors -= 1
            return p
        self.store(n, M.add(cur, M.from_int(step)))
        return get16(r, e)

    def input_(self, p, out):
        """INPUT [message ,|;] v, ...: each typed line is evaluated as an
        expression; a string variable takes the text as typed unless it
        starts with a quote. An error in the typed line shows with no line
        number and INPUT waits again: after CL the value is typed anew
        (BC10). ENTER alone skips the rest of the line (manual pp.54-56)."""
        r = self.ram
        while True:
            if r[p] == CODE['"']:
                _, p = self.string_at(p)
                if r[p] in (CODE[','], CODE[';']):
                    p += 1
            n, s, p = self.target(p)
            while True:
                if not self.keys:
                    raise NeedInput()
                typed = self.keys.pop(0)
                if typed is None:
                    return r.index(EOL, p)
                if s and not typed.startswith('"'):
                    v = typed
                    break
                try:
                    v = self.evaluate(tokenize(typed))
                    if isinstance(v, str) != s:
                        raise Err(1)
                    break
                except Err as ex:
                    out.append(show_error(ex.code))     # no line (BC10)
            self.store(n, v)
            if r[p] != CODE[',']:
                return p
            p += 1

    def using_(self, p):
        """USING "mask" sets the format of numbers, USING alone cancels
        it; it stays until the next USING (BC03). In PRINT, a `;` follows."""
        r = self.ram
        if r[p] == CODE['"']:
            self.mask, p = self.string_at(p)
        else:
            self.mask = None
        if r[p] == CODE[';']:
            p += 1
        return p

    def text(self, v):
        """A number for PRINT or PAUSE, under USING; a result typed in RUN
        mode is shown without it (BC33)."""
        if isinstance(v, str):
            return v
        return M.using(v, self.mask) if self.mask else M.display(v)

    def print_(self, p, out):
        """PRINT and PAUSE: one display. One number right-justified, a
        string left-justified; `,` puts two items in 12-column halves,
        numbers right, strings left; `;` joins from the left (manual
        pp.56-58; layout BC01, BC02)."""
        r = self.ram
        if r[p] == TOK['USING']:
            p = self.using_(p + 1)
        if r[p] in (CODE[':'], EOL):
            out.append(' ' * COLS)
            return p
        items, seps = [], []
        while True:
            if seps and seps[-1] == ';' and not (
                    is_letter(r[p]) or r[p] == CODE['"']):
                raise Err(1)             # after `;` a variable or a string
                                         # (manual p.57; BC14, BC22)
            v, p = self.expr(p)
            items.append(v)
            if r[p] in (CODE[','], CODE[';']):
                if ',' in seps:
                    raise Err(1)         # `,` takes two items (BC24)
                seps.append(CHARS[r[p]])
                p += 1
                continue
            break
        if len(items) == 1:
            t = self.text(items[0])
            out.append(t[:COLS].ljust(COLS) if isinstance(items[0], str)
                       else t.rjust(COLS))
        elif seps == [',']:
            out.append(''.join(half(v, self.text(v)) for v in items))
        else:
            out.append(show_string(''.join(self.text(v) for v in items)))
        return p

    def run_from(self, p, out):
        """Execute from p until the end of the program, END or an error:
        the error shows with its line and the run stops."""
        r = self.ram
        here = p
        count = 0
        last = None
        try:
            while True:
                here = p
                count += 1
                if self.budget and count > self.budget:
                    self.out_of_time = True  # a program that never stops,
                    return                   # for the replay tools
                if self.debug:               # leaving a line: its number
                    line = self.line_of(p)   # (manual p.72); CONT, the
                    if last and line != last:  # machine's, goes on
                        out.append(show_string('%d:' % last))
                        return
                    last = line
                p = self.statement(p, out)
                if p is None:
                    return
                if r[p] == CODE[':']:
                    p += 1
                elif r[p] == EOL:
                    if p + 1 >= PROG + self.plen:
                        return
                    p += 3               # EOL, then the next line number
                # else p is the body of a line jumped to
        except Err as ex:
            out.append(show_error(ex.code, self.line_of(here)))
        except NeedInput:
            pass

    # ------------------------------------------------------------ RUN mode
    def command(self, text):
        """A line typed in RUN mode after `>`: the displays it produces.
        The line goes to the input buffer and runs from there."""
        out = []
        body = tokenize(text)
        if not body:
            return out
        r = self.ram
        try:
            self.to_buffer(body)
            b, p = r[INBUF], INBUF + 1
            if b == TOK['NEW']:
                self.new()
            elif b == TOK['CLEAR']:
                self.clear()
            elif b == TOK['MEM']:
                steps = AREA - self.plen
                out.append(show_string('%dSTEPS %dMEMORIES'
                                       % (steps, steps // 8)))
            elif b == TOK['LIST']:
                start = self.find(self.expr(p)[0]) if r[p] != EOL else None
                for n, bb, e in self.lines():
                    if start is None or bb >= start:
                        out.append(show_string('%d:' % n + detokenize(
                            r[bb:e])))
            elif b in (TOK['RUN'], TOK['DEBUG']):
                # RUN keeps the variables and USING (BC33); it resets the
                # stacks. DEBUG stops leaving the first line.
                self.debug = b == TOK['DEBUG']
                self.gosubs = self.fors = 0
                if r[p] != EOL:
                    start = self.find(self.expr(p)[0])
                else:
                    start = PROG + 2 if self.plen else None
                if start is not None:
                    self.run_from(start, out)
            elif b in (TOK['DEGREE'], TOK['RADIAN'], TOK['GRAD']):
                self.mode = {TOK['DEGREE']: 'DEG', TOK['RADIAN']: 'RAD',
                             TOK['GRAD']: 'GRAD'}[b]
            elif b == TOK['CONT']:
                pass        # goes on after a break; the replay never breaks
            elif self.tape_op(INBUF)[0]:
                op, q = self.tape_op(INBUF)
                start = self.tape_(op, q)
                if op == CHAIN and start is not None:
                    self.run_from(start, out)
            else:
                if self.is_assignment(INBUF):
                    v, p = self.assign(INBUF)
                else:
                    v, p = self.expr(INBUF)
                if r[p] != EOL:
                    raise Err(1)
                out.append(show(v))
        except Err as ex:
            out.append(show_error(ex.code))
        return out

    def to_buffer(self, body):
        if len(body) + 1 > INBUF_SIZE:
            raise Err(1)                 # the keyboard stops at 80 steps
        self.ram[INBUF:INBUF + len(body) + 1] = bytes(body + [EOL])

    def evaluate(self, body):
        """A line typed at INPUT: its value, from the input buffer."""
        self.to_buffer(body)
        v, p = self.expr(INBUF)
        if self.ram[p] != EOL:
            raise Err(1)
        return v

    def is_assignment(self, p):
        """Whether the line at p starts with a target and `=`."""
        r = self.ram
        b = r[p]
        if not is_letter(b):
            return False
        q = p + 1 + (r[p + 1] == CODE['$'])
        if b == CODE['A'] and r[q] == CODE['(']:
            depth = 0
            while r[q] != EOL:
                depth += (r[q] == CODE['(']) - (r[q] == CODE[')'])
                q += 1
                if depth == 0:
                    break
        return r[q] == CODE['=']


class NeedInput(Exception):
    """INPUT found no typed line: the replay stops the run there."""


def put16(r, a, v):
    r[a:a + 2] = v.to_bytes(2, 'big')


def get16(r, a):
    return int.from_bytes(r[a:a + 2], 'big')


def sign12(x):
    return x - 0x1000 if x & 0x800 else x


def loop_int(v):
    """A FOR limit or step: its integer part, at most 3 digits."""
    k = M.to_int(num(v))
    if abs(k) > 999:
        raise Err(1)
    return k


def half(v, t):
    """One item of PRINT x, y in its 12 columns: a number right-justified
    in 11 columns after a sign column, losing decimals if too long (the
    mantissa's, before an exponent): 1/3 is ` 3.33333E-01` (BC02); a
    string left-justified, losing its tail (manual p.57, BC02)."""
    if isinstance(v, str):
        return t[:12].ljust(12)
    while len(t.lstrip('-')) > 11:
        m = re.match(r'(.*\..*?)\d(E.*)?$', t)
        if not m:
            break
        t = m.group(1) + (m.group(2) or '')
    return t[:12].rjust(12)


def num(v):
    if isinstance(v, str):
        raise Err(1)
    return v


def binop_at(r, p):
    """The binary operator at p, as (text, steps), or None."""
    if r[p] in RELATIONS.values():
        return NAME[r[p]], 1
    c = CHARS.get(r[p], '')
    if c and c in '+-*/^=<>':
        return c, 1
    return None


def bcd(b):
    return (b >> 4) * 10 + (b & 0x0F)


def binary(op, a, b, condition=False):
    if op in ('=', '<>', '<', '>', '<=', '>='):
        if isinstance(a, str) or isinstance(b, str):
            # two strings, `=`, in an IF condition only: `PRINT A$="X"`
            # and `IF "AB"<>"AC"` are error 1 (BC09, BC12, BC18, BC19)
            if not (isinstance(a, str) and isinstance(b, str)) or \
                    op != '=' or not condition:
                raise Err(1)
            c = 0 if a[:7] == b[:7] else 1      # 7 characters (p.63, BC12)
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
    'UC04': 'a key at a PRINT: machine layer (test_machine.py)',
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


def typed_after(lines, k):
    """What the corpus says to type at INPUT after the command on line k:
    `(type 1+2 ENTER)` gives '1+2', `(press ENTER alone)` gives None."""
    keys = []
    for ln in lines[k + 1:]:
        if ln.startswith('> ') or re.fullmatch(
                r'(RUN|LIST)( \S+)?|NEW|CLEAR|MEM', ln.strip()):
            break
        m = re.match(r'\(type (.*?)(?: with the quotes,)? ENTER\)', ln)
        if m:
            keys.append(m.group(1))
        elif re.match(r'\(press ENTER alone\)', ln):
            keys.append(None)
    return keys


def replay(path, programs=True, verbose=False, Basic=None):
    """Replay one corpus on a machine kept across its entries (later
    entries reuse earlier memories, as on the real machine). An entry that
    types program lines starts with NEW. Basic: the implementation's class
    (basic/impl.py), the reference's by default. Returns (match, differ,
    todo)."""
    with open(path, encoding='utf-8') as f:
        text = f.read()
    m = (Basic or globals()['Basic'])()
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
            for k, ln in enumerate(lines):
                if ln.startswith('> ') or re.fullmatch(
                        r'(RUN|LIST)( \S+)?|NEW|CLEAR|MEM', ln.strip()):
                    cmd = ln.lstrip('> ').strip()
                    m.keys = typed_after(lines, k)
                    queue = m.command(cmd)
                    shown = bool(queue)
                elif re.match(r'^\d+ ?\S', ln):
                    m.enter(ln)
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
    # --strict: an entry not yet replayed fails too, not only a difference
    v = '-v' in sys.argv
    strict = '--strict' in sys.argv
    root = os.path.join(HERE, '..')
    bad = 0
    for path, programs in [('basic/Oracle_Basic.md', True),
                           ('machine/Oracle_Machine.md', True),
                           # the math corpus's typed lines through the real
                           # tokenizer and evaluator (its programs need
                           # statements not written yet)
                           ('math/Oracle_Math.md', False)]:
        _, differ, todo = replay(os.path.join(root, path), programs=programs,
                                 verbose=v)
        bad += differ + (todo if strict else 0)
    sys.exit(1 if bad else 0)
