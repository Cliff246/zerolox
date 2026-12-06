import unittest

from ..encoding_v2 import encode
from ..zerolox_fp import Status
from ..zerolox_reference import Fault, Machine, ZLX3_V2
from ..zerolox_wide_v2 import Condition as C


class PostFmaTest(unittest.TestCase):
    def machine(self, op, values, **fields):
        cpu = Machine(encode(op, **fields), ZLX3_V2, memory_size=64)
        cpu.wide.registers[:len(values)] = values
        return cpu

    def test_tsfx_golden_parcels(self):
        # w1 in P1.F. P2.T/S/F/X = destination/addend/right/format.
        code = encode('fma', a=1, b=2, e=3, d=4, fmt=1)
        self.assertEqual(code, bytes.fromhex('8257c520'))

    def test_compact_post_status_before_correction(self):
        cpu = self.machine('addkeepw', [127, 1, 0xab44], a=0, b=1, d=2,
                           width=0, signed=1, c=1)
        cpu.step()
        self.assertEqual(cpu.wide.registers[2], 0xab44)
        self.assertEqual(cpu.wide.read_c(1), C.LESS | C.NEGATIVE | C.SIGNED_OVERFLOW | C.P0)
        cpu = self.machine('subkeepw', [9, 1, 0xab44], a=0, b=1, d=2,
                           width=0, signed=0, c=1)
        cpu.step()
        self.assertEqual(cpu.wide.registers[2], 0xab08)
        self.assertEqual(cpu.wide.read_c(1), C.GREATER)

    def test_mixed_alias_and_fault(self):
        for small in (126, 127):
            cpu = self.machine('addpostx', [small, 1, 0xff33], a=0, b=1, e=2,
                               d=2, ad=8, bd=0, dd=8, c=0)
            cpu.step()
            self.assertEqual(cpu.wide.registers[2], 0xff7f if small == 126 else 0xff33)
            self.assertEqual(cpu.wide.read_c(0), 0)
        cpu = self.machine('subpostx', [1, 2, 3], a=0, b=1, e=1, d=2,
                           ad=0, bd=0, dd=7, c=1)
        with self.assertRaises(Fault):
            cpu.step()
        self.assertEqual((cpu.pc, cpu.wide.registers[2], cpu.wide.read_c(1)), (0, 3, 0))

    def test_fused_cancellation_and_special_values(self):
        # (1+2^-23)*(1-2^-23)-1 gives -2^-46 exactly.
        for values, bits, exceptions in (
            ((0x3f800001, 0x3f7ffffe, 0xbf800000), 0xa8800000, 0),
            ((0x80000000, 0x3f800000, 0x80000000), 0x80000000, 0),
            ((0, 0x7f800000, 0x7fc00001), 0x7fc00000, Status.INVALID),
            ((0x7f800000, 0x3f800000, 0xff800000), 0x7fc00000, Status.INVALID),
            ((0x7f800001, 0, 0), 0x7fc00000, Status.INVALID),
        ):
            cpu = self.machine('fma', values, a=0, b=1, e=2, d=2, fmt=0)
            cpu.step()
            self.assertEqual((cpu.wide.registers[2], cpu._u_exceptions), (bits, exceptions))

    def test_fma_rounding_status_and_reserved_descriptor(self):
        # FP32 halfway at 1.0, with exact FP64 addend 2^-24.
        for mode, bits in enumerate((0x3f800000, 0x3f800000, 0x3f800000, 0x3f800001)):
            cpu = self.machine('fmamix', [0x3f800000, 0x3f800000, 0x3e70000000000000],
                               a=0, b=1, e=2, d=2, af=0, bf=0, ef=1, df=0,
                               rounding=mode, c=1)
            cpu.step()
            self.assertEqual(cpu.wide.registers[2], bits)
            self.assertEqual(cpu.wide.read_c(1), C.GREATER | C.INEXACT)
            self.assertEqual(cpu._u_exceptions, Status.INEXACT)
        cpu = self.machine('fmamix', [1, 2, 3], a=0, b=1, e=2, d=2,
                           af=2, bf=0, ef=0, df=0, rounding=0, c=1)
        with self.assertRaises(Fault):
            cpu.step()
        self.assertEqual((cpu.pc, cpu.wide.registers[2], cpu._u_exceptions), (0, 3, 0))
