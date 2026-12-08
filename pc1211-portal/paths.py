"""Where pc1211-portal finds its parts and its two dependencies.

    import paths                    (with this folder on sys.path)

The one file naming places outside this repository (PLAN.md): staged in
pc1211, the dependencies are the repository around this folder and its
portal/ folder; once copied out (PLAN.md, step 3), ext/pc1211 and
ext/portal. PC1211_ROOT and PORTAL_ROOT, if set, say otherwise.
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))

# The dependencies.
PC1211 = os.environ.get('PC1211_ROOT') or os.path.normpath(
    os.path.join(ROOT, '..'))
PORTAL = os.environ.get('PORTAL_ROOT') or os.path.normpath(
    os.path.join(ROOT, '..', 'portal'))

# This repository's parts.
MATH = os.path.join(ROOT, 'math')               # the numeric core
BASIC = os.path.join(ROOT, 'basic')             # the language
MACHINE = os.path.join(ROOT, 'machine')         # the machine layer
PORTAL_LAYER = os.path.join(ROOT, 'portal')     # the Portal's hardware layer
CORES = [MATH, BASIC, MACHINE]                  # asl's include folders

# What they use from pc1211.
PC1211_MATH = os.path.join(PC1211, 'math')
PC1211_BASIC = os.path.join(PC1211, 'basic')
PC1211_MACHINE = os.path.join(PC1211, 'machine')
PROGRAMS = os.path.join(PC1211_BASIC, 'programs')
ORACLES = [os.path.join(PC1211_BASIC, 'Oracle_Basic.md'),
           os.path.join(PC1211_MACHINE, 'Oracle_Machine.md'),
           os.path.join(PC1211_MATH, 'Oracle_Math.md')]

# What they use from portal.
EMU = os.path.join(PORTAL, 'emulator', 'i8085')               # the 8085, asl's wrapper
PORTAL_DISKS = os.path.join(PORTAL, 'disks')    # mkboot.py: a bootable disk
PORTAL_EMULATOR = os.path.join(PORTAL, 'emulator')  # portal.py: the machine


def use(*folders):
    """Put folders first on sys.path, so their modules can be imported."""
    for f in reversed(folders):
        if f not in sys.path:
            sys.path.insert(0, f)
