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

    def test_joint_flags_program_runs(self):
        cpu = self.run_program('joint_flags')
        self.assertEqual(cpu.read_r(24), 0)
        self.assertEqual(cpu.read_r(25) & Status.SIGNED_OVERFLOW, Status.SIGNED_OVERFLOW)

    @unittest.expectedFailure
    def test_t4_joint_carry_and_signed_overflow(self):
        cpu = self.run_program('joint_flags')
        both = Status.SIGNED_OVERFLOW | Status.CARRY
        self.assertEqual(cpu.read_r(25) & both, both)


class WideFrontend(unittest.TestCase):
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
