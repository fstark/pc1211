#!/usr/bin/env python3
"""The C version's plausible speed against the timing readings (c/Design.md
section 6; machine/Oracle_Machine.md, UB07 and UB09).

    python3 c/test_speed.py [-v]

Each program is entered, then RUN typed, on a machine given one work
unit a millisecond (the PC-1211's own speed, as a host would give it);
the milliseconds until it waits for a key again are its time, PAUSE's
wait included. Each must match its reading within the reading's
precision: a stopwatch, about half a second.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pc1211_c                             # noqa: E402

# (the reading, its program's lines), UB07 then UB09 a-g
READINGS = [
    (24, ['10 FOR I=1 TO 100:NEXT I']),
    (32, ['10 FOR I=1 TO 100:A=1:NEXT I']),
    (44, ['10 FOR I=1 TO 100:A=1+1+1+1+1:NEXT I']),
    (91, ['10 FOR I=1 TO 100:A=SIN 30:NEXT I']),
    (43, ['10 FOR I=1 TO 100:A=LOG 2:NEXT I']),
    (41, ['10 FOR I=1 TO 100:A=√2:NEXT I']),
    (27, ['10 I=0', '20 I=I+1:IF I<100 THEN 20']),
    (27, ['10 FOR I=1 TO 20:PAUSE I:NEXT I']),
]
PRECISION = 0.5                             # seconds
STEP = 10                                   # ms a call to run()


def seconds(lines):
    """The time of RUN, in seconds of the PC-1211."""
    m = pc1211_c.Machine()
    m.press('{MODE}' + ''.join(line + '\n' for line in lines) + '{MODE}' * 3)
    m.per_ms = 1
    m.type('RUN\n')
    start = m.now
    m.run(STEP)
    while pc1211_c._lib.pc1211_state(m._m) != pc1211_c.S_KEY or m.queue:
        m.run(STEP)
        if m.now - start > 600000:
            raise RuntimeError('more than ten minutes: %r' % lines)
    return (m.now - start) / 1000


def main(verbose):
    bad = 0
    for want, lines in READINGS:
        got = seconds(lines)
        ok = abs(got - want) <= PRECISION
        bad += not ok
        if verbose or not ok:
            print('%s %5.1f s, read %d s: %s' % ('ok  ' if ok else 'FAIL', got,
                                                 want, ' / '.join(lines)))
    print('plausible speed: %d readings, %d off by more than %.1f s' % (
        len(READINGS), bad, PRECISION))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main('-v' in sys.argv[1:]))
