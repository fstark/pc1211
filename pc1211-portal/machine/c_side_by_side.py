#!/usr/bin/env python3
"""The C machine layer (pc1211's c/machine.c) against the 8085 one
(machine.asm), key by key: the only other machine layer there is
(c/Design.md section 7).

    python3 pc1211-portal/machine/c_side_by_side.py [sessions [seed]]

Random sessions of key scripts, typed into both: lines, editing keys,
the modes, programs entered, listed, recalled and run (PRINT, PAUSE and
INPUT waits answered, CONT, DEBUG and ↓, breaks), RESERVE and DEF keys
(AREAD), the tape on the host's files. After each script, compared: the
24 cells, the cursor, the annunciators, the beeps, the files, and the RAM
image but the stacks (8085 addresses on one side) and the input buffer.
Programs only jump forward, so every run ends.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import paths                                # noqa: E402
paths.use(HERE, os.path.join(paths.PC1211, 'c'))

import machine8085                          # noqa: E402
import pc1211_c                             # noqa: E402

STACKS, INBUF, AV, MEM_SIZE = 1504, 1536, 1616, 1792

EXPRS = ['1+2', 'A*3', '5/4', 'SIN 30', 'A$', '"HI"', '2^3', 'B-1',
         '(1+2)*3', '1/0', 'LOG 0', '√9', 'π', 'A(30)', '12345678901',
         '1E5', '.5', 'AB', '2A', 'INT -2.5', 'B$', '"ABCDEFGHIJ"', '7-9',
         '-4.2+5', '1E99*10', 'A=1', '3', '0']


def statement(rnd, here, top):
    fwd = lambda: str(rnd.choice(range(here + 10, top + 30, 10)))
    e = lambda: rnd.choice(EXPRS)
    return rnd.choice([
        lambda: rnd.choice('ABCW') + '=' + e(),
        lambda: 'B$="' + rnd.choice(['X', 'HELLO', '']) + '"',
        lambda: 'PRINT ' + e(),
        lambda: 'PRINT ' + e() + ';B$',
        lambda: 'PRINT ' + e() + ',' + e(),
        lambda: 'PRINT',
        lambda: 'PAUSE ' + e(),
        lambda: 'INPUT ' + rnd.choice(['A', 'B$', '"N=";B', '"S",C$',
                                       'A,B']),
        lambda: 'IF A>1 THEN ' + fwd(),
        lambda: 'IF B PRINT "T"',
        lambda: 'GOTO ' + fwd(),
        lambda: 'GOSUB ' + fwd(),
        lambda: 'RETURN',
        lambda: 'FOR I=1 TO ' + rnd.choice(['2', '3']),
        lambda: 'NEXT I',
        lambda: 'BEEP ' + rnd.choice(['1', '2']),
        lambda: rnd.choice(['STOP', 'END', 'REM X', 'CLEAR', 'DEGREE',
                            'RADIAN', 'USING "##.#"', 'USING']),
        lambda: 'AREAD ' + rnd.choice(['A', 'B$']),
        lambda: rnd.choice(['P.', 'PR.', 'G.', 'IN.']) + 'A',
        lambda: 'PRINT #"D"',
        lambda: 'INPUT #"D"',
    ])()


def program(rnd):
    n = rnd.randint(1, 5)
    nums = sorted(rnd.sample(range(10, 10 * n + 20, 10), n))
    lines = []
    for k in nums:
        body = ':'.join(statement(rnd, k, nums[-1])
                        for _ in range(rnd.randint(1, 3)))
        if rnd.random() < 0.3:
            body = '"' + rnd.choice('AS') + '" ' + body
        lines.append('%d %s\n' % (k, body))
    return lines


class Session:
    """A random session: its scripts, the mode followed."""

    def __init__(self, rnd):
        self.rnd = rnd
        self.mode = 1                   # RUN; MODE: DEF RUN PRO RESERVE

    def to(self, mode):
        k = (mode - self.mode) % 4
        self.mode = mode
        return '{MODE}' * k

    def script(self):
        rnd = self.rnd
        r = rnd.random()
        if r < 0.12:
            return self.to(rnd.choice([0, 1])) + rnd.choice(EXPRS) + '\n'
        if r < 0.22:
            return self.to(2) + ''.join(program(rnd))
        if r < 0.34:
            return self.to(rnd.choice([0, 1])) + rnd.choice(
                ['RUN\n', 'RUN 20\n', 'LIST\n', 'LIST 20\n', 'MEM\n',
                 'CONT\n', 'DEBUG\n', 'NEW\n', 'CLEAR\n', 'A\n', 'B$\n'])
        if r < 0.48:                    # what a waiting run takes
            return rnd.choice(['\n', '\n', '{ON}', '{DOWN}', '{UP}', '{CL}',
                               '5\n', '"X"\n', 'HELLO\n', '1+\n', '{SHIFT}A',
                               '{SHIFT}S', '{SHIFT}', 'X'])
        if r < 0.58:                    # editing
            keys = [rnd.choice(['1', 'A', '+', '(', '{LEFT}', '{RIGHT}',
                                '{INS}', '{DEL}', 'PRINT ', '"', '{SHIFT}Q'])
                    for _ in range(rnd.randint(1, 12))]
            return ''.join(keys) + rnd.choice(['\n', '', '{CL}'])
        if r < 0.66:                    # PRO: lines shown and recalled
            return self.to(2) + ''.join(rnd.choice(
                ['{DOWN}', '{UP}', '{RIGHT}', '{LEFT}', '{DEL}', '1', '\n'])
                for _ in range(rnd.randint(1, 6)))
        if r < 0.74:                    # RESERVE
            return (self.to(3) + rnd.choice(['{SHIFT}A', '{SHIFT}S',
                                             '{SHIFT}='])
                    + rnd.choice(['PRINT 1\n', 'X+1\n', '\n', '{RIGHT}2\n',
                                  'NEW\n', '']))
        if r < 0.82:                    # DEF keys, AREAD
            return (self.to(0) + rnd.choice(['', '12', '3+4\n', 'A'])
                    + rnd.choice(['{SHIFT}A', '{SHIFT}S']))
        if r < 0.88:                    # the tape
            return self.to(rnd.choice([1, 3])) + rnd.choice(
                ['CSAVE "P"\n', 'CLOAD "P"\n', 'CLOAD? "P"\n',
                 'PRINT #"D"\n', 'INPUT #"D"\n', 'CHAIN "P"\n',
                 'CSAVE "Q"\n', 'CLOAD "Z"\n'])
        if r < 0.92:
            self.mode = (self.mode + 1) % 4
            return '{MODE}'
        if r < 0.95:
            return '{ON}'
        return ''.join(rnd.choice(['{SHIFT}', 'Q', 'W', '{UP}', '{DOWN}',
                                   '{LEFT}', '{RIGHT}', '{INS}', '{DEL}',
                                   '{CL}', '\n', '7', '{ON}', 'π'])
                       for _ in range(rnd.randint(1, 5)))


def state(m):
    ram = bytes(m.ram)
    return {'cells': m.cells, 'cursor': m.cursor, 'annun': m.annun,
            'beeps': m.beeps, 'files': dict(m.files),
            'ram': ram[:STACKS] + ram[AV:MEM_SIZE]}


def first_diff(a, b):
    for k in a:
        if a[k] != b[k]:
            if k == 'ram':
                i = next(i for i in range(len(a[k])) if a[k][i] != b[k][i])
                at = i if i < STACKS else i - STACKS + AV
                return 'RAM at %d: 8085 %s, C %s' % (
                    at, a[k][i:i + 8].hex(), b[k][i:i + 8].hex())
            return '%s: 8085 %r, C %r' % (k, a[k], b[k])
    return None


def run(sessions, seed, scripts=40):
    rnd = random.Random(seed)
    bad = n = stuck = 0
    for s in range(sessions):
        a, c = machine8085.Machine(), pc1211_c.Machine()
        sess = Session(rnd)
        done = []
        for _ in range(scripts):
            script = sess.script()
            done.append(script)
            try:
                a.press(script)
            except RuntimeError:
                stuck += 1
                break
            c.press(script)
            n += 1
            d = first_diff(state(a), state(c))
            if d:
                bad += 1
                print('session %d, after %r:\n  %s\n  scripts: %r' % (
                    s, script, d, done[-6:]))
                break
    print('C and 8085 machines side by side (seed %d): %d sessions, %d '
          'scripts, %d differ%s' % (seed, sessions, n, bad,
                                    ', %d runs that never end' % stuck
                                    if stuck else ''))
    return bad


if __name__ == '__main__':
    args = [int(a) for a in sys.argv[1:]]
    sessions = args[0] if args else 200
    seed = args[1] if len(args) > 1 else 1211
    sys.exit(1 if run(sessions, seed) else 0)
