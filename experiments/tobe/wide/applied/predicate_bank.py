"""Non-ISA experiment: size and lifetime tradeoffs for independent P and C.

Run: python -m experiments.tobe.wide.applied.predicate_bank
No production encoding allocated. C uses the existing 16-bit Status library.
Compound writes allocate an aligned four-bit block; scalar writes only one bit.
"""
from dataclasses import dataclass
from itertools import product
from random import Random
from struct import pack

def bits(value):
    return int.from_bytes(pack('>d',value),'big')
from ..zerolox_fp import Status, arithmetic, divide


@dataclass(frozen=True)
class Layout:
    name: str
    bits: int
    address: int
    group: int

    def budgets(self):
        p, g = self.address, self.group
        # Payload only; 11-bit header is common to all forms.
        return {
            'pcmpw': (10+3+3+p, 21),
            'pcmpf': (10+2+4+p, 21),
            'selp': (15+p+1, 21),
            'pbool3': (4*p+8, 37),
            'pcmp4w': (20+3+1+3+3+4+g, 37),
            'pchainw': (20+3+1+3+g, 37),
            # independent types, C output, sat, guard-enable, polarity
            'GP + sat + enable': (15+12+3+1+p+1+1, 37),
            # C group input, C output, output selector, independent P dest, sat
            'GC + P output': (15+12+3+6+1+3+6+p+1, 53),
            'P from C': (3+6+p+1, 21),
        }


LAYOUTS = [Layout('8 x 1',8,3,1), Layout('16 x 1',16,4,2),
           Layout('4 x 4 (scalar-addressable)',16,4,2)]


class Bank:
    def __init__(self, layout):
        self.layout=layout
        self.p=0
        self.c=[0]*8  # C0 is sink, all P bits writable.

    def read(self, bit):
        assert 0<=bit<self.layout.bits
        return (self.p>>bit)&1

    def put(self, bit, value):
        assert 0<=bit<self.layout.bits
        self.p=(self.p&~(1<<bit))|(int(bool(value))<<bit)

    def solve(self, group, comparisons, table):
        """Write aggregate followed by individual comparisons; unused bits clear."""
        assert 0<=group<self.layout.bits//4
        results=tuple(map(int,comparisons))
        index=sum(v<<i for i,v in enumerate(results))
        value=(table>>index)&1
        value|=sum(v<<(i+1) for i,v in enumerate(results))
        offset=group*4
        self.p=(self.p&~(15<<offset))|(value<<offset)

    def status(self,c,flags):
        assert 0<=c<8
        if c:self.c[c]=int(flags)&0xffff

    def from_c(self,p,c,mask):
        self.put(p,bool(self.c[c]&mask))

    def guarded_add(self,p,c,x,y,d,invert=False,enable=True,sat=False):
        if enable and (bool(self.read(p))==invert):return d
        exact=x+y
        z=(min(127,max(-128,exact)) if sat else ((exact+128)%256)-128)
        flags=Status.EQUAL|Status.ZERO if z==0 else Status.LESS|Status.NEGATIVE if z<0 else Status.GREATER
        if not -128<=exact<=127:flags|=Status.SIGNED_OVERFLOW
        self.status(c,flags)
        return z


def exercise(layout):
    rng=Random(20261211)
    checks=0
    for _ in range(1024):
        b=Bank(layout)
        xs=[rng.randrange(-128,128) for _ in range(layout.bits*2)]
        expected=[int(x<y) for x,y in zip(xs[::2],xs[1::2])]
        for i,v in enumerate(expected):b.put(i,v)
        # Full live predicate bank remains intact over C updates.
        saved=b.p
        for i in range(1,8):b.status(i,Status.GREATER|Status.CARRY)
        assert b.p==saved and all(b.read(i)==v for i,v in enumerate(expected))
        checks+=1
        # Each aligned compound group can retain 2 or 3 individual tests.
        for g in range(layout.bits//4):
            x,y,z,t=[rng.randrange(16) for _ in range(4)]
            p=(x<=y,y<=z,z<=t)
            old=b.p
            b.solve(g,p,0x80)
            assert tuple(b.read(g*4+i) for i in range(4))==(int(all(p)),*map(int,p))
            assert (b.p&~(15<<(g*4)))==(old&~(15<<(g*4)))
            checks+=1
        # Guard, numerical flags, and C-to-P result without clobbering others.
        for p,inv,sat in product((0,1),(False,True),(False,True)):
            b.put(0,p);old=b.p;b.status(1,Status.NAN)
            r=b.guarded_add(0,1,120,20,55,invert=inv,sat=sat)
            execute=bool(p)!=inv
            assert r == ((127 if sat else -116) if execute else 55)
            assert b.p==old
            assert bool(b.c[1]&Status.SIGNED_OVERFLOW)==execute
            if not execute:assert b.c[1]==Status.NAN
            b.from_c(1,1,Status.SIGNED_OVERFLOW)
            assert b.read(1)==execute and b.p&~2==old&~2
            checks+=1
        # Unconditional execution need not reserve any predicate constant.
        assert b.guarded_add(0,1,3,4,55,enable=False)==7
        checks+=1
    # Exact operation-local FP flags from the existing FP semantic implementation.
    cases=[('mul',1e308,1e308,Status.OVERFLOW|Status.INEXACT),
           ('mul',2.0**-1074,0.5,Status.UNDERFLOW|Status.INEXACT),
           ('div',1.,0.,Status.DIVZERO),('div',0.,0.,Status.INVALID)]
    for op,x,y,required in cases:
        b=Bank(layout);b.put(0,True)
        raw,flags=(divide(bits(x),bits(y),1,0) if op=='div' else
                   arithmetic('fmul',bits(x),bits(y),(1,1,1),0))
        b.status(1,flags)
        assert b.c[1]&required==required
        assert b.read(0)==1
        checks+=1
    return checks


def main():
    for l in LAYOUTS:
        print(l.name, 'checks', exercise(l), 'compound groups', l.bits//4)
        for name,(used,limit) in l.budgets().items():
            assert used<=limit,(l.name,name,used,limit)
            print(' ',name, f'{used}/{limit}',f'({limit-used} spare)')


if __name__=='__main__':main()
