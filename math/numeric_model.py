"""Executable form of math/Numeric_Model.md: 12-digit PC-1211 arithmetic on
integer mantissas, with the display conversion. Reproduces all 96 section A
readings of math/Oracle_Math.md.

    python3 math/numeric_model.py math/Oracle_Math.md

replays every section A test: mismatches against recorded readings are
listed, tests without a reading get the model's prediction. Only + - * /,
parentheses, unary minus and literals are understood; it is a checker for
the arithmetic rules, not an interpreter.
 A value is (sign, mant, exp) with 10**11 <= mant < 10**12
or mant == 0, value = sign * mant * 10**(exp-11)."""
import re
D = 12
LIM = 10**D

def norm(sign, m, E):
    """value = m * 10**E (m any non-negative int) -> canonical (sign, mant, exp)."""
    if m == 0:
        return (1, 0, 0)
    while m >= LIM:
        m //= 10; E += 1                       # truncation
    while m < LIM // 10:
        m *= 10; E -= 1
    exp = E + 11
    if exp > 99: raise ValueError("ERROR 1")
    if exp < -99: return (1, 0, 0)
    return (sign, m, exp)

def from_literal(txt):
    txt = txt.upper()
    m = re.fullmatch(r'(\d*)\.?(\d*)(?:E([+-]?\d+))?', txt)
    ip, fp, ex = m.group(1), m.group(2) or '', int(m.group(3) or 0)
    alld = ip + fp
    stripped = alld.lstrip('0')
    if not stripped: return (1, 0, 0)
    lead = len(alld) - len(stripped)           # leading zeros
    # position of first significant digit: value = int(alld) * 10**(ex - len(fp))
    digits = stripped[:10]                     # input keeps 10 digits
    E = ex - len(fp) + (len(stripped) - len(digits))
    return norm(1, int(digits), E)

def neg(a): s, m, e = a; return (-s if m else 1, m, e)

def mul(a, b):
    s = a[0]*b[0]; m = a[1]*b[1]
    return norm(s, m, (a[2]-11)+(b[2]-11))     # truncated to 12 digits in norm

def div(a, b):
    if b[1] == 0: raise ValueError("ERROR 1")
    s = a[0]*b[0]
    if a[1] == 0: return (1, 0, 0)
    m = (a[1] * LIM) // b[1]                   # 12 or 13 digits, truncated
    return norm(s, m, (a[2]-11)-(b[2]-11)-12)

def align_second(m, d, e):
    """Shift the second operand (exponent e) right by d digits, truncating.
    Measured exception (Numeric_Model.md section 5): when the exponent passes
    from negative to non-negative during the alignment (e < 0 <= e + d) and
    the first digit shifted out (the least significant one) is 8 or 9, the
    last kept digit is set to 0. Readings: A46, A57, A62, A64, A65, A67, A78
    to A80, A88, A90, A91, A95, A96, D72, D80 (hit); A66, A68 to A77, A81 to
    A84, A87, A89, A92 to A94, D18 (not). D18 (dropped 83) and D72 (dropped
    5718) are what separate "first shifted out" from "most significant"."""
    if d >= D: return 0
    q, r = divmod(m, 10**d)
    if e < 0 <= e + d and r % 10 >= 8:
        q -= q % 10
    return q

def add(a, b, subtract=False):
    """X + Y or X - Y."""
    if subtract: b = neg(b)
    if a[1] == 0: return b
    if b[1] == 0: return a
    (sa, ma, ea), (sb, mb, eb) = a, b
    if ea >= eb:
        if ea > eb: mb = align_second(mb, ea - eb, eb)
        e = ea
    else:
        d = eb - ea
        ma = ma // 10**d if d < D else 0       # first operand: plain truncating shift
        e = eb
    v = sa*ma + sb*mb
    s = 1 if v >= 0 else -1
    return norm(s, abs(v), e - 11)

def sub(a, b): return add(a, b, subtract=True)

def display(a):
    s, m, e = a
    if m == 0: return '0.'
    # round to 10 digits, half away from zero
    r = (m + 50) // 100
    if r >= 10**10: r //= 10; e += 1
    digits = str(r).rstrip('0')
    d = len(digits)
    sign = '-' if s < 0 else ''
    if e >= 0 and e <= 9:
        if d <= e + 1: txt = digits.ljust(e+1, '0') + '.'
        else: txt = digits[:e+1] + '.' + digits[e+1:]
    elif e < 0 and d - e <= 10:
        txt = '0.' + '0'*(-e-1) + digits
    else:
        mant = digits[0] + '.' + digits[1:]
        txt = mant + 'E' + ('-' if e < 0 else ' ') + '%02d' % abs(e)
    return sign + txt

# --- tiny expression evaluator: + - * / parentheses, unary minus, literals
class P:
    def __init__(s, t): s.t = t; s.i = 0
    def peek(s): return s.t[s.i] if s.i < len(s.t) else None
    def tok(s): c = s.t[s.i]; s.i += 1; return c
    def expr(s):
        v = s.term()
        while s.peek() in ('+', '-'):
            op = s.tok(); w = s.term()
            v = add(v, w) if op == '+' else sub(v, w)
        return v
    def term(s):
        v = s.unary()
        while s.peek() in ('*', '/'):
            op = s.tok(); w = s.unary()
            v = mul(v, w) if op == '*' else div(v, w)
        return v
    def unary(s):
        if s.peek() == '-': s.tok(); return neg(s.unary())
        return s.atom()
    def atom(s):
        if s.peek() == '(':
            s.tok(); v = s.expr(); s.tok(); return v
        return from_literal(s.tok())

def tokenize(src):
    return re.findall(r'\d+\.?\d*(?:E-?\d+)?|\.\d+(?:E-?\d+)?|[-+*/()]', src.upper())

def evaluate(src):
    try: return display(P(tokenize(src)).expr())
    except ValueError as ex: return str(ex)

if __name__ == '__main__':
    import sys
    text = open(sys.argv[1]).read()
    sec = text[text.index('## A.'):text.index('## B.')]
    tests = re.findall(r'### (A\d+)[^\n]*\n> ([^\n]+)\n= ?([^\n]*)', sec)
    bad = 0
    for name, src, got in tests:
        if '=' in src or re.search(r'[A-DF-Z]', src.upper()):
            continue                            # uses variables: not a pure expression
        got = got.strip().strip('|').strip()
        if got.startswith('1......'): got = 'ERROR 1'
        pred = evaluate(src)
        if not got:
            print(f'{name:5} {src:40} predicted {pred}')
        elif pred != got:
            bad += 1; print(f'{name:5} {src:40} machine {got:20} model {pred}  <-- MISMATCH')
    print(f'{len(tests)} tests, {bad} mismatches among the recorded ones')
