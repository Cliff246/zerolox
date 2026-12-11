"""Semantic workload corpus for provisional W/C v2 (functional, not timing).

Each named problem has an independent Python oracle, an executable encoded
register-to-register implementation, and optionally an unfused baseline.
Operands and explicitly declared literals are preloaded; no ABI/setup/return
cost is included. Inputs are constrained where the problem demands it.
Run: python -m experiments.tobe.wide.workloads_v2
"""
from dataclasses import dataclass
from collections import Counter
import argparse
import itertools
import json
import math
import random
import struct

from . import libm
from .encoding import WIDE_OPS, TRANSFERS
from .encoding_v2 import encode, FORMS, WIDTHS_EXT, GUARD_OPS
from .zerolox_reference import Machine, ZLX3_V2
from .zerolox_wide_v2 import Condition as C
from ..assembler.wide import (encode_integer, encode_fp, encode_fp_compare,
                             encode_conversion, encode_transfer, encode_branch,
                             encode_c_move, encode_c_state, encode_memory)
M=(1<<64)-1
LT,EQ,GT,UN=1,2,4,8
LE,GE,NE=3,6,5
AND,OR,XOR=8,14,6

def signed(x,w=64):
    return (x&((1<<w)-1))-(1<<w) if x&(1<<(w-1)) else x&((1<<w)-1)

def fpbits(x,w=64):
    return int.from_bytes(struct.pack('<d' if w==64 else '<f',x),'little')

