import unittest

from experiments.tobe.wide.encoding_v2 import encode
from experiments.tobe.wide.zerolox_fp import FORMATS, Status, canonical_nan, divide, square_root
from experiments.tobe.wide.zerolox_reference import Fault, Machine, ZLX3_V2
from experiments.tobe.wide.zerolox_wide import FP_EXCEPTIONS


class DivideSquareRootTest(unittest.TestCase):
    def test_special_values_and_rounding(self):
        for index, fmt in enumerate(FORMATS):
            one = fmt.pack(False, fmt.bias)
            two = fmt.pack(False, fmt.bias + 1)
            three = two + (1 << (fmt.fraction_bits - 1))
            infinity = fmt.pack(False, fmt.exponent_mask)
            sign = fmt.pack(True)
            nan = canonical_nan(fmt)
            for a, b, result, flags in (
                (one, sign, infinity | sign, Status.DIVZERO),
                (sign, one, sign, 0), (one, infinity | sign, sign, 0),
                (infinity, 0, infinity, 0), (0, 0, nan, Status.INVALID),
                (infinity, infinity, nan, Status.INVALID),
                (nan, one, nan, 0), (infinity + 1, one, nan, Status.INVALID),
            ):
                bits, got = divide(a, b, index, 0)
                self.assertEqual((bits, got & FP_EXCEPTIONS), (result, flags))
            for a, result, flags in (
                (sign, sign, 0), (infinity, infinity, 0),
                (one | sign, nan, Status.INVALID), (infinity | sign, nan, Status.INVALID),
                (infinity + 1, nan, Status.INVALID), (nan | sign, nan, 0),
            ):
                bits, got = square_root(a, index, 0)
                self.assertEqual((bits, got & FP_EXCEPTIONS), (result, flags))
            for op in (lambda mode: divide(one, three, index, mode),
                       lambda mode: square_root(two, index, mode)):
                lower, flags = op(2)
                self.assertTrue(flags & Status.INEXACT)
                self.assertEqual(op(1)[0], lower)
                self.assertEqual(op(3)[0], lower + 1)
            for mode, want in enumerate((0, 0, 0, 1)):
                bits, flags = divide(1, two, index, mode)
                self.assertEqual((bits, flags & FP_EXCEPTIONS),
                                 (want, Status.UNDERFLOW | Status.INEXACT))
            for mode, want in enumerate((infinity, infinity-1, infinity-1, infinity)):
                bits, flags = divide(infinity-1, one-(1 << fmt.fraction_bits), index, mode)
                self.assertEqual((bits, flags & FP_EXCEPTIONS),
                                 (want, Status.OVERFLOW | Status.INEXACT))

    def test_aliased_dest_status_and_sticky_flags(self):
        code = encode('fdiv', a=0, b=1, d=0, fmt=0, rounding=0, c=4)
        code += encode('fsqrt', a=1, d=1, fmt=0, rounding=0, c=0)
        cpu = Machine(code, ZLX3_V2)
        cpu.wide.registers[:2] = [0x3f800000, 0]
        cpu.run()
        self.assertEqual(cpu.wide.registers[:2], [0x7f800000, 0])
        self.assertTrue(cpu.wide.read_c(4) & (int(Status.INF) << 4))
        self.assertEqual(cpu._u_exceptions, Status.DIVZERO)
        self.assertEqual(cpu.wide.read_c(0), 0)

    def test_reserved_sqrt_bits(self):
        code = bytearray(encode('fsqrt', a=0, d=1, fmt=1, rounding=3, c=7))
        Machine(code, ZLX3_V2).step()
        for bit in (0, 12, 13, 14, 15):
            bad = code.copy()
            bad[2 + bit//8] |= 1 << (bit%8)
            with self.assertRaises(Fault):
                Machine(bad, ZLX3_V2).step()
