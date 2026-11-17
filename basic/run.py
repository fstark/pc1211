#!/usr/bin/env python3
"""Run a .bas file through the basic reference and print its displays.

    python3 basic/run.py prog.bas [typed ...]

Each display is printed between bars, 24 columns. PRINT's wait for ENTER
is taken as answered. The typed arguments answer INPUT in order; an empty
argument is ENTER alone. The run stops at the first INPUT with nothing
left to type.
"""

import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    'basic_reference', os.path.join(HERE, 'reference.py'))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)


def run(path, typed=()):
    """(displays, problem): problem is None, or why the run fell short."""
    m = B.Basic()
    with open(path, encoding='utf-8', errors='replace') as f:
        for ln in f:
            ln = ln.strip()
            if ln and ln[0].isdigit():
                try:
                    m.enter(ln)
                except B.Err as ex:
                    return [], 'line refused: error %d: %s' % (ex.code, ln)
    m.keys = [t if t else None for t in typed]
    try:
        return m.command('RUN'), None
    except NotImplementedError as ex:
        return [], 'not implemented: %s' % ex


if __name__ == '__main__':
    out, problem = run(sys.argv[1], sys.argv[2:])
    for d in out:
        print('|%s|' % d)
    if problem:
        print(problem)
