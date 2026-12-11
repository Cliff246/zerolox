import unittest
from itertools import product

from ..encoding_v2 import encode
from ..zerolox_fp import Status
from ..zerolox_reference import Fault, Machine, ZLX3_V2
from ..zerolox_wide_v2 import Condition as C


def machine(op, values, **fields):
    cpu = Machine(encode(op, **fields), ZLX3_V2, memory_size=64)
    cpu.wide.registers[:len(values)] = values
    return cpu


class DraftForms(unittest.TestCase):
    def test_mixed_guards_and_read_before_write(self):
        # signed byte -7 and unsigned byte 3, signed 16-bit output.
        for op, expected in [('add', -4), ('sub', -10), ('neg', 7), ('abs', 7)]:
            unary = op in ('neg', 'abs')
            for family, invert in product(('gp','gc'), (0,1)):
                control = dict(bit=1) if family == 'gp' else dict(sel=0x24,outsel=0x22)
                cpu = machine(op+family, [249,3,0xbeef0000], a=0,b=0 if unary else 1,d=2,
                              ad=8,bd=0,dd=9,c=1,cs=1,invert=invert,**control)
                old = C.CARRY | C.P1
                cpu.wide.write_c(1,old)
                cpu.step()
                if invert:
                    self.assertEqual(cpu.wide.registers[2],0xbeef0000)
                    self.assertEqual(cpu.wide.read_c(1),old)
                else:
                    self.assertEqual(cpu.wide.registers[2],0xbeef0000 | (expected & 65535))
                    status = C.GREATER if expected > 0 else C.NEGATIVE | C.LESS
                    self.assertEqual(cpu.wide.read_c(1) & (C.GREATER|C.NEGATIVE|C.LESS|C.P0),
                                     status | (C.P0 if family=='gc' and expected<0 else 0))

    def test_guarded_product_division(self):
        # Mixed signed and unsigned sources and independent destination size.
        for op, result in [('mullo', -21), ('mulhi', -1), ('div', -2), ('rem', -1)]:
            for family, invert in product(('gp','gc'), (0,1)):
                control = dict(bit=1) if family=='gp' else dict(sel=0x24,outsel=0x22)
                cpu = machine(op+family, [249,3,0xbeef0000], a=0,b=1,d=2,
                              ad=8,bd=0,dd=9,c=1,cs=1,invert=invert,**control)
                old = C.P1|C.CARRY
                cpu.wide.write_c(1,old)
                cpu.step()
                if invert:
                    self.assertEqual(cpu.wide.registers[2],0xbeef0000)
                    self.assertEqual(cpu.wide.read_c(1),old)
                else:
                    self.assertEqual(cpu.wide.registers[2],0xbeef0000|(result&65535))
                    self.assertEqual(cpu.wide.read_c(1), C.NEGATIVE|C.LESS|
                                     (C.P0 if family=='gc' else 0))
        for op, family, invert in product(('div','rem'), ('gp','gc'), (0,1)):
            control = dict(bit=0) if family=='gp' else dict(sel=0x01,outsel=0x18)
            cpu = machine(op+family, [42,0,0xabcd], a=0,b=1,d=2,ad=8,bd=0,dd=9,
                          c=1,cs=1,invert=invert,**control)
            cpu.wide.write_c(1,C.P0)
            cpu.step()
            self.assertEqual(cpu.wide.registers[2],0xabcd)
            self.assertEqual(cpu.wide.read_c(1), C.P0 if invert else
                             C.UNORDERED|(C.P0 if family=='gc' else 0))
            self.assertEqual(cpu._u_exceptions,0)

    def test_guarded_saturation(self):
        # op, input A/B, independent descriptors, clamped result, wrapped result.
        cases = [('add',127,1,8,8,8,127,128),
                 ('sub',0,1,0,0,0,0,255),
                 ('neg',128,0,8,0,8,127,128),
                 ('abs',128,0,8,0,8,127,128),
                 ('mullo',200,2,0,0,0,255,144),
                 ('mulhi',65535,65535,1,1,0,255,0),
                 ('div',128,255,8,8,8,127,128),
                 ('rem',500,1000,1,1,0,255,244),
                 ('add',249,3,8,0,0,0,252),
                 ('add',250,20,0,0,8,127,14)]
        # 65535^2 >> 8 has low byte zero.
        for op,x,y,ad,bd,dd,clamped,wrapped in cases:
            for family,sat,skip in product(('gp','gc'),(0,1),(0,1)):
                control = dict(bit=0) if family=='gp' else dict(sel=0x01,outsel=0x21)
                cpu = machine(op+family,[x,y,0xdeadbeef00],a=0,
                              b=0 if op in ('neg','abs') else 1,d=2,
                              ad=ad,bd=bd,dd=dd,c=1,cs=1,invert=skip,sat=sat,**control)
                cpu.wide.write_c(1,C.P0)
                cpu.step()
                expected = 0 if skip else clamped if sat else wrapped
                self.assertEqual(cpu.wide.registers[2],0xdeadbeef00|expected,
                                 (op,family,sat,skip))
                if skip:
                    self.assertEqual(cpu.wide.read_c(1),C.P0)
                else:
                    flags=cpu.wide.read_c(1)
                    self.assertEqual(bool(flags&C.ZERO), expected==0)
                    self.assertEqual(bool(flags&C.NEGATIVE),bool(dd&8 and expected&128))
                    self.assertEqual(bool(flags&C.P0),family=='gc' and expected==0)
        # Signed overflow is determined before clamping; relation describes output.
        cpu=machine('addgp',[127,1,0],a=0,b=1,d=2,ad=8,bd=8,dd=8,
                    cs=0,bit=0,invert=1,c=1,sat=1)
        cpu.step()
        self.assertEqual(cpu.wide.read_c(1),C.GREATER|C.SIGNED_OVERFLOW)
        # Saturation does not mask an invalid divisor or affect U.
        cpu=machine('divgp',[1,0,55],a=0,b=1,d=2,ad=8,bd=8,dd=8,
                    cs=0,bit=0,invert=1,c=1,sat=1)
        cpu.step()
        self.assertEqual((cpu.wide.registers[2],cpu.wide.read_c(1),cpu._u_exceptions),(55,C.UNORDERED,0))

    def test_compare_post_actions(self):
        for op, raw in [('add',0x80),('sub',0x7e),('neg',0x81),('abs',0x7f)]:
            for action, rel in product(range(3),(0,7)):
                cpu = machine(op+'postcmp',[127,1,0,0x5a,0xab11],a=0,
                              b=0 if op in ('neg','abs') else 1,e=2,f=3,d=4,
                              width=0,signed=1,c=1,rel=rel,action=action)
                cpu.step()
                result = (0x5a,-raw & 255,0x11)[action] if rel else raw
                self.assertEqual(cpu.wide.registers[4],0xab00 | result)
                self.assertEqual(bool(cpu.wide.read_c(1) & C.P0),bool(rel))

    def test_fp_posts(self):
        for left,right,bits,match in [(0xbf800000,0xbf800000,0,True),
                                     (0x80000000,0x80000000,0x80000000,False),
                                     (0x7f800001,0,0x7fc00000,False)]:
            cpu = machine('faddpos',[left,right],a=0,b=1,d=0,fmt=0,rounding=0,c=1)
            cpu.step()
            self.assertEqual(cpu.wide.registers[0],bits)
            self.assertEqual(bool(cpu.wide.read_c(1)&C.P0),match)
            if match:self.assertTrue(cpu.wide.read_c(1)&C.NEGATIVE)
            if left==0x7f800001:self.assertTrue(cpu._u_exceptions&Status.INVALID)
        cpu = machine('fmulpost',[0x40000000,0x40400000,0x7f800001,0xff],a=0,b=1,
                      e=2,f=3,d=3,fmt=0,rounding=0,c=1,rel=8)
        cpu.step()
        self.assertEqual(cpu.wide.registers[3],0xff)
        self.assertEqual(cpu.wide.read_c(1),C.P0|C.GREATER|C.FP_INVALID)
        self.assertTrue(cpu._u_exceptions&Status.INVALID)

    def test_q15(self):
        for a,b,expected in [(-32768,-32768,32767),(1,16384,0),(3,16384,2),
                             (-1,16384,0),(-3,16384,-2)]:
            cpu=machine('qmul15',[a&65535,b&65535,0xab0000],a=0,b=1,d=2,c=1)
            cpu.step()
            self.assertEqual(cpu.wide.registers[2],0xab0000|(expected&65535))
            self.assertEqual(bool(cpu.wide.read_c(1)&C.SIGNED_OVERFLOW),a==b==-32768)

    def test_illegal_before_writeback(self):
        for op,kw in [('addgp',dict(ad=7,bd=0,dd=0,cs=0,bit=0,invert=0)),
                      ('subpostcmp',dict(e=0,f=0,width=0,signed=1,rel=1,action=3))]:
            cpu=machine(op,[19],a=0,b=0,d=0,c=1,**kw)
            with self.assertRaises(Fault):cpu.step()
            self.assertEqual((cpu.pc,cpu.wide.registers[0],cpu.wide.read_c(1)),(0,19,0))
