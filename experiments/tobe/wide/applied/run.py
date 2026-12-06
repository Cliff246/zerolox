"""Differential execution of hand-written W images and separately compiled C."""
import argparse
from collections import Counter
import ctypes as ct
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from .programs import kernels, fft, audio_block
from ..encoding_v2 import DRAFT_INTEGER, decode
from ..workloads_v2 import fpbits, wire_key
from ..zerolox_reference import Machine, ZLX3_V2
from ..zerolox_wide_v2 import group_hit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent/'assembler'))
import zlx3_w_exp_v2 as assembler

U = ct.c_uint64
MASK = 2**64-1

def assemble(source):
    return assembler.build_image(assembler.assemble(source))

def inputs(domain, i, rng):
    if domain=='phase':
        return [rng.getrandbits(64),rng.getrandbits(64),0,rng.randrange(65536),
                rng.randrange(65536),rng.getrandbits(64)]
    if domain in ('sparse','dense'):
        vals=[rng.randrange(65536) for _ in range(8)]
        vals[2]=int((i%16==0) == (domain=='sparse'))
        return vals
    if domain=='sensor':
        x=rng.choice([float('nan'),float('inf'),float('-inf'),rng.uniform(-2,2)])
        return [fpbits(x),fpbits(-1),fpbits(1),fpbits(-9)]
    if domain=='band':
        return [fpbits(0),fpbits(rng.choice([-1.,0.,.5,1.,2.])),fpbits(1),17]
    if domain=='meter':
        return [rng.choice([0,fpbits(1,32),fpbits(-3,32),0x7f7fffff,0xff7fffff]),fpbits(2,32)]
    if domain == 'roots':
        if i%4==0:
            p,q=rng.randint(-32,32),rng.randint(-32,32)
            b,c=-(p+q),p*q
        else:
            b,c=rng.randint(-127,127),rng.randint(-4096,4096)
        return [fpbits(b),fpbits(c)]
    if domain in ('pcm','control','fir'):
        edges=[0,1,65535,32767,32768,32769,16384,49152,255,128,127]
        def sample():
            return rng.choice(edges) if i%3==0 else rng.randrange(65536)
        if domain=='control':
            return [sample(),sample(),int(i%2==0),sample()]
        return [sample() for _ in range(16 if domain=='fir' else 1)]
    if domain=='raw':
        edges=[0,1,2,63,2**63-1,2**63,MASK]
        return [rng.choice(edges) if i%3==0 else rng.getrandbits(64) for _ in range(4)]
    vals=[rng.uniform(-12,12) for _ in domain]
    if i%16==0: vals=[rng.choice([-8.,-1.,-0.,0.,1.,8.]) for _ in domain]
    return [fpbits(v,32 if w=='f' else 64) for v,w in zip(vals,domain)]

def record(cpu, counts):
    counts.update(wire_key(words[0]) if name!='R' else 'R'
                  for _,words,name,_ in cpu.trace)

def execute(code,x,n,counts,guards):
    cpu=Machine(code,ZLX3_V2,memory_size=2048,trace=True)
    cpu.wide.registers[:len(x)]=x
    cpu.wide.registers[26:32]=[fpbits(1/32768,32),1<<31,fpbits(.5,32),fpbits(-4.),1,0]
    while not cpu.done:
        cpu.step()
        pc,words,name,_=cpu.trace[-1]
        # These application programs use different Cs and Cd for the guards.
        if name in DRAFT_INTEGER and DRAFT_INTEGER[name][1] in ('gc','gp'):
            v=decode(name,words)
            assert v['cs']!=v['c']
            bits=cpu.wide.read_c(v['cs'])
            hit=group_hit(bits,v['sel']) if 'sel' in v else bool(bits&(1<<v['bit']))
            guards['execute' if hit!=bool(v['invert']) else 'skip']+=1
    record(cpu,counts)
    return cpu.wide.registers[20:20+n],cpu.retired

def scalar(lib,k,cases,rng):
    fn=getattr(lib,'quad_update' if k.name.startswith('quad_update_') else k.name)
    fn.argtypes=[ct.POINTER(U),ct.POINTER(U)];fn.restype=None
    code=assemble(k.code);alt=assemble(k.baseline) if k.baseline else None
    short=assemble(k.short_guard) if k.short_guard else None
    counts,basecounts,guards,shortcounts=Counter(),Counter(),Counter(),Counter()
    for i in range(cases):
        x=inputs(k.domain,i,rng)
        expected=(U*k.outputs)()
        fn((U*len(x))(*x),expected)
        actual,_=execute(code,x,k.outputs,counts,guards)
        if actual!=list(expected):raise AssertionError((k.name,i,x,actual,list(expected)))
        if alt:
            actual,_=execute(alt,x,k.outputs,basecounts,Counter())
            if actual!=list(expected):raise AssertionError((k.name,'baseline',i,x,actual,list(expected)))
        if short:
            actual,_=execute(short,x,k.outputs,shortcounts,Counter())
            if actual!=list(expected):raise AssertionError((k.name,'short guard',i,x,actual,list(expected)))
    return dict(short_guard_bytes=len(short) if short else None,short_guard_retired=dict(shortcounts),name=k.name,cases=cases,bytes=len(code),retired=dict(counts),
                baseline_bytes=len(alt) if alt else None,baseline_retired=dict(basecounts),guard=dict(guards))

