"""Run from the repo root: python -m experiments.tobe.wide.applied.post_options"""
from random import Random
from struct import pack, unpack
from itertools import product
from .run import assemble, MASK
from .programs import kernels
from ..zerolox_reference import Machine, ZLX3_V2

def signed(x):
    return ((x & 65535) ^ 32768) - 32768

def qmul(a,b):
    return min(32767, round(signed(a)*signed(b)/32768))

def bits(x):
    return int.from_bytes(pack('>d', x),'big')

def real(x):
    return unpack('>d',x.to_bytes(8,'big'))[0]

def compare(name, samples, variants, oracle):
    codes = [assemble(source) for source in variants]
    retired = [0]*len(codes)
    for values in samples:
        expected = oracle(values) & MASK
        sticky = None
        for i, code in enumerate(codes):
            cpu = Machine(code,ZLX3_V2,memory_size=1024)
            regs = cpu.wide.registers
            regs[:len(values)] = values
            regs[20] = values[3] if len(values) in (4,5) else 0
            cpu.run()
            assert regs[20] == expected, (name,i,values,regs[20],expected)
            if i:
                assert sticky == cpu._u_exceptions, (name,i,values)
            sticky = cpu._u_exceptions
            retired[i] += cpu.retired
    print(name,len(samples),[(len(code), round(n/len(samples),2)) for code,n in zip(codes,retired)])

def main():
    rng=Random(20261206)
    edge=[0,1,32767,32768,32769,65535,16384,49152]
    pairs=list(product(edge,repeat=2))+[tuple(rng.randrange(65536) for _ in range(2)) for _ in range(960)]
    fpedge=[bits(i) for i in (0.,-0.,1.,-1.,float('inf'),-float('inf'))]+[0x7ff8000000000000]
    floats=list(product(fpedge,repeat=2))+[(bits(rng.uniform(-8,8)),bits(rng.uniform(-8,8))) for _ in range(975)]
    def raw(z):
        return bits(z) if z==z else 0x7ff8000000000000
    def conditional_neg(v):
        z=real(v[0])*real(v[1])
        return raw(-z if z<0 else z)
    compare('T4 conditional_negation',floats,[
        'fmul.f64 w20,w0,w1,c1\nbc.not c1,4,#end\nfneg.f64 w20,w20\nend:',
        'fmulpost w0,w1,w31,w31,w20,1,0,c0,1,1'],conditional_neg)
    samples=[(a,b,bits(rng.choice([-1.,0.,1.])),rng.getrandbits(64)) for a,b in floats]
    def threshold(v):
        z=real(v[0])*real(v[1])+real(v[2])
        return raw(z) if z>0 else v[3]
    mul='fmul.f64 w8,w0,w1,c0\n'
    compare('T4 threshold_update (zero bound)',samples,[
        mul+'fadd.f64 w9,w8,w2,c1\nselw w20,w9,w20,c1,gt',
        mul+'faddpost w8,w2,w31,w31,w20,1,0,c0,11,2'],threshold)
    # Also test the original variable-bound T4 operation.
    bounded=[(*v,bits(rng.choice([-1.,0.,1.]))) for v in samples]
    compare('T4 threshold_update (variable bound)',bounded,[
        mul+'fadd.f64 w9,w8,w2,c0\nfcmp.f64 w9,w4,c1\nselw w20,w9,w20,c1,gt',
        mul+'faddpost w8,w2,w4,w31,w20,1,0,c0,11,2'],
        lambda v: raw(real(v[0])*real(v[1])+real(v[2])) if real(v[0])*real(v[1])+real(v[2])>real(v[4]) else v[3])
    compare('Q15 rectified gain (new)',pairs,[
        'qmul15 w0,w1,w20,c0\nabswu w20,w0,w20,1,1,c0',
        'qmul15post w0,w1,w20,c0,1'],lambda v:abs(qmul(*v)))
    compare('Q15 positive gain (new)',pairs,[
        'qmul15 w0,w1,w20,c1\nselw w20,w31,w20,c1,lt',
        'qmul15post w0,w1,w20,c0,2'],lambda v:max(0,qmul(*v)))
    held=[(a,b,0,rng.randrange(65536)) for a,b in pairs]
    compare('Q15 hold on saturation (new)',held,[
        'qmul15 w0,w1,w8,c1\nselm w20,w8,w20,c1,40,0',
        'qmul15post w0,w1,w20,c0,3'],lambda v:v[3] if signed(v[0])==signed(v[1])==-32768 else qmul(*v[:2])&65535)
    peak = next(k.code for k in kernels if k.name == 'peak_hold')
    compare('existing peak hold', pairs, [peak],
            lambda v: max(abs(signed(v[0])), v[1]))
    for sign in (0,1):
        code = assemble(f'abspostcmp w0,w0,w1,w1,w20,1,{sign},c0,1,0')
        misses = 0
        for a,b in pairs:
            cpu = Machine(code,ZLX3_V2,memory_size=1024)
            cpu.wide.registers[:2] = [a,b]
            cpu.run()
            misses += cpu.wide.registers[20] != max(abs(signed(a)), b)
        print('peak_hold shared signedness',sign,'mismatches',misses,'/',len(pairs))
    fir=[tuple(rng.choice(edge) if i%2 else rng.randrange(65536) for _ in range(16)) for i in range(512)]
    original=next(k.code for k in kernels if k.name=='fir8')
    mixed=['movew w20,w31']
    widened=mixed.copy()
    for i in range(8):
        mixed.extend([f'qmul15 w{i},w{i+8},w16,c0','addw.s w20:64lo,w20:64lo,w16:16lo,c0'])
        widened.extend([f'qmul15post w{i},w{i+8},w16,c0,0','addwu w20,w16,w20,3,1,c0'])
    compare('existing Q15 FIR8',fir,[original,'\n'.join(mixed),'\n'.join(widened)],
            lambda v:sum(qmul(a,b) for a,b in zip(v[:8],v[8:])))
if __name__=='__main__':
    main()
