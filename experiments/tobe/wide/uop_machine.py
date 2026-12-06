"""Provisional W µop scheduling experiment. Python 3, no dependencies.

Baseline assembly and body sizes: LLVM 19.1 -O2 IR lowering,
generic AArch64, RV64IM+Zbb(+C). No returns, loads, or ABI transfers.
W forms are provisional size budgets, not assigned wire encodings.
Timing is a common hypothetical machine, not measured silicon.
Run: python experiments/tobe/wide/uop_machine.py
Units are pipelined; frontend fetch is streaming, decode is macro-op limited.
Scheduling uses unlimited renamed window and no retirement or write-port
limit, and counts unique register reads per uop (including old destination),
with separate W/R/C/internal temporary read budgets. No cache, spill,
control-flow or ABI costs; conventional instructions are assigned one
hypothetical uop each, not actual hardware-specific decompositions.
The 32-copy workload is a throughput proxy, not a real loop trace.
The 64-bit ALU profile splits 128-bit add and compound compare / MADD;
it does not model all possible 64-bit multiplier implementation costs.
This is separate from the current compact 32-bit R frontend uop format.
"""
from dataclasses import dataclass, field
from collections import Counter
from random import Random
from itertools import product

MASK128=(1<<128)-1
@dataclass(frozen=True)
class Op:
    kind:str; dst:str; src:tuple; size:int
    width:int=128; imm:int=0; preserve:bool=False; source_widths:tuple=(); signed:bool=False
    # architectural instruction, W or baseline

@dataclass(frozen=True)
class Uop:
    kind:str; dst:str; src:tuple; latency:int; unit:str
    width:int=128; imm:int=0; preserve:bool=False
    resources:tuple=(); source_widths:tuple=(); signed:bool=False
@dataclass(frozen=True)
class Profile:
    name:str; issue:int=2; decode:int=2; fetch:int=8; ooo:bool=True
    alu_width:int=128; fused_cmp:bool=True; fused_madd:bool=True
    read_ports:tuple=(('w',4),('r',4),('c',2),('t',8))
    units:tuple=(('alu',2),('shift',1),('mul',1),('cmp',3),('logic',2),('merge',1))
    # All units pipelined, one start per slot/cycle. Mul latency 3/4 below.

def O(k,d,*s,size=4,width=128,imm=0,preserve=False,source_widths=(),signed=False):
    return Op(k,d,s,size,width,imm,preserve,source_widths,signed)
def W(k,d,*s,size=4,width=32,imm=0,source_widths=(),signed=False):
    return O(k,d,*s,size=size,width=width,imm=imm,source_widths=source_widths,signed=signed,preserve=(d.startswith('w') and width<128) or (d.startswith('c') and k=='chain'))
def R(k,d,*s,size=4,imm=0):
    return O(k,d,*s,size=size,width=64,imm=imm)

W_KERNELS={
 'sha_sigma':[W('ror','w4','w0',imm=7),W('ror','w5','w0',imm=18),W('shr','w6','w0',imm=3),W('xor3','w0','w4','w5','w6',size=6)],
 'sha_choose':[W('choose','w0','w0','w1','w2',size=6)],
 'sorted4':[W('chain','c1','w0','w1','w2','w3',size=6),W('pget','r0','c1',size=2)],
 'mod16':[W('add','w0','w0','w1',width=16),W('madd','w0','w0','w2','w3',width=16,size=6)],
 'add128':[W('add','w0','w0','w1',width=128,size=6)],
 'fir2':[W('mul','w4','w2','w3',width=64,size=6,source_widths=(32,32),signed=True),W('madd','w4','w0','w1','w4',width=64,size=6,source_widths=(32,32,64),signed=True),W('sar','w0','w4',width=64,imm=15)]
}
# FIR W inputs are arbitrary raw bits; mixed signed 32-bit sources
# are extended internally, while the baseline receives ABI-sign-extended inputs.
# Return contracts: native low N bits for W, low N bits for other ISAs;
# mod16 conventional code also zero-extends to 32 bits as C ABI requires.
# Add a 4-byte explicit W zero-fill conversion if full zero extension is needed.

