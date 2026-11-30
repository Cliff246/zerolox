import unittest

from experiments.cpus.frontends.zerolox import family, major, minor, raw
from ..zerolox_fp import Status
from ..zerolox_reference import Fault, Machine, ZLX1, ZLX3_EXPERIMENTAL
from experiments.tobe.assembler.wide import (
    chunk, encode_branch, encode_c_move, encode_c_state, encode_exception_read,
    encode_fp, encode_integer, encode_mask_branch, encode_memory, encode_select,
    encode_transfer,
)


class ReferenceTest(unittest.TestCase):
    def test_condition_slot_bit_positions(self):
        by_slot = (
            (Status.LESS, Status.EQUAL, Status.GREATER, Status.UNORDERED),
            (Status.ZERO, Status.NEGATIVE, Status.CARRY, Status.SIGNED_OVERFLOW),
            (Status.NAN, Status.INF, Status.SUBNORMAL, Status.INEXACT),
            (Status.INVALID, Status.DIVZERO, Status.OVERFLOW, Status.UNDERFLOW),
        )
        self.assertEqual(tuple(flag.value for slot in by_slot for flag in slot),
                         tuple(1 << bit for bit in range(16)))

    def wide_machine(self, code, values=None, **kwargs):
        cpu = Machine(code, ZLX3_EXPERIMENTAL, memory_size=256, **kwargs)
        for reg, bits in (values or {}).items():
            cpu.wide.registers[reg] = bits
        return cpu

    def test_pc_underflow_saturates_for_r_and_w_branches(self):
        short = raw(minor(6, 31, 30))
        long = raw(major('b21', 31), 0xfffe)
        for code in (short, long, encode_branch(1, 0, -4), encode_mask_branch(1, 1, -4)):
            with self.subTest(code=code.hex()):
                cpu = self.wide_machine(code)
                cpu.wide.write_c(1, Status.LESS)
                cpu.step()
                self.assertEqual(cpu.pc, 0)

    def test_generation_boundaries(self):
        r = raw(family(7, 9, 8))
        w = encode_transfer('movein', 1, 8)
        for profile in (ZLX1, ZLX3_EXPERIMENTAL):
            self.assertEqual(Machine(r, profile).run().read_r(8), 9)
        for w_instruction in (w, encode_fp('fadd', 0, 1, 2)):
            cpu = Machine(r + w_instruction, ZLX1)
            with self.assertRaises(Fault) as error:
                cpu.run()
            self.assertEqual(error.exception.pc, 2)
            self.assertEqual(cpu.retired, 1)
            self.assertIsNone(cpu.wide)
        self.assertEqual(self.wide_machine(r + w).run().wide.registers[1], 9)

    def test_fp_branch_with_c0_and_writable_c(self):
        # max finite FP32 * 2 overflows and takes the branch, skipping getpos.
        kernel = (encode_fp('fmul', 3, 1, 2, condition=0) +
                  encode_fp('fmul', 4, 1, 2, condition=7) +
                  encode_branch(7, 14, 6) + raw(family(7, 1, 8)) +
                  encode_transfer('movez', 9, 4))
        cpu = self.wide_machine(kernel, {1: 0x7f7fffff, 2: 0x40000000}, trace=True).run()
        self.assertEqual(cpu.wide.registers[3:5], [0x7f800000] * 2)
        self.assertEqual(cpu.wide.read_c(0), 0)
        self.assertEqual(cpu.wide.read_c(7),
                         Status.GREATER | Status.INF | Status.OVERFLOW | Status.INEXACT)
        self.assertEqual((cpu.read_r(8), cpu.read_r(9)), (0, 0x7f800000))
        self.assertEqual((cpu.retired, cpu.parcels), (4, 7))
        self.assertEqual([entry[0] for entry in cpu.trace], [0, 4, 8, 14])

    def test_mixed_rounds_once_to_destination(self):
        operation = encode_fp('fadd', 3, 1, 2, formats=(64, 64, 32))
        # 1 + 2**-24 plus 2**-54. FP64-then-FP32 rounds down.
        cpu = self.wide_machine(operation, {1: 0x3ff0000010000000,
                                            2: 0x3c90000000000000,
                                            3: 0xffffffff00000000}).run()
        self.assertEqual(cpu.wide.registers[3], 0x3f800001)

    def test_fp_edge_status(self):
        cases = (
            ('fadd', 0x80000000, 0x80000000, 0x80000000,
             Status.ZERO | Status.NEGATIVE | Status.EQUAL),
            ('fsub', 0x7f800000, 0x7f800000, 0x7fc00000,
             Status.INVALID | Status.NAN | Status.UNORDERED),
            ('fmul', 0, 0x7f800000, 0x7fc00000,
             Status.INVALID | Status.NAN | Status.UNORDERED),
            ('fadd', 0x7f800001, 0, 0x7fc00000,
             Status.INVALID | Status.NAN | Status.UNORDERED),
            ('fadd', 0x7fc00001, 0, 0x7fc00000, Status.NAN | Status.UNORDERED),
            ('fmul', 1, 0x3f000000, 0,
             Status.EQUAL | Status.ZERO | Status.UNDERFLOW | Status.INEXACT),
            ('fmul', 0x00800000, 0x3f000000, 0x00400000,
             Status.GREATER | Status.SUBNORMAL),
        )
        for op, a, b, expected, flags in cases:
            with self.subTest(op=op, a=a, b=b):
                code = encode_fp(op, 0, 1, 2, condition=1)
                cpu = self.wide_machine(code, {0: (1 << 64) - 1, 1: a, 2: b}).run()
                self.assertEqual(cpu.wide.registers[0], expected)
                self.assertEqual(cpu.wide.read_c(1), flags)

    def test_integer_saturation_subword_and_status(self):
        for addend, carry in ((10, Status.CARRY), (5, 0)):
            code = encode_integer('addw', 3, 1, 2, sizes=(0, 0, chunk(8, True)),
                                  condition=1, saturating=True)
            cpu = self.wide_machine(code, {1: 250, 2: addend, 3: 0xdeadbeef00001234}).run()
            self.assertEqual(cpu.wide.registers[3], 0xdeadbeef0000ff34)
            self.assertEqual(cpu.wide.read_c(1), Status.GREATER | carry)
        code = encode_integer('addw', 3, 1, 2, sizes=(chunk(16), chunk(16), chunk(8, True)),
                              condition=1, saturating=True)
        cpu = self.wide_machine(code, {1: 256, 2: 1, 3: 0x1234}).run()
        self.assertEqual(cpu.wide.registers[3], 0xff34)
        self.assertEqual(cpu.wide.read_c(1), Status.GREATER | Status.CARRY | Status.SIGNED_OVERFLOW)

    def test_integer_range_flags_are_independent_of_signed_mode(self):
        range_flags = Status.CARRY | Status.SIGNED_OVERFLOW
        cases = (
            ('addw', 0x01, 0x01, False, 0),
            ('addw', 0xff, 0x01, False, Status.CARRY),
            ('addw', 0x7f, 0x01, False, Status.SIGNED_OVERFLOW),
            ('addw', 0x80, 0x80, False, range_flags),
            ('adcw', 0x7f, 0x7f, True, Status.SIGNED_OVERFLOW),
            ('subw', 0x7f, 0x80, False, range_flags),
            ('sbbw', 0x80, 0x00, True, Status.SIGNED_OVERFLOW),
        )
        for op, left, right, carry_in, expected in cases:
            for signed in (False, True):
                with self.subTest(op=op, left=left, right=right, signed=signed):
                    code = encode_integer(op, 3, 1, 2, sizes=(0, 0, 0), signed=signed,
                                          condition=1, carry_in=2 if carry_in else 0)
                    cpu = self.wide_machine(code, {1: left, 2: right})
                    cpu.wide.write_c(2, Status.CARRY)
                    cpu.run()
                    self.assertEqual(cpu.wide.read_c(1) & range_flags, expected)

    def test_integer_compare_and_select(self):
        for signed, result, flags in ((True, 0xa, Status.LESS), (False, 0xb, Status.GREATER)):
            code = (encode_integer('cmpw', 0, 1, 2, signed=signed, condition=1) +
                    encode_select(0, 3, 4, 1, 2))
            cpu = self.wide_machine(code, {1: 0x80, 2: 0x7f, 3: 0xa, 4: 0xb}).run()
            self.assertEqual(cpu.wide.read_c(1), flags)
            self.assertEqual(cpu.wide.registers[0], result)

    def test_mask_branch(self):
        mask = Status.NAN | Status.INF
        skip = raw(family(7, 1, 8))
        for flags in (Status.NAN, Status.INF, mask, Status.OVERFLOW, Status(0)):
            for invert in (False, True):
                code = encode_mask_branch(7, mask, 8, invert=invert) + skip
                cpu = self.wide_machine(code)
                cpu.wide.write_c(7, flags)
                cpu.run()
                taken = bool(flags & mask) != invert
                self.assertEqual(cpu.read_r(8), 0 if taken else 1)
                self.assertEqual(cpu.wide.read_c(7), flags)
        for displacement in (-65536, 65534):
            cpu = self.wide_machine(encode_mask_branch(0, 0xffff, displacement, invert=True))
            cpu.step()
            self.assertEqual(cpu.pc, max(0, displacement))
        for displacement in (-65538, 1, 65536):
            with self.assertRaises(ValueError):
                encode_mask_branch(1, mask, displacement)
        with self.assertRaises(Fault):
            self.wide_machine(raw((0x134 << 6) | 2, int(mask), 0)).step()

    def test_condition_save_restore_and_moves(self):
        code = (
            encode_c_move(7, 9, source_bank='r') +
            encode_c_state('cpush', 7) +
            encode_c_state('cclr', 7) +
            encode_c_state('cpop', 6) +
            encode_c_move(5, 6) +
            encode_c_move(10, 5, dest_bank='r') +
            encode_c_move(0, 5) +
            encode_c_move(11, 0, dest_bank='r')
        )
        cpu = self.wide_machine(code)
        cpu.registers[2] = 101
        cpu.registers[9] = 0xdead8005
        cpu.run()
        self.assertEqual(cpu.memory[99:101], b'\x05\x80')
        self.assertEqual(cpu.read_r(2), 101)
        self.assertEqual(cpu.wide.read_c(7), 0)
        self.assertEqual(cpu.wide.read_c(6), 0x8005)
        self.assertEqual(cpu.read_r(10), 0x8005)
        self.assertEqual(cpu.read_r(11), 0)

    def test_condition_stack_fault_preserves_state(self):
        for op, sp in (('cpush', 1), ('cpop', 255)):
            cpu = self.wide_machine(encode_c_state(op, 7))
            cpu.registers[2] = sp
            cpu.wide.write_c(7, Status.INF)
            before = bytes(cpu.memory)
            with self.assertRaises(Fault):
                cpu.step()
            self.assertEqual((cpu.pc, cpu.retired, cpu.read_r(2)), (0, 0, sp))
            self.assertEqual(cpu.wide.read_c(7), Status.INF)
            self.assertEqual(bytes(cpu.memory), before)

    def test_accrued_exceptions_are_independent_of_c(self):
        code = (
            encode_fp('fmul', 0, 1, 2, condition=0) +
            encode_exception_read(8) +
            encode_fp('fmul', 0, 3, 4) +
            encode_c_state('cclr', 1) +
            encode_fp('fadd', 0, 5, 5, condition=1) +
            encode_exception_read(9)
        )
        inputs = {1: 0x7f7fffff, 2: 0x40000000, 3: 0, 4: 0x7f800000, 5: 0x3f800000}
        cpu = self.wide_machine(code, inputs).run()
        overflow = Status.OVERFLOW | Status.INEXACT
        self.assertEqual(cpu.read_r(8), overflow)
        self.assertEqual(cpu.read_r(9), overflow | Status.INVALID)
        self.assertEqual(cpu.wide.read_c(0), 0)
        self.assertEqual(cpu.wide.read_c(1), Status.GREATER)
        self.assertEqual(self.wide_machine(encode_exception_read(8)).run().read_r(8), 0)
        with self.assertRaises(Fault):
            Machine(encode_exception_read(8), ZLX1).step()

    def test_carry_chains(self):
        sizes = (chunk(64),) * 3
        for producer, consumer, left, right, high in (
            ('addw', 'adcw', (1 << 64) - 1, 1, 48),
            ('subw', 'sbbw', 0, 1, 46),
        ):
            code = (encode_integer(producer, 0, 1, 2, sizes=sizes, condition=7) +
                    encode_integer(consumer, 6, 3, 4, sizes=sizes, condition=7, carry_in=7))
            cpu = self.wide_machine(code, {1: left, 2: right, 3: 47, 4: 0}).run()
            self.assertEqual(cpu.wide.registers[6], high)
            self.assertEqual(cpu.wide.read_c(7), Status.GREATER)

    def test_transfers_and_unaligned_memory(self):
        code = (encode_memory('stw', 1, 8, -1) + encode_memory('ldw', 2, 8, -1) +
                encode_transfer('movew', 3, 2) + encode_transfer('movez', 9, 3) +
                encode_transfer('movein', 4, 9))
        cpu = self.wide_machine(code, {1: 0xfedcba9876543210, 4: 0xffffffff00000000})
        cpu.registers[8] = 100
        cpu.run()
        self.assertEqual(cpu.wide.registers[1:4], [0xfedcba9876543210] * 3)
        self.assertEqual(cpu.memory[99:107], bytes.fromhex('1032547698badcfe'))
        self.assertEqual(cpu.wide.registers[4], 0x76543210)

    def test_faults_preserve_state(self):
        code = raw(major('push3', 8), (18 << 11) | (10 << 6) | (9 << 1))
        cpu = Machine(code, memory_size=128)
        cpu.registers[2] = 4
        cpu.registers[8] = 99
        before = bytes(cpu.memory)
        with self.assertRaises(Fault):
            cpu.step()
        self.assertEqual(bytes(cpu.memory), before)
        self.assertEqual((cpu.pc, cpu.read_r(2), cpu.retired), (0, 4, 0))

        cpu = self.wide_machine(encode_integer('addw', 3, 1, 2,
                                               sizes=(0, 0, chunk(64, True))),
                                {3: 0x1234})
        with self.assertRaises(Fault):
            cpu.step()
        self.assertEqual((cpu.pc, cpu.wide.registers[3], cpu.parcels), (0, 0x1234, 0))
        for code in (encode_fp('fmul', 3, 1, 2)[:2], raw(0x121 << 6, 0xfc00)):
            with self.assertRaises(Fault):
                self.wide_machine(code).step()


if __name__ == '__main__':
    unittest.main()
