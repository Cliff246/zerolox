"""Encoded-packet value checks for all 36 new forms; no RTL/FP flag claims."""
import collections,math,random,struct
import formats as fmt
from audit_ops import execute,NEW
rng=random.Random(0x3342026)
counts=collections.Counter()
def pack(x,w):
    m=(1<<w)-1
    return int.from_bytes(b''.join((int(z)&m).to_bytes(w//8,'little') for z in x),'little')
def fbits(x):return int.from_bytes(struct.pack('<f',x),'little')
def fpack(x):return pack([fbits(z) for z in x],32)
def packet(name,**fields):
    f=fmt.BY_NAME[name]
    # Use distinct nonzero register indices unless a test exercises otherwise.
    d={k:0 for k,w in f.fields};d.update({k:v for k,v in {'A':2,'B':3,'D':5,'E':6,'I':7,'J':8,'C':1}.items() if k in d});d.update(fields)
    return fmt.encode(f,d)
def run(name,want,a=0,b=0,e=0,i=0,j=0,**f):
    got=execute(packet(name,**f),a,b,e,i,j)
    assert got==want,(name,got,want,f)
    counts[name]+=1
def reject(name,a=0,b=0,e=0,i=0,j=0,**f):
    try:execute(packet(name,**f),a,b,e,i,j)
    except ValueError:counts[name]+=1
    else:raise AssertionError(('accepted illegal fields/index',name,f))
for wi,w in enumerate((8,16,32)):
    n=128//w;m=(1<<w)-1
    for _ in range(384):
        x=[rng.choice([0,m,1,rng.randrange(1<<w)]) for _ in range(n)]
        y=[rng.choice([0,m,1,rng.choice(x),rng.randrange(1<<w)]) for _ in range(n)]
        z=[rng.randrange(1<<w) for _ in range(n)]
        a,b,e=pack(x,w),pack(y,w),pack(z,w)
        i,j=rng.randrange(n),rng.randrange(n)
        st,step=rng.randrange(-32768,32768),rng.randrange(-31,32)
        ai,bi=rng.randrange(2),rng.randrange(2);iv,jv=st&31,step&31
        st0=(iv-32 if iv&16 else iv) if ai else st
        step0=(jv-32 if jv&16 else jv) if bi else step
        run('INDEXV',pack([st0+k*step0 for k in range(n)],w),st&0xffffffff,step&0xffffffff,W=wi,A=iv,B=jv,AI=ai,BI=bi)
        s=rng.randrange(2);c=rng.randrange(8192);val=c-8192 if s and c>=4096 else c
        run('BCASTIV',pack([val]*n,w),W=wi,S=s,IMM=c)
        c=rng.randrange(256);val=c-256 if s and c>=128 else c
        for name,fn in [('ADDIV',lambda q:q+val),('SUBIV',lambda q:q-val),('ANDIV',lambda q:q&val),('ORIV',lambda q:q|val),('XORIV',lambda q:q^val)]:
            run(name,pack([fn(q) for q in x],w),a,W=wi,S=s,IMM=c)
        for inv in (0,1):
            hit=sum((bool(set(y)&{q})^bool(inv))<<k for k,q in enumerate(x))
            run('MATCHV.R',hit,a,b,W=wi,INV=inv)
        if w>=16:
            bitmap=[];seen={}
            for k,q in enumerate(x):
                bitmap.append(seen.get(q,0));seen[q]=seen.get(q,0)|(1<<k)
            run('CONFLICTV',pack(bitmap,w),a,W=wi)
        for mode in range(3):
            vals=[collections.Counter(y if mode==0 else y[:k+(mode==1)])[q] for k,q in enumerate(x)]
            run('HISTV',pack(vals,w),a,b,W=wi,MODE=mode)
        run('INTERSECTV.R',(sum((q in set(y))<<k for k,q in enumerate(x)),sum((q in set(x))<<k for k,q in enumerate(y))),a,b,W=wi)
        def num(v,s0):return v-(1<<w) if s0 and v>=1<<(w-1) else v
        if w<32:
            signa,signb=rng.randrange(2),rng.randrange(2)
            for part,indices in enumerate((list(range(n//2)),list(range(n//2,n)),list(range(0,n,2)),list(range(1,n,2)))):
                for op,sign in [('WADDV',1),('WSUBV',-1)]:
                    run(op,pack([num(x[k],signa)+sign*num(y[k],signb) for k in indices],2*w),a,b,W=wi,AS=signa,BS=signb,PART=part)
            g=rng.choice([2,4]);dw=2*w
            for sg in (0,1):
                vals=[num(q,sg) for q in x]
                groups=[sum(vals[k:k+g]) for k in range(0,n,g)]
                run('SUMGROUPV',pack(groups,dw),a,W=wi,S=sg,GROUP=g.bit_length()-2,DW=wi+1)
            dif=[abs(num(q,signa)-num(p,signb)) for q,p in zip(x,y)]
            run('SADGROUPV',pack([sum(dif[k:k+g]) for k in range(0,n,g)],dw),a,b,W=wi,AS=signa,BS=signb,GROUP=g.bit_length()-2,DW=wi+1)
        if w>8:
            dw=w//2
            for rnd in (0,1):
                for op,sign in [('ADDHNV',1),('SUBHNV',-1)]:
                    vals=[((q+sign*p+rnd*(1<<(dw-1)))%(1<<w))//(1<<dw) for q,p in zip(x,y)]
                    run(op,pack(vals,dw),a,b,W=wi,ROUND=rnd)
            ds,saturate=rng.randrange(2),rng.randrange(2);lo=-(1<<(dw-1)) if ds else 0;hi=(1<<(dw-ds))-1
            vals=[max(lo,min(hi,num(q,s))) if saturate else q for q in x]
            run('NARROWV',pack(vals,dw),a,W=wi,AS=s,DS=ds,SAT=saturate)
        for rm in range(4):
            fn=(math.floor,math.trunc,math.ceil,round)[rm]
            run('HALFSUBV',pack([fn((num(q,s)-num(p,s))/2) for q,p in zip(x,y)],w),a,b,W=wi,S=s,ROUND=rm)
        lo,hi=zip(*(sorted([num(q,s),num(p,s)]) for q,p in zip(y,z)))
        run('CLAMPV',pack([max(l,min(h,num(q,s))) for q,l,h in zip(x,lo,hi)],w),a,pack(lo,w),pack(hi,w),W=wi,S=s)
        for bank in (0,1):
            sv=s if bank==0 else 0
            run('VEXTX',num(x[i],sv)% (1<<(64 if bank else 32)),a,i=i,W=wi,BANK=bank,SIGN=sv)
            out=x[:];out[i]=y[j]
            run('VINSX',pack(out,w),a,y[j],i=i,W=wi,BANK=bank)
            low=-(1<<(w-1)) if s else 0;high=(1<<(w-s))-1
            for saturate in (0,1):
                for name,acc in [('MULV.S',[0]*n),('MACV.S',z)]:
                    vals=[num(q,s)*num(y[j],s)+num(t,s) for q,t in zip(x,acc)]
                    if saturate:vals=[min(high,max(low,v)) for v in vals]
                    run(name,pack(vals,w),a,y[j],e,W=wi,S=s,SAT=saturate,BANK=bank)
        run('SPLATVX',pack([x[i]]*n,w),a,i=i,W=wi)
        xx,yy=num(x[i],s),num(y[j],s)
        c=(16 if xx<yy else 64 if xx>yy else 32)
        run('CMPVL',c,a,b,i=i,j=j,W=wi,T=0,S=s)
        run('CMPVL',0,a,b,i=i,j=j,W=wi,T=0,S=s,C=0)
# FP32 raw classification cases, including sNaN without converting it to float.
special=[(0x00000000,16,2),(0x80000000,16|32,2),(1,4,4),(0x80000001,4|32,1),
         (0x3f800000,8,4),(0xbf800000,8|32,1),(0x7f800000,2,4),(0xff800000,2|32,1),
         (0x7f800001,1|64,8),(0x7fc00000,1|128,8),(0xffc00000,1|32|128,8)]
for k in range(len(special)):
    group=[special[(k+j)%len(special)] for j in range(4)]
    a=pack([q[0] for q in group],32)
    for select in range(256):
        run('FCLASSV.R',sum(bool(z[1]&select)<<j for j,z in enumerate(group)),a,FMT=2,SELECT=select)
    for g in range(4):
        nibbles=[(0,q[2],0,q[1]&7)[g] for q in group]
        run('FCLASSV.W',sum(q<<(j*4) for j,q in enumerate(nibbles)),a,FMT=2,G=g)
# Finite FP32 values, exact arithmetic on small integers/powers of two.
for _ in range(512):
    x=[rng.randint(-100,100) for _ in range(4)];b=[rng.randint(-100,100) for _ in range(4)];z=[rng.randint(-100,100) for _ in range(4)]
    idx=rng.randrange(4);a=fpack(x);bp=fpack(b);e=fpack(z);scalar=fbits(b[idx])
    for name,source,extra in [('FMULV.S',scalar,{}),('FMULV.L',bp,{'INDEX':idx})]:
        run(name,fpack([float(q)*float(b[idx]) for q in x]),a,source,FMT=2,RM=0,**extra)
    for signs in range(4):
        for name,source,extra in [('FMAV.S',scalar,{}),('FMAV.L',bp,{'INDEX':idx})]:
            out=[(-1 if signs&2 else 1)*q*b[idx]+(-1 if signs&1 else 1)*p for q,p in zip(x,z)]
            # A negative zero can arise only from a particular all-zero sign combination.
            # Make the independent expected value use signed IEEE scalar arithmetic.
            out=[float((-1 if signs&2 else 1)*q)*float(b[idx])+float((-1 if signs&1 else 1)*p) for q,p in zip(x,z)]
            # Exact nonzero integer operations suffice here; zero sign is covered by existing workload oracle separately.
            if all(out):run(name,fpack(out),a,source,e,FMT=2,RM=0,SIGNS=signs,**extra)
    i,j=rng.randrange(4),rng.randrange(4)
    run('CMPVL',16 if x[i]<b[j] else 64 if x[i]>b[j] else 32,a,bp,i=i,j=j,W=2,T=1,S=0)
    exps=[rng.randint(-120,100) for _ in range(4)];mants=[rng.choice([1.0,1.25,1.5,1.75]) for _ in range(4)]
    vals=[m*2.0**ex for m,ex in zip(mants,exps)]
    run('FGETEXPV',pack(exps,32),fpack(vals),FMT=2,MODE=0)
    run('FGETEXPV',fpack(exps),fpack(vals),FMT=2,MODE=1)
    signs=[rng.choice([-1,1]) for _ in mants]
    svals=[v*sg for v,sg in zip(vals,signs)]
    for inter in range(4):
        for sign in range(3):
            want=[m*(.5 if inter==1 or inter==2 and m>=1.5 or inter==3 and exp%2 else 1)*(-1 if sign==2 or sign==0 and sg<0 else 1) for m,exp,sg in zip(mants,exps,signs)]
            run('FGETMANTV',fpack(want),fpack(svals),FMT=2,INTERVAL=inter,SIGN=sign)
    scal=[rng.randrange(-7,8) for _ in range(4)]
    expect=fpack([q*2**p for q,p in zip(x,scal)])
    run('FSCALEV',expect,a,pack(scal,32),FMT=2,RM=0,EINT=1)
    run('FSCALEV',expect,a,fpack([p+.25 for p in scal]),FMT=2,RM=0,EINT=0)
    lo,hi=zip(*(sorted([q,p]) for q,p in zip(b,z)))
    run('FCLAMPV',fpack([max(l,min(h,q)) for q,l,h in zip(x,lo,hi)]),a,fpack(lo),fpack(hi),FMT=2,NAN=0)
# Illegal semantic fields (the generic encoder packs raw field patterns).
reject('CONFLICTV',W=0)
reject('HISTV',W=0,MODE=3)
reject('INTERSECTV.R',W=1,D=3,E=3)
reject('WADDV',W=2)
reject('NARROWV',W=0)
reject('VEXTX',W=2,i=4)
reject('VINSX',W=1,i=0xffffffff)
reject('SPLATVX',W=0,i=16)
reject('CMPVL',W=2,i=4,j=0)
reject('SUMGROUPV',W=0,DW=0,GROUP=0)
reject('SADGROUPV',W=2,DW=2,GROUP=0)
assert set(counts)==NEW,(NEW-set(counts),set(counts)-NEW)
print(sum(counts.values()),'value/legality checks;',len(counts),'new forms covered')
print(dict(sorted(counts.items())))