RV={
 'sha_sigma':[R('ror32','r1','r0',imm=7),R('ror32','r2','r0',imm=18),R('shr32','r0','r0',imm=3),R('xor','r1','r1','r2'),R('xor','r0','r1','r0')],
 'sha_choose':[R('and','r1','r1','r0'),R('andn','r0','r2','r0'),R('or','r0','r0','r1')],
 'sorted4':[R('lt','r0','r1','r0'),R('not','r0','r0'),R('lt','r1','r2','r1'),R('lt','r2','r3','r2'),R('xori','r2','r2',imm=1),R('andn','r0','r0','r1'),R('and','r0','r0','r2')],
 'mod16':[R('add','r0','r1','r0'),R('mul','r0','r0','r2'),R('add','r0','r0','r3'),R('mask','r0','r0',imm=65535)],
 'add128':[R('add','r1','r3','r1'),R('add','r0','r2','r0'),R('lt','r2','r0','r2'),R('add','r1','r1','r2')],
 'fir2':[R('mul','r0','r1','r0'),R('mul','r1','r3','r2'),R('add','r0','r1','r0'),R('sar','r0','r0',imm=15)]
}
# Compressed object sizes measured from symbols, individual sizes below
# follow emitted assembly (compressed commutative variants have same deps).
RV_C_SIZES={'sha_sigma':[4,4,4,2,2],'sha_choose':[2,4,2],
 'sorted4':[4,2,4,4,4,4,4], 'mod16':[2,4,2,4],
 'add128':[2,2,4,2],'fir2':[4,4,2,2]}
# zext.h is 4 bytes; compressed mul is not Zbb+C (requires Zcb).
ARM={
 'sha_sigma':[R('ror32','r8','r0',imm=7),R('xor_ror','r8','r8','r0',imm=18),R('xor_shr','r0','r8','r0',imm=3)],
 'sha_choose':[R('and','r8','r1','r0'),R('andn','r9','r2','r0'),R('or','r0','r9','r8')],
 'sorted4':[R('le','c1','r0','r1'),R('ccmp','c1','r1','r2','c1'),R('ccmp','c1','r2','r3','c1'),R('pget','r0','c1')],
 'mod16':[R('add','r8','r1','r0'),R('madd','r8','r8','r2','r3'),R('mask','r0','r8',imm=65535)],
 'add128':[R('addcarry','r0','r2','r0'),R('adc','r1','r3','r1','c0')],
 'fir2':[R('mul','r8','r3','r2'),R('madd','r8','r1','r0','r8'),R('sar','r0','r8',imm=15)]
}
BASE_BYTES={'sha_sigma':(20,16,12),'sha_choose':(12,8,12),'sorted4':(28,26,16),'mod16':(16,12,12),'add128':(16,10,8),'fir2':(16,12,12)}
from dataclasses import replace
RV_C={k:[replace(o,size=n) for o,n in zip(v,RV_C_SIZES[k])] for k,v in RV.items()}
for k,b in BASE_BYTES.items():
 assert tuple(sum(x.size for x in v[k]) for v in (RV,RV_C,ARM))==b

def lower(o,p,idx):
    """One architectural instruction to µops; width/preservation are controls."""
    s=o.src+((o.dst,) if o.preserve and o.dst not in o.src else ())
    k=o.kind; unit='alu';lat=1;res=()
    def U(k,d,src,lat,unit,**kw):return Uop(k,d,tuple(src),lat,unit,**kw)
    if k=='chain':
        if p.fused_cmp:
            return [U(k,o.dst,s,2,'cmp',width=o.width,preserve=True,resources=(('cmp',3),))]
        temps=[f't{idx}_{i}' for i in range(3)]
        return [U('le',t,o.src[i:i+2],1,'cmp',width=o.width) for i,t in enumerate(temps)]+[U('packchain',o.dst,tuple(temps)+(o.dst,),1,'logic',preserve=True)]
    if k=='madd' and not p.fused_madd:
        t=f't{idx}_m'
        return [U('mul',t,o.src[:2],3,'mul',width=o.width,source_widths=o.source_widths[:2],signed=o.signed),U('add',o.dst,(t,o.src[2])+((o.dst,) if o.preserve and o.dst!=o.src[2] else ()),1,'alu',width=o.width,preserve=o.preserve)]
    if k=='add' and o.width==128 and p.alu_width==64:
        # Internal low result and carry, then high result and full register commit.
        # Operands latched by first µop; model second as reread for conservative port demand.
        t=f't{idx}_lo'
        return [U('addlo',t,s,1,'alu'),U('addhi',o.dst,(t,)+s,1,'alu')]
    if k in ('ror','shr','sar','ror32','shr32'):unit='shift'
    if k in ('xor_ror','xor_shr'):unit='alu' # ARM shifted operand integrated in ALU
    if k in ('mul','madd'):unit='mul';lat=3 if k=='mul' else 4
    if k in ('lt','le','ccmp'):unit='cmp'
    if k in ('choose','xor3'):unit='logic'
    return [U(k,o.dst,s,lat,unit,width=o.width,imm=o.imm,preserve=o.preserve,resources=res,source_widths=o.source_widths,signed=o.signed)]

