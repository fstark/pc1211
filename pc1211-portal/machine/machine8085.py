"""The 8085 build of the machine layer as a machine for pc1211's
machine/test_machine.py: keys in, display out, through the hardware
layer's I/O ports (machine/Machine.md section 1; Host.md).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import paths                                # noqa: E402
paths.use(paths.EMU, paths.PC1211_MACHINE)

from asm import assemble                    # noqa: E402
from cpu import CPU                         # noqa: E402
from keys import (B, SHOWN, ANNUNCIATORS, CURSORS,  # noqa: E402
                  key_codes)

class Machine:
    """The 8085 build, keys in, display out: the machine interface of
    pc1211's machine/test_machine.py."""
    _image = None

    def __init__(self):
        if Machine._image is None:
            Machine._image = assemble(
                os.path.join(HERE, 'test_main.asm'), [paths.MATH, paths.BASIC])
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

    # -- the machine interface
    def press(self, script):
        """Type the keys, run until the machine waits; the display."""
        self.frames = []
        self.queue += key_codes(script)
        self._run()
        return self.cells

    def type(self, script):
        """The keys, queued: taken as the machine asks for them."""
        self.queue += key_codes(script)

    def run(self, ms):
        """Run that long, in the machine's time, whatever it does."""
        for _ in range(ms * 2000 // 200000):
            self.cpu.run(200000, -1)

    @property
    def text(self):
        return self.cells.rstrip()

    @property
    def ram(self):
        """The PC-1211's memory, as basic/reference.py lays it out."""
        return bytearray(self.cpu.read(self.sym['IMG'], B.MEM_SIZE))