def fpval(x,w=64):
    return struct.unpack('<d' if w==64 else '<f',x.to_bytes(w//8,'little'))[0]

def rot(x,n,w=64):
    n%=w;return ((x<<n)|(x>>(w-n)))&((1<<w)-1)

def clmul(a,b):
    v=0
    while b:
        if b&1:v^=a
        b>>=1;a<<=1
    return v

def lut3(fn):
    return sum(int(fn(a,b,c))<<(a+2*b+4*c)
               for a,b,c in itertools.product((0,1),repeat=3))

class Plan:
    def __init__(self):
        self.parts=[];self.constants={};self.next_temp=8;self.next_c=1
        self.next_const=31;self.result=None
    def emit(self,name,**kw):
        self.parts.append(encode(name,**kw))
    def raw(self,x):self.parts.append(x)
    def temp(self):
        r=self.next_temp;self.next_temp+=1
        assert self.next_temp<=self.next_const
        return r
    def c(self):
        r=self.next_c;self.next_c+=1;assert r<8
        return r
    def const(self,x):
        x &= M
        for r,v in self.constants.items():
            if x==v:return r
        r=self.next_const;self.next_const-=1
        assert r>=self.next_temp
        self.constants[r]=x;return r
    def bit(self,op,a,b=None,w=64,**kw):
        d=self.temp();args=dict(a=a,d=d,width=WIDTHS_EXT.index(w),c=0,**kw)
        if b is not None:args['b']=b
        self.emit(op,**args);return d
    def alu(self,op,a,b=0,w=64,s=False,c=0):
        d=self.temp()
        self.emit(op+'u',a=a,b=b,d=d,width=(8,16,32,64).index(w),signed=int(s),c=c)
        return d
    def sized(self,op,a,b=0,*,w=64,s=False,sat=False,c=0,carry=0,ds=None,as_=None,bs=None,d=None):
        if d is None:d=self.temp()
        k=(8,16,32,64).index(w)
        self.raw(encode_integer(op,d,a,b,sizes=(k if as_ is None else as_,0 if op in ('negw','absw') else k if bs is None else bs,k if ds is None else ds),signed=s,saturating=sat,condition=c,carry_in=carry))
        return d
    def cmp(self,a,b,mask,s=False,w=64,fp=False,af=1,bf=1):
        c=self.c()
        if fp:self.emit('pcmpf',a=a,b=b,c=c,af=af,bf=bf,rel=mask)
        else:self.emit('pcmpw',a=a,b=b,c=c,width=(8,16,32,64).index(w),signed=int(s),rel=mask)
        return c
    def pred3(self,a,b,e,r1,r2,table=AND,adjacent=True,s=False,w=64,fp=False,fused=True):
        if not fused:
            x=self.cmp(a,b,r1,s,w,fp);y=self.cmp(b if adjacent else a,e,r2,s,w,fp)
            return self.bool2(x,y,table)
        c=self.c()
        kw=dict(a=a,b=b,e=e,c=c,r1=r1,r2=r2,truth=table,adjacent=int(adjacent))
        if fp:self.emit('pcmp3f',**kw,af=1,bf=1,ef=1)
        else:self.emit('pcmp3w',**kw,width=WIDTHS_EXT.index(w),signed=int(s))
        return c
    def pred4(self,a,b,e,f,r1,r2,table=AND,s=False,fp=False,fused=True):
        if not fused:return self.bool2(self.cmp(a,b,r1,s,fp=fp),self.cmp(e,f,r2,s,fp=fp),table)
        c=self.c();kw=dict(a=a,b=b,e=e,f=f,c=c,r1=r1,r2=r2,truth=table)
        if fp:self.emit('pcmp4f',**kw,fmt=1)
        else:self.emit('pcmp4w',**kw,width=5,signed=int(s))
        return c
    def chain(self,mask,s=False,fp=False,fused=True):
        if not fused:return self.bool3(*(self.cmp(i,i+1,mask,s,fp=fp) for i in range(3)),128)
        c=self.c()
        if fp:self.emit('pchainf',a=0,b=1,e=2,f=3,c=c,fmt=1,rel=mask)
        else:self.emit('pchainw',a=0,b=1,e=2,f=3,c=c,width=5,signed=int(s),rel=mask)
        return c
    def bool2(self,a,b,t):
        c=self.c();self.emit('pbool2m',a=a,ai=1,b=b,bi=1,c=c,truth=t);return c
    def bool3(self,a,b,e,t):
        c=self.c();self.emit('pbool3',a=a,ai=0,b=b,bi=0,e=e,ei=0,c=c,truth=t);return c
    def select(self,c,a,b,bit=0,invert=False):
        d=self.temp();self.emit('selp',a=a,b=b,d=d,c=c,bit=bit,invert=int(invert));return d
    def select_compare(self,a,b,mask,s=False,fp=False):
        return self.select(self.cmp(a,b,mask,s,fp=fp),a,b)
    def fp(self,op,a,b,w=64,formats=None,c=None):
        d=self.temp();self.raw(encode_fp(op,d,a,b,formats=formats or (w,)*3,condition=c));return d
    def ternary(self,a,b,e,fn,fused=True,kind='choose'):
        if fused:return self.bit('log3w',a,b,e=e,truth=lut3(fn))
        if kind=='choose':
            return self.bit('orw',self.bit('andw',a,b),self.bit('andnw',e,a))
        return self.bit('orw',self.bit('andw',a,b),self.bit('andw',self.bit('orw',a,b),e))
    def return_w(self,*r):self.result=tuple(('w',i,64) for i in r);return self
    def return_c(self,*r):self.result=tuple(('c',i,1) for i in r);return self
    def return_flag(self,c,mask):self.result=(('flag',c,int(mask)),);return self
    def return_r(self,r):self.result=(('r',r,32),);return self
    def execute(self,inputs,retired=None):
        cpu=Machine(b''.join(self.parts),ZLX3_V2,memory_size=256,trace=retired is not None)
        cpu.wide.registers[:len(inputs)]=inputs
        for r,x in self.constants.items():cpu.wide.registers[r]=x
        cpu.run(max_steps=2048)
        if retired is not None:
            retired.update(wire_key(words[0]) for _,words,_,_ in cpu.trace)
        out=[]
        for bank,i,width in self.result:
            if bank=='flag':out.append(int(bool(cpu.wide.read_c(i)&width)))
            elif bank=='c':out.append(int(cpu.wide.read_c(i))&1)
            elif bank=='r':out.append(cpu.read_r(i))
            else:out.append(cpu.wide.registers[i]&M)
        return tuple(out),cpu.retired
    @property
    def bytes(self):return sum(map(len,self.parts))

@dataclass
class Problem:
    name:str
    category:str
    n:int
    build:object
    oracle:object
    domain:str='u64'
    baseline:object=None
    opportunity:str=''

PROBLEMS=[]
def problem(category,name,n,build,oracle,domain='u64',baseline=None,opportunity=''):
    assert name not in {p.name for p in PROBLEMS}
    PROBLEMS.append(Problem(name,category,n,build,oracle,domain,baseline,opportunity))

def pred3_problem(name,oracle,r1,r2,table=AND,adjacent=True,s=False,fp=False,domain=None):
    def build(fused):
        p=Plan();return p.return_c(p.pred3(0,1,2,r1,r2,table,adjacent,s,fp=fp,fused=fused))
    problem('FP predicates' if fp else 'Integer predicates',name,3,lambda:build(True),oracle,
            domain or ('fp64' if fp else 's64' if s else 'small'),lambda:build(False))

def pred4_problem(name,oracle,r1,r2,table=AND,s=False,fp=False,order=(0,1,2,3)):
    def build(fused):
        p=Plan();return p.return_c(p.pred4(*order,r1,r2,table,s,fp,fused))
    problem('FP predicates' if fp else 'Integer predicates',name,4,lambda:build(True),oracle,
            'fp64' if fp else 's64' if s else 'small',lambda:build(False))

def chain_problem(name,oracle,mask,s=False,fp=False):
    def build(fused):
        p=Plan();return p.return_c(p.chain(mask,s,fp,fused))
    problem('FP predicates' if fp else 'Integer predicates',name,4,lambda:build(True),oracle,
            'fp64' if fp else 's64' if s else 'small',lambda:build(False))

# Predicate problems: genuinely distinct relationships rather than random op names.
pred3_problem('closed interval membership',lambda l,x,h:l<=x<=h,LE,LE)
pred3_problem('open interval membership',lambda l,x,h:l<x<h,LT,LT)
pred3_problem('half-open array slice',lambda l,x,h:l<=x<h,LE,LT)
pred3_problem('outside closed interval',lambda x,l,h:x<l or x>h,LT,GT,OR,False)
pred3_problem('either sentinel matches',lambda x,a,b:x==a or x==b,EQ,EQ,OR,False)
pred3_problem('different from both sentinels',lambda x,a,b:x!=a and x!=b,NE,NE,AND,False)
pred3_problem('local maximum',lambda a,b,c:a<b>c,LT,GT)
pred3_problem('local minimum',lambda a,b,c:a>b<c,GT,LT)
pred3_problem('three-way agreement',lambda a,b,c:a==b==c,EQ,EQ)
pred3_problem('adjacent values distinct',lambda a,b,c:a!=b and b!=c,NE,NE)
pred3_problem('signed temperature bounds',lambda a,b,c:signed(a)<=signed(b)<=signed(c),LE,LE,s=True)
pred4_problem('interval intersection',lambda l1,h1,l2,h2:l1<=h2 and l2<=h1,LE,LE,order=(0,3,2,1))
pred4_problem('disjoint intervals',lambda l1,h1,l2,h2:h1<l2 or h2<l1,LT,LT,OR,order=(1,2,3,0))
pred4_problem('interval containment',lambda l1,h1,l2,h2:l1<=l2 and h2<=h1,LE,LE,order=(0,2,3,1))
pred4_problem('pairwise equality',lambda a,b,c,d:a==b and c==d,EQ,EQ)
pred4_problem('exclusive comparison outcomes',lambda a,b,c,d:(a<b)!=(c>d),LT,GT,XOR)
chain_problem('sorted four ascending',lambda a,b,c,d:a<=b<=c<=d,LE)
chain_problem('strictly descending four',lambda a,b,c,d:a>b>c>d,GT)
chain_problem('four identical values',lambda a,b,c,d:a==b==c==d,EQ)
chain_problem('signed monotonic sequence',lambda *x:all(signed(a)<signed(b) for a,b in zip(x,x[1:])),LT,True)

# Selection and arithmetic compositions.
def select_problem(name,n,calc,oracle,domain='u64',opportunity=''):
    def build():
        p=Plan();r=calc(p);return p.return_w(*(r if isinstance(r,tuple) else (r,)))
    problem('Selection',name,n,build,oracle,domain,opportunity=opportunity)

select_problem('unsigned minimum',2,lambda p:p.select_compare(0,1,LT),min,opportunity='min/max with optional C')
select_problem('unsigned maximum',2,lambda p:p.select_compare(0,1,GT),max,opportunity='min/max with optional C')
select_problem('signed minimum',2,lambda p:p.select_compare(0,1,LT,True),lambda a,b:min((a,b),key=signed),'s64')
select_problem('signed maximum',2,lambda p:p.select_compare(0,1,GT,True),lambda a,b:max((a,b),key=signed),'s64')
select_problem('clamp to interval',3,lambda p:p.select_compare(p.select_compare(0,1,GT),2,LT),lambda x,l,h:min(max(x,l),h),opportunity='three-input clamp')
def median3(p):
    c=p.cmp(0,1,LE)
    lo,hi=p.select(c,0,1),p.select(c,1,0)
    return p.select_compare(hi,p.select_compare(lo,2,GT),LT)
select_problem('median of three',3,median3,lambda *x:sorted(x)[1],opportunity='median3')
select_problem('minimum of three',3,lambda p:p.select_compare(p.select_compare(0,1,LT),2,LT),min,opportunity='min3/max3')
select_problem('maximum of three',3,lambda p:p.select_compare(p.select_compare(0,1,GT),2,GT),max,opportunity='min3/max3')
select_problem('absolute unsigned difference',2,lambda p:p.select(p.cmp(0,1,GE),p.alu('subw',0,1),p.alu('subw',1,0)),lambda a,b:abs(a-b),opportunity='absdiff')
select_problem('compare-swap ascending',2,lambda p:(p.select((c:=p.cmp(0,1,LE)),0,1),p.select(c,1,0)),lambda a,b:tuple(sorted((a,b))),opportunity='compare + multi-result select')
select_problem('first nonzero fallback',2,lambda p:p.select(p.cmp(0,p.const(0),NE),0,1),lambda a,b:a or b,'small')
select_problem('select range-member or default',4,lambda p:p.select(p.pred3(1,0,2,LE,LE),0,3),lambda x,l,h,d:x if l<=x<=h else d,'small',opportunity='range-check + select')
select_problem('lexicographic key winner',4,lambda p:p.select(p.bool2(p.cmp(0,2,LT),p.bool2(p.cmp(0,2,EQ),p.cmp(1,3,LE),AND),OR),0,2),lambda a,b,c,d:a if (a,b)<=(c,d) else c,'small',opportunity='lexicographic compare')
select_problem('zero on underflowing subtraction',2,lambda p:p.sized('subw',0,1,sat=True),lambda a,b:max(0,a-b))
select_problem('signed sign selection',3,lambda p:p.select(p.cmp(0,p.const(0),LT,True),1,2),lambda x,a,b:a if signed(x)<0 else b,'s64')

def arithmetic(name,n,calc,oracle,domain='u64',opportunity=''):
    def build():
        p=Plan();r=calc(p);return p.return_w(*(r if isinstance(r,tuple) else (r,)))
    problem('Integer arithmetic',name,n,build,oracle,domain,opportunity=opportunity)

arithmetic('128-bit addition',4,lambda p:(p.alu('addw',0,2,c=(c:=p.c())),p.sized('adcw',1,3,carry=c)),lambda al,ah,bl,bh:((al+bl)&M,(ah+bh+((al+bl)>>64))&M),opportunity='multiword add/carry')
arithmetic('128-bit subtraction',4,lambda p:(p.alu('subw',0,2,c=(c:=p.c())),p.sized('sbbw',1,3,carry=c)),lambda al,ah,bl,bh:((al-bl)&M,(ah-bh-int(al<bl))&M),opportunity='multiword subtract/borrow')
arithmetic('unsigned 8-bit saturating brightness',2,lambda p:p.sized('addw',0,1,w=8,sat=True),lambda a,b:min(255,(a&255)+(b&255)))
arithmetic('signed 16-bit audio saturation',2,lambda p:p.sized('addw',0,1,w=16,s=True,sat=True),lambda a,b:min(32767,max(-32768,signed(a,16)+signed(b,16)))&65535)
arithmetic('signed saturating absolute magnitude',1,lambda p:p.sized('absw',0,w=64,s=True,sat=True),lambda a:min((1<<63)-1,abs(signed(a))),'s64')
arithmetic('signed wrapping negation',1,lambda p:p.alu('negw',0,s=True),lambda a:-a&M)
arithmetic('overflow-safe floor average',2,lambda p:p.alu('addw',p.bit('andw',0,1),p.bit('shrw',p.bit('xorw',0,1),p.const(1))),lambda a,b:(a+b)//2,opportunity='average with rounding')
arithmetic('round up to 64-byte alignment',1,lambda p:p.bit('andw',p.alu('addw',0,p.const(63)),p.const(M^63)),lambda a:((a+63)&~63)&M,opportunity='align up with carry')
arithmetic('round down to page boundary',1,lambda p:p.bit('andw',0,p.const(M^4095)),lambda a:a&~4095)
arithmetic('modulo power-of-two ring advance',2,lambda p:p.bit('andw',p.alu('addw',0,1),p.const(1023)),lambda a,b:(a+b)&1023,opportunity='add-and-mask')
arithmetic('unsigned rounded divide by 16',1,lambda p:p.alu('addw',p.bit('shrw',0,p.const(4)),p.bit('bgetw',0,p.const(3))),lambda a:(a+8)//16,opportunity='rounded shift')
arithmetic('signed 12-bit field extension',1,lambda p:p.bit('bfextw',0,start=7,length=12,signed=1),lambda a:signed((a>>7)&4095,12)&M)
def subtract_absolute(fused):
    p = Plan()
    if fused:
        d = p.temp()
        p.emit('subpostcmp', a=0,b=1,e=p.const(0),f=0,d=d,width=3,signed=1,c=0,rel=LT,action=1)
    else:
        d = p.alu('absw', p.alu('subw',0,1,s=True), s=True)
    return p.return_w(d)
problem('Integer arithmetic','subtract with zero-crossing absolute',2,
        lambda:subtract_absolute(True),lambda a,b:abs(signed((a-b)&M))&M,
        's64', baseline=lambda:subtract_absolute(False))
arithmetic('high-byte update of packed scalar',2,lambda p:(p.sized('addw',0,1,w=8,as_=8,bs=0,ds=8,d=0)),lambda a,b:(a&~0xff00)|((((a>>8)+(b&255))&255)<<8))
arithmetic('fixed-point signed rescale toward negative infinity',1,lambda p:p.bit('sarw',0,p.const(15)),lambda a:(signed(a)>>15)&M,'s64')

# Bit-string/crypto workloads: scalar W, not SIMD.
def bit_problem(name,n,calc,oracle,domain='u64',opportunity='',baseline=None):
    def build():
        p=Plan();r=calc(p);return p.return_w(*(r if isinstance(r,tuple) else (r,)))
    def base():
        p=Plan();return p.return_w(baseline(p))
    problem('Bit strings / crypto',name,n,build,oracle,domain,base if baseline else None,opportunity)

def choose(a,b,c):return (a&b)|(~a&c)
def majority(a,b,c):return (a&b)|(a&c)|(b&c)
bit_problem('SHA choose',3,lambda p:p.ternary(0,1,2,choose),choose,
            baseline=lambda p:p.ternary(0,1,2,choose,False))
bit_problem('SHA majority',3,lambda p:p.ternary(0,1,2,majority),majority,
            baseline=lambda p:p.ternary(0,1,2,majority,False,'majority'))
bit_problem('SHA-512 big sigma zero',1,lambda p:p.bit('xorw',p.bit('xorw',p.bit('rorw',0,p.const(28)),p.bit('rorw',0,p.const(34))),p.bit('rorw',0,p.const(39))),lambda a:rot(a,-28)^rot(a,-34)^rot(a,-39),opportunity='rotate-XOR fusion')
bit_problem('SHA-512 schedule sigma one',1,lambda p:p.bit('xorw',p.bit('xorw',p.bit('rorw',0,p.const(19)),p.bit('rorw',0,p.const(61))),p.bit('shrw',0,p.const(6))),lambda a:rot(a,-19)^rot(a,-61)^(a>>6),opportunity='rotate/shift-XOR fusion')
bit_problem('popcount parity',1,lambda p:p.bit('andw',p.bit('popcntw',0),p.const(1)),lambda a:a.bit_count()%2,opportunity='parity predicate')
bit_problem('isolate lowest set bit',1,lambda p:p.bit('andw',0,p.alu('negw',0)),lambda a:a&-a,opportunity='bit-isolate')
bit_problem('clear lowest set bit',1,lambda p:p.bit('andw',0,p.alu('subw',0,p.const(1))),lambda a:a&(a-1),opportunity='clear-lowest')
bit_problem('fill below lowest set bit',1,lambda p:p.bit('orw',0,p.alu('subw',0,p.const(1))),lambda a:(a|(a-1))&M)
bit_problem('Hamming distance',2,lambda p:p.bit('popcntw',p.bit('xorw',0,1)),lambda a,b:(a^b).bit_count(),opportunity='xor-popcount')
bit_problem('network byte order conversion',1,lambda p:p.bit('revbytew',0),lambda a:int.from_bytes(a.to_bytes(8,'little'),'big'))
bit_problem('reverse a binary codeword',1,lambda p:p.bit('revbitw',0),lambda a:int(f'{a:064b}'[::-1],2))
bit_problem('extract IPv4 header version',1,lambda p:p.bit('bfextw',0,start=4,length=4,signed=0),lambda a:(a>>4)&15)
bit_problem('replace color alpha field',2,lambda p:p.bit('bfinsw',0,1,start=24,length=8),lambda a,b:(a&~(255<<24))|((b&255)<<24))
bit_problem('indexed allocation mark',2,lambda p:p.bit('bsetw',0,1),lambda a,i:a|(1<<i) if i<64 else a,'index')
bit_problem('indexed allocation release',2,lambda p:p.bit('bclrw',0,1),lambda a,i:a&~(1<<i) if i<64 else a,'index')
bit_problem('toggle indexed feature flag',2,lambda p:p.bit('btogw',0,1),lambda a,i:a^(1<<i) if i<64 else a,'index')
bit_problem('rotate fixed-width 24-bit word',2,lambda p:p.bit('rolw',0,1,w=24),lambda a,b:rot(a&0xffffff,b,24))
bit_problem('extract crossing 64-bit boundary',3,lambda p:p.bit('fshw',0,1,e=2,direction=1),lambda a,b,n:((a>>(n%64))|(b<<(64-n%64)))&M,'u64')
bit_problem('polynomial product halves',2,lambda p:(p.bit('clmullow',0,1),p.bit('clmulhiw',0,1)),lambda a,b:(clmul(a,b)&M,clmul(a,b)>>64),opportunity='dual-result carryless multiply')
even=0x5555555555555555;odd=M^even
bit_problem('Morton encode two 32-bit coordinates',2,lambda p:p.bit('orw',p.bit('bdepositw',0,p.const(even)),p.bit('bdepositw',1,p.const(odd))),lambda x,y:sum(((x>>i)&1)<<(2*i)|((y>>i)&1)<<(2*i+1) for i in range(32)),opportunity='interleave two sources')
bit_problem('Morton decode coordinates',1,lambda p:(p.bit('bcompressw',0,p.const(even)),p.bit('bcompressw',0,p.const(odd))),lambda a:tuple(sum(((a>>(2*i+j))&1)<<i for i in range(32)) for j in range(2)))
bit_problem('bit width for allocation sizing',1,lambda p:p.alu('subw',p.const(64),p.bit('clzw',0)),lambda a:a.bit_length(),opportunity='bit width')
bit_problem('integer bit floor including zero',1,lambda p:p.select(p.cmp(0,p.const(0),EQ),p.const(0),p.bit('shlw',p.const(1),p.alu('subw',p.const(63),p.bit('clzw',0)))),lambda a:1<<(a.bit_length()-1) if a else 0,opportunity='bit floor with zero semantics')

def bit_pred(name,test,oracle,n=2,domain='u64'):
    def build():
        p=Plan();c=p.c();p.emit('masktstw',a=0,b=1,width=5,c=c,test=test);return p.return_c(c)
    problem('Bit strings / crypto',name,n,build,oracle,domain)
bit_pred('all required permissions',1,lambda a,m:(a&m)==m)
bit_pred('no forbidden permission',2,lambda a,m:not(a&m))

# 15 floating-point problems (finite dyadic inputs except explicit specials).
pred3_problem('FP closed range',lambda l,x,h:l<=x<=h,LE,LE,fp=True)
pred3_problem('FP local maximum',lambda a,b,c:a<b>c,LT,GT,fp=True)
pred3_problem('FP unordered-or-out-of-range',lambda x,l,h:not(l<=x<=h),LT|UN,GT|UN,OR,False,fp=True,domain='fp_nan')
pred4_problem('FP interval intersection',lambda a,b,c,d:a<=d and c<=b,LE,LE,fp=True,order=(0,3,2,1))
chain_problem('FP ordered four',lambda a,b,c,d:a<=b<=c<=d,LE,fp=True)

def floating(name,n,calc,oracle,domain='fp64',opportunity='',outfmt=64):
    def build():
        p=Plan();r=calc(p);return p.return_w(r)
    problem('FP arithmetic',name,n,build,lambda *x:fpbits(oracle(*x),outfmt),
            domain,opportunity=opportunity)

floating('FP maximum',2,lambda p:p.select_compare(0,1,GT,fp=True),max)
floating('FP minimum',2,lambda p:p.select_compare(0,1,LT,fp=True),min)
floating('FP multiply then add',3,lambda p:p.fp('fadd',p.fp('fmul',0,1),2),lambda a,b,c:a*b+c,opportunity='FMA (distinct single-rounding semantics)')
floating('FP dot product of two lanes',4,lambda p:p.fp('fadd',p.fp('fmul',0,1),p.fp('fmul',2,3)),lambda a,b,c,d:a*b+c*d,opportunity='dot2 / dual multiply-add')
floating('2x2 determinant',4,lambda p:p.fp('fsub',p.fp('fmul',0,3),p.fp('fmul',1,2)),lambda a,b,c,d:a*d-b*c,opportunity='multiply-subtract')
floating('linear interpolation',3,lambda p:p.fp('fadd',0,p.fp('fmul',p.fp('fsub',1,0),2)),lambda a,b,t:a+(b-a)*t,opportunity='FMA after subtract')
floating('2D squared distance',4,lambda p:p.fp('fadd',p.fp('fmul',(a:=p.fp('fsub',0,2)),a),p.fp('fmul',(b:=p.fp('fsub',1,3)),b)),lambda a,b,c,d:(a-c)**2+(b-d)**2,opportunity='squared-difference accumulation')
floating('FP midpoint',2,lambda p:p.fp('fmul',p.fp('fadd',0,1),p.const(fpbits(.5))),lambda a,b:(a+b)*.5)
floating('FP absolute value',1,lambda p:p.bit('andw',0,p.const((1<<63)-1)),abs)
def mixed_fp():
    p=Plan();return p.return_c(p.cmp(0,1,LT,fp=True,af=0,bf=1))
problem('FP predicates','mixed FP32/FP64 threshold',2,mixed_fp,lambda a,b:a<b,'fp32_64')

# Ten application-shaped control, status, and mixed predicate kernels.
def ctrl(name,n,build,oracle,domain='small',opportunity='',baseline=None):
    problem('Control / mixed',name,n,build,oracle,domain,baseline,opportunity)

def arithmetic_flag(op,flag,s=False):
    p=Plan();c=p.c();p.alu(op,0,1,s=s,c=c);return p.return_flag(c,flag)
ctrl('unsigned addition overflow',2,lambda:arithmetic_flag('addw',C.CARRY),lambda a,b:a+b>M,'u64')
ctrl('signed addition overflow',2,lambda:arithmetic_flag('addw',C.SIGNED_OVERFLOW,True),lambda a,b:not -(1<<63)<=signed(a)+signed(b)<1<<63,'s64')
ctrl('unsigned subtraction borrow',2,lambda:arithmetic_flag('subw',C.CARRY),lambda a,b:a<b,'u64')
def masked_after_compare(fused):
    p=Plan();c=p.c();p.alu('addw',0,1,c=c)
    if fused:
        d=p.c();p.emit('pcmpcw',a=2,b=3,cs=c,c=d,ad=5,bd=5,rel=LT,sel=0x24,truth=AND)
    else:
        q=p.cmp(2,3,LT);d=p.c();p.emit('pbool2m',a=q,ai=1,b=c,bi=0x24,c=d,truth=AND)
    return p.return_c(d)
ctrl('carry and independent bound check',4,lambda:masked_after_compare(True),lambda a,b,c,d:a+b>M and c<d,'u64',baseline=lambda:masked_after_compare(False))
def guard(fused):
    p=Plan();c=p.cmp(0,1,EQ);d=p.temp()
    p.raw(encode_transfer('movew',d,2))
    if fused:p.emit('bitguardw',a=2,b=3,d=d,width=5,c=0,cs=c,sel=1,op=GUARD_OPS.index('xorw'))
    else:
        p.raw(encode_branch(c,0,8))
        p.emit('xorw',a=2,b=3,d=d,width=5,c=0)
    return p.return_w(d)
ctrl('conditional XOR update',4,lambda:guard(True),lambda a,b,c,d:c if a==b else c^d,'small',baseline=lambda:guard(False))
def selected_pattern():
    p=Plan();c=p.pred3(0,1,2,LT,LT,OR,False);d=p.temp()
    p.emit('selpat',a=3,b=4,d=d,c=c,care=6,expected=2,invert=0)
    return p.return_w(d)
ctrl('choose when exactly first comparison matches',5,selected_pattern,lambda x,a,b,y,z:y if x<a and not x<b else z)
def exactly_one():
    p=Plan();a=p.cmp(0,1,LT);b=p.cmp(2,3,EQ);e=p.cmp(4,5,GT)
    return p.return_c(p.bool3(a,b,e,0x16))
ctrl('exactly one of three independent tests',6,exactly_one,lambda a,b,c,d,e,f:sum((a<b,c==d,e>f))==1,opportunity='mixed-relations six-source compare reduction')
def quorum():
    p=Plan();a=p.cmp(0,1,LT);b=p.cmp(2,3,LT);e=p.cmp(4,5,LT)
    return p.return_c(p.bool3(a,b,e,0xe8))
ctrl('two-of-three comparator quorum',6,quorum,lambda a,b,c,d,e,f:sum((a<b,c<d,e<f))>=2)
def signed_mixed():
    p=Plan();c=p.c();p.emit('pcmpwx',a=0,b=1,c=c,ad=8,bd=3,rel=LT);return p.return_c(c)
ctrl('signed byte compared with unsigned word',2,signed_mixed,lambda a,b:signed(a,8)<(b&0xffffffff),'u64')
def differential_c():
    p=Plan();c=p.c();p.raw(encode_fp('fmul',8,0,1,formats=(64,)*3,condition=c))
    d=p.c();p.emit('pcmpcf',a=2,b=3,cs=c,c=d,af=1,bf=1,rel=LT,sel=0x32,truth=OR)
    return p.return_c(d)
ctrl('floating overflow-or-independent-threshold',4,differential_c,lambda a,b,c,d:math.isinf(a*b) or c<d,'fp_overflow')

# Additional targeted gaps: runnable software expressions for missing
# arithmetic/guard families and broader mixed-width conversion cases.
def multiply():
    p=Plan();d,a,b=p.temp(),p.temp(),p.temp();zero,one=p.const(0),p.const(1);c=p.c()
    for target,source in ((d,zero),(a,0),(b,1)):p.raw(encode_transfer('movew',target,source))
    loop=p.bytes
    p.emit('btstw',a=b,b=zero,c=c,width=5)
    p.raw(encode_branch(c,0,8,invert=True))
    p.emit('addwu',a=d,b=a,d=d,width=3,signed=0,c=0)
    p.emit('shlw',a=a,b=one,d=a,width=5,c=0)
    p.emit('shrw',a=b,b=one,d=b,width=5,c=0)
    p.emit('pcmpw',a=b,b=zero,c=c,width=3,signed=0,rel=NE)
    p.raw(encode_branch(c,0,loop-p.bytes))
    return p.return_w(d)
def native_multiply():
    p=Plan();return p.return_w(p.alu('mullow',0,1))
problem('Gap probes','W64 multiplication',2,native_multiply,lambda a,b:a*b&M,
        baseline=multiply)

def division():
    # Restoring unsigned long division. The old remainder's high bit is
    # retained as a carry when it is shifted, so large divisors work.
    p=Plan();q,r,n,i,bit=p.temp(),p.temp(),p.temp(),p.temp(),p.temp()
    zero,one,sixtyfour=p.const(0),p.const(1),p.const(64)
    for target,source in ((q,zero),(r,zero),(n,0),(i,sixtyfour)):
        p.raw(encode_transfer('movew',target,source))
    c,overflow,ge,combined=p.c(),p.c(),p.c(),p.c()
    shift63=p.const(63)
    loop=p.bytes
    p.emit('btstw',a=r,b=shift63,c=overflow,width=5)
    p.emit('shrw',a=n,b=shift63,d=bit,width=5,c=0)
    p.emit('shlw',a=r,b=one,d=r,width=5,c=0)
    p.emit('orw',a=r,b=bit,d=r,width=5,c=0)
    p.emit('shlw',a=n,b=one,d=n,width=5,c=0)
    p.emit('shlw',a=q,b=one,d=q,width=5,c=0)
    p.emit('pcmpw',a=r,b=1,c=ge,width=3,signed=0,rel=GE)
    p.emit('pbool2m',a=overflow,ai=1,b=ge,bi=1,c=combined,truth=OR)
    # skip both the conditional subtraction and quotient-bit update
    p.raw(encode_branch(combined,0,12,invert=True))
    p.emit('subwu',a=r,b=1,d=r,width=3,signed=0,c=0)
    p.emit('orw',a=q,b=one,d=q,width=5,c=0)
    p.emit('subwu',a=i,b=one,d=i,width=3,signed=0,c=0)
    p.emit('pcmpw',a=i,b=zero,c=c,width=3,signed=0,rel=NE)
    p.raw(encode_branch(c,0,loop-p.bytes))
    return p.return_w(q,r)
def native_division():
    p=Plan();return p.return_w(p.alu('divw',0,1),p.alu('remw',0,1))
problem('Gap probes','W64 quotient and remainder',2,native_division,divmod,
        'nonzero_divisor',baseline=division,opportunity='optional dual-result DIVREM')

def dynamic_extract(p):
    mask=p.alu('subw',p.bit('shlw',p.const(1),2),p.const(1))
    return p.bit('andw',p.bit('shrw',0,1),mask)
arithmetic('dynamic bit-field extraction',3,dynamic_extract,
           lambda a,start,n:(a>>start)&((1<<n)-1),'field',
           opportunity='register-controlled bit-field extraction')
def dynamic_insert(p):
    mask=p.alu('subw',p.bit('shlw',p.const(1),3),p.const(1))
    return p.bit('orw',p.bit('andnw',0,p.bit('shlw',mask,2)),
                 p.bit('shlw',p.bit('andw',1,mask),2))
arithmetic('dynamic bit-field insertion',4,dynamic_insert,
           lambda a,b,start,n:((a&~(((1<<n)-1)<<start))|((b&((1<<n)-1))<<start))&M,
           'field',opportunity='register-controlled bit-field insertion')

floating('mixed FP64 plus FP32 to FP32',2,
         lambda p:p.fp('fadd',0,1,formats=(64,32,32)),lambda a,b:a+b,'fp64_32',outfmt=32)
def convert(source,dest):
    p=Plan();d=p.temp();p.raw(encode_conversion('fcvt',d,0,width=source,option=int(dest==64)));return p.return_w(d)
problem('Gap probes','FP64 narrow to FP32',1,lambda:convert(64,32),lambda a:fpbits(a,32),'fp_round')
problem('Gap probes','FP32 widen to FP64',1,lambda:convert(32,64),lambda a:fpbits(a),'fp32')
def float_to_int():
    p=Plan();p.raw(encode_conversion('ftoi',24,0,width=64,option=1,rounding=1));return p.return_r(24)
problem('Gap probes','checked FP64 to signed R32',1,float_to_int,
        lambda a:((2147483647 if math.isnan(a) or a>=2147483647 else
                   -2147483648 if a<=-2147483648 else math.trunc(a))&0xffffffff),
        'fp_int')
def finite():
    p=Plan();c=p.c();p.raw(encode_fp_compare('fcmp',0,0,c,formats=(64,64),option=15))
    d=p.c();p.emit('pbool2m',a=c,ai=0x33,b=0,bi=0,c=d,truth=1)
    return p.return_c(d)
problem('Gap probes','finite FP classification',1,finite,math.isfinite,'fp_nan')
def conditional_add(fused=True):
    p=Plan();c=p.cmp(0,1,LT)
    if fused:
        p.emit('addgp',a=2,b=3,d=2,ad=5,bd=5,dd=5,cs=c,bit=0,invert=0,c=0)
        return p.return_w(2)
    d=p.temp()
    p.raw(encode_transfer('movew',d,2))
    p.raw(encode_branch(c,0,8,invert=True))
    p.emit('addwu',a=2,b=3,d=d,width=3,signed=0,c=0)
    return p.return_w(d)
problem('Gap probes','conditional accumulator update',4,conditional_add,
        lambda a,b,c,d:(c+d)&M if a<b else c,'small',
        baseline=lambda:conditional_add(False))

libm.register(problem)


def inputs(p,rng,count):
    if p.domain == 'libm':
        rows = libm.vectors()[p.name]
        # Spread smaller runs across directed and random inputs.
        n = min(count, len(rows))
        profile = min(n, libm.PROFILE_CASES)
        indices = [i * libm.PROFILE_CASES // profile for i in range(profile)]
        extra = n - profile
        indices.extend(profile + i*(len(rows)-profile)//extra for i in range(extra))
        for i in indices:
            operands = rows[i][:p.n]
            yield operands, operands
        return
    # Inputs are raw W bits, oracle receives the corresponding decoded values.
    integer_edges=(0,1,2,7,15,16,31,63,64,127,128,255,256,
                   (1<<31)-1,1<<31,(1<<63)-1,1<<63,M-1,M)
    fp_edges=(-16.,-8.,-2.,-1.,-.5,0.,.5,1.,2.,8.,16.)
    for i in range(count):
        if p.domain.startswith('fp'):
            choices=fp_edges+(-1e308,1e308) if p.domain=='fp_overflow' else fp_edges+(float('nan'),float('inf'),-float('inf')) if p.domain=='fp_nan' else fp_edges+(-1e30,1e30,2147483648.,-2147483649.,float('nan'),float('inf'),-float('inf')) if p.domain=='fp_int' else fp_edges
            vals=tuple(rng.choice(choices) if i<64 or p.domain in ('fp_overflow','fp_nan','fp_int') else rng.randrange(-64,65)/8 for _ in range(p.n))
            if p.domain=='fp_round' and i>=64:vals=tuple(rng.uniform(-1e20,1e20) for _ in range(p.n))
            widths=([32,64] if p.domain=='fp32_64' else [64,32] if p.domain=='fp64_32' else [32]*p.n if p.domain=='fp32' else [64]*p.n)
            raw=tuple(fpbits(v,w) for v,w in zip(vals,widths))
            yield raw,tuple(fpval(v,w) for v,w in zip(raw,widths))
        else:
            if p.domain=='small':
                vals=tuple(rng.randrange(0,16) for _ in range(p.n))
            elif p.domain=='index':
                vals=(rng.getrandbits(64),rng.choice((0,1,31,63,64,65,M)) if i<64 else rng.randrange(100))
            elif i<64:
                vals=tuple(rng.choice(integer_edges) for _ in range(p.n))
            else:
                vals=tuple(rng.getrandbits(64) for _ in range(p.n))
            # directed all-equal and all-zero cases ensure ties are tested.
            if i==0:vals=(0,)*p.n
            elif i==1:vals=(1,)*p.n
            elif p.domain not in ('small','index') and i==2:vals=(M,)*p.n
            elif p.domain not in ('small','index') and i==3:vals=tuple(M if j%2==0 else 1 for j in range(p.n))
            elif p.domain not in ('small','index') and i==4:vals=((1<<63),)*p.n
            if p.domain=='nonzero_divisor':vals=(vals[0],vals[1] or 1)
            if p.domain=='field':vals=(*vals[:-2],vals[-2]%80,vals[-1]%65)
            yield vals,vals

def wire_key(head):
    return f'minor:{head>>11:02x}' if head&1 else f'major:{head>>6:03x}'

def run_suite(cases=256,seed=20261206):
    rows=[];coverage=Counter();rng=random.Random(seed)
    retired=Counter()
    catalog={f'major:{k:03x}':v[0] for k,v in WIDE_OPS.items()}
    catalog.update({f'major:{v.opcode:03x}':k for k,v in FORMS.items()})
    catalog.update({f'minor:{k:02x}':v for k,v in TRANSFERS.items()})
    for prob in PROBLEMS:
        plan=prob.build();base=prob.baseline() if prob.baseline else None
        dynamic=Counter();base_dynamic=Counter()
        for raw,values in inputs(prob,rng,cases):
            expected=prob.oracle(*values)
            expected=tuple(int(v) for v in (expected if isinstance(expected,tuple) else (expected,)))
            actual,n=plan.execute(raw,retired);dynamic[n]+=1
            if actual!=expected:
                raise AssertionError(f'{prob.name}: {values!r}: got {actual!r}, expected {expected!r}')
            if base:
                actual,n=base.execute(raw);base_dynamic[n]+=1
                if actual!=expected:raise AssertionError(f'{prob.name} baseline: {values!r}: {actual!r} != {expected!r}')
        for part in plan.parts:
            head=int.from_bytes(part[:2],'little')
            coverage[wire_key(head)]+=1
        rows.append(dict(name=prob.name,category=prob.category,instructions=len(plan.parts),
                         bytes=plan.bytes,checked_inputs=sum(dynamic.values()),
                         mean_retired=sum(n*k for n,k in dynamic.items())/sum(dynamic.values()),
                         temporary_w=None if prob.domain=='libm' else plan.next_temp-8,
                         temporary_c=None if prob.domain=='libm' else plan.next_c-1,
                         constants=None if prob.domain=='libm' else len(plan.constants),
                         **({'constant_data_bytes':sum(map(len,plan.blobs.values())),
                             'c_source':libm.CATALOG[prob.name]['c_source']} if prob.domain=='libm' else {}),retired_range=[min(dynamic),max(dynamic)],
                         baseline_instructions=len(base.parts) if base else None,
                         baseline_bytes=base.bytes if base else None,
                         baseline_retired_range=[min(base_dynamic),max(base_dynamic)] if base else None,
                         opportunity=prob.opportunity))
    return dict(problems=len(rows),cases_per_problem=cases,seed=seed,
                checked_inputs=sum(r["checked_inputs"] for r in rows),baseline_inputs=sum(r['baseline_bytes'] is not None for r in rows)*cases,
                rows=rows,form_usage={k:dict(name=catalog[k],sites=coverage[k],retired=retired[k])
                    for k in sorted(catalog)},opcode_coverage=dict(sorted(coverage.items())))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cases',type=int,default=256)
    parser.add_argument('--json',action='store_true')
    args=parser.parse_args()
    if args.cases<1:parser.error('cases must be positive')
    result=run_suite(args.cases)
    if args.json:print(json.dumps(result,indent=2));return
    print(f"{result['problems']} problems, {result['checked_inputs']} primary and {result['baseline_inputs']} baseline cases")
    for row in result['rows']:
        b=row['baseline_bytes']
        print(f"{row['name']:49} {row['instructions']:2} ops {row['bytes']:3} B"+(f" vs {b} B" if b else ''))
    print(f"{len(result['opcode_coverage'])} forms used in primary implementations")
if __name__=='__main__':main()
