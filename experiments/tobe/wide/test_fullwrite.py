#!/usr/bin/env python3
"""Directed architectural tests of whole-W writeback and explicit no-write cases."""
import unittest
from experiments.tobe.wide.encoding import WIDE_OPS
from experiments.tobe.wide.encoding_v2 import encode, GUARD_OPS
from experiments.tobe.wide.zerolox_wide_v2 import WideStateV2, Condition

FULL = (1<<64)-1
POISON = 0xdeadcafe12345678
D = 5

class LogRegs(list):
    def __init__(self, values):
        super().__init__(values)
        self.reads = []
        self.writes = []
    def __getitem__(self, idx):
        if isinstance(idx,int): self.reads.append(idx)
        return super().__getitem__(idx)
    def __setitem__(self, idx, val):
        if isinstance(idx,int): self.writes.append((idx,val))
        super().__setitem__(idx,val)

class Machine:
    def __init__(self):
        self.registers=[0]*32
        self._u_exceptions=0
        self.u_rounding=0
        self.pc=0
        self.memory=bytearray(1024)
    def read_r(self,r): return self.registers[r] if r else 0
    def check_mem(self,address,size):
        if not 0<=address<=len(self.memory)-size: raise ValueError('memory fault')
    def read_mem(self,address,size):
        self.check_mem(address,size)
        return int.from_bytes(self.memory[address:address+size],'little')

