import json
from pathlib import Path
import unittest

import assembler as r_assembler
from model import Error
import zlx3_w_exp_v1 as wide_assembler

from experiments.tobe.wide.zerolox_fp import Status
from experiments.tobe.wide.zerolox_reference import Fault, Machine, ZLX1, ZLX3_EXPERIMENTAL

PROGRAMS = Path(__file__).resolve().parents[1] / 'wide' / 'programs'


class WidePrograms(unittest.TestCase):
    def run_program(self, name):
        source = PROGRAMS / f'{name}.zlx'
        obj = wide_assembler.assemble(source.read_text(), str(source))
        program = wide_assembler.build_image(obj)
        cpu = Machine(program, ZLX3_EXPERIMENTAL, memory_size=2048)
        return cpu.run(max_steps=1000)

    def test_transfers(self):
        cpu = self.run_program('transfers')
        self.assertEqual((cpu.read_r(24), cpu.read_r(25)), (0x89abcdef, 0))
        self.assertEqual(cpu.wide.registers[2], 0xfedcba9889abcdef)

    def test_condition_loop(self):
        cpu = self.run_program('condition_loop')
        self.assertEqual((cpu.read_r(24), cpu.read_r(25)), (4, Status.EQUAL))

    def test_condition_stack(self):
        cpu = self.run_program('condition_stack')
        actual = tuple(cpu.read_r(i) for i in (2,24,25,26,27))
        self.assertEqual(actual, (0x301, 0x12345678, 0x8005, 0, 0))
        self.assertEqual(cpu.wide.read_c(1), 0)

    def test_fp_nonfinite(self):
        cpu = self.run_program('fp_nonfinite')
        actual = tuple(cpu.read_r(i) for i in (24,25,26,27))
        exceptions = Status.OVERFLOW | Status.INEXACT
        self.assertEqual(actual, (1, 0x3f800000,
                                 Status.GREATER | Status.INF | exceptions, exceptions))
        self.assertEqual(cpu.wide.read_c(1), 0)

    def test_mixed_fp(self):
        cpu = self.run_program('mixed_fp')
        actual = tuple(cpu.read_r(i) for i in (24,25,26))
        self.assertEqual(actual, (0x3f800001, 0, Status.INEXACT))

    def test_chunks_and_carry(self):
        cpu = self.run_program('chunks_and_carry')
        actual = tuple(cpu.read_r(i) for i in (24,25,26,27))
        self.assertEqual(actual, (0xff34, Status.GREATER | Status.CARRY, 1,
                                 Status.EQUAL | Status.ZERO | Status.CARRY))

    def test_mixed_call(self):
        cpu = self.run_program('mixed_call')
        actual = tuple(cpu.read_r(i) for i in (2,3,24,25))
        self.assertEqual(actual, (0x400, 0x20, 0x80, Status.GREATER))

    def test_t4_joint_carry_and_signed_overflow(self):
        cpu = self.run_program('joint_flags')
        self.assertEqual(cpu.read_r(24), 0)
        self.assertEqual(cpu.read_r(25), Status.EQUAL | Status.ZERO |
                         Status.SIGNED_OVERFLOW | Status.CARRY)


