#!/usr/bin/env python3
"""Check programs against the basic reference.

    python3 basic/programs/check.py [file.bas ...]     (default: all)
    PC1211_IMPL=c python3 basic/programs/check.py      on another implementation

book/ holds the programs of 119 Practical Programs for the TRS-80 Pocket
Computer (J. C. Craig, Tab Books 1982), aldweb/ one program by Laurent
Duveau, troypress/ Tunnels & Traps from the Troy Press blog (ported: its
published listing never ran on a PC-1211), sharp/ a program of Sharp's
Applications Manual, misc/ a factorial program the earlier C interpreter
was tested with. Sources are kept apart, one folder each.

A program file is a PC-1211 program plus `#` lines:

    # steps N           the length the book gives, in steps, the
                        subroutines it uses included
    # steps N, M here   the book says N, the faithful transcription takes
                        M: an unresolved difference, reported, not failed
    # uses x.bas        another file loaded with it (subroutines)
    # run               no driver: the program alone, started by RUN
    # mode RAD          the angle mode the program needs (default DEG)
    # seed              the displays depend on a random seed left in memory
                        by earlier programs: not compared
    # etc               the book's session stops before the program does
                        (it loops until BREAK or an overflow)
    #> L                typed at the driver's >>> prompt: run label L
    #? text             typed at an INPUT (`#?` alone: ENTER alone)
    #= text             a display, in order (spaces do not count); with
                        none, only the steps and a clean run are checked
    # erratum: ...      a book display corrected, and why (a reading)
    # port: ...         a line changed so that it runs on a PC-1211, for a
                        listing written for another BASIC
    # demo NAME         on the Portal's PC-1211 disk as the file NAME
                        (pc1211-portal's portal/mkdisk.py)

Each program is loaded with the driver.bas of its folder and run from the
driver, the typed lines in order, as the book's examples show them. Its
own lines must take exactly the steps the book gives: that checks the
transcription byte for byte. A run stops after BUDGET statements (some
programs never end); the displays up to there are compared.

A display that differs only in how a number is written (`.9999977889`
for `9.999977889E-01`, `C= 1` for `C= 1.`) counts as `format`: the
book's author retyped the displays, and the oracle corpora, not the
book, decide formats.
"""

import glob
import importlib.util
import os
import re
import sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    'basic_reference', os.path.join(HERE, '..', 'reference.py'))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)


def parse(path):
    lines, meta = [], {'steps': None, 'uses': [], 'keys': [], 'shows': [],
                       'driver': True, 'mode': 'DEG', 'seed': False,
                       'etc': False}
    with open(path, encoding='utf-8') as f:
        for ln in f:
            ln = ln.rstrip('\n')
            if ln[:1].isdigit():
                lines.append(ln)
            elif ln.startswith('# steps '):
                m = re.match(r'# steps (\d+)(?:.*?(\d+) here)?', ln)
                meta['steps'] = int(m.group(1))
                meta['here'] = int(m.group(2)) if m.group(2) else None
            elif ln.startswith('# mode '):
                meta['mode'] = ln.split()[2]
            elif ln.strip() in ('# seed', '# etc'):
                meta[ln.strip()[2:]] = True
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


BUDGET = 20000
NUM = re.compile(r'-?(?:\d+\.?\d*|\.\d+)(?:E[-+]?\d+)?')


def squash(s):
    return ''.join(s.split())


def same_values(a, b):
    """Equal once the numbers are read as values. `E 55` is an exponent;
    numbers are taken before spaces are dropped, so `1.E-01 2.` stays
    two numbers."""
    a, b = (re.sub(r'E (?=\d)', 'E', x) for x in (a, b))
    if squash(NUM.sub('#', a)) != squash(NUM.sub('#', b)):
        return False
    na, nb = NUM.findall(a), NUM.findall(b)
    return len(na) == len(nb) and all(
        Decimal(x.rstrip('.') or '0') == Decimal(y.rstrip('.') or '0')
        for x, y in zip(na, nb))


def check(path, Basic=None):
    """(problems, formats): what is wrong, and the displays that differ
    only in number formatting. Basic: the implementation's class
    (basic/impl.py), the reference's by default."""
    Basic = Basic or B.Basic
    problems, formats = [], []
    here = os.path.dirname(os.path.abspath(path))
    lines, meta = parse(path)
    own = Basic()                   # the book counts the subroutines
    for f in meta['uses']:          # a program needs, with it
        for ln in parse(os.path.join(here, f))[0]:
            own.enter(ln)
    for ln in lines:
        own.enter(ln)
    if meta.get('here') is not None and own.plen == meta['here']:
        formats.append('steps: the book says %d, %d here' % (
            meta['steps'], own.plen))
    elif meta['steps'] is not None and own.plen != meta['steps']:
        problems.append('%d steps, the book says %d' % (own.plen,
                                                       meta['steps']))
    m = Basic()
    m.mode = meta['mode']
    m.budget = BUDGET
    first = ['driver.bas'] if meta['driver'] else []
    for f in first + meta['uses']:
        for ln in parse(os.path.join(here, f))[0]:
            m.enter(ln)
    for ln in lines:
        m.enter(ln)
    m.keys = list(meta['keys'])
    try:
        out = m.command('RUN')
    except NotImplementedError as ex:
        return problems + ['not implemented: %s' % ex], formats
    if meta['seed']:
        return problems, formats
    for k, want in enumerate(meta['shows']):
        got = out[k] if k < len(out) else None
        if got is not None and squash(got) == squash(want):
            continue
        msg = 'display %d: book %r, ours %r' % (
            k + 1, want, got.strip() if got else None)
        if got is not None and same_values(got, want):
            formats.append(msg)
        else:
            problems.append(msg)
    extra = out[len(meta['shows']):]
    if meta['shows'] and extra and not (m.out_of_time or meta['etc']):
        problems.append('%d more displays, the first %r' % (
            len(extra), extra[0].strip()))
    return problems, formats


if __name__ == '__main__':
    verbose = '-v' in sys.argv
    args = [a for a in sys.argv[1:] if a != '-v']
    files = args or sorted(
        f for f in glob.glob(os.path.join(HERE, '*', '*.bas'))
        if os.path.basename(f) != 'driver.bas')
    # the implementation: PC1211_IMPL (basic/impl.py), the reference here
    sys.path.insert(0, os.path.join(HERE, '..'))
    import impl
    chosen = impl.load() if os.environ.get('PC1211_IMPL') else None
    bad = fmt = 0
    for f in files:
        try:
            p, q = check(f, chosen.Basic if chosen else None)
        except Exception as ex:             # a PC-1211 error, whoever raised it
            if not isinstance(getattr(ex, 'code', None), int):
                raise
            p, q = ['error %d while loading' % ex.code], []
        bad += bool(p)
        fmt += bool(q) and not p
        name = os.path.relpath(f, HERE)
        if p:
            print('%-34s %s' % (name, p[0]))
            for x in p[1:]:
                print('%34s %s' % ('', x))
        elif q:
            print('%-34s format (%d)' % (name, len(q)))
            if verbose:
                for x in q:
                    print('%34s %s' % ('', x))
    print('%d programs: %d ok, %d ok but number formats, %d with problems'
          % (len(files), len(files) - bad - fmt, fmt, bad))
    sys.exit(1 if bad else 0)
