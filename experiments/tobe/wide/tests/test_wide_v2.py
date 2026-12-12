import itertools
import random
import unittest
from experiments.tobe.wide.encoding_v2 import FORMS, encode, decode, WIDTHS_EXT
from experiments.tobe.wide.zerolox_reference import Machine,Fault,ZLX1,ZLX3_V2
from experiments.tobe.wide.zerolox_wide_v2 import Condition as C
from experiments.tobe.wide.zerolox_fp import Status
from experiments.tobe.assembler.wide import encode_integer,encode_fp,encode_fp_compare,encode_c_move

class V2Test(unittest.TestCase):
    def run_form(self,name,regs=(),flags=0,**kw):
        code=encode(name,**kw)
        cpu=Machine(code,ZLX3_V2,memory_size=256)
        cpu.wide.registers[:len(regs)]=regs
        cpu.wide.write_c(kw['c'],flags)
        cpu.step()
        self.assertEqual(cpu.parcels,FORMS[name].parcels)
        return cpu

    def test_all_formats_roundtrip(self):
        rng=random.Random(12)
        for name,f in FORMS.items():
            for _ in range(250):
                values={k:rng.randrange(1<<n) for k,n in f.fields}
                if name=='qmovpost' and values['mode']:
                    # Encoder/decoder expose logical E and six-bit selector,
                    # not their overlapping physical wire fields.
                    values['e']=0
                    values['sel']=rng.randrange(64)
                code=encode(name,**values)
                words=tuple(int.from_bytes(code[i:i+2],'little') for i in range(0,len(code),2))
                self.assertEqual(decode(name,words),values)
                self.assertEqual(len(code),2*f.parcels)
                with self.assertRaises(Fault):Machine(code,ZLX1,memory_size=64).step()

    def test_integer_uniform_vs_sized(self):
        rng=random.Random(100)
        for short in ('addw','subw','negw','absw','cmpw'):
            for w,s in itertools.product(range(4),range(2)):
                for _ in range(100):
                    unary=short in ('negw','absw')
                    a,b,d=0,0 if unary else 1,0 if short=='cmpw' else 2
                    regs=[rng.getrandbits(64) for i in range(3)]
                    compact=self.run_form(short+'u',regs,a=a,b=b,d=d,c=1,width=w,signed=s)
                    code=encode_integer(short,d,a,b,sizes=(w,0 if unary else w,0 if short=='cmpw' else w),signed=s,condition=1)
                    other=Machine(code,ZLX3_V2,memory_size=64)
                    other.wide.registers[:3]=regs;other.step()
                    self.assertEqual(compact.wide.registers,other.wide.registers)
                    self.assertEqual(compact.wide.conditions,other.wide.conditions)

    def test_uniform_product_halves(self):
        rng = random.Random(149)
        for w, width in enumerate((8, 16, 32, 64)):
            n = 1 << width
            mask = n - 1
            sign = n >> 1
            edges = (0, 1, 2, sign-1, sign, sign+1, mask-1, mask)
            pairs = list(itertools.product(edges, repeat=2))
            pairs += [(rng.randrange(n), rng.randrange(n)) for _ in range(256)]
            for a, b in pairs:
                sa, sb = (x-n if x >= sign else x for x in (a, b))
                unsigned, signed = a*b, sa*sb
                for s, product in enumerate((unsigned, signed)):
                    for high, op in enumerate(('mullowu', 'mulhiwu')):
                        with self.subTest(width=width, signed=s, high=high, a=a, b=b):
                            dest = rng.choice((0, 1, 2))
                            regs = [(rng.getrandbits(64)&~mask)|a,
                                    (rng.getrandbits(64)&~mask)|b, rng.getrandbits(64)]
                            cpu = self.run_form(op, regs, flags=0xffff, a=0, b=1,
                                                d=dest, width=w, signed=s, c=1)
                            raw = ((product % (n*n)) // (n if high else 1)) % n
                            value = raw-n if s and raw >= sign else raw
                            expected = C.LESS|C.NEGATIVE if value < 0 else (
                                C.EQUAL|C.ZERO if value == 0 else C.GREATER)
                            if unsigned >= n:
                                expected |= C.CARRY
                            if not -sign <= signed < sign:
                                expected |= C.SIGNED_OVERFLOW
                            self.assertEqual(cpu.wide.registers[dest], (regs[dest]&~mask)|raw)
                            self.assertEqual(cpu.wide.read_c(1), expected)
                            self.assertEqual(cpu._u_exceptions, 0)
        cpu = self.run_form('mulhiwu', [255, 2, 0x123400], a=0, b=1, d=2,
                            width=0, signed=1, c=0)
        self.assertEqual(cpu.wide.registers[2], 0x1234ff)
        self.assertEqual(cpu.wide.read_c(0), 0)

    def test_uniform_divide_remainder(self):
        rng = random.Random(171)
        for w, width in enumerate((8, 16, 32, 64)):
            n = 1 << width
            mask = n - 1
            sign = n >> 1
            edges = (0, 1, 2, sign-1, sign, sign+1, mask-1, mask)
            pairs = list(itertools.product(edges, repeat=2))
            pairs += [(rng.randrange(n), rng.randrange(n)) for _ in range(256)]
            for a, b in pairs:
                sa, sb = (x-n if x >= sign else x for x in (a,b))
                for signed in (0, 1):
                    x, y = (sa,sb) if signed else (a,b)
                    for op in ('divwu','remwu'):
                        dest = rng.choice((0,1,2))
                        regs = [(rng.getrandbits(64)&~mask)|a,
                                (rng.getrandbits(64)&~mask)|b, rng.getrandbits(64)]
                        cpu = self.run_form(op, regs, flags=0xffff, a=0,b=1,d=dest,
                                            width=w,signed=signed,c=1)
                        if b == 0:
                            self.assertEqual(cpu.wide.registers, regs + [0]*29)
                            self.assertEqual(cpu.wide.read_c(1), C.UNORDERED)
                        else:
                            q = x//y
                            if x*y < 0 and x % y:
                                q += 1
                            raw = (q if op=='divwu' else x-q*y) & mask
                            value = raw-n if signed and raw >= sign else raw
                            expected = C.LESS|C.NEGATIVE if value < 0 else (
                                C.EQUAL|C.ZERO if value == 0 else C.GREATER)
                            if op=='divwu' and sa==-sign and sb==-1:
                                expected |= C.SIGNED_OVERFLOW
                            self.assertEqual(cpu.wide.registers[dest], (regs[dest]&~mask)|raw)
                            self.assertEqual(cpu.wide.read_c(1), expected)
                        self.assertEqual(cpu._u_exceptions, 0)

    def test_status_and_u(self):
        code=encode_fp('fmul',3,1,2,formats=(32,)*3,condition=1)
        cpu=Machine(code,ZLX3_V2)
        cpu.wide.registers[1:3]=[0x7f7fffff,0x40000000];cpu.run()
        self.assertEqual(cpu.wide.read_c(1),C.GREATER|C.INF|C.INEXACT|C.FP_OVERFLOW)
        self.assertEqual(cpu._u_exceptions,Status.OVERFLOW|Status.INEXACT)
        code=encode_fp_compare('fcmpm',1,2,1,formats=(32,32),option=int(C.UNORDERED))
        cpu=Machine(code,ZLX3_V2)
        cpu.wide.registers[1:3]=[0x7f800001,0];cpu.run()
        self.assertEqual(cpu.wide.read_c(1),C.UNORDERED)
        self.assertEqual(cpu._u_exceptions,Status.INVALID)

    def test_carry_and_raw_moves(self):
        code=encode_integer('addw',3,1,2,sizes=(0,0,0),condition=1)+encode_integer('adcw',4,0,0,sizes=(0,0,0),condition=2,carry_in=1)+encode_c_move(5,1,dest_bank='r',source_bank='c')
        cpu=Machine(code,ZLX3_V2)
        cpu.wide.registers[1:3]=[255,1];cpu.run()
        self.assertEqual(cpu.wide.registers[4],1)
        self.assertEqual(cpu.read_r(5),int(C.CARRY|C.ZERO|C.EQUAL))

    def test_numeric_predicates(self):
        for a,b in itertools.product(range(-3,4),repeat=2):
            for mask in range(8):
                cpu=self.run_form('pcmpw',[a&255,b&255],flags=0xffff,a=0,b=1,c=1,width=0,signed=1,rel=mask)
                expected=bool(mask&(1 if a<b else 2 if a==b else 4))
                self.assertEqual(cpu.wide.read_c(1),0xfff0|expected)
        for name,kw in [
            ('pcmpwx',dict(ad=8,bd=8)),
            ('pcmpf',dict(af=0,bf=0)),
        ]:
            regs=[0xbf800000,0x40000000] if name.endswith('f') else [255,1]
            cpu=self.run_form(name,regs,a=0,b=1,c=1,rel=1,**kw)
            self.assertEqual(cpu.wide.read_c(1),C.P0)
        for name in ('pcmp3w','pcmp3f','pcmp4w','pcmp4f','pchainw','pchainf'):
            regs=[1,2,3,4] if name.endswith('w') else [0x3f800000,0x40000000,0x40400000,0x40800000]
            v=dict(a=0,b=1,e=2,c=1)
            if '3' in name:v.update(adjacent=1)
            else:v.update(f=3)
            if name.endswith('w'):v.update(width=0,signed=0)
            elif '3' in name:v.update(af=0,bf=0,ef=0)
            else:v.update(fmt=0)
            if name.startswith('pchain'):v.update(rel=1)
            else:v.update(r1=1,r2=1,truth=8)
            self.assertEqual(self.run_form(name,regs,**v).wide.read_c(1),15 if name.startswith('pchain') else 7)
        for name,kw,regs in [('pcmpcw',dict(ad=0,bd=0),[1,2]),('pcmpcf',dict(af=0,bf=0),[0x3f800000,0x40000000])]:
            cpu=self.run_form(name,regs,flags=int(C.CARRY),a=0,b=1,c=1,cs=1,rel=1,sel=0x24,truth=8,**kw)
            self.assertEqual(cpu.wide.read_c(1),int(C.CARRY)|7)

    def test_boolean_exhaustive(self):
        for bits in itertools.product((0,1),repeat=3):
            for table in range(256):
                code=encode('pbool3',a=1,ai=0,b=2,bi=3,e=3,ei=15,c=1,truth=table)
                cpu=Machine(code,ZLX3_V2,memory_size=64)
                cpu.wide.conditions[1:4]=[bits[0],bits[1]<<3,bits[2]<<15];cpu.step()
                index=sum(x<<i for i,x in enumerate(bits))
                self.assertEqual(cpu.wide.read_c(1),(table>>index&1)|(index<<1))
        for flags in range(16):
            for care in range(16):
                for expected in range(16):
                    cpu=self.run_form('selpat',[11,22],flags=flags,a=0,b=1,d=2,c=1,care=care,expected=expected,invert=0)
                    self.assertEqual(cpu.wide.registers[2],11 if flags&care==expected&care else 22)

    def test_other_consumers(self):
        for op,kw in [
            ('selp',dict(bit=0)),('selm',dict(sel=0x1)),
            ('bcmg',dict(sel=1,disp=4)),('bcpat',dict(care=1,expected=1,disp=4))]:
            v=dict(c=1,invert=0,**kw)
            if op.startswith('sel'):v.update(a=0,b=1,d=2)
            cpu=self.run_form(op,[11,22],flags=1,**v)
            if op.startswith('sel'):self.assertEqual(cpu.wide.registers[2],11)
            else:self.assertEqual(cpu.pc,8)
        cpu=self.run_form('pbool2m',flags=1,a=1,ai=1,b=1,bi=1,c=1,truth=8)
        self.assertEqual(cpu.wide.read_c(1),7)

    def test_bit_operations(self):
        # Hand-computed independent golden results, all 32 operations.
        expected={'andw':2,'orw':0xb,'xorw':9,'notw':0xf5,'andnw':8,'ornw':0xfe,
        'xnorw':0xf6,'shlw':80,'shrw':1,'sarw':1,'rolw':80,'rorw':65,
        'clzw':4,'ctzw':1,'popcntw':2,'clsw':3,'revbitw':80,'revbytew':10,
        'bsetw':10,'bclrw':2,'btogw':2,'bgetw':1,'btstw':1,'masktstw':1,
        'bfextw':1,'bfinsw':14,'fshw':20,'log3w':10,
        'clmullow':30,'clmulhiw':0,'bdepositw':2,'bcompressw':2}
        for name,result in expected.items():
            kw={k:0 for k,n in FORMS[name].fields}
            kw.update(a=0,width=0,c=1)
            for key,val in dict(b=1,e=2,d=3,start=1,length=2,truth=0xaa).items():
                if key in kw:kw[key]=val
            cpu=self.run_form(name,[10,3,1,0x123400],**kw)
            if name in ('btstw','masktstw'):actual=cpu.wide.read_c(1)
            else:
                actual=cpu.wide.registers[3]&255
                self.assertEqual(cpu.wide.registers[3]>>8,0x1234)
            self.assertEqual(actual,result,name)
        for width in (24,48,64):
            for count in (0,1,width-1,width,width+1,2**63):
                for name in ('rolw','rorw','shlw','shrw','sarw'):
                    cpu=self.run_form(name,[1,count],a=0,b=1,d=2,c=0,width=WIDTHS_EXT.index(width))
                    n=count%width
                    want={'rolw':1<<n,'rorw':1<<((-n)%width),'shlw':1<<count if count<width else 0,'shrw':1 if count==0 else 0,'sarw':1 if count==0 else 0}[name]
                    self.assertEqual(cpu.wide.registers[2],want)

    def test_fault_atomic_and_c0(self):
        cpu=Machine(encode('andw',a=0,b=1,d=2,c=1,width=7),ZLX3_V2)
        before=cpu.wide.registers.copy()
        with self.assertRaises(Fault):cpu.step()
        self.assertEqual(cpu.wide.registers,before)
        self.assertEqual(cpu.retired,0)
        cpu=self.run_form('pcmpw',[1,2],a=0,b=1,c=0,width=0,signed=0,rel=1)
        self.assertEqual(cpu.wide.read_c(0),0)

    def test_guard_and_fp_aliases(self):
        for flags,src,result in [(1,1,99),(1,0,2),(0,1,2)]:
            cpu=self.run_form('bitguardw',[10,3,99],flags=flags,
                              a=0,b=1,d=2,width=0,c=1,cs=src,sel=1,op=0)
            self.assertEqual(cpu.wide.registers[2],result)
            if result==99:self.assertEqual(cpu.wide.read_c(1),1)
        cpu=self.run_form('pcmpf',[0x3f800000,0x3ff0000000000000],
                          a=0,b=1,c=1,af=0,bf=1,rel=2)
        self.assertEqual(cpu.wide.read_c(1),C.P0)
        cpu=self.run_form('pcmpf',[0x7f800001,0],a=0,b=1,c=1,af=0,bf=0,rel=8)
        self.assertEqual(cpu.wide.read_c(1),C.P0)
        self.assertEqual(cpu._u_exceptions,Status.INVALID)

    def test_fused_vs_unfused_kernels(self):
        # Three adjacent <= comparisons and their conjunction.
        fused=encode('pchainw',a=0,b=1,e=2,f=3,c=1,width=3,signed=0,rel=3)
        unfused=b''.join(encode('pcmpw',a=i,b=i+1,c=i+1,width=2,signed=0,rel=3)
                         for i in range(3))+encode('pbool3',a=1,ai=0,b=2,bi=0,e=3,ei=0,c=1,truth=128)
        for values in itertools.product(range(4),repeat=4):
            result=[]
            for code in (fused,unfused):
                cpu=Machine(code,ZLX3_V2,memory_size=64)
                cpu.wide.registers[:4]=values;cpu.run()
                result.append(cpu.wide.read_c(1))
            self.assertEqual(*result)
        self.assertEqual((len(fused),len(unfused)),(6,18))
        # Bitwise ternary choose: (a&b)|(~a&c).
        lut=sum(int((a and b) or (not a and c))<<(a+2*b+4*c)
                for a,b,c in itertools.product(range(2),repeat=3))
        fused=encode('log3w',a=0,b=1,e=2,d=3,width=5,c=0,truth=lut)
        unfused=encode('andw',a=0,b=1,d=4,width=5,c=0)+encode('andnw',a=2,b=0,d=5,width=5,c=0)+encode('orw',a=4,b=5,d=3,width=5,c=0)
        rng=random.Random(34)
        for _ in range(256):
            values=[rng.getrandbits(64) for _ in range(3)]
            result=[]
            for code in (fused,unfused):
                cpu=Machine(code,ZLX3_V2,memory_size=64)
                cpu.wide.registers[:3]=values;cpu.run()
                result.append(cpu.wide.registers[3])
            self.assertEqual(*result)
        self.assertEqual((len(fused),len(unfused)),(6,12))
