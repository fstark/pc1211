"""Tests for the 8085 core, with hand-assembled code (asl comes later).

Run: python3 machine/emu/test_i8085.py
"""
import random
import unittest

from cpu import CPU, F_AC, F_CY, F_P, F_S, F_Z

ORG = 0x100


def run(code, **regs):
    """Load code + RET at ORG, set registers, call it; return (cpu, T-states)."""
    cpu = CPU()
    cpu.load(ORG, bytes(code) + b"\xC9")
    for k, v in regs.items():
        setattr(cpu, k, v)
    t = cpu.call(ORG) - 10          # minus the trailing RET
    return cpu, t


class Arithmetic(unittest.TestCase):
    def test_add_flags(self):
        cpu, t = run([0x80], a=0x7F, b=0x01)            # ADD B
        self.assertEqual(cpu.a, 0x80)
        self.assertEqual(cpu.f & (F_S | F_Z | F_AC | F_P | F_CY), F_S | F_AC)
        self.assertEqual(t, 4)
        cpu, _ = run([0x80], a=0xFF, b=0x01)
        self.assertEqual(cpu.a, 0)
        self.assertEqual(cpu.f & (F_Z | F_CY | F_P | F_AC), F_Z | F_CY | F_P | F_AC)

    def test_sub_borrow(self):
        cpu, _ = run([0x90], a=0x01, b=0x02)            # SUB B
        self.assertEqual(cpu.a, 0xFF)
        self.assertTrue(cpu.flag(F_CY))
        cpu, _ = run([0xFE, 0x05], a=0x05)              # CPI 5
        self.assertTrue(cpu.flag(F_Z))
        self.assertFalse(cpu.flag(F_CY))
        self.assertEqual(cpu.a, 0x05)

    def test_ana_sets_ac_on_8085(self):
        cpu, _ = run([0xA0], a=0xF0, b=0x0F)            # ANA B
        self.assertEqual(cpu.a, 0)
        self.assertTrue(cpu.flag(F_AC))
        cpu, _ = run([0xB0], a=0xF0, b=0x0F)            # ORA B
        self.assertFalse(cpu.flag(F_AC))

    def test_inr_dcr_keep_carry(self):
        cpu, _ = run([0x37, 0x04], b=0xFF)              # STC; INR B
        self.assertEqual(cpu.b, 0)
        self.assertTrue(cpu.flag(F_Z) and cpu.flag(F_CY))
        cpu, _ = run([0x05], b=0x00)                    # DCR B
        self.assertEqual(cpu.b, 0xFF)
        self.assertFalse(cpu.flag(F_CY))

    def test_daa_exhaustive_bcd_add(self):
        # ADD + DAA on every pair of BCD bytes, with and without carry in.
        cpu = CPU()
        cpu.load(ORG, bytes([0x88, 0x27, 0xC9]))        # ADC B; DAA; RET
        for x in range(100):
            for y in range(100):
                for cin in (0, 1):
                    cpu.a = int(str(x), 16)
                    cpu.b = int(str(y), 16)
                    cpu.f = cin
                    cpu.sp = 0
                    cpu.call(ORG)
                    s = x + y + cin
                    self.assertEqual(cpu.a, int(str(s % 100), 16), (x, y, cin))
                    self.assertEqual(cpu.flag(F_CY), s >= 100, (x, y, cin))

    def test_dad(self):
        cpu, t = run([0x19], hl=0xFFFF, de=0x0002)       # DAD D
        self.assertEqual(cpu.hl, 0x0001)
        self.assertTrue(cpu.flag(F_CY))
        self.assertEqual(t, 10)


