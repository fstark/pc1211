#!/usr/bin/env python3
"""TEMPORARY: why test_def_key_at_print fails on Linux (CI, 2026-12-08).

    python3 c/debug_linux.py

Prints: the platform; a trace of the test's calls into the library (the
state and the cells after each); the same calls replayed by a C program
(plain, then with the sanitizers); the test with the library built
otherwise. Everything goes to the terminal; the library is rebuilt
normally at the end. Delete this file once the bug is found.
"""
import os
import platform
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    return (r.stdout + r.stderr).strip(), r.returncode


def section(title):
    print('\n==== ' + title, flush=True)


section('platform')
print(platform.platform(), platform.machine(), 'python', sys.version.split()[0])
for cc in ('cc', 'gcc', 'clang'):
    if shutil.which(cc):
        print(cc + ':', sh([cc, '--version'])[0].splitlines()[0])

section('the test alone, then the whole suite')
print(sh([sys.executable, os.path.join(ROOT, 'machine', 'test_machine.py'),
          'Manual.test_def_key_at_print'])[0])
print(sh([sys.executable, os.path.join(ROOT, 'machine', 'test_machine.py')]
         )[0].splitlines()[-1])

section('trace: each call, then the state and the cells')
import pc1211_c                             # noqa: E402

STATES = ['KEY', 'REPEAT', 'RUN', 'PRINT', 'PAUSE', 'INPUT', 'VIEW']
lib = pc1211_c._lib
calls = []


class Traced:
    def __getattr__(self, name):
        f = getattr(lib, name)
        if name == 'pc1211_key':
            def key(m, t, code, down):
                f(m, t, code, down)
                calls.append('pc1211_key(m, %d, %d, %d);' % (t, code, down))
                after('key %3d %s' % (code, 'down' if down else 'up  '), m)
            return key
        if name == 'pc1211_run':
            def run(m, t, budget, wake):
                st = f(m, t, budget, wake)
                calls.append('st = pc1211_run(m, %d, %d, &wake); '
                             'printf("run -> %%d\\n", st);' % (t, budget))
                after('run -> %d' % st, m)
                return st
            return run
        return f


machine = None


def after(what, m):
    if machine is not None:
        print('  %-14s state %-6s |%s|' % (
            what, STATES[lib.pc1211_state(m)], machine.cells), flush=True)


pc1211_c._lib = Traced()
machine = pc1211_c.Machine()
machine.press('{MODE}NEW\n10"A":PRINT 1\n20END\n30"S":PRINT 2\n40END\n'
              '{MODE}{MODE}')
calls.append('printf("---- SHIFT A\\n");')
print('---- {SHIFT}A')
got_a = machine.press('{SHIFT}A').strip()
calls.append('printf("---- SHIFT S\\n");')
print('---- {SHIFT}S')
got_s = machine.press('{SHIFT}S').strip()
print('after {SHIFT}A: %r (want 1.), after {SHIFT}S: %r (want 2.)' % (
    got_a, got_s))
pc1211_c._lib = lib

section('the same calls replayed in C')
DRIVE = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "pc1211.h"
static void show(void *c, const uint8_t cells[24], uint8_t a, int col, int k)
{
    int i;
    (void)c; (void)a; (void)col; (void)k;
    printf("  show:");
    for (i = 0; i < 24; i++) printf(" %02x", cells[i]);
    printf("\n");
}
static void beep(void *c) { (void)c; }
static int ld(void *c, const uint8_t h[8], uint8_t *t, uint16_t s, uint16_t *l)
{ (void)c; (void)h; (void)t; (void)s; (void)l; return 1; }
static int sv(void *c, const uint8_t h[8], const uint8_t *f, uint16_t l)
{ (void)c; (void)h; (void)f; (void)l; return 0; }
static int rm(void *c, const uint8_t h[8]) { (void)c; (void)h; return 0; }
int main(void)
{
    pc1211_host h = {0, show, beep, ld, sv, rm};
    pc1211 *m = calloc(1, sizeof *m);
    uint32_t wake;
    int st;
    pc1211_power_on(m, &h);
#include "calls.inc"
    (void)st; (void)wake;
    return 0;
}
'''
tmp = tempfile.mkdtemp()
with open(os.path.join(tmp, 'drive.c'), 'w') as f:
    f.write(DRIVE)
with open(os.path.join(tmp, 'calls.inc'), 'w') as f:
    f.write('\n'.join(calls) + '\n')
srcs = [os.path.join(HERE, s) for s in ('number.c', 'basic.c', 'machine.c')]
for cc, flags in (('cc', ['-O2']), ('cc', ['-O0']),
                  ('cc', ['-O1', '-g', '-fsanitize=address,undefined']),
                  ('clang', ['-O1', '-g', '-fsanitize=memory'])):
    if not shutil.which(cc):
        continue
    exe = os.path.join(tmp, 'drive')
    out, rc = sh([cc, '-std=c99', '-w', *flags, '-I' + HERE, *srcs,
                  os.path.join(tmp, 'drive.c'), '-o', exe])
    print('-- %s %s' % (cc, ' '.join(flags)))
    if rc:
        print('  (does not build: %s)' % out.splitlines()[-1] if out else '')
        continue
    out, rc = sh([exe])
    lines = out.splitlines()
    i = next((k for k, ln in enumerate(lines) if 'SHIFT S' in ln), 0)
    print('\n'.join(lines[i:]))
    print('  (exit %d)' % rc)

section('the test with the library built otherwise')
for env in ({'CFLAGS': '-std=c99 -O0 -w'}, {'CC': 'clang'},
            {'CFLAGS': '-std=c99 -O2 -w -fno-strict-aliasing'}):
    if env.get('CC') and not shutil.which(env['CC']):
        continue
    out, rc = sh(['make', '-s', '-B', '-C', HERE] +
                 ['%s=%s' % kv for kv in env.items()])
    if rc:
        print('%s: does not build: %s' % (env, out))
        continue
    lib_path = pc1211_c.LIB
    os.utime(lib_path, (2e9, 2e9))      # newer than the sources: kept
    out, rc = sh([sys.executable, os.path.join(ROOT, 'machine',
                                               'test_machine.py'),
                  'Manual.test_def_key_at_print'])
    print('%s: %s' % (env, out.splitlines()[-1]))
sh(['make', '-s', '-B', '-C', HERE])
shutil.rmtree(tmp, ignore_errors=True)
print('\n(the library rebuilt as usual)')
