#!/usr/bin/env python3
"""The 8085 basic layer (basic.asm) against pc1211's reference
(basic/reference.py).

    python3 pc1211-portal/basic/test_basic.py          corpora, then the side-by-side run
    python3 pc1211-portal/basic/test_basic.py -v       also list every matching reading
    python3 pc1211-portal/basic/test_basic.py --strict an entry not yet replayed fails too

Emu is the 8085 build behind reference.Basic's interface (enter, command,
new, load_program, keys, budget, mode, plen, ram, out_of_time). pc1211's
basic/side_by_side.py does the rest, as for any implementation: the test
lists replayed on it, the programs, then the reference and the 8085 side
by side, line after line, displays and RAM image compared.
"""
import glob
import importlib.util
import os
import re
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import paths                                # noqa: E402
paths.use(paths.EMU, paths.PC1211_BASIC)
import side_by_side                         # noqa: E402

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


keys = side_by_side.keys                   # text to the codes typed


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
                except Exception as ex:     # a PC-1211 error, whoever raised it
                    if not isinstance(getattr(ex, 'code', None), int):
                        raise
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


if __name__ == '__main__':
    # the test lists replayed on the 8085, its programs, then the
    # reference and the 8085 side by side: pc1211's basic/side_by_side.py
    # (--strict: an entry not yet replayed fails too)
    impl = types.SimpleNamespace(name='8085', Basic=Emu)
    sys.exit(1 if side_by_side.run(impl, '--strict' in sys.argv,
                                   '-v' in sys.argv) else 0)
