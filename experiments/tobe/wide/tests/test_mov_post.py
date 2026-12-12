"""Uniform typed MOV-POST: comparison/status triggers and all corrections."""
import itertools
import random
import struct
import unittest

from ..encoding_v2 import encode, decode, WIDTHS_EXT, Q15_TYPE, q_width_fraction
from ..zerolox_fp import Status
from ..zerolox_reference import Fault, Machine, ZLX3_V2
from ..zerolox_wide_v2 import Condition as C


def run(op, values, **kwargs):
    v = dict(a=0,e=1,f=2,d=3,type=0,c=1,mode=0,sel=4,action=0)
    v.update(kwargs)
    cpu = Machine(encode(op, **v), ZLX3_V2, memory_size=128)
    cpu.wide.registers[:len(values)] = values
    cpu.wide.write_c(1,0xffff)
    cpu._u_exceptions = Status.UNDERFLOW
    return cpu


class MovPostTest(unittest.TestCase):
    def test_integer_random_and_aliasing(self):
        rng = random.Random(20261211)
        for size,signed,mode,action in itertools.product(range(6),range(2),range(2),range(3)):
            width = WIDTHS_EXT[size]
            mask = (1<<width)-1
            def value(n):
                n &= mask
                return n-(1<<width) if signed and n>>(width-1) else n
            for i in range(64):
                x = [rng.getrandbits(64) for _ in range(4)]
                a,e,f,d = 0,0 if mode else 1,2,rng.randrange(4)
                # When status mode is used, select from relation-to-zero.
                selector = rng.randrange(16) if not mode else 0x10|rng.randrange(16)
                aa,bb=value(x[a]),value(x[e])
                rel = lambda left,right: 1 if left<right else 2 if left==right else 4
                flags = rel(aa,0)<<4
                if aa==0:flags|=C.ZERO
                if aa<0:flags|=C.NEGATIVE
                hit = bool(rel(aa,0 if mode else bb)&(selector&15))
                result = (x[f],-aa,x[d])[action] if hit else aa
                expected=x.copy()
                expected[d]=(x[d]&~mask)|(result&mask)
                cpu=run('movpostw',x,a=a,e=e,f=f,d=d,type=size|(signed<<3),
                        mode=mode,sel=selector,action=action)
                cpu.step()
                self.assertEqual(cpu.wide.registers[:4],expected)
                self.assertEqual(cpu.wide.read_c(1),flags|int(hit))
                self.assertEqual(cpu._u_exceptions,Status.UNDERFLOW)
                self.assertEqual(cpu.parcels,3)

    def test_fixed_point(self):
        for a,b,action in itertools.product((-32768,-1,0,1,32767),(-32768,0,32767),range(3)):
            cpu=run('qmovpost',[a&65535,b&65535,123,0xabcdef001234],type=Q15_TYPE,sel=1,action=action)
            cpu.step()
            hit=a<b
            expected=(123,min(32767,-a),0x1234)[action] if hit else a
            self.assertEqual(cpu.wide.registers[3],0xabcdef000000|(expected&65535))
            flags=C.LESS|C.NEGATIVE if a<0 else C.ZERO|C.EQUAL if a==0 else C.GREATER
            self.assertEqual(cpu.wide.read_c(1),flags|int(hit))
            self.assertEqual(cpu._u_exceptions,Status.UNDERFLOW)

    def test_all_uniform_q_types_and_packed_selectors(self):
        for size,width in enumerate((8,16,32)):
            mask=(1<<width)-1
            limit=1<<(width-1)
            for n in range(width):
                typ=(size<<6)|n
                self.assertEqual(q_width_fraction(typ),(width,n))
                compare=encode('qcmpw',a=0,b=1,c=1,type=typ)
                self.assertEqual(len(compare),4)
                for a,b,want in ((-limit,0,C.LESS),(limit-1,0,C.GREATER),(1,1,C.EQUAL)):
                    m=Machine(compare,ZLX3_V2,memory_size=128)
                    m.wide.registers[:2]=[a&mask,b&mask]
                    m.step()
                    self.assertEqual(m.wide.read_c(1),want)
                # All six-bit group selectors, including the upper E extension.
                for sel in range(64):
                    for a in (-limit,0,limit-1):
                        cpu=run('qmovpost',[a&mask,0,0x55,0xabcdef0123456789],
                                type=typ,e=0,mode=1,sel=sel)
                        raw=bytes(cpu.memory[:6])
                        parcels=tuple(int.from_bytes(raw[i:i+2],'little') for i in range(0,6,2))
                        self.assertEqual((parcels[1]>>1)&31,sel>>3)
                        self.assertEqual(decode('qmovpost',parcels)['sel'],sel)
                        flags=C.LESS|C.NEGATIVE if a<0 else C.EQUAL|C.ZERO if a==0 else C.GREATER
                        hit=bool((int(flags)>>(4*(sel>>4)))&(sel&15))
                        cpu.step()
                        self.assertEqual(cpu.wide.read_c(1),flags|int(hit))
                        self.assertEqual(cpu.wide.registers[3],
                                         (0xabcdef0123456789&~mask)|((0x55 if hit else a)&mask))
                # Compare-triggered minimum, including the saturating negative boundary.
                cpu=run('qmovpost',[limit,0,1,0],type=typ,sel=1,action=1)
                cpu.step()
                self.assertEqual(cpu.wide.registers[3],limit-1)
        # E high bits are reserved in the physical status-mode encoding.
        code=bytearray(encode('qmovpost',a=0,e=0,f=2,d=3,type=Q15_TYPE,
                              c=1,mode=1,sel=0x22,action=0))
        code[2]|=0x20
        with self.assertRaises(Fault): Machine(code,ZLX3_V2,memory_size=128).step()
        for typ in (8,63,64+16,128+32,192,255):
            code=encode('qcmpw',a=0,b=1,c=1,type=typ)
            with self.assertRaises(Fault): Machine(code,ZLX3_V2,memory_size=128).step()

    def test_fp_classification_raw_moves_and_exception_policy(self):
        for fmt in (0,1):
            width=32<<fmt
            sign=1<<(width-1)
            inf=(0x7f800000 if fmt==0 else 0x7ff0000000000000)
            snan=inf|1
            qnan=inf|(1<<(22 if not fmt else 51))
            one=0x3f800000 if not fmt else 0x3ff0000000000000
            cases=[
                (snan,one,0,8,0,one,C.UNORDERED|C.NAN|C.FP_INVALID|C.P0,Status.INVALID),
                (qnan,one,0,8,0,one,C.UNORDERED|C.NAN|C.P0,0),
                (snan,one,1,0x31,0,one,C.UNORDERED|C.NAN|C.P0,0),
                (snan,one,1,0x31,1,snan|sign,C.UNORDERED|C.NAN|C.P0,0),
                (inf,one,1,0x32,0,one,C.GREATER|C.INF|C.P0,0),
                (1,one,1,0x34,1,1|sign,C.GREATER|C.SUBNORMAL|C.P0,0),
                (sign,0,0,2,1,0,C.EQUAL|C.P0,0),
                (sign,0,0,1,0,sign,C.EQUAL,0),
                (one,0,0,4,2,0x123456789abcdef0,C.GREATER|C.P0,0),
            ]
            for a,b,mode,sel,action,want,flags,exc in cases:
                cpu=run('fmovpost',[a,b,one,0x123456789abcdef0],type=fmt,
                        e=0 if mode else 1,mode=mode,sel=sel,action=action)
                cpu.step()
                self.assertEqual(cpu.wide.registers[3],want)
                self.assertEqual(cpu.wide.read_c(1),flags)
                self.assertEqual(cpu._u_exceptions,Status.UNDERFLOW|exc)
            cpu=run('fmovpost',[snan,one,one,0],type=fmt,c=0,sel=8)
            cpu.step()
            self.assertEqual(cpu.wide.read_c(0),0)
            self.assertTrue(cpu._u_exceptions&Status.INVALID)

    def test_two_bound_clamp(self):
        from ..applied.run import assemble
        for op,kind in (('movpostw',11),('qmovpost',Q15_TYPE),('fmovpost',1)):
            code=assemble(f'{op} w0,w1,w1,w3,{kind},c1,0,1,0\n'
                          f'{op} w3,w2,w2,w3,{kind},c2,0,4,0')
            self.assertEqual(len(code),12)
            if op=='fmovpost':
                pack=lambda n:int.from_bytes(struct.pack('<d',n),'little')
            else:
                mask=(1<<(16 if op=='qmovpost' else 32))-1
                pack=lambda n:n&mask
            for a in range(-32,33):
                cpu=Machine(code,ZLX3_V2,memory_size=128)
                cpu.wide.registers[:3]=list(map(pack,(a,-7,13)))
                cpu.run()
                self.assertEqual(cpu.wide.registers[3],pack(min(13,max(-7,a))))
                self.assertEqual(bool(cpu.wide.read_c(1)&C.P0),a<-7)
                self.assertEqual(bool(cpu.wide.read_c(2)&C.P0),a>13)

    def test_t4_affine_clip(self):
        from ..applied.run import assemble
        code=assemble("""
            fmul.f64 w8,w0,w1,c0
            faddpost w8,w2,w31,w31,w8,1,0,c1,1,0
            fmovpost w8,w30,w30,w8,1,c2,0,4,0
        """)
        self.assertEqual(len(code),16)
        pack=lambda x:int.from_bytes(struct.pack('<d',x),'little')
        rng=random.Random(20261211)
        for _ in range(1024):
            a,b,c=[rng.uniform(-10,10) for _ in range(3)]
            cpu=Machine(code,ZLX3_V2,memory_size=128)
            cpu.wide.registers[:3]=list(map(pack,(a,b,c)))
            cpu.wide.registers[30:32]=[pack(1.),pack(0.)]
            cpu.run()
            raw=a*b+c
            self.assertEqual(cpu.wide.registers[8],pack(min(1.,max(0.,raw))))
            self.assertEqual(bool(cpu.wide.read_c(1)&C.P0),raw<0)
            self.assertEqual(bool(cpu.wide.read_c(2)&C.P0),raw>1)

    def test_reserved_controls(self):
        for op in ('movpostw','fmovpost','qmovpost'):
            for options in (dict(action=3),dict(sel=16),dict(mode=1,e=1),
                            dict(type=15)):
                if op=='qmovpost' and ('sel' in options or 'mode' in options):
                    with self.assertRaises(ValueError):run(op,[0,1,2,3],**options)
                    continue
                cpu=run(op,[0,1,2,3],**options)
                with self.assertRaises(Fault):cpu.step()
                self.assertEqual(cpu.wide.registers[3],3)
                self.assertEqual(cpu.wide.read_c(1),0xffff)
                self.assertEqual(cpu._u_exceptions,Status.UNDERFLOW)