class ControlFlow(unittest.TestCase):
    def test_call_ret_and_cycles(self):
        # CALL sub; RET   sub: MVI A,42h; RET
        code = [0xCD, 0x04, 0x01, 0xC9, 0x3E, 0x42, 0xC9]
        cpu = CPU()
        cpu.load(ORG, bytes(code))
        t = cpu.call(ORG)
        self.assertEqual(cpu.a, 0x42)
        self.assertEqual(t, 18 + 7 + 10 + 10)

    def test_conditional_timing(self):
        cpu, t = run([0xC2, 0x05, 0x01, 0x00, 0x00], f=F_Z)  # JNZ not taken
        self.assertEqual(t, 7 + 4 + 4)

    def test_push_pop_psw(self):
        cpu, _ = run([0xF5, 0xC1], a=0x12, f=0xFF)      # PUSH PSW; POP B
        self.assertEqual(cpu.bc, 0x12FF)
        cpu, _ = run([0xC5, 0xF1], bc=0x34FF)           # PUSH B; POP PSW
        self.assertEqual((cpu.a, cpu.f), (0x34, 0xF7))

    def test_io(self):
        seen = []
        cpu = CPU(in_port=lambda p: p + 1, out_port=lambda p, v: seen.append((p, v)))
        cpu.load(ORG, bytes([0xDB, 0x10, 0xD3, 0x80, 0xC9]))  # IN 10h; OUT 80h
        cpu.call(ORG)
        self.assertEqual(seen, [(0x80, 0x11)])


class Undocumented(unittest.TestCase):
    def test_dsub(self):
        cpu, t = run([0x08], hl=0x1000, bc=0x0001)
        self.assertEqual(cpu.hl, 0x0FFF)
        self.assertFalse(cpu.flag(F_CY))
        self.assertEqual(t, 10)
        cpu, _ = run([0x08], hl=0x0000, bc=0x0001)
        self.assertEqual(cpu.hl, 0xFFFF)
        self.assertTrue(cpu.flag(F_CY))

    def test_arhl(self):
        cpu, _ = run([0x10], hl=0x8003)
        self.assertEqual(cpu.hl, 0xC001)
        self.assertTrue(cpu.flag(F_CY))

    def test_rdel(self):
        cpu, _ = run([0x37, 0x18], de=0x8001)           # STC; RDEL
        self.assertEqual(cpu.de, 0x0003)
        self.assertTrue(cpu.flag(F_CY))

    def test_ldhi_ldsi(self):
        cpu, _ = run([0x28, 0x10], hl=0x1FF8)
        self.assertEqual(cpu.de, 0x2008)
        cpu = CPU()
        cpu.load(ORG, bytes([0x38, 0x02, 0xC9]))
        cpu.sp = 0x8000
        cpu.call(ORG)
        self.assertEqual(cpu.de, 0x7FFE + 2)            # SP after the CALL push

    def test_shlx_lhlx(self):
        cpu, _ = run([0xD9, 0x21, 0, 0, 0xED], hl=0xBEEF, de=0x4000)
        self.assertEqual(cpu.read(0x4000, 2), b"\xEF\xBE")
        self.assertEqual(cpu.hl, 0xBEEF)


class BcdLoop(unittest.TestCase):
    """A 6-byte packed BCD add, the shape of the future mantissa add."""

    CODE = bytes([
        0x0E, 0x06,         # MVI C,6
        0xB7,               # ORA A        (clear CY)
        0x1A,               # loop: LDAX D
        0x8E,               # ADC M
        0x27,               # DAA
        0x12,               # STAX D
        0x1B,               # DCX D
        0x2B,               # DCX H
        0x0D,               # DCR C
        0xC2, 0x03, 0x01,   # JNZ loop
        0xC9,               # RET
    ])

    def test_random(self):
        rnd = random.Random(1211)
        cpu = CPU()
        cpu.load(ORG, self.CODE)
        for _ in range(2000):
            x, y = rnd.randrange(10**12), rnd.randrange(10**12)
            cpu.load(0x2000, bytes.fromhex(f"{x:012d}"))
            cpu.load(0x3000, bytes.fromhex(f"{y:012d}"))
            cpu.de, cpu.hl, cpu.sp = 0x2005, 0x3005, 0
            cpu.call(ORG)
            self.assertEqual(cpu.read(0x2000, 6).hex(), f"{(x + y) % 10**12:012d}")
            self.assertEqual(cpu.flag(F_CY), x + y >= 10**12)


if __name__ == "__main__":
    unittest.main()
