"""Uniform Q arithmetic against an independent Fraction-based rounding oracle."""
import itertools
import math
import random
import unittest
from fractions import Fraction

from ..encoding_v2 import Q_GUARDS, Q15_TYPE, encode
from ..zerolox_fp import Status
from ..zerolox_reference import Fault, Machine, ZLX3_V2
from ..zerolox_wide_v2 import Condition as C


def run(op, family, values, **overrides):
    v=dict(a=0,b=1,d=2,type=Q15_TYPE,rm=0,cs=1,invert=0,c=1,sat=0)
    v.update(dict(bit=0) if family=='gp' else dict(sel=1,outsel=0x28))
    v.update(overrides)
    m=Machine(encode(op+family,**v),ZLX3_V2,memory_size=128)
    m.wide.registers[:len(values)]=values
    m.wide.write_c(1,C.P0|C.P2|C.NEGATIVE)
    m._u_exceptions=Status.INEXACT
    m.u_rounding=3
    return m


def status(value):
    return C.LESS|C.NEGATIVE if value<0 else C.EQUAL|C.ZERO if value==0 else C.GREATER


def oracle(op,a,b,width,frac,mode,sat,old):
    mask=(1<<width)-1
    limit=1<<(width-1)
    if op=='qdiv' and b==0:
        return old,C.UNORDERED
    x=Fraction(a*b,1<<frac) if op=='qmul' else Fraction(a<<frac,b)
    q=(round,int,math.floor,math.ceil)[mode](x)
    overflow=not -limit<=q<limit
    inexact=x.denominator!=1
    stored=(min(limit-1,max(-limit,q)) if sat else (q+limit)%(2*limit)-limit)
    flags=status(stored)
    if overflow:flags|=C.Q_OVERFLOW
    if inexact:flags|=C.Q_INEXACT
    return (old&~mask)|(stored&mask),flags


class QGuards(unittest.TestCase):
    def test_all_formats_rounding_and_saturation(self):
        rng=random.Random(20261211)
        for size,width in enumerate((8,16,32)):
            limit=1<<(width-1);mask=2*limit-1
            for frac in range(width):
                typ=(size<<6)|frac
                for op,family in Q_GUARDS.values():
                    for rm,sat in itertools.product(range(5),range(2)):
                        samples=[(-limit,-limit),(-limit,-1),(limit-1,1),(1,0),
                                 (0,0),(1,3),(-1,3),(3,-2),(-3,-2),(0,1)]
                        samples.extend((rng.randrange(-limit,limit),rng.randrange(-limit,limit))
                                       for _ in range(6))
                        for a,b in samples:
                            old=rng.getrandbits(64)
                            expected,flags=oracle(op,a,b,width,frac,3 if rm==4 else rm,sat,old)
                            cpu=run(op,family,[a&mask,b&mask,old],type=typ,rm=rm,sat=sat)
                            cpu.step()
                            if family=='gc':
                                flags|=int(bool(flags&C.Q_OVERFLOW))
                            self.assertEqual((cpu.wide.registers[2],cpu.wide.read_c(1),cpu._u_exceptions),
                                             (expected,flags,Status.INEXACT),(op,family,typ,rm,sat,a,b))
                            self.assertEqual(cpu.parcels,3 if family=='gp' else 4)

    def test_suppression_and_aliasing(self):
        for op,family in Q_GUARDS.values():
            for invert,d in itertools.product(range(2),range(3)):
                x=[0xdead8000,0,0x0123456789abcdef]
                m=run(op,family,x,invert=invert,d=d,sat=1)
                old=m.wide.read_c(1)
                m.step()
                expected=x.copy()
                if invert:
                    flags=old
                else:
                    expected[d],flags=oracle(op,-32768,0,16,15,0,1,x[d])
                    if family=='gc':flags|=int(bool(flags&C.Q_OVERFLOW))
                self.assertEqual(m.wide.registers[:3],expected)
                self.assertEqual(m.wide.read_c(1),flags)
                self.assertEqual(m._u_exceptions,Status.INEXACT)
        m=run('qdiv','gc',[1,0,7],cs=0,invert=1,outsel=0x18)
        m.step()
        self.assertEqual((m.wide.registers[2],m.wide.read_c(1)),(7,C.UNORDERED|C.P0))
        m=run('qmul','gp',[0x4000,0x4000,0],cs=0,c=0,invert=1)
        m.step()
        self.assertEqual((m.wide.registers[2],m.wide.read_c(0)),(0x2000,0))

    def test_q15_legacy_equivalence(self):
        rng=random.Random(37)
        for i in range(1024):
            a,b=rng.randrange(65536),rng.randrange(65536)
            legacy=Machine(encode('qmul15',a=0,b=1,d=2,c=1),ZLX3_V2,memory_size=128)
            legacy.wide.registers[:3]=[a,b,0x123456789abc]
            legacy.step()
            general=run('qmul','gp',[a,b,0x123456789abc],sat=1,rm=0)
            general.step()
            self.assertEqual((general.wide.registers[2],general.wide.read_c(1)),
                             (legacy.wide.registers[2],legacy.wide.read_c(1)))

    def test_integer_compatible_status(self):
        rng=random.Random(281)
        for width,desc in ((8,8),(16,9),(32,11)):
            limit=1<<(width-1);mask=2*limit-1
            for op,sat in itertools.product(('add','sub','neg','abs'),range(2)):
                unary=op in ('neg','abs')
                pairs=[(-limit,-limit),(-limit,1),(limit-1,1),(0,0)]
                pairs.extend((rng.randrange(-limit,limit),rng.randrange(-limit,limit))
                             for _ in range(128))
                for a,b in pairs:
                    code=encode(op+'gp',a=0,b=0 if unary else 1,d=2,ad=desc,
                                bd=0 if unary else desc,dd=desc,cs=0,bit=0,invert=1,c=1,sat=sat)
                    m=Machine(code,ZLX3_V2,memory_size=128)
                    m.wide.registers[:2]=[a&mask,b&mask]
                    m.step()
                    q={'add':a+b,'sub':a-b,'neg':-a,'abs':abs(a)}[op]
                    overflow=not -limit<=q<limit
                    v=min(limit-1,max(-limit,q)) if sat else (q+limit)%(2*limit)-limit
                    flags=status(v)|(C.Q_OVERFLOW if overflow else 0)
                    # Integer unsigned carry/borrow is additional context.
                    self.assertEqual(m.wide.read_c(1)&~C.CARRY,flags)
                    self.assertEqual(m.wide.registers[2]&mask,v&mask)

    def test_invalid_format_before_skip(self):
        for op,family in Q_GUARDS.values():
            for bad in (dict(type=8),dict(type=192),dict(rm=5)):
                m=run(op,family,[0,0,7],invert=1,**bad)
                old=m.wide.read_c(1)
                with self.assertRaises(Fault):m.step()
                self.assertEqual((m.wide.registers[2],m.wide.read_c(1)),(7,old))
