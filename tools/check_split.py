#!/usr/bin/env python3
"""Each staged part run alone, as step 3 will set them apart (PLAN.md,
step 1.7).

    python3 tools/check_split.py [--keep] [--no-build]

Copies the files git tracks, as they are in the working tree, into a
temporary folder laid out as the three repositories will be:

    pc1211/          this repository without portal/ and pc1211-portal/
                     (nor FUTURE.md and PLAN.md, which step 3 deletes)
    portal/          the portal repository (next to this one) with
                     portal/ over it, and the PC-1211's disk and sheet
                     copied into its front end, as step 3 does
    pc1211-portal/   pc1211-portal/, its dependencies the two above
                     (PC1211_ROOT, PORTAL_ROOT: paths.py)

and runs each one's checks there. A path that crosses a boundary,
however it is written, finds nothing on the other side and fails.
Untracked files do not come along: asl is linked in from portal/tools,
not built again; the front end's SDL and ImGui sources come from its
build here, not the network.

--keep leaves the folder (its path is printed); --no-build skips the
front ends' native builds (the PC-1211's, the Portal's).
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
PORTAL_REPO = os.path.normpath(os.path.join(ROOT, '..', 'portal'))
sys.path.insert(0, HERE)
import links                                # noqa: E402

def tracked(repo):
    out = subprocess.run(['git', 'ls-files', '-z'], cwd=repo,
                         capture_output=True, check=True).stdout
    return [p for p in out.decode().split('\0') if p]


def copy(src_root, paths, dst_root, strip=''):
    for p in paths:
        dst = os.path.join(dst_root, p[len(strip):])
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(src_root, p), dst)


def layout(tmp):
    mine = tracked(ROOT)
    pc = os.path.join(tmp, 'pc1211')
    po = os.path.join(tmp, 'portal')
    pp = os.path.join(tmp, 'pc1211-portal')
    copy(ROOT, [p for p in mine
                if not p.startswith(('portal/', 'pc1211-portal/'))
                and p not in ('FUTURE.md', 'PLAN.md')], pc)
    copy(PORTAL_REPO, tracked(PORTAL_REPO), po)
    copy(ROOT, [p for p in mine if p.startswith('portal/')
                and p != 'portal/IMPORT.md'], po, 'portal/')
    copy(ROOT, [p for p in mine if p.startswith('pc1211-portal/')], pp,
         'pc1211-portal/')
    asl_in(po)
    # step 3 copies the PC-1211's disk and sheet into portal's front end
    sdl = os.path.join(po, 'emulator', 'sdl')
    os.makedirs(os.path.join(sdl, 'disks'), exist_ok=True)
    subprocess.run([sys.executable, os.path.join(pp, 'portal', 'mkdisk.py'),
                    os.path.join(sdl, 'disks', 'pc1211.img')], check=True,
                   env=env(tmp), stdout=subprocess.DEVNULL)
    shutil.copy2(os.path.join(pp, 'portal', 'pc1211.txt'),
                 os.path.join(sdl, 'sheets', 'pc1211.txt'))
    for d in (pc, po, pp):                  # each its own repository
        subprocess.run(['git', 'init', '-q'], cwd=d, check=True)
        subprocess.run(['git', 'add', '-A'], cwd=d, check=True)
    return pc, po, pp


def env(tmp, **more):
    e = dict(os.environ)
    for k in ('PC1211_IMPL', 'PORTAL_REPO'):
        e.pop(k, None)
    po = os.path.join(tmp, 'portal')
    e.update(PC1211_ROOT=os.path.join(tmp, 'pc1211'), PORTAL_ROOT=po,
             PORTAL_ROM=os.path.join(po, 'roms', 'portal.bin'),
             PORTAL_REQUIRE_ROM='1')
    e.update(more)
    return e


def asl_in(po):
    """asl, built here, linked into the copy."""
    src = os.path.join(ROOT, 'portal', 'emulator', 'i8085', 'asl')
    if not os.path.isdir(src):
        sys.exit('no asl in portal/emulator/i8085/asl: run make check first')
    os.symlink(src, os.path.join(po, 'emulator', 'i8085', 'asl'))


def broken_links(repo, files):
    bad = []
    for f in files:
        for n, target in links.broken(os.path.join(repo, f), repo):
            bad.append('%s:%d: %s' % (f, n, target))
    return bad


def disk_fingerprint(tmp, pp):
    with open(os.path.join(HERE, 'fingerprints.txt')) as f:
        want = dict(reversed(ln.rstrip('\n').split('  ', 1)) for ln in f
                    if ln.strip())['disk pc1211']
    out = os.path.join(tmp, 'pc1211.img')
    subprocess.run([sys.executable, os.path.join(pp, 'portal', 'mkdisk.py'),
                    out], check=True, env=env(tmp), stdout=subprocess.DEVNULL)
    with open(out, 'rb') as f:
        got = hashlib.sha256(f.read()).hexdigest()
    return got == want


def main(argv):
    keep, build = '--keep' in argv, '--no-build' not in argv
    tmp = tempfile.mkdtemp(prefix='pc1211-split-')
    failed = []
    try:
        pc, po, pp = layout(tmp)
        e = env(tmp)
        impl = env(tmp, PC1211_IMPL=os.path.join(pp, 'impl8085.py'))
        steps = [
            ('pc1211', pc, e, ['python3', 'basic/reference.py', '--strict']),
            ('pc1211', pc, e, ['python3', 'basic/programs/check.py']),
            ('pc1211', pc, e, ['make', '-C', 'c', 'check']),
            ('pc1211', pc, e, ['python3', 'math/test_numbers.py']),
            ('pc1211', pc, e, ['python3', 'c/test_speed.py']),
            ('pc1211', pc, env(tmp, PC1211_IMPL='c'),
             ['python3', 'basic/side_by_side.py', '--strict']),
            ('pc1211', pc, e, ['python3', 'machine/test_tape.py']),
            ('pc1211', pc, e, ['python3', 'machine/test_machine.py']),
            ('pc1211', pc, e, ['python3', 'tools/links.py', '.']),
            ('portal', po, e, ['make', '-C', 'emulator/i8085', 'test']),
            ('portal', po, e, ['make', '-C', 'emulator', 'test']),
            ('pc1211-portal', pp, e, ['python3', 'math/test_core.py']),
            ('pc1211-portal', pp, e, ['python3', 'basic/test_basic.py',
                                      '--strict']),
            ('pc1211-portal', pp, e, ['python3', 'portal/test_portal.py']),
            ('pc1211-portal', pc, impl, ['python3', 'machine/test_machine.py']),
            ('pc1211-portal', pp, e, ['python3', 'machine/c_side_by_side.py',
                                      '200']),
            ('pc1211-portal', pc, impl, ['python3', 'machine/test_tape.py',
                                         'Tape.test_load_and_run']),
            ('pc1211-portal', pp, e, ['python3', 'tools/../../pc1211/tools/links.py', '.']),
        ]
        if build:
            deps = os.path.join(ROOT, 'sdl', 'build', 'native', '_deps')
            steps.append(('pc1211', os.path.join(pc, 'sdl'), e, [
                'cmake', '-S', '.', '-B', 'build', '-G', 'Ninja',
                '-DCMAKE_BUILD_TYPE=Release',
                '-DFETCHCONTENT_SOURCE_DIR_SDL3=' + os.path.join(deps, 'sdl3-src'),
                '-DFETCHCONTENT_SOURCE_DIR_IMGUI=' + os.path.join(deps, 'imgui-src')]))
            steps.append(('pc1211', os.path.join(pc, 'sdl'), e,
                          ['cmake', '--build', 'build']))
            sdl = os.path.join(po, 'emulator', 'sdl')
            deps = os.path.join(ROOT, 'portal', 'emulator', 'sdl', 'build',
                                'native', '_deps')
            steps.append(('portal', sdl, e, [
                'cmake', '-S', '.', '-B', 'build', '-G', 'Ninja',
                '-DCMAKE_BUILD_TYPE=Release',
                '-DFETCHCONTENT_SOURCE_DIR_SDL3=' + os.path.join(deps, 'sdl3-src'),
                '-DFETCHCONTENT_SOURCE_DIR_IMGUI=' + os.path.join(deps, 'imgui-src')]))
            steps.append(('portal', sdl, e, ['cmake', '--build', 'build']))
        for part, cwd, en, cmd in steps:
            if 'tools/../../pc1211/tools/links.py' in cmd:
                cmd = ['python3', os.path.join(pc, 'tools', 'links.py'), '.']
            r = subprocess.run(cmd, cwd=cwd, env=en, capture_output=True,
                               text=True)
            what = '%-14s %s' % (part, ' '.join(cmd if len(' '.join(cmd)) < 60
                                                else cmd[:3]))
            last = (r.stdout.strip().splitlines() or [''])[-1][:60]
            print('%s  %s  %s' % ('ok  ' if r.returncode == 0 else 'FAIL', what, last))
            if r.returncode:
                failed.append(what)
                print('\n'.join('      ' + ln for ln in
                                (r.stdout + r.stderr).strip().splitlines()[-15:]))
        # portal's own links: those of the files coming from portal/ only
        # (the portal repository's own are its business)
        mine = [p[len('portal/'):] for p in tracked(ROOT)
                if p.startswith('portal/') and p.endswith('.md')
                and p != 'portal/IMPORT.md']
        bad = broken_links(po, mine)
        print('%s  %-14s %d links of portal/\'s %d Markdown files' % (
            'ok  ' if not bad else 'FAIL', 'portal', len(bad), len(mine)))
        for b in bad:
            print('      ' + b)
        if bad:
            failed.append('portal links')
        same = disk_fingerprint(tmp, pp)
        print('%s  %-14s the PC-1211 disk, against its fingerprint' % (
            'ok  ' if same else 'FAIL', 'pc1211-portal'))
        if not same:
            failed.append('the PC-1211 disk')
    finally:
        if keep:
            print('kept in ' + tmp)
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    print('%d failed' % len(failed))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
