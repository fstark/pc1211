#!/usr/bin/env python3
"""The machine layer (pc1211-portal/machine/machine.asm) driven by key presses.

    python3 machine/test_machine.py          the tests
    python3 machine/test_machine.py -v       with names

Machine plays keys into the 8085 build and reads the display back when
the machine waits for the next key: 24 cells as text, the cursor (column,
kind) and the annunciators. Most tests are examples of the instruction
manual, its key operations and displays (machine/Machine.md).
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'portal', 'emu'))
sys.path.insert(0, os.path.join(ROOT, 'pc1211-portal', 'basic'))

from asm import assemble                    # noqa: E402
from cpu import CPU, STOP_PC                # noqa: E402
import test_basic                           # noqa: E402

B = test_basic.B
SHOWN = dict(test_basic.SHOWN)
SHOWN.update({0x4D: '▯'})                   # the insertion frame

KEYS = {'ENTER': 0xF0, 'CL': 0xF1, 'MODE': 0xF2, 'SHIFT': 0xF3, 'UP': 0xF4,
        'DOWN': 0xF5, 'LEFT': 0xF6, 'RIGHT': 0xF7, 'ON': 0xF8, 'OFF': 0xF9,
        'SPC': 0x11, 'EXP': 0x4B}
SHIFTED = {'!': 'Q', '"': 'W', '#': 'E', '$': 'R', '%': 'T', '¥': 'Y',
           '?': 'U', ':': 'I', ',': 'O', ';': 'P', 'π': 'UP', '^': '√',
           '<': '(', '>': ')'}
ANNUNCIATORS = ['SHFT', 'DEG', 'RAD', 'GRAD', 'DEF', 'RUN', 'PRO', 'RESERVE']
CURSORS = {0: '_', 1: 'block', 2: 'frame'}


def key_codes(script):
    """Keys for a script: characters as typed (a shifted one gets SHFT
    first), a newline for ENTER, a space for SPC, {NAME} for the others
    ({INS} and {DEL} are SHFT ▶ and SHFT ◀), ᴇ for EXP. {NAME+} holds the
    key until {-}; {NAME*ms} holds it that long. A list of (code, hold):
    hold None, 'held', or milliseconds."""
    return [(c, None) if not isinstance(c, tuple) else c
            for c in _codes(script)]


def _codes(script):
    out = []
    for m in re.finditer(r'\{(\w+)([+]|\*\d+)?\}|\{-\}|(.)', script, re.S):
        name, hold, ch = m.groups()
        if m.group(0) == '{-}':
            out.append(('release', None))
            continue
        if hold:
            h = 'held' if hold == '+' else int(hold[1:])
            out.append((KEYS[name], h))
            continue
        if name == 'INS':
            out += [KEYS['SHIFT'], KEYS['RIGHT']]
        elif name == 'DEL':
            out += [KEYS['SHIFT'], KEYS['LEFT']]
        elif name:
            out.append(KEYS[name])
        elif ch == '\n':
            out.append(KEYS['ENTER'])
        elif ch == ' ':
            out.append(KEYS['SPC'])
        elif ch == 'ᴇ':
            out.append(KEYS['EXP'])
        elif ch in SHIFTED:
            base = SHIFTED[ch]
            out += [KEYS['SHIFT'], KEYS[base] if base in KEYS else B.CODE[base]]
        else:
            out.append(B.CODE[ch.upper()])
    return out


class Machine:
    """The 8085 build, keys in, display out."""
    _image = None

    def __init__(self):
        if Machine._image is None:
            Machine._image = assemble(
                os.path.join(ROOT, 'pc1211-portal', 'machine', 'test_main.asm'),
                [os.path.join(ROOT, 'pc1211-portal', 'math'),
                 os.path.join(ROOT, 'pc1211-portal', 'basic')])
        self.sym = Machine._image.sym
        self.cpu = CPU(in_port=self._in, out_port=self._out)
        Machine._image.load_into(self.cpu)
        self.queue = []
        self.held = None                # the key last given: None, 'held'
        self.idle = False               # or until a cycle count
        self.beeps = 0
        self.frames = []
        self.cells, self.cursor, self.annun = ' ' * 24, None, set()
        self.files = {}                 # HLOAD HSAVE HDEL: (kind, name)
        self.file_result = 0xFF         # to bytes; None: no files kept
        self.idle_ret = self.sym['GKLOOP'] + 3     # after its CALL HKEY
        self.cpu.sp = 0xF000
        self.cpu.pc = self.sym['ENTRY']
        self._run()

    # -- the hardware layer
    def _in(self, port):
        if port == 0xE0:                            # HKEY
            if self.queue and self.queue[0][0] == 'release':
                self.queue.pop(0)
                self.held = None
            waiting = self.cpu.read16(self.cpu.sp) == self.idle_ret
            if self.queue and not waiting and self.queue[0][0] != 0xF8:
                return 0                            # typed when it waits,
            if self.queue:                          # but ON breaks a run
                code, hold = self.queue.pop(0)
                self.held = (hold if hold in (None, 'held') else
                             self.cpu.cycles + hold * 2000)
                return code
            if waiting:
                self.idle = True
            return 0
        if port == 0xE1:                            # HHELD
            if self.queue and self.queue[0][0] == 'release':
                self.queue.pop(0)
                self.held = None
            if self.held == 'held':
                if not self.queue:
                    self.idle = True                # waiting, key down
                return 1
            if self.held is None:
                return 0
            if self.cpu.cycles < self.held:
                return 1
            self.held = None
            return 0
        if port == 0xE3:                            # HTIME, from cycles:
            self.ms = self.cpu.cycles // 2000       # the low byte latches
            return self.ms & 0xFF
        if port == 0xE4:
            return self.ms >> 8 & 0xFF
        if port == 0xE6:
            return self.file_result
        return 0xFF

    def _file(self, op):
        """HLOAD (1), HSAVE (2), HDEL (3): the result, 0 done."""
        c = self.cpu
        if self.files is None:
            return 0xFF
        raw = bytes(c.read(c.hl, 8))
        key = (raw[0], B.decode(raw[1:].rstrip(b'\0')))
        if op == 1:
            if key not in self.files:
                return 1
            data = self.files[key]
            if len(data) > c.bc:
                return 2
            c.load(c.de, data)
            c.bc = len(data)
        elif op == 2:
            self.files[key] = bytes(c.read(c.de, c.bc))
        else:
            self.files.pop(key, None)
        return 0

    def _out(self, port, a):
        c = self.cpu
        if port == 0xE2:                            # HSHOW
            raw = c.read(c.hl, 24)
            self.cells = ''.join(SHOWN.get(b, '?') for b in raw)
            self.cursor = None if c.e == 0xFF else (c.e, CURSORS[c.c])
            self.annun = {n for i, n in enumerate(ANNUNCIATORS)
                          if c.d >> i & 1}
            self.frames.append((self.cells, self.cursor, set(self.annun)))
        elif port == 0xE5:
            self.beeps += 1
        elif port == 0xE6:
            self.file_result = self._file(a)

    def _run(self, budget=5 * 10**9):
        self.idle = False
        spent = 0
        while not self.idle:
            why = self.cpu.run(200000, -1)
            spent += 200000
            if spent > budget:
                raise RuntimeError('the machine does not settle')

    # -- for the tests
    def press(self, script):
        """Type the keys, run until the machine waits; the display."""
        self.frames = []
        self.queue += key_codes(script)
        self._run()
        return self.cells

    @property
    def text(self):
        return self.cells.rstrip()


class Manual(unittest.TestCase):
    """Examples of the instruction manual."""

    def setUp(self):
        self.m = Machine()

    def assertShows(self, cells, want, cursor='same'):
        self.assertEqual(cells.rstrip() if not want.startswith(' ')
                         else cells, want if want.startswith(' ')
                         else want.rstrip())
        if cursor != 'same':
            self.assertEqual(self.m.cursor, cursor)

    def test_power_on(self):
        """Prompt, DEG, RUN (p.10, p.95)."""
        self.assertEqual(self.m.text, '>')
        self.assertEqual(self.m.annun, {'DEG', 'RUN'})

    def test_arithmetic(self):
        """p.15: typed, the cursor at the end; ENTER, the result."""
        m = self.m
        self.assertShows(m.press('7-9+14'), '7-9+14', (6, '_'))
        self.assertEqual(m.press('\n'), ' ' * 21 + '12.')
        self.assertEqual(m.press('{CL}-4.2+5-12.3\n').strip(), '-11.5')

    def test_result_carried(self):
        """p.16: after a result, - carries it into the next line."""
        m = self.m
        m.press('3+4\n')
        self.assertShows(m.press('-'), '7.-', (3, '_'))
        self.assertShows(m.press('5+6'), '7.-5+6')
        self.assertEqual(m.press('\n').strip(), '8.')

    def test_playback(self):
        """p.23: ◀ after ENTER recalls the line, the cursor on its head."""
        m = self.m
        m.press('A=19+54\n')
        self.assertShows(m.press('{LEFT}'), 'A=19+54', (0, 'block'))

    def test_playback_error(self):
        """p.75: 5+*3 is error 1; ◀ recalls it, the cursor on the *."""
        m = self.m
        self.assertEqual(m.press('5+*3\n'), '       1................')
        self.assertShows(m.press('{LEFT}'), '5+*3', (2, 'block'))

    def test_editing(self):
        """p.24: + typed for *, corrected; SIN inserted; 1 deleted."""
        m = self.m
        m.press('A=5+6+')
        self.assertShows(m.press('{LEFT}'), 'A=5+6+', (5, 'block'))
        self.assertShows(m.press('*'), 'A=5+6*', (6, '_'))
        m.press('{CL}A=5+6*(21/30)')
        self.assertShows(m.press('{LEFT}{LEFT}{LEFT}'), 'A=5+6*(21/30)',
                         (10, 'block'))
        self.assertShows(m.press('{INS}'), 'A=5+6*(21/▯30)', (10, 'frame'))
        self.assertShows(m.press('{INS}{INS}'), 'A=5+6*(21/▯▯▯30)')
        self.assertShows(m.press('SIN'), 'A=5+6*(21/SIN30)')
        self.assertEqual(m.press('\n').strip(), '257.')
        m.press('{CL}A=5+6*(211/SIN30)')
        m.press('{LEFT}' * 8)
        self.assertShows(m.press('{DEL}'), 'A=5+6*(21/SIN30)')
        self.assertEqual(m.press('\n').strip(), '257.')

    def test_modes(self):
        """MODE steps DEF RUN PRO RESERVE (p.13)."""
        m = self.m
        seen = []
        for _ in range(4):
            m.press('{MODE}')
            seen.append(m.annun - {'DEG'})
        self.assertEqual(seen, [{'PRO'}, {'RESERVE'}, {'DEF'}, {'RUN'}])

    def test_shift(self):
        """SHFT lights its annunciator; again, it goes (p.12)."""
        m = self.m
        m.press('{SHIFT}')
        self.assertIn('SHFT', m.annun)
        m.press('{SHIFT}')
        self.assertNotIn('SHFT', m.annun)

    def test_program_1(self):
        """pp.29-36: PROGRAM 1 written in PRO, run in RUN."""
        m = self.m
        m.press('{MODE}NEW\n')
        self.assertEqual(m.text, '>')
        self.assertEqual(m.press('10INPUT A,B\n').rstrip(), '10:INPUT A,B')
        self.assertEqual(m.press('20C=√(A*A+B*B)\n').rstrip(),
                         '20:C=√(A*A+B*B)')
        m.press('30PRINT C\n40END\n')
        self.assertEqual(m.press('{UP}').rstrip(), '30:PRINT C')
        self.assertEqual(m.press('{UP}{UP}').rstrip(), '10:INPUT A,B')
        self.assertEqual(m.press('{DOWN}').rstrip(), '20:C=√(A*A+B*B)')
        m.press('{MODE}{MODE}{MODE}')                       # to RUN
        self.assertEqual(m.press('RUN\n').rstrip(), '?')
        self.assertShows(m.press('12.3'), '12.3')
        self.assertEqual(m.press('\n').rstrip(), '?')
        self.assertEqual(m.press('15.7\n').strip(), '19.94442278')
        self.assertEqual(m.press('\n').rstrip(), '>')

    def test_correction(self):
        """p.33: a line recalled, corrected, written again."""
        m = self.m
        m.press('{MODE}NEW\n20C=√(A*A+B+B)\n')
        m.press('{UP}')
        self.assertShows(m.press('{RIGHT}'), '20 C=√(A*A+B+B)', (3, 'block'))
        m.press('{RIGHT}' * 9)                              # on the +
        self.assertShows(m.press('*'), '20 C=√(A*A+B*B)')
        self.assertEqual(m.press('\n').rstrip(), '20:C=√(A*A+B*B)')

    def test_delete_line(self):
        """p.34: a number alone deletes its line."""
        m = self.m
        m.press('{MODE}NEW\n10A=1\n15B=2\n20C=3\n')
        self.assertEqual(m.press('15\n').rstrip(), '>')
        m.press('{CL}')
        self.assertEqual(m.press('{DOWN}').rstrip(), '10:A=1')
        self.assertEqual(m.press('{DOWN}').rstrip(), '20:C=3')

    def test_input_forms(self):
        """pp.53-54: ?, a message that goes, a message the text follows."""
        m = self.m
        m.press('{MODE}NEW\n10INPUT A,B\n20INPUT "C=",C,"DATA D=";D\n'
                '{MODE}{MODE}{MODE}')
        self.assertEqual(m.press('RUN\n').rstrip(), '?')
        self.assertShows(m.press('3'), '3', (1, '_'))
        self.assertEqual(m.press('\n4\n').rstrip(), 'C=')
        self.assertShows(m.press('5'), '5')
        self.assertEqual(m.press('\n').rstrip(), 'DATA D=')
        self.assertShows(m.press('5*6'), 'DATA D=5*6', (10, '_'))
        self.assertEqual(m.press('\n').rstrip(), '>')
        self.assertEqual(m.press('D\n').strip(), '30.')

    def test_print_wait(self):
        """p.56: PRINT shows and waits for ENTER."""
        m = self.m
        m.press('{MODE}NEW\n10PRINT 5*6\n20PRINT "PROGRAM A"\n'
                '{MODE}{MODE}{MODE}')
        self.assertEqual(m.press('RUN\n').strip(), '30.')
        self.assertEqual(m.press('\n').rstrip(), 'PROGRAM A')
        self.assertEqual(m.press('\n').rstrip(), '>')

    def test_def_keys(self):
        """pp.38-40: labelled programs run from SHFT + key in DEF mode."""
        m = self.m
        m.press('{MODE}NEW\n10"A":INPUT A,B\n20C=√(A*A+B*B)\n30PRINT C\n'
                '40END\n50"S":INPUT D\n60E=4/3*π*D^3\n70PRINT E\n80END\n'
                '{MODE}{MODE}')                              # to DEF
        self.assertEqual(m.annun - {'DEG'}, {'DEF'})
        self.assertEqual(m.press('{SHIFT}A').rstrip(), '?')
        m.press('4\n')
        self.assertEqual(m.press('3\n').strip(), '5.')
        m.press('\n')
        m.press('{SHIFT}S')
        self.assertEqual(m.press('2\n').strip(), '33.51032164')

    def test_break_cont(self):
        """ON breaks a run, CONT goes on (pp.72, 91)."""
        m = self.m
        m.press('{MODE}NEW\n10A=0\n20A=A+1:GOTO 20\n{MODE}{MODE}{MODE}')
        m.queue += key_codes('RUN\n')
        for _ in range(50):
            m.cpu.run(200000, -1)
        m.press('{ON}')
        self.assertTrue(m.text.startswith('BREAK AT '), m.text)
        a1 = float(m.press('A\n'))
        m.queue += key_codes('CONT\n')
        for _ in range(50):
            m.cpu.run(200000, -1)
        m.press('{ON}')
        self.assertGreater(float(m.press('A\n')), a1)

    def test_long_line(self):
        """A line past 24 columns shifts left so the cursor shows (p.10;
        at exactly 24, Machine.md section 9); the 79th key shows under the
        cursor and is not kept (p.25, UB08)."""
        m = self.m
        m.press('1+' * 11 + '1')
        self.assertShows(m.cells, '1+' * 11 + '1', (23, '_'))
        m.press('+')
        self.assertShows(m.cells, '+1' * 11 + '+', (23, '_'))
        m.press('3')
        self.assertShows(m.cells, '1+' * 11 + '3', (23, '_'))
        m.press('{CL}' + '1' * 78)
        self.assertShows(m.press('2'), '1' * 23 + '2', (23, 'block'))
        self.assertEqual(m.press('\n').strip(), '1.111111111E 77')


class Stage2(unittest.TestCase):
    """DEBUG, ↑ held, AREAD, RESERVE and the reservable keys, held keys."""

    def setUp(self):
        self.m = Machine()

    def prog(self, lines):
        m = self.m
        m.press('{MODE}NEW\n' + ''.join(l + '\n' for l in lines))
        m.press('{MODE}{MODE}{MODE}')                       # to RUN

    def test_debug(self):
        """p.37: PROGRAM 1 under DEBUG, A=36, B=27."""
        m = self.m
        self.prog(['10INPUT A,B', '20C=√(A*A+B*B)', '30PRINT C', '40END'])
        self.assertEqual(m.press('DEBUG\n').rstrip(), '?')
        m.press('36\n')
        self.assertEqual(m.press('27\n').rstrip(), '10:')
        self.assertEqual(m.press('{UP+}').rstrip(), '10 INPUT A,B')
        self.assertEqual(m.cursor, (12, '_'))           # after the line
        self.assertEqual(m.press('{-}').rstrip(), '>')
        self.assertEqual(m.press('{DOWN}').rstrip(), '20:')
        self.assertEqual(m.press('{DOWN}').strip(), '45.')
        self.assertEqual(m.press('A\n').strip(), '36.')
        self.assertEqual(m.press('B\n').strip(), '27.')
        self.assertEqual(m.press('{DOWN}').rstrip(), '30:')
        self.assertEqual(m.press('{DOWN}').rstrip(), '>')

    def test_error_line(self):
        """p.75: ↑ held after an error in line 30 shows it, the cursor on
        the error; let go, the prompt."""
        m = self.m
        self.prog(['30A=5+*3'])
        self.assertEqual(m.press('RUN\n'), '30:    1................')
        self.assertEqual(m.press('{UP+}').rstrip(), '30 A=5+*3')
        self.assertEqual(m.cursor, (7, 'block'))
        self.assertEqual(m.press('{-}').rstrip(), '>')

    def test_print_up(self):
        """↑ held at a PRINT shows the line being run (p.93)."""
        m = self.m
        self.prog(['10A=2:PRINT A*3', '20END'])
        self.assertEqual(m.press('RUN\n').strip(), '6.')
        self.assertEqual(m.press('{UP+}').rstrip(), '10 A=2:PRINT A*3')
        self.assertEqual(m.cursor, (7, 'block'))         # on PRINT
        self.assertEqual(m.press('{-}').strip(), '6.')
        self.assertEqual(m.press('\n').rstrip(), '>')

    def test_aread(self):
        """p.70: compound interest, each value typed before its DEF key."""
        m = self.m
        m.press('{MODE}NEW\n10"A":AREAD I\n20I=I/100\n30END\n'
                '40"B":AREAD N\n50END\n60"D":AREAD P\n70END\n'
                '80"F":F=P*(1+I)^N\n90PRINT F\n100END\n{MODE}{MODE}')
        self.assertEqual(m.annun - {'DEG'}, {'DEF'})
        self.assertEqual(m.press('6.8{SHIFT}A').rstrip(), '>')
        m.press('4{SHIFT}B5000{SHIFT}D')
        self.assertEqual(m.press('{SHIFT}F').strip(), '6505.115547')
        m.press('\n5{SHIFT}B')
        self.assertEqual(m.press('{SHIFT}F').strip(), '6947.463404')

    def test_reserve(self):
        """pp.41-45: reserve COS, A*A+B*B, RUN 130; check, correct,
        delete; error 4 when full."""
        m = self.m
        m.press('{MODE}{MODE}')
        self.assertEqual(m.annun - {'DEG'}, {'RESERVE'})
        m.press('NEW\n')
        self.assertShows = None
        self.assertEqual(m.press('{SHIFT}A').rstrip(), 'A:')
        self.assertEqual(m.cursor, (2, '_'))
        self.assertEqual(m.press('COS').rstrip(), 'A:COS')
        self.assertEqual(m.press('\n').rstrip(), 'A:COS')
        self.assertIsNone(m.cursor)
        m.press('{SHIFT}SA*A+B*B\n{SHIFT}ZRUN130\n')
        self.assertEqual(m.press('{SHIFT}S').rstrip(), 'S:A*A+B*B')
        self.assertEqual(m.press('{SHIFT}Z').rstrip(), 'Z:RUN 130')
        self.assertEqual(m.press('{SHIFT}D').rstrip(), 'D:')
        m.press('{SHIFT}A')                              # correction
        self.assertEqual(m.press('{LEFT}').rstrip(), 'A:COS')
        self.assertEqual(m.cursor, (2, 'block'))
        self.assertEqual(m.press('SIN\n').rstrip(), 'A:SIN')
        m.press('{SHIFT}Z{LEFT}')                         # deletion
        m.press('       \n')
        self.assertEqual(m.press('{SHIFT}Z').rstrip(), 'Z:')
        # 10 steps used (A:SIN, S:A*A+B*B); 1 + 44 more do not fit
        self.assertEqual(m.press('{CL}{SHIFT}X' + 'A+' * 22 + '\n'),
                         '       4................')
        m.press('{CL}{SHIFT}X' + 'A+' * 18 + '\n')       # 1 + 36: 47
        self.assertEqual(m.press('{CL}{SHIFT}C1+2+3\n'),
                         '       4................')

    def test_reserve_keys(self):
        """pp.42-43: reserved steps typed in RUN, frames filled first."""
        m = self.m
        m.press('{MODE}{MODE}NEW\n{SHIFT}ACOS\n{SHIFT}SA*A+B*B\n'
                '{MODE}{MODE}')                           # to RUN
        self.assertEqual(m.press('DEGREE\n{SHIFT}A').rstrip(), 'COS')
        self.assertEqual(m.press('60').rstrip(), 'COS 60')
        self.assertEqual(m.press('\n').strip(), '0.5')
        m.press('A=32\nB=53\n')
        self.assertEqual(m.press('{SHIFT}S\n').strip(), '3833.')
        m.press('{CL}5*6*60{LEFT}{LEFT}{INS}')
        self.assertEqual(m.text, '5*6*▯60')
        self.assertEqual(m.press('{SHIFT}A').rstrip(), '5*6*COS 60')
        m.press('{LEFT}{INS}{INS}')
        self.assertEqual(m.press('{SHIFT}S').rstrip(), '5*6*A*A+B*BCOS 60')

    def test_held_cursor(self):
        """p.25: ◀ held runs at 10 steps a second after about a second."""
        m = self.m
        m.press('1234567890123456789')
        m.press('{LEFT*1550}')
        self.assertEqual(m.cursor, (12, 'block'))         # 1 + 6 steps

    def test_beep(self):
        m = self.m
        self.prog(['10BEEP 3', '20END'])
        m.press('RUN\n')
        self.assertEqual(m.beeps, 3)


class Tape(unittest.TestCase):
    """CSAVE, CLOAD, CLOAD?, CHAIN, PRINT#, INPUT# (manual pp.77-83) on
    the host's files (Machine.md section 10)."""

    def setUp(self):
        self.m = Machine()

    def prog(self, lines):
        m = self.m
        m.press('{MODE}NEW\n' + ''.join(l + '\n' for l in lines))
        m.press('{MODE}{MODE}{MODE}')                       # to RUN

    def test_save_load(self):
        """CSAVE, NEW, CLOAD: the program back; CLOAD? agrees, then not."""
        m = self.m
        self.prog(['10 A=6*7', '20 PRINT A'])
        self.assertEqual(m.press('CSAVE "ANSWER"\n').rstrip(), '>')
        self.assertIn((0x80, 'ANSWER'), m.files)
        m.press('NEW\n')
        self.assertEqual(m.press('MEM\n').strip(), '1424STEPS 178MEMORIES')
        self.assertEqual(m.press('CLOAD "ANSWER"\n').rstrip(), '>')
        self.assertEqual(m.press('RUN\n').strip(), '42.')
        self.assertEqual(m.press('\nCLOAD? "ANSWER"\n').rstrip(), '>')
        self.prog(['10 A=6*8', '20 PRINT A'])
        self.assertEqual(m.press('CLOAD? "ANSWER"\n'),
                         '       5................')

    def test_long_name_shorter_program(self):
        """7 characters of a name; a shorter program leaves no tail."""
        m = self.m
        self.prog(['10 A=1'])
        m.press('CSAVE "SEVENCHARS"\n')
        self.assertIn((0x80, 'SEVENCH'), m.files)
        self.prog(['10 B=2:C=3:D=4:E=5', '20 F=6'])
        m.press('CLOAD "SEVENCH"\n')
        self.assertEqual(m.press('MEM\n').strip(), '1418STEPS 177MEMORIES')
        ram = m.cpu.read(m.sym['IMG'] + 48, 40)
        self.assertEqual(bytes(ram[6:]), bytes(34))

    def test_not_there(self):
        """A name not kept: error 5 (the PC-1211 searches on, Machine.md
        section 10); a data file is not a program."""
        m = self.m
        self.assertEqual(m.press('CLOAD "NONE"\n'),
                         '       5................')
        m.press('{CL}A=1:PRINT #"DATA"\n')
        self.assertEqual(m.press('{CL}CLOAD "DATA"\n'),
                         '       5................')
        self.assertEqual(m.press('{CL}INPUT #"NONE"\n'),
                         '       5................')

    def test_empty_csave_deletes(self):
        """CSAVE with no program: the file goes."""
        m = self.m
        self.prog(['10 A=1'])
        m.press('CSAVE "P"\n')
        self.assertIn((0x80, 'P'), m.files)
        m.press('NEW\nCSAVE "P"\n')
        self.assertEqual(m.files, {})
        self.assertEqual(m.text, '>')

    def test_reserve(self):
        """In RESERVE, CSAVE and CLOAD take the reserve programs."""
        m = self.m
        m.press('{MODE}{MODE}NEW\n{SHIFT}ACOS\n{CL}')
        m.press('CSAVE "KEYS"\n')
        self.assertIn((0x81, 'KEYS'), m.files)
        m.press('NEW\n')
        self.assertEqual(m.press('{SHIFT}A').rstrip(), 'A:')
        m.press('{CL}CLOAD "KEYS"\n')
        self.assertEqual(m.press('{SHIFT}A').rstrip(), 'A:COS')

    def test_data(self):
        """PRINT# from A to the last memory free; INPUT# from A, then from
        A(5); fewer memories than data, the rest is left."""
        m = self.m
        m.press('A=1.5\nB$="HELLO"\nZ=-2\n')
        m.press('PRINT #"D"\n')
        self.assertEqual(len(m.files[(0x8F, 'D')]), 204 * 8)
        m.press('CLEAR\nINPUT #"D"\n')
        self.assertEqual(m.press('A\n').strip(), '1.5')
        self.assertEqual(m.press('B$\n').strip(), 'HELLO')
        self.assertEqual(m.press('Z\n').strip(), '-2.')
        m.press('CLEAR\nINPUT #"D";A(5)\n')
        self.assertEqual(m.press('E\n').strip(), '1.5')
        self.assertEqual(m.press('F$\n').strip(), 'HELLO')
        self.prog(['10 PRINT #"S";X:END'])
        m.press('X=7\nY=8\nRUN\n')
        last = 26 + (1424 - 12) // 8                     # 12 steps: A(202)
        self.assertEqual(len(m.files[(0x8F, 'S')]), (last - 24 + 1) * 8)
        m.press('CLEAR\nINPUT #"S";Y\n')
        self.assertEqual(m.press('Y\n').strip(), '7.')

    def test_chain(self):
        """CHAIN in a program: the next one runs, variables kept; CHAIN
        n starts at line n."""
        m = self.m
        self.prog(['10 PRINT B*2', '20 PRINT B*3'])
        m.press('CSAVE "TWO"\n')
        self.prog(['10 B=21:CHAIN "TWO"'])
        self.assertEqual(m.press('RUN\n').strip(), '42.')
        self.assertEqual(m.press('\n').strip(), '63.')
        m.press('\n')
        self.prog(['10 B=5:CHAIN "TWO",20'])
        self.assertEqual(m.press('RUN\n').strip(), '15.')

    def test_no_files(self):
        """A host that keeps no files: nothing happens."""
        m = self.m
        m.files = None
        self.prog(['10 A=1'])
        self.assertEqual(m.press('CSAVE "P"\n').rstrip(), '>')
        self.assertEqual(m.press('CLOAD "P"\n').rstrip(), '>')


if __name__ == '__main__':
    unittest.main()