class FullWrite(unittest.TestCase):
    def setUp(self):
        self.w=WideStateV2(64)
        self.w.registers=LogRegs(self.w.registers)
        self.m=Machine()

    def prep(self,a=0,b=0,e=0,f=0,d=POISON,c1=0,c2=0):
        self.w.registers[1:6]=[a,b,e,f,d]
        self.w.conditions[1:3]=[Condition(c1),Condition(c2)]
        self.w.registers.reads.clear();self.w.registers.writes.clear()

    def run_op(self,name,**kw):
        data=encode(name,**kw)
        words=tuple(int.from_bytes(data[i:i+2],'little') for i in range(0,len(data),2))
        self.w.execute(self.m,name,words)

    def legacy(self,name,ad,bd,dd,signed=False):
        op=next(k for k,v in WIDE_OPS.items() if v[0]==name)
        a,b=1,0 if name in ('negw','absw') else 2
        mode=ad | (bd<<4) | (dd<<8) | (int(signed)<<12)
        self.w.execute(self.m,name,((op<<6)|(a<<1),(b<<1)|(D<<6)|(1<<11),mode))

    def result(self,value,explicit_old_d=False):
        self.assertEqual(self.w.registers.writes,[(D,value)])
        if not explicit_old_d: self.assertNotIn(D,self.w.registers.reads)
        self.assertEqual(list.__getitem__(self.w.registers,D),value)

    def no_write(self):
        self.assertEqual(self.w.registers.writes,[])
        self.assertNotIn(D,self.w.registers.reads)
        self.assertEqual(list.__getitem__(self.w.registers,D),POISON)

    def test_legacy_chunk_positions_and_typed_source_reads(self):
        for desc in (0,1,2,3,8,9,10):
            with self.subTest(desc=desc):
                width=(8,16,32,64)[desc&7];shift=width if desc&8 else 0
                self.prep(a=0x444433330002fffe)
                self.legacy('negw',9,0,desc,True)
                self.result((((1<<width)-2)<<shift)&FULL)
                self.assertTrue(self.w.read_c(1)&Condition.NEGATIVE)
        self.prep()
        with self.assertRaises(ValueError): self.legacy('negw',9,0,11,True)
        self.no_write()

    def test_typed_move_all_widths(self):
        for dd,width in enumerate((8,16,24,32,48,64)):
            with self.subTest(width=width):
                self.prep(a=0xff)
                self.run_op('movwt',a=1,d=D,ad=8,dd=dd|8,c=1)
                self.result((1<<width)-1)
                self.assertTrue(self.w.read_c(1)&Condition.NEGATIVE)
        for invalid in (6,7):
            self.prep(a=1)
            with self.assertRaises(ValueError): self.run_op('movwt',a=1,d=D,ad=0,dd=invalid,c=1)
            self.no_write()

    def test_uniform_integer_results_and_no_result(self):
        for op,a,b,expected in [('addwu',0xffff,0,0xffff),('subwu',0,1,0xffff),
                    ('mullowu',2,3,6),('mulhiwu',0xffff,0xffff,0),
                    ('divwu',0xfffa,2,0xfffd),('remwu',0xfff9,3,0xffff)]:
            with self.subTest(op=op):
                self.prep(a=a,b=b)
                self.run_op(op,a=1,b=2,d=D,width=1,signed=1,c=1)
                self.result(expected)
        for op in ('divwu','remwu'):
            self.prep(a=8,b=0)
            self.run_op(op,a=1,b=2,d=D,width=1,signed=0,c=1)
            self.no_write()
            self.assertEqual(self.w.read_c(1),Condition.UNORDERED)

    def test_mixed_integer_guard_write_skip_saturation_divzero(self):
        def gp(op,**over):
            fields=dict(a=1,b=2,d=D,ad=9,bd=9,dd=8,cs=1,bit=0,invert=0,c=2,sat=0)
            self.run_op(op,**(fields|over))
        self.prep(a=127,b=1,c2=Condition.GREATER)
        gp('addgp')
        self.no_write()
        self.assertEqual(self.w.read_c(2),Condition.GREATER)
        self.prep(a=127,b=1,c1=1)
        gp('addgp')
        self.result(128)
        self.prep(a=127,b=1,c1=1)
        gp('addgp',sat=1)
        self.result(127)
        self.prep(a=7,b=0,c1=1)
        gp('divgp')
        self.no_write()
        self.assertEqual(self.w.read_c(2),Condition.UNORDERED)
        self.prep(a=9,b=4,c1=1)
        gp('mullogp')
        self.result(36)
        self.prep(a=0xffff,b=0xffff,c1=1)
        self.run_op('mullogc',a=1,b=2,d=D,ad=1,bd=1,dd=1,cs=1,sel=1,invert=0,c=2,outsel=34,sat=0)
        self.result(1)

    def test_integer_keep_and_typed_replace(self):
        for op,a,b in [('addkeepw',0x7fff,1),('subkeepw',0x8000,1)]:
            with self.subTest(op=op):
                self.prep(a=a,b=b)
                self.run_op(op,a=1,b=2,d=D,width=1,signed=1,c=1)
                self.no_write();self.assertTrue(self.w.read_c(1)&Condition.P0)
        self.prep(a=2,b=3)
        self.run_op('addkeepw',a=1,b=2,d=D,width=1,signed=1,c=1)
        self.result(5);self.assertFalse(self.w.read_c(1)&Condition.P0)
        self.prep(a=0x7fff,b=1,e=0xaabbccdd98765432)
        self.run_op('addpostx',a=1,b=2,e=3,d=D,ad=9,bd=9,dd=9,c=1)
        self.result(0x5432);self.assertTrue(self.w.read_c(1)&Condition.P0)
        self.prep(a=3,b=4,e=0xabcdef)
        self.run_op('subpostx',a=1,b=2,e=3,d=D,ad=9,bd=9,dd=9,c=1)
        self.result(0xffff);self.assertFalse(self.w.read_c(1)&Condition.P0)

    def test_integer_comparison_post_all_actions(self):
        for action,expected in [(0,0x1234),(1,0xfffd),(2,None)]:
            self.prep(a=1,b=2,e=1,f=0x8888777700001234)
            self.run_op('addpostcmp',a=1,b=2,e=3,f=4,d=D,width=1,signed=1,c=1,rel=4,action=action)
            if expected is None: self.no_write()
            else: self.result(expected)
            self.assertTrue(self.w.read_c(1)&Condition.P0)
        self.prep(a=1,b=2,e=9)
        self.run_op('addpostcmp',a=1,b=2,e=3,f=4,d=D,width=1,signed=1,c=1,rel=4,action=2)
        self.result(3)

    def test_q15_specialized_and_general_q_guards(self):
        self.prep(a=0xc000,b=0x4000)
        self.run_op('qmul15',a=1,b=2,d=D,c=1)
        self.result(0xe000)
        self.assertTrue(self.w.read_c(1)&Condition.NEGATIVE)
        for action,expected in [(0,0xffffffffffffe000),(1,0x2000),(2,0),(3,0xe000)]:
            self.prep(a=0xc000,b=0x4000)
            self.run_op('qmul15post',a=1,b=2,d=D,c=1,action=action)
            self.result(expected)
        self.prep(a=0x8000,b=0x8000)
        self.run_op('qmul15post',a=1,b=2,d=D,c=1,action=3)
        self.no_write();self.assertTrue(self.w.read_c(1)&Condition.Q_OVERFLOW)
        for op,a,b,expected,cs in [('qmulgp',0xc000,0x4000,0xe000,1),('qdivgp',0x1000,0x4000,0x2000,1),
                             ('qdivgp',0x1000,0,None,1),('qmulgp',0xc000,0x4000,None,0)]:
            self.prep(a=a,b=b,c1=cs)
            self.run_op(op,a=1,b=2,d=D,type=79,rm=0,cs=1,bit=0,invert=0,c=2,sat=1)
            if expected is None: self.no_write()
            else: self.result(expected)

    def test_general_post_integer_q_and_fp(self):
        for op,typ,a,e,f,result in [('movpostw',9,4,1,0x999900001234,0x1234),
            ('qmovpost',79,4,1,0x999900001234,0x1234),
            ('fmovpost',0,0x40800000,0x3f800000,0x9999999940000000,0x40000000)]:
            for action in (0,1,2):
                with self.subTest(op=op,action=action):
                    self.prep(a=a,e=e,f=f)
                    self.run_op(op,a=1,e=3,f=4,d=D,type=typ,c=1,mode=0,sel=4,action=action)
                    if action==2: self.no_write()
                    else: self.result(result if action==0 else 0xc0800000 if op=='fmovpost' else 0xfffc)
                    self.assertTrue(self.w.read_c(1)&Condition.P0)
            self.prep(a=a,e=e,f=f)
            self.run_op(op,a=1,e=3,f=4,d=D,type=typ,c=1,mode=0,sel=1,action=2)
            self.result(a)

    def test_bitops_and_explicit_insert(self):
        self.prep(a=0x1111222233334444,b=0x2222111144443333)
        self.run_op('xorw',a=1,b=2,d=D,width=3,c=1)
        self.result(0x77777777)
        self.prep(a=0x1111222280003333)
        self.run_op('bfextw',a=1,d=D,width=3,c=1,start=16,length=16,signed=1)
        self.result(0xffff8000)
        self.prep(a=0x1111222233334444,b=0x1234)
        self.run_op('bfinsw',a=1,b=2,d=D,width=5,c=1,start=16,length=16)
        self.result(0x1111222212344444)
        for cond,expected in [(1,None),(0,3)]:
            self.prep(a=1,b=2,c1=cond)
            self.run_op('bitguardw',a=1,b=2,d=D,width=1,c=2,cs=1,sel=1,op=GUARD_OPS.index('xorw'))
            if expected is None:self.no_write()
            else:self.result(expected)

    def test_fp32_fma_guard_and_post_keep(self):
        self.prep(a=0xaaaaaaa03f800000,b=0xbbbbbbbb40000000,e=0xcccccccc3f800000)
        self.run_op('fma',a=1,b=2,e=3,d=D,fmt=0)
        self.result(0x40400000)
        for cs in (0,1):
            self.prep(a=0x3f800000,b=0x40000000,c1=cs)
            self.run_op('faddgp',a=1,b=2,d=D,af=0,bf=0,df=0,rm=0,cs=1,bit=0,invert=0,c=2)
            if cs:self.result(0x40400000)
            else:self.no_write()
        for action in (0,1,2):
            self.prep(a=0x3f800000,b=0x40000000,e=0x3f800000,f=0xabcdefaa3f000000)
            self.run_op('faddpost',a=1,b=2,e=3,f=4,d=D,fmt=0,rounding=0,c=1,rel=4,action=action)
            if action==2:self.no_write()
            else:self.result(0x3f000000 if action==0 else 0xc0400000)

    def test_select_full_source_signed_loads_and_stores(self):
        self.prep(a=0x1111222233334444,b=0x5555666677778888,c1=1)
        self.run_op('selp',a=1,b=2,d=D,c=1,bit=0,invert=0)
        self.result(0x1111222233334444)
        self.m.registers[1]=32
        self.m.memory[32:35]=b'\x12\x34\x80'
        for signed,expected in [(0,0x803412),(1,0xffffffffff803412)]:
            self.prep()
            self.run_op('ldwx',base=1,d=D,width=2,signed=signed,disp=0)
            self.result(expected)
        self.prep(a=0x123456789abc)
        self.run_op('stwx',base=1,a=1,width=2,disp=0)
        self.no_write()
        self.assertEqual(self.m.memory[32:35],b'\xbc\x9a\x78')
        self.prep()
        self.m.memory[32:34]=b'\x34\x80'
        self.run_op('ldsw',base=1,d=D,width=1,disp=0)
        self.result(0xffffffffffff8034)

if __name__=='__main__': unittest.main(verbosity=2)
