#!/usr/bin/env python3
"""TEMPORARY: why pc1211-portal/machine/c_side_by_side.py crashes on
Linux (CI, 2026-12-08).

    python3 c/debug_linux.py > debug.txt 2>&1

1. The side-by-side run with Python's fault handler: the Python stack at
   the crash (which library, which call).
2. The same sessions with the C machine's calls recorded (line by line,
   so a crash keeps them), then replayed by a C program built with the
   sanitizers: a fault in the C version shows with its line.
Delete this file once the bug is found.
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
SIDE = os.path.join(ROOT, 'pc1211-portal', 'machine', 'c_side_by_side.py')
TMP = tempfile.mkdtemp()
CALLS = os.path.join(TMP, 'calls.txt')

if len(sys.argv) > 1 and sys.argv[1] == '--record':
    # the child: c_side_by_side with the C machine's calls written down
    sys.path.insert(0, os.path.dirname(SIDE))
    sys.path.insert(0, os.path.join(ROOT, 'pc1211-portal'))
    import paths
    paths.use(os.path.dirname(SIDE), os.path.join(paths.PC1211, 'c'))
    import pc1211_c
    out = open(sys.argv[2], 'w', buffering=1)
    lib = pc1211_c._lib

    class Traced:
        def __getattr__(self, n):
            f = getattr(lib, n)
            if n == 'pc1211_key':
                def key(m, t, c, d):
                    out.write('K %d %d %d\n' % (t, c, d))
                    return f(m, t, c, d)
                return key
            if n == 'pc1211_run':
                def run(m, t, b, w):
                    out.write('R %d %d\n' % (t, b))
                    return f(m, t, b, w)
                return run
            if n == 'pc1211_power_on':
                def power_on(m, h):
                    out.write('P\n')
                    return f(m, h)
                return power_on
            return f
    pc1211_c._lib = Traced()
    import c_side_by_side
    c_side_by_side.run(200, 1211)
    sys.exit(0)

REPLAY = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "pc1211.h"
typedef struct { int used; uint8_t h[8]; uint16_t n; uint8_t d[4096]; } file;
static file files[64];
static file *lookup(const uint8_t h[8])
{
    int i;
    for (i = 0; i < 64; i++)
        if (files[i].used && !memcmp(files[i].h, h, 8)) return &files[i];
    return 0;
}
static void show(void *c, const uint8_t x[24], uint8_t a, int col, int k)
{ (void)c; (void)x; (void)a; (void)col; (void)k; }
static void beep(void *c) { (void)c; }
static int ld(void *c, const uint8_t h[8], uint8_t *t, uint16_t s, uint16_t *l)
{
    file *f = lookup(h);
    (void)c;
    if (!f) return 1;
    if (f->n > s) return 2;
    memcpy(t, f->d, f->n);
    *l = f->n;
    return 0;
}
static int sv(void *c, const uint8_t h[8], const uint8_t *from, uint16_t l)
{
    int i;
    file *f = lookup(h);
    (void)c;
    for (i = 0; !f && i < 64; i++)
        if (!files[i].used) f = &files[i];
    if (!f || l > 4096) { printf("the replay's file store is full\n"); exit(2); }
    f->used = 1; memcpy(f->h, h, 8); f->n = l; memcpy(f->d, from, l);
    return 0;
}
static int rm(void *c, const uint8_t h[8])
{ file *f = lookup(h); (void)c; if (f) f->used = 0; return 0; }
int main(int argc, char **argv)
{
    FILE *in = fopen(argv[1], "r");
    char line[64];
    pc1211 *m = 0;
    pc1211_host h = {0, show, beep, ld, sv, rm};
    long n = 0;
    int sessions = 0;
    (void)argc;
    while (fgets(line, sizeof line, in)) {
        unsigned t, a, b;
        uint32_t wake;
        n++;
        if (line[0] == 'P') {
            free(m);
            m = calloc(1, sizeof *m);
            memset(files, 0, sizeof files);
            pc1211_power_on(m, &h);
            sessions++;
        } else if (line[0] == 'K' && sscanf(line + 2, "%u %u %u", &t, &a, &b) == 3) {
            pc1211_key(m, t, (uint8_t)a, b);
        } else if (line[0] == 'R' && sscanf(line + 2, "%u %u", &t, &a) == 2) {
            pc1211_run(m, t, a, &wake);
        }
    }
    free(m);
    printf("replayed %ld calls, %d sessions, no fault\n", n, sessions);
    return 0;
}
'''


def section(title):
    print('\n==== ' + title, flush=True)


section('1. the side-by-side run, with the fault handler')
r = subprocess.run([sys.executable, '-X', 'faulthandler', SIDE, '200'],
                   capture_output=True, text=True)
print((r.stdout + r.stderr).strip()[-6000:])
print('(exit %d)' % r.returncode)

section('2. recorded, then replayed in C with the sanitizers')
r = subprocess.run([sys.executable, '-X', 'faulthandler', __file__,
                    '--record', CALLS], capture_output=True, text=True)
print((r.stdout + r.stderr).strip()[-3000:])
print('(recording exit %d, %d calls written)' % (
    r.returncode, sum(1 for _ in open(CALLS))))
with open(os.path.join(TMP, 'replay.c'), 'w') as f:
    f.write(REPLAY)
srcs = [os.path.join(HERE, s) for s in ('number.c', 'basic.c', 'machine.c')]
exe = os.path.join(TMP, 'replay')
for flags in (['-O1', '-g', '-fsanitize=address,undefined',
               '-fno-sanitize-recover=all', '-fno-omit-frame-pointer'],
              ['-O2']):
    b = subprocess.run(['cc', '-std=c99', '-w', *flags, '-I' + HERE, *srcs,
                        os.path.join(TMP, 'replay.c'), '-o', exe],
                       capture_output=True, text=True)
    print('-- cc ' + ' '.join(flags))
    if b.returncode:
        print('(does not build)\n' + b.stderr[-2000:])
        continue
    r = subprocess.run([exe, CALLS], capture_output=True, text=True)
    print((r.stdout + r.stderr).strip()[-4000:])
    print('(exit %d)' % r.returncode)
shutil.rmtree(TMP, ignore_errors=True)