class WideFrontend(unittest.TestCase):
    def test_float_compare_options_mask_and_branch(self):
        source = (
            'fcmp w31:f32, w30:f64, c1\n'
            'fcmp w31:f32, w30:f64, c2, 0x2\n'
            'fcmpm.f64 w29, w28, c3, 0x208\n'
            'fcmpm.f64 w29, w28, c4, 0x8\n'
            'fcmpm.f64 w27, w28, c5, 0x208\n'
            'bc c3, 9, #invalid\n'
            'get a0, 1\n'
            'invalid:\n'
            'rdexc a1\n'
        )
        code = wide_assembler.build_image(wide_assembler.assemble(source))
        self.assertEqual(code[:4], bytes.fromhex('3e50e4f3'))
        self.assertEqual(code[8:14], bytes.fromhex('7a50c5070802'))
        cpu = Machine(code, ZLX3_EXPERIMENTAL)
        cpu.wide.registers[27:32] = [0x7ff8000000000000, 0x7ff0000000000000,
                                     0x7ff0000000000001, 0, 0xbf800000]
        cpu.run()
        self.assertEqual(cpu.wide.read_c(1), Status.LESS | Status.NEGATIVE | Status.ZERO)
        self.assertEqual(cpu.wide.read_c(2), Status.NEGATIVE | Status.ZERO)
        self.assertEqual(cpu.wide.read_c(3), Status.UNORDERED | Status.INVALID)
        self.assertEqual(cpu.wide.read_c(4), Status.UNORDERED)
        self.assertEqual(cpu.wide.read_c(5), Status.UNORDERED)
        self.assertEqual((cpu.read_r(24), cpu.read_r(25)), (0, Status.INVALID))
        masked_only = Machine(code[14:20], ZLX3_EXPERIMENTAL)
        masked_only.wide.registers[28:30] = cpu.wide.registers[28:30]
        masked_only.run()
        self.assertEqual(masked_only.wide.read_c(4), Status.UNORDERED)
        self.assertEqual(masked_only._u_exceptions, Status.INVALID)

    def test_float_compare_reserved_format_and_masked_bits_fault(self):
        for payload in ('00500200', '405000100000'):
            with self.subTest(payload=payload), self.assertRaisesRegex(Fault, 'reserved'):
                Machine(bytes.fromhex(payload), ZLX3_EXPERIMENTAL).run()

    def test_rounded_mixed_and_uniform_forms(self):
        source = (
            'fadd.mix.rne w3:f32, w1:f32, w2:f64\n'
            'fadd.mix.rup w4:f32, w1:f32, w2:f64\n'
            'fadd.f32.rdn w5, w6, w7, c1\n'
        )
        code = wide_assembler.build_image(wide_assembler.assemble(source))
        self.assertEqual(len(code), 12)
        self.assertEqual(int.from_bytes(code[:2], 'little') >> 6, 0x13a)
        cpu = Machine(code, ZLX3_EXPERIMENTAL)
        cpu.wide.registers[1:3] = [0x3f800000, 0x3e70000000000000]  # 1 and 2**-24
        cpu.wide.registers[6:8] = [0xbf800000, 0xb3800000]
        cpu.run()
        self.assertEqual(cpu.wide.registers[3:6], [0x3f800000, 0x3f800001, 0xbf800001])
        self.assertEqual(cpu.wide.read_c(1), Status.LESS | Status.NEGATIVE | Status.INEXACT)

    def test_conversions_and_sticky_exceptions(self):
        source = (
            'itof.f64.u w1, a0\n'
            'fcvt.f32.f64.rtz w1\n'
            'ftoi.f32.u a1, w1\n'
            'ftoi.f64.s.rne a2, w2\n'
            'ftoi.f64.s a3, w2\n'
            'ftoi.f64.s a4, w3\n'
            'rdexc a5\n'
        )
        code = wide_assembler.build_image(wide_assembler.assemble(source))
        cpu = Machine(code, ZLX3_EXPERIMENTAL)
        cpu.registers[24] = 0xffffffff
        cpu.wide.registers[2:4] = [0xc00c000000000000, 0x7ff8000000000000]
        cpu.run()
        self.assertEqual(cpu.wide.registers[1], 0x4f7fffff)
        self.assertEqual(tuple(cpu.read_r(i) for i in range(25, 30)),
                         (0xffffff00, 0xfffffffc, 0xfffffffd, 0x7fffffff,
                          Status.INEXACT | Status.INVALID))

    def test_versioned_objects_and_compatible_r_bytes(self):
        source = 'get t0, &end\naddi t0, 1\nend:'
        obj = wide_assembler.assemble(source)
        self.assertEqual(obj['target'], 'zlx3-w-exp-v1')
        self.assertEqual(wide_assembler.build_image(json.loads(json.dumps(obj))),
                         r_assembler.build_image(r_assembler.assemble(source)))
        with self.assertRaises(Error):
            r_assembler.build_image(obj)
        with self.assertRaises(Error):
            wide_assembler.build_image(r_assembler.assemble(source))
        with self.assertRaises(Error):
            r_assembler.assemble('movein w1, t0')

    def test_r_profile_rejects_first_w_instruction(self):
        code = wide_assembler.build_image(wide_assembler.assemble('get t0, 1\nmovein w1, t0'))
        cpu = Machine(code, ZLX1)
        cpu.step()
        with self.assertRaises(Fault) as failure:
            cpu.step()
        self.assertEqual(failure.exception.pc, 2)
        self.assertEqual((cpu.retired, cpu.read_r(8)), (1, 1))

    def test_long_c_branch_after_r_relaxation_and_data(self):
        source = ('get t0, 0x10\ncmov c1, t0\nbcm c1, 0x30, #far\n'
                  '@jumpto 3000\nfar:\nget a0, 7')
        obj = wide_assembler.assemble(source)
        listing, labels = wide_assembler.link(obj)
        pc, size, _, _ = next(row for row in listing if row[2]=='bcm')
        self.assertEqual(size, 6)
        code = wide_assembler.build_image(obj)
        displacement = int.from_bytes(code[pc+4:pc+6], 'little', signed=True)
        self.assertEqual(pc + 2*displacement, labels['far']['value'])
        cpu = Machine(code, ZLX3_EXPERIMENTAL).run(max_steps=10)
        self.assertEqual(cpu.read_r(24), 7)

    def test_invalid_w_source_reports_location(self):
        cases = (
            ('cmov t0, t1', 'requires at least one C'),
            ('ldw.128 w0, [t0]', 'W memory width'),
            ('fadd.mix w1:f32, w2:f64, w3', 'mixed FP operands'),
            ('fcmp w1:f128, w2, c1', 'operand format'),
            ('fcmp w1, w2, c1, 16', 'does not fit in 4 bits'),
            ('fcmpm w1, w2, c1, 0x10000', 'does not fit in 16 bits'),
            ('addw w0:64hi, w1, w2', 'unavailable on W64'),
            ('bcm c1, 0x30, 65536', 'signed 16-bit parcel displacement'),
            ('bcm c1, 0x10000, 6', 'does not fit in 16 bits'),
            ('bc c1, 16, 4', 'does not fit in 4 bits'),
            ('bcm c1, 1, #missing', 'undefined symbol missing'),
        )
        for source, message in cases:
            with self.subTest(source=source), self.assertRaisesRegex(Error, f'case.zlx:2:.*{message}'):
                wide_assembler.build_image(wide_assembler.assemble('\n'+source, 'case.zlx'))

    def test_short_c_branch_reports_range(self):
        source = 'bc c1, 1, #far\n@jumpto 3000\nfar:'
        with self.assertRaisesRegex(Error, 'signed 11-bit parcel displacement'):
            wide_assembler.build_image(wide_assembler.assemble(source))