def schedule(code,p,copies=1):
    """Renaming, fetched/decode-ready µops, in-order or OoO issue, resource limits."""
    uops=[];latest={};total_bytes=0;decode_count=0;front=0
    for rep in range(copies):
      for j,o0 in enumerate(code):
        # Prefix independent copies, preserving bank letter. No alias between iterations.
        def reg(r):return r[0]+str(rep)+'_'+r[1:]
        o=replace(o0,dst=reg(o0.dst),src=tuple(map(reg,o0.src)))
        total_bytes+=o.size
        arrival=(total_bytes-1)//p.fetch
        if decode_count>=p.decode:
            front+=1;decode_count=0
        if arrival>front:
            front=arrival;decode_count=0
        decode_count+=1
        for u in lower(o,p,rep*len(code)+j):
            src=tuple(dict.fromkeys(u.src))
            deps={latest[r] for r in src if r in latest}
            # addcarry has two architectural destinations, same completion.
            i=len(uops);uops.append((u,deps,front+1,Counter(r[0] for r in src)))
            latest[u.dst]=i
            if u.kind=='addcarry':latest[reg('c0')]=i
    remaining=list(range(len(uops)));done={};cycle=0;peak=Counter();stall=Counter()
    while remaining:
        ports=Counter();units=Counter();issued=0
        for i in list(remaining):
            if issued>=p.issue:break
            u,deps,available,reads=uops[i]
            need=Counter(dict(u.resources)) if u.resources else Counter({u.unit:1})
            if not all(reads[b]<=dict(p.read_ports)[b] for b in reads):raise ValueError(('impossible read demand',u))
            if not all(need[b]<=dict(p.units)[b] for b in need):raise ValueError(('impossible unit demand',u))
            why=None
            if available>cycle:why='frontend'
            elif any(d not in done or done[d]>cycle for d in deps):why='dependency'
            elif any(ports[b]+reads[b]>dict(p.read_ports)[b] for b in reads):why='read ports'
            elif any(units[b]+need[b]>dict(p.units)[b] for b in need):why='execution slots'
            if why:
                stall[why]+=1
                if not p.ooo:break
                continue
            ports.update(reads);units.update(need);done[i]=cycle+u.latency;remaining.remove(i);issued+=1
        for b,n in ports.items():peak[b]=max(peak[b],n)
        cycle+=1
    return len(uops),max(done.values(),default=0)-1,dict(peak),dict(stall)

# Functional checker for the candidate W instruction semantics, independently
# of timing. Preserve old upper destination bits in whole-register writes.
def eval_w(code,regs):
    regs=dict(regs)
    for o in code:
        m=(1<<o.width)-1
        def operand(x,w):
            v=regs.get(x,0)&((1<<w)-1)
            return (v^(1<<(w-1)))-(1<<(w-1)) if o.signed else v
        v=[operand(x,w) for x,w in zip(o.src,o.source_widths or (o.width,)*len(o.src))]
        old=regs.get(o.dst,0)
        k=o.kind
        if k=='add':z=v[0]+v[1]
        elif k=='mul':z=v[0]*v[1]
        elif k=='madd':z=v[0]*v[1]+v[2]
        elif k=='xor3':z=v[0]^v[1]^v[2]
        elif k=='choose':z=(v[0]&v[1])^(~v[0]&v[2])
        elif k=='ror':z=(v[0]>>o.imm)|(v[0]<<(o.width-o.imm))
        elif k=='shr':z=v[0]>>o.imm
        elif k=='sar':z=((v[0]^(1<<(o.width-1)))-(1<<(o.width-1)))>>o.imm
        elif k=='chain':
            p=[int(a<=b) for a,b in zip(v,v[1:])]
            regs[o.dst]=(old&~15)|int(all(p))|sum(x<<(i+1) for i,x in enumerate(p));continue
        elif k=='pget':regs[o.dst]=v[0]&1;continue
        else:raise ValueError(k)
        regs[o.dst]=((old&~m) if o.preserve else 0)|(z&m)
    return regs

def eval_lowered(code,regs,p):
    regs=dict(regs)
    count={'add':2,'mul':2,'madd':3,'xor3':3,'choose':3,'ror':1,'shr':1,'sar':1,'chain':4,'pget':1}
    for i,o in enumerate(code):
      for u in lower(o,p,i):
        if u.kind=='le':
            m=(1<<u.width)-1
            regs[u.dst]=int((regs.get(u.src[0],0)&m)<=(regs.get(u.src[1],0)&m))
        elif u.kind=='packchain':
            bits=[regs.get(x,0)&1 for x in u.src[:3]]
            regs[u.dst]=(regs.get(u.dst,0)&~15)|int(all(bits))|sum(v<<(j+1) for j,v in enumerate(bits))
        elif u.kind=='addlo':
            m=(1<<64)-1
            regs[u.dst]=sum(regs.get(x,0)&m for x in u.src)
        elif u.kind=='addhi':
            lo,a,b=[regs.get(x,0) for x in u.src]
            regs[u.dst]=((lo&((1<<64)-1))|((((a>>64)+(b>>64)+(lo>>64))&((1<<64)-1))<<64))
        else:
            op=O(u.kind,u.dst,*u.src[:count[u.kind]],size=0,width=u.width,
                imm=u.imm,preserve=u.preserve,source_widths=u.source_widths,signed=u.signed)
            regs=eval_w([op],regs)
    return regs

