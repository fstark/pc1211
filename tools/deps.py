#!/usr/bin/env python3
"""The staged parts do not reach across their boundaries (PLAN.md,
step 1.7).

    python3 tools/deps.py

Three parts share this repository until step 3: portal/ (the portal
repository's additions), pc1211-portal/ (that repository), and the rest,
pc1211. pc1211-portal may use the other two; pc1211 and portal use
nothing outside themselves. This looks, in the code and build files of
pc1211 and portal, for a path into another part, and follows the
Markdown links of all their documents.

It reads paths as text: a relative path (`../x/`) is resolved from its
file's folder; a path from the root (`portal/x`, `${ROOT}/portal/x`) or a
quoted name in a join (`'portal'`) is taken as the part it names. A
path built otherwise escapes it: make check-split runs each part alone
and catches the rest. Prose is not checked (a document may name another
repository's files, as "pc1211-portal's portal/mkdisk.py" does), nor
are paths out of the repository, to the portal repository next to it
(the ROM, the dumps), which step 3 brings in.

Exempt, because they glue the parts together until step 3: FUTURE.md,
PLAN.md, .gitignore, the root Makefile, tools/, .github/, and
portal/IMPORT.md (step 3's notes). EXCEPTIONS names the rest, with
their reasons.
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import links                                # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

GLUE = ['FUTURE.md', 'PLAN.md', '.gitignore', 'Makefile', 'tools/',
        '.github/', 'portal/IMPORT.md']

# Files allowed to cross, until the step that ends their need.
EXCEPTIONS = {
    'sdl/': 'runs the 8085 version\'s machine binary in portal\'s 8085 '
            'emulator until the C version replaces it (PLAN.md, step 2.4)',
}

CODE = ('.py', '.sh', '.c', '.cpp', '.hpp', '.h', '.in', '.asm', '.inc',
        '.json', '.html', '.cfg', '.yml', 'Makefile', 'CMakeLists.txt')

# The top folders: a path naming one is a path into the repository.
TOP = ['math', 'basic', 'machine', 'sdl', 'manuals', 'docs', 'tools',
       'portal', 'pc1211-portal']
_TOP = '|'.join(re.escape(n) for n in TOP)
# A path: `../` times k, then a name, then `/`; not inside a URL or a
# longer path (`fstark/portal/`), not a mention (`pc1211-portal's
# portal/x`).
RELATIVE = re.compile(r"(?<![\w./$}-])(?<!'s )((?:\.\./)*)([\w.-]+)/")
FROM_ROOT = re.compile(r'\$\{ROOT\}/(%s)/' % _TOP)
# Quoted, only the staged folders' names: `'math'` in a join may be any
# part's own folder, `'pc1211-portal'` is always the staged one.
QUOTED = re.compile(r'[\'"](portal|pc1211-portal)[\'"]')


def crossings(path, line):
    """The paths of a line of path (a pc1211 or portal file) that land in
    another part: (what was written, where it lands)."""
    here = os.path.dirname(path)
    for m in RELATIVE.finditer(line):
        ups, name = m.groups()
        if ups:
            t = os.path.normpath(os.path.join(here, ups + name))
            if t.startswith('..'):
                continue                    # out of the repository
        elif name in TOP:
            t = name if part(path) == 'pc1211' else 'portal/' + name
        else:
            continue
        if part(t + '/') != part(path):
            yield m.group(0), t
    for m in FROM_ROOT.finditer(line):
        if part(m.group(1) + '/') != part(path):
            yield m.group(0), m.group(1)
    for m in QUOTED.finditer(line):
        if m.group(1) == 'pc1211-portal' or part(path) == 'pc1211':
            yield m.group(0), m.group(1)


def part(path):
    if path.startswith('pc1211-portal/'):
        return 'pc1211-portal'
    if path.startswith('portal/'):
        return 'portal'
    return 'pc1211'


def exempt(path):
    return any(path == g or (g.endswith('/') and path.startswith(g))
               for g in GLUE + list(EXCEPTIONS))


def main():
    files = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT,
                           capture_output=True, check=True
                           ).stdout.decode().split('\0')
    bad = 0
    for path in filter(None, files):
        p = part(path)
        if p == 'pc1211-portal' or exempt(path):
            continue
        full = os.path.join(ROOT, path)
        if path.endswith(CODE):
            with open(full, encoding='utf-8', errors='replace') as f:
                for n, line in enumerate(f, 1):
                    for written, lands in crossings(path, line):
                        bad += 1
                        print('%s:%d: %s lands in %s: %s' % (
                            path, n, written, part(lands + '/'),
                            line.strip()[:72]))
        if path.endswith('.md'):
            for n, target in _links(full):
                t = os.path.relpath(os.path.normpath(os.path.join(
                    os.path.dirname(full), target)), ROOT)
                if part(t) != p or t.startswith('..'):
                    bad += 1
                    print('%s:%d: a link out of %s: %s' % (path, n, p, target))
    print('%d crossings out of pc1211 and portal (%d exceptions: %s)' % (
        bad, len(EXCEPTIONS), ', '.join(EXCEPTIONS)))
    return 1 if bad else 0


def _links(path):
    """The relative links of a Markdown file, anchors cut."""
    fence = False
    with open(path, encoding='utf-8') as f:
        for n, line in enumerate(f, 1):
            if line.lstrip().startswith(('```', '~~~')):
                fence = not fence
                continue
            if fence:
                continue
            for target in links.LINK.findall(links.CODE.sub('', line)):
                if re.match(r'[a-zA-Z][a-zA-Z0-9+.-]*:', target) or \
                        target.startswith(('#', '/')):
                    continue
                yield n, target.split('#', 1)[0]


if __name__ == '__main__':
    sys.exit(main())
