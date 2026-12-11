"""FP GP/GC wire, guard, contextual status, and mixed rounding regressions."""
import itertools
import random
import struct
import unittest

from ..encoding_v2 import FP_GUARDS, encode
from ..zerolox_fp import Status, arithmetic, divide, square_root, unary_fp
from ..zerolox_reference import Fault, Machine, ZLX3_V2
from ..zerolox_wide import FP_EXCEPTIONS
from ..zerolox_wide_v2 import Condition as C, fp_condition, group_hit

UNARY = ('fsqrt', 'frecip', 'frsqrt')


def make(op, family, values, **overrides):
    v = dict(a=0, b=0 if op in UNARY else 1, d=2, af=0, bf=0, df=0,
             rm=0, cs=1, invert=0, c=1)
    v.update(dict(bit=0) if family == 'gp' else dict(sel=1, outsel=0x2f))
    v.update(overrides)
    code = encode(op+family, **v)
    cpu = Machine(code, ZLX3_V2, memory_size=128)
    cpu.wide.registers[:len(values)] = values
    cpu.wide.write_c(1, C.P0 | C.P2 | C.INF)
    cpu._u_exceptions = Status.UNDERFLOW
    return cpu


class FPGuards(unittest.TestCase):
    def test_uniform_random_wire_equivalence(self):
        rng = random.Random(20261211)
        for op, family in FP_GUARDS.values():
            for fmt, rm, invert in itertools.product(range(2), range(5), range(2)):
                for i in range(24):
                    n = 32 << fmt
                    a,b = (rng.getrandbits(n) for _ in range(2))
                    d = rng.getrandbits(64)
                    machine = make(op, family, [a,b,d], af=fmt,
                                   bf=0 if op in UNARY else fmt, df=fmt,
                                   rm=rm, invert=invert)
                    machine.u_rounding = 3
                    initial = machine.wide.read_c(1)
                    effective_rm = 3 if rm == 4 else rm
                    if invert:
                        expected, condition, exc = d, initial, Status.UNDERFLOW
                    else:
                        if op == 'fdiv':
                            bits, flags = divide(a,b,fmt,effective_rm)
                        elif op == 'fsqrt':
                            bits, flags = square_root(a,fmt,effective_rm)
                        elif op in UNARY:
                            bits, flags = unary_fp(op,a,fmt,effective_rm)
                        else:
                            bits, flags = arithmetic(op,a,b,(fmt,)*3,effective_rm)
                        expected, condition = bits, fp_condition(flags)
                        if family == 'gc':
                            condition |= int(group_hit(condition,0x2f))
                        exc = Status.UNDERFLOW | (flags & FP_EXCEPTIONS)
                    machine.step()
                    self.assertEqual((machine.wide.registers[2],machine.wide.read_c(1),
                                      machine._u_exceptions),
                                     (expected,condition,exc),
                                     (op,family,fmt,rm,invert,i))
                    self.assertEqual(machine.parcels,3 if family=='gp' else 4)

    def test_exception_suppression_and_aliases(self):
        cases = [
            ('fdiv',0x3f800000,0,C.FP_DIVZERO),
            ('fdiv',0,0,C.FP_INVALID),
            ('fsqrt',0xbf800000,0,C.FP_INVALID),
            ('frecip',0,0,C.FP_DIVZERO),
            ('frsqrt',0,0,C.FP_DIVZERO),
            ('fmul',0x7f7fffff,0x40000000,C.FP_OVERFLOW),
        ]
        for family,(op,a,b,flag) in itertools.product(('gp','gc'),cases):
            for skip in (0,1):
                cpu=make(op,family,[a,b,0xdeadbeef],d=0,invert=skip)
                old=cpu.wide.read_c(1)
                cpu.step()
                if skip:
                    self.assertEqual(cpu.wide.registers[0],a)
                    self.assertEqual(cpu.wide.read_c(1),old)
                    self.assertEqual(cpu._u_exceptions,Status.UNDERFLOW)
                else:
                    self.assertTrue(cpu.wide.read_c(1)&flag)
                    self.assertEqual(int(cpu.wide.read_c(1))&15,int(family=='gc'))
        # Unconditional through inverted C0; C0 still discards status.
        cpu=make('fdiv','gp',[0x3f800000,0,0],cs=0,c=0,invert=1)
        cpu.step()
        self.assertEqual(cpu.wide.registers[2],0x7f800000)
        self.assertEqual(cpu.wide.read_c(0),0)
        self.assertTrue(cpu._u_exceptions&Status.DIVZERO)

    def test_mixed_rounding_vectors(self):
        f64=lambda x:int.from_bytes(struct.pack('<d',x),'little')
        cases=[
            ('fadd',0x3f800000,f64(2**-24),0,1,0,0x3f800000,C.INEXACT),
            ('fdiv',0x3f800000,f64(3),0,1,0,0x3eaaaaab,C.INEXACT),
            ('fdiv',0x3f800000,f64(3),0,1,2,0x3eaaaaaa,C.INEXACT),
            ('fsqrt',f64((1+2**-24)**2),0,1,0,0,0x3f800000,C.INEXACT),
            ('fsqrt',f64((1+2**-24)**2),0,1,0,3,0x3f800001,C.INEXACT),
            ('fsqrt',f64(2**-298),0,1,0,0,1,C.SUBNORMAL),
            ('fsqrt',f64(2**-300),0,1,0,0,0,C.FP_UNDERFLOW|C.INEXACT),
            ('fsqrt',f64(2**-300),0,1,0,3,1,C.SUBNORMAL|C.FP_UNDERFLOW|C.INEXACT),
            ('fsqrt',f64(2**600),0,1,0,0,0x7f800000,C.INF|C.FP_OVERFLOW|C.INEXACT),
            ('frecip',f64(3),0,1,0,0,0x3eaaaaab,C.INEXACT),
            ('frsqrt',f64(4),0,1,0,0,0x3f000000,0),
            ('frsqrt',f64(2**-600),0,1,0,0,0x7f800000,C.INF|C.FP_OVERFLOW|C.INEXACT),
        ]
        mask=C.INEXACT|C.FP_OVERFLOW|C.FP_UNDERFLOW|C.SUBNORMAL|C.INF|C.FP_INVALID|C.FP_DIVZERO
        for family,(op,a,b,af,bf,rm,result,flags) in itertools.product(('gp','gc'),cases):
            cpu=make(op,family,[a,b,0xffffffffffffffff],af=af,bf=bf,rm=rm)
            cpu.step()
            self.assertEqual(cpu.wide.registers[2],result,(op,af,bf,rm))
            self.assertEqual(cpu.wide.read_c(1)&mask,flags,(op,af,bf,rm))

    def test_reject_reserved_fields_before_skip(self):
        for op,family in FP_GUARDS.values():
            cases=[dict(af=2),dict(df=3),dict(rm=5)]
            cases.extend([dict(b=1),dict(bf=1)] if op in UNARY else [dict(bf=3)])
            for bad in cases:
                cpu=make(op,family,[0,0,7],invert=1,**bad)
                old=cpu.wide.read_c(1)
                with self.assertRaises(Fault):
                    cpu.step()
                self.assertEqual((cpu.wide.registers[2],cpu.wide.read_c(1),cpu._u_exceptions),
                                 (7,old,Status.UNDERFLOW))
