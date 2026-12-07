"""The PC-1211's keys and display for the machine layer's tests: key
scripts as the machine API takes them, the key codes they become
(machine/Machine.md section 2), the display's codes as text, the
annunciators and the cursors (section 3).

Shared by machine/test_machine.py and every implementation's machine.
"""
import importlib.util
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    'basic_reference', os.path.join(HERE, '..', 'basic', 'reference.py'))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

SHOWN = dict(B.SHOWN)
SHOWN.update({0x4D: '▯'})                   # the insertion frame

KEYS = {'ENTER': 0xF0, 'CL': 0xF1, 'MODE': 0xF2, 'SHIFT': 0xF3, 'UP': 0xF4,
        'DOWN': 0xF5, 'LEFT': 0xF6, 'RIGHT': 0xF7, 'ON': 0xF8, 'OFF': 0xF9,
        'SPC': 0x11, 'EXP': 0x4B}
SHIFTED = {'!': 'Q', '"': 'W', '#': 'E', '$': 'R', '%': 'T', '¥': 'Y',
           '?': 'U', ':': 'I', ',': 'O', ';': 'P', 'π': 'UP', '^': '√',
           '<': '(', '>': ')'}
ANNUNCIATORS = ['SHFT', 'DEG', 'RAD', 'GRAD', 'DEF', 'RUN', 'PRO', 'RESERVE']
CURSORS = {0: '_', 1: 'block', 2: 'frame'}


def key_codes(script):
    """Keys for a script: characters as typed (a shifted one gets SHFT
    first), a newline for ENTER, a space for SPC, {NAME} for the others
    ({INS} and {DEL} are SHFT ▶ and SHFT ◀), ᴇ for EXP. {NAME+} holds the
    key until {-}; {NAME*ms} holds it that long. A list of (code, hold):
    hold None, 'held', or milliseconds."""
    return [(c, None) if not isinstance(c, tuple) else c
            for c in _codes(script)]


def _codes(script):
    out = []
    for m in re.finditer(r'\{(\w+)([+]|\*\d+)?\}|\{-\}|(.)', script, re.S):
        name, hold, ch = m.groups()
        if m.group(0) == '{-}':
            out.append(('release', None))
            continue
        if hold:
            h = 'held' if hold == '+' else int(hold[1:])
            out.append((KEYS[name], h))
            continue
        if name == 'INS':
            out += [KEYS['SHIFT'], KEYS['RIGHT']]
        elif name == 'DEL':
            out += [KEYS['SHIFT'], KEYS['LEFT']]
        elif name:
            out.append(KEYS[name])
        elif ch == '\n':
            out.append(KEYS['ENTER'])
        elif ch == ' ':
            out.append(KEYS['SPC'])
        elif ch == 'ᴇ':
            out.append(KEYS['EXP'])
        elif ch in SHIFTED:
            base = SHIFTED[ch]
            out += [KEYS['SHIFT'], KEYS[base] if base in KEYS else B.CODE[base]]
        else:
            out.append(B.CODE[ch.upper()])
    return out
