"""Exercise real W/C encodings; no hypothetical predicate-bank timing.

Run python -m experiments.tobe.wide.applied.condition_pressure
All W inputs/outputs are preloaded/read by the harness; no ABI setup counted.
"""
from random import Random
from .run import assemble
from ..zerolox_reference import Machine, ZLX3_V2
from ..zerolox_wide_v2 import Condition as C

MASK = (1 << 64) - 1


def compare(name, source, samples, oracle, outputs):
    code = assemble(source)
    retired = set()
    for values in samples:
        cpu = Machine(code, ZLX3_V2, memory_size=256)
        cpu.wide.registers[:len(values)] = values
        cpu.wide.registers[30:32] = [1, 0]
        cpu.run()
        regs = cpu.wide.registers
        observed = tuple(regs[i] if bank == 'w' else int(cpu.wide.read_c(i))
                         for bank, i in outputs)
        assert observed == oracle(values), (name, values, observed, oracle(values))
        retired.add(cpu.retired)
    print(f'{name}: {len(code)} B, retired {min(retired)}–{max(retired)}, {len(samples)} cases')
    print(source.strip(), '\n')


def main():
    rng = Random(20261211)
    def samples(n):
        return [tuple(rng.randrange(16) for _ in range(n)) for _ in range(1024)]

    # Three comparisons produce four outputs: component predicates plus aggregate.
    chain = 'pchainw w0,w1,w2,w3,c1,5,0,3\n' + '\n'.join(
        f'selp w30,w31,w{8+i},c1,{i},0' for i in range(4))
    def chain_ref(v):
        p = tuple(a <= b for a,b in zip(v,v[1:]))
        return (int(all(p)),*map(int,p))
    compare('ordered interval + three diagnostics',chain,samples(4),chain_ref,
            [('w',i) for i in range(8,12)])

    # One guard gated by an interval; saturated output and new predicate.
    # c1.P0 checks lo <= x <= hi; GC derives P0 from fresh overflow.
    gate = '''pcmp3w w0,w1,w2,c1,5,0,3,3,8,1
addgc w3,w4,w8,8,8,8,c1,1,0,c2,40,1
selp w30,w31,w9,c2,0,0'''
    def gate_ref(v):
        lo,x,hi,a,b=v
        if lo<=x<=hi:
            a,b=[i-256 if i&128 else i for i in (a,b)]
            return min(127,max(-128,a+b))&255, int(not -128<=a+b<=127)
        return 0,0
    gate_samples=[(*v[:3],rng.randrange(256),rng.randrange(256)) for v in samples(3)]
    compare('gated saturating update + overflow decision',gate,gate_samples,gate_ref,
            [('w',8),('w',9)])

    # Eight independent comparisons, all computed before any consumer.
    # Scalar form needs eight condition destinations; packed form needs four.
    packed='\n'.join(f'pcmp4w w{4*i},w{4*i+1},w{4*i+2},w{4*i+3},c{i+1},5,0,1,1,8' for i in range(4))
    packed+='\n'+'\n'.join(f'selp w30,w31,w{16+i},c{i//2+1},{i%2+1},0' for i in range(8))
    # Spill a full C to R for comparison #8; restore after its immediate consumer.
    spill='\n'.join(f'pcmpw w{2*i},w{2*i+1},c{i+1},3,0,1' for i in range(7))
    spill+='\ncmov t0,c1\npcmpw w14,w15,c1,3,0,1\nselp w30,w31,w23,c1,0,0\ncmov c1,t0\n'
    spill+='\n'.join(f'selp w30,w31,w{16+i},c{i+1},0,0' for i in range(7))
    def independent_ref(v):return tuple(int(v[i]<v[i+1]) for i in range(0,16,2))
    inputs=samples(16); out=[('w',i) for i in range(16,24)]
    compare('eight independent decisions, packed',packed,inputs,independent_ref,out)
    compare('eight independent decisions, scalar + spill',spill,inputs,independent_ref,out)
    streaming='\n'.join(f'pcmpw w{2*i},w{2*i+1},c1,3,0,1\nselp w30,w31,w{16+i},c1,0,0' for i in range(8))
    compare('eight decisions, streaming consumers',streaming,inputs,independent_ref,out)


    # Coexistence: predicates preserve high C bits; descriptive writes clear P.
    # Seven live arithmetic status values and seven live comparisons simultaneously.
    coexist='\n'.join(f'addwu w{2*i},w{2*i+1},w{14+i},3,0,c{i+1}' for i in range(7))
    coexist+='\n'+'\n'.join(f'pcmpw w{2*i},w{2*i+1},c{i+1},3,0,1' for i in range(7))
    def coexist_ref(v):
        flags=[]
        for a,b in zip(v[::2],v[1::2]):
            raw=(a+b)&MASK
            sa,sb=[i-(1<<64) if i>>63 else i for i in (a,b)]
            f=(C.ZERO|C.EQUAL if raw==0 else C.GREATER)
            if a+b>MASK:f|=C.CARRY
            if not -(1<<63)<=sa+sb<(1<<63):f|=C.SIGNED_OVERFLOW
            if a<b:f|=C.P0
            flags.append(int(f))
        return tuple(flags)
    full=[tuple(rng.getrandbits(64) for _ in range(14)) for _ in range(1024)]
    compare('seven statuses + seven comparisons',coexist,full,coexist_ref,[('c',i) for i in range(1,8)])

    # Preserve a predicate across replacement of that C's numerical flags.
    hazard='''pcmpw w0,w1,c1,3,0,1
addwu w2,w3,w8,3,0,c1'''
    compare('same-C writeback destroys saved P0',hazard,samples(4),
            lambda v:(int(C.EQUAL|C.ZERO if v[2]+v[3]==0 else C.GREATER),),[('c',1)])
    repaired='''pcmpw w0,w1,c1,3,0,1
addwu w2,w3,w8,3,0,c2
selp w30,w31,w9,c1,0,0'''
    compare('same computation with separate C allocation',repaired,samples(4),
            lambda v:(int(v[0]<v[1]),int(C.EQUAL|C.ZERO if v[2]+v[3]==0 else C.GREATER)),
            [('w',9),('c',2)])

if __name__ == '__main__':
    main()
