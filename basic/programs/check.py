#!/usr/bin/env python3
"""Check the book programs against the basic reference.

    python3 basic/programs/check.py [file.bas ...]     (default: all)

A program file is a PC-1211 program plus `#` lines:

    # steps N           the length the book gives, in steps, the
                        subroutines it uses included
    # uses x.bas        another file loaded with it (subroutines)
    # run               no driver: the program alone, started by RUN
    #> L                typed at the driver's >>> prompt: run label L
    #? text             typed at an INPUT (`#?` alone: ENTER alone)
    #= text             a display, in order (spaces do not count); with
                        none, only the steps and a clean run are checked
    # erratum: ...      a book display corrected, and why (a reading)

Each program is loaded with driver.bas and run from the driver, the
typed lines in order, as the book's examples show them. Its own lines
must take exactly the steps the book gives: that checks the
transcription byte for byte.
"""

import glob
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    'basic_reference', os.path.join(HERE, '..', 'reference.py'))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)


def parse(path):
    lines, meta = [], {'steps': None, 'uses': [], 'keys': [], 'shows': [],
                       'driver': True}
    with open(path, encoding='utf-8') as f:
        for ln in f:
            ln = ln.rstrip('\n')
            if ln[:1].isdigit():
                lines.append(ln)
            elif ln.startswith('# steps '):
                meta['steps'] = int(ln.split()[2])
            elif ln.strip() == '# run':
                meta['driver'] = False
            elif ln.startswith('# uses '):
                meta['uses'] += ln.split()[2:]
            elif ln.startswith('#>') or ln.startswith('#?'):
                t = ln[2:].strip()
                meta['keys'].append(t if t else None)
            elif ln.startswith('#='):
                meta['shows'].append(ln[2:].strip())
    return lines, meta


def squash(s):
    return ''.join(s.split())


def check(path):
    """A list of problems, empty if the program checks out."""
    problems = []
    lines, meta = parse(path)
    own = B.Basic()                 # the book counts the subroutines
    for f in meta['uses']:          # a program needs, with it
        for ln in parse(os.path.join(HERE, f))[0]:
            own.enter(ln)
    for ln in lines:
        own.enter(ln)
    if meta['steps'] is not None and own.plen != meta['steps']:
        problems.append('%d steps, the book says %d' % (own.plen,
                                                       meta['steps']))
    m = B.Basic()
    first = ['driver.bas'] if meta['driver'] else []
    for f in first + meta['uses']:
        for ln in parse(os.path.join(HERE, f))[0]:
            m.enter(ln)
    for ln in lines:
        m.enter(ln)
    m.keys = list(meta['keys'])
    try:
        out = m.command('RUN')
    except NotImplementedError as ex:
        return problems + ['not implemented: %s' % ex]
    for k, want in enumerate(meta['shows']):
        got = out[k] if k < len(out) else None
        if got is None or squash(got) != squash(want):
            problems.append('display %d: book %r, ours %r' % (
                k + 1, want, got.strip() if got else None))
    if meta['shows'] and len(out) > len(meta['shows']):
        problems.append('more displays: %r' % [d.strip() for d in
                                               out[len(meta['shows']):]])
    return problems


if __name__ == '__main__':
    files = sys.argv[1:] or sorted(
        f for f in glob.glob(os.path.join(HERE, '*.bas'))
        if os.path.basename(f) not in ('driver.bas',))
    bad = 0
    for f in files:
        try:
            p = check(f)
        except B.Err as ex:
            p = ['error %d while loading' % ex.code]
        bad += bool(p)
        print('%-28s %s' % (os.path.basename(f), 'ok' if not p else p[0]))
        for q in p[1:]:
            print('%28s %s' % ('', q))
    print('%d programs, %d with problems' % (len(files), bad))
    sys.exit(1 if bad else 0)