def transform(lib,n,precision,cases,rng):
    fn=lib.direct_dft;fn.argtypes=[ct.POINTER(ct.c_double),ct.POINTER(ct.c_double),ct.c_int];fn.restype=None
    code=assemble(fft(n,precision));w=precision//8
    typ=ct.c_float if precision==32 else ct.c_double
    counts=Counter();worst=0
    for i in range(cases):
        if i==0: vals=[0.]*(2*n)
        elif i==1: vals=[1.]+[0.]*(2*n-1)
        elif i==2: vals=[1.,0.]*n
        elif i==3: vals=[func(2*math.pi*j/n) for j in range(n) for func in (math.cos,math.sin)]
        else: vals=[rng.uniform(-1,1) for _ in range(2*n)]
        array=(typ*(2*n))(*vals);expected=(ct.c_double*(2*n))()
        fn((ct.c_double*(2*n))(*array),expected,n)
        cpu=Machine(code,ZLX3_V2,memory_size=8192,trace=True)
        a,b,t=4096,4608,5120
        cpu.registers[8:11]=[a,b,t]
        cpu.memory[a:a+2*n*w]=bytes(array)
        tw=(typ*n)(*[fn_(-2*math.pi*j/n) for j in range(n//2) for fn_ in (math.cos,math.sin)])
        cpu.memory[t:t+n*w]=bytes(tw)
        cpu.run();record(cpu,counts)
        actual=(typ*(2*n)).from_buffer_copy(cpu.memory[b:b+2*n*w])
        err=max(abs(v-e) for v,e in zip(actual,expected));worst=max(err,worst)
        if not err <= (3e-7 if precision==32 else 2e-15)*n:raise AssertionError((n,precision,i,err))
    return dict(name=f'fft{n}_fp{precision}',cases=cases,bytes=len(code),retired=dict(counts),
                worst_abs_error=worst,baseline_bytes=None,baseline_retired={},guard={})

def stream(lib,cases,rng):
    n=64
    code=assemble(audio_block(n))
    counts=Counter()
    fn=lib.filter_block
    ptr=ct.POINTER(ct.c_float)
    fn.argtypes=[ptr,ptr,ct.c_uint,ptr];fn.restype=None
    for i in range(cases):
        vals=([1.]+[0.]*(n-1) if i==0 else [1.]*n if i==1 else
              [(-1.)**j for j in range(n)] if i==2 else [rng.uniform(-1,1) for _ in range(n)])
        x=(ct.c_float*n)(*vals);y=(ct.c_float*n)()
        state=(ct.c_float*2)(0,0) if i<3 else (ct.c_float*2)(rng.uniform(-1,1),rng.uniform(-1,1))
        cpu=Machine(code,ZLX3_V2,memory_size=8192,trace=True)
        cpu.registers[8:10]=[4096,4608]
        cpu.wide.registers[1:8]=[fpbits(v,32) for v in (.25,.125,.0625,.75,-.25,*state)]
        cpu.memory[4096:4096+4*n]=bytes(x)
        fn(x,y,n,state)
        cpu.run();record(cpu,counts)
        if cpu.memory[4608:4608+4*n]!=bytes(y) or cpu.wide.registers[6:8]!=[fpbits(v,32) for v in state]:
            raise AssertionError(('audio block',i))
    return dict(name='biquad_block64',cases=cases,bytes=len(code),retired=dict(counts),
                baseline_bytes=None,baseline_retired={},guard={})

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cases',type=int,default=1024);ap.add_argument('--fft-cases',type=int,default=128)
    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    if min(args.cases,args.fft_cases)<1:ap.error('case counts must be positive')
    rng=random.Random(20261206)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'reference.so'
        subprocess.run(['cc','-std=c11','-O2','-ffp-contract=off','-shared','-fPIC',str(HERE/'kernels.c'),'-o',str(path),'-lm'],check=True)
        lib=ct.CDLL(str(path))
        rows=[scalar(lib,k,args.cases,rng) for k in kernels]
        rows.append(stream(lib,args.fft_cases,rng))
        rows.extend(transform(lib,n,w,args.fft_cases,rng) for n in (8,16) for w in (32,64))
    args.out.write_text(json.dumps(rows,indent=2)+'\n')
    print(f'{len(rows)} kernels; {sum(r["cases"] for r in rows)} primary cases passed')
if __name__=='__main__':main()