def check():
 rng=Random(1234);n=0
 for k,code in W_KERNELS.items():
  for _ in range(10000):
    a,b,c,d=[rng.getrandbits(128) for _ in range(4)]
    rs={f'w{i}':x for i,x in enumerate((a,b,c,d))};rs.update(w4=rng.getrandbits(128),w5=rng.getrandbits(128),w6=rng.getrandbits(128),c1=rng.randrange(65536))
    x,y,z,t=[v&0xffffffff for v in (a,b,c,d)]
    def ro(v,n):return ((v>>n)|(v<<(32-n)))&0xffffffff
    if k=='sha_sigma':expected=ro(x,7)^ro(x,18)^(x>>3);width=32
    elif k=='sha_choose':expected=(x&y)^(~x&z);width=32
    elif k=='sorted4':expected=int(x<=y<=z<=t);width=0
    elif k=='mod16':expected=((x+y)*z+t)&65535;width=16
    elif k=='add128':expected=(a+b)&MASK128;width=128
    elif k=='fir2':
        signed=lambda x:(x^0x80000000)-0x80000000
        raw=(signed(x)*signed(y)+signed(z)*signed(t))&((1<<64)-1)
        expected=(((raw^(1<<63))-(1<<63))>>15)&((1<<64)-1);width=64
    result=eval_w(code,rs)
    for prof in (Profile('fused'),Profile('split',alu_width=64,fused_cmp=False,fused_madd=False)):
        lowered=eval_lowered(code,rs,prof)
        for reg in set(result)|set(rs):
            assert lowered.get(reg,0)==result.get(reg,0),(k,prof.name,reg)
    if width:
      assert (result['w0']&((1<<width)-1))==expected
      assert result['w0']>>width==rs['w0']>>width
    else:
      assert result['r0']==expected
      assert result['c1']&~15==rs['c1']&~15
    n+=1
 return n

def main():
 print('functional inputs',check(),'(both fused and split µop execution checked)')
 profiles=[Profile('W128 fused'),Profile('W128 / 64-bit ALU',alu_width=64,fused_cmp=False,fused_madd=False,units=(('alu',2),('shift',1),('mul',1),('cmp',1),('logic',2),('merge',1))),Profile('W128 in-order',ooo=False)]
 base=Profile('baseline')
 print('kernel, target, bytes, uops, latency, cycles/32 independent copies, max W reads')
 for key,code in W_KERNELS.items():
    for p in profiles:
        n,t,peak,_=schedule(code,p);_,batch,_,_=schedule(code,p,32)
        print(key,p.name,sum(o.size for o in code),n,t,batch,peak.get('w',0),sep=',')
    for name,bank in [('RV64',RV),('RV64C',RV_C),('ARM64',ARM)]:
        n,t,peak,_=schedule(bank[key],base);_,batch,_,_=schedule(bank[key],base,32)
        print(key,name,sum(o.size for o in bank[key]),n,t,batch,0,sep=',')
 # Representative false-dependency stress: independent results overwritten
 # on same reg but upper contents must survive. Compare full-width writes.
 stress=replace(profiles[0],fetch=16,decode=4,read_ports=(('w',8),('r',4),('c',2),('t',8)))
 for preserve in (True,False):
    code=[O('add','w0',f'w{i*2+1}',f'w{i*2+2}',width=32,size=4,preserve=preserve) for i in range(8)]
    print('preservation stress (same sizes, 8 W read ports)',preserve,schedule(code,stress)[:3])
 # Independent multiply alternative to expose reduction critical path.
 alt=[W('mul','w4','w2','w3',width=64,size=6,source_widths=(32,32),signed=True),
      W('mul','w5','w0','w1',width=64,size=6,source_widths=(32,32),signed=True),
      W('add','w4','w4','w5',width=64),W('sar','w0','w4',width=64,imm=15)]
 print('FIR alternative',sum(o.size for o in alt),schedule(alt,profiles[0])[:3],schedule(alt,profiles[0],32)[:2])
 # same frontend/issue, sweep read bandwidth (comparison demands 4 W reads)
 for ports in (4,6,8):
    p=replace(profiles[0],read_ports=(('w',ports),('r',4),('c',2),('t',8)))
    print('read port sensitivity',ports,{k:schedule(v,p,32)[1] for k,v in W_KERNELS.items()})
if __name__=='__main__':main()
