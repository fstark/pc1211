#!/usr/bin/env python3
"""Type at the 8085 basic in a shell (the emulator, not the Python
reference).

    python3 basic/repl.py [file.bas ...]

Two modes, as on the machine: `:pro` and `:run` switch (the prompt shows
which). In RUN mode a line runs: RUN, LIST, MEM, NEW, CLEAR, DEGREE, an
expression, an assignment (`2^3^2` is a calculation). In PRO mode a line
starting with a number goes into the program; other lines run as in RUN
mode. Files given on the command line are loaded as programs. Each display is printed between bars, 24
columns; PRINT does not wait for ENTER. INPUT asks on the terminal (an
empty line is ENTER alone). Ctrl-C stops a run (BREAK), Ctrl-D quits.
π and √ are typed as those characters (`pi` is the letters P and I);
1E5 is typed as is, ᴇ5 for the EXP key with no digit before it.

This is only a way in to the language layer; the machine's own modes,
keys and display come in step 6 (pc1211-portal/Plan.md).
"""
import os
import signal
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'pc1211-portal', 'basic'))

import test_basic as T                      # noqa: E402
import cpu as C                             # noqa: E402

try:
    import readline                         # noqa: F401  (history, editing)
except ImportError:
    pass


class Shell(T.Emu):
    """The 8085 build with the hooks answered by the terminal."""

    def __init__(self):
        super().__init__()
        self.stop = False

    def _call(self, name, what=''):
        """Run until the routine returns, however long (a run ends with
        END, an error or Ctrl-C)."""
        cpu = self.cpu
        cpu.sp = T.STACK - 2
        cpu.write16(cpu.sp, C.RETURN_TRAP)
        cpu.pc = self.sym[name]
        while True:
            why = cpu.run(10**8, C.RETURN_TRAP)
            if why == C.STOP_PC:
                return
            if why == C.STOP_HALT:
                raise RuntimeError('HLT at %s' % self.where(cpu.pc))

    def _out(self, port, a):
        if port == 0xF0:
            raw = self.cpu.read(self.cpu.hl, 24)
            print('|%s|' % ''.join(T.SHOWN.get(b, '?') for b in raw),
                  flush=True)

    def _in(self, port):
        if port == 0xF1:                    # INPUT, with its prompt
            n, at = self.cpu.c, self.cpu.de
            prompt = ''.join(T.SHOWN.get(b, '?')
                             for b in self.cpu.read(at, n)) if at else ''
            try:
                typed = input((prompt or '?') + ' ')
            except EOFError:
                return 2
            if not typed.strip():
                return 1
            try:
                self._text(typed)
            except T.B.Err:
                return 1
            return 0
        if port == 0xF2:                    # BREAK
            if self.stop:
                self.stop = False
                print('BREAK')
                return 1
            return 0
        return 0xFF


def main():
    sh = Shell()

    def on_break(signum, frame):
        sh.stop = True
    signal.signal(signal.SIGINT, on_break)

    for path in sys.argv[1:]:
        with open(path, encoding='utf-8', errors='replace') as f:
            for ln in f:
                ln = ln.strip()
                if ln and ln[0].isdigit():
                    sh.enter(ln)
        print('loaded %s, %d steps' % (path, sh.plen))
    print('PC-1211 basic on the 8085 emulator. :pro and :run switch modes,'
          ' Ctrl-D quits.')
    mode = 'RUN'
    while True:
        try:
            line = input('%s> ' % mode)
        except EOFError:
            print()
            return
        except KeyboardInterrupt:
            print()
            continue
        if not line.strip():
            continue
        if line.strip().lower() in (':pro', ':run'):
            mode = line.strip()[1:].upper()
            continue
        sh.stop = False
        try:
            if mode == 'PRO' and line.strip()[0].isdigit():
                sh.enter(line)
            else:
                sh.command(line)
        except T.B.Err as ex:
            print('|%s|' % T.B.show_error(ex.code))
        except NotImplementedError:
            print('(not in the basic layer: a machine statement)')
        except RuntimeError as ex:
            print('(the 8085 did not return: %s)' % ex)


if __name__ == '__main__':
    main()
