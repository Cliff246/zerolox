"""Direct encoded tests: exact clipping, fresh condition, wrap/overflow.
All 65,536 u8 operand pairs, grouped 16 lanes per execution.
Then randomized signed/unsigned 16/32-bit and finite FP32 value checks.
"""
import sys,random,struct,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import formats as f,post_ops as p
from audit_ops import packed,lanes,rawfp
def packet(name,**kw):
    form=f.BY_NAME[name];v={k:0 for k,_ in form.fields};v.update(kw);return f.encode(form,v)
def sx(x,w):
    return x if x<1<<(w-1) else x-(1<<w)
checks=0
# U8 full input space -- subtract with explicit zero on carry/borrow.
q=packet('SUBV.POST',W=0,SEL=0x24,ACT=3)
a8=packet('SUBV.POST',W=0,S=1,SEL=0x11,ACT=1)
m8=packet('SUBV.POST',W=0,SEL=0x24,ACT=0,F=4)
for a in range(256):
    for j in range(0,256,16):
        bs=list(range(j,j+16));av=packed([a]*16,8);bv=packed(bs,8)
        assert p.execute(q,av,bv)==packed([max(a-b,0) for b in bs],8)
        assert p.execute(a8,av,bv)==packed([abs(sx((a-b)&255,8)) for b in bs],8)
        assert p.execute(m8,av,bv,replace=packed([77]*16,8))==packed([77 if a<b else a-b for b in bs],8)
        checks+=48
# One lane packet may hit or not, based on *wrapped* result and saturating candidate.
rng=random.Random(20261224)
for w in (8,16,32):
    m=(1<<w)-1;n=128//w;wc=(8,16,32).index(w)
    for signed in (0,1):
        num=lambda x:sx(x,w) if signed else x
        for i in range(512):
            a=[rng.randrange(m+1) for _ in range(n)];b=[rng.randrange(m+1) for _ in range(n)]
            lim=[rng.randrange(m+1) for _ in range(n)];r=[rng.randrange(m+1) for _ in range(n)]
            sat=i%2;action=i//2%4
            # Signed/unsigned addition, upper clamp/replace or negate when greater.
            pp=packet('ADDV.POSTCMP',W=wc,S=signed,SAT=sat,F=4 if action in (0,2) else 0,EBOUND=5,REL=4,ACT=action)
            lo,hi=(-(1<<(w-1)),(1<<(w-1))-1) if signed else (0,m)
            want=[]
            for x,y,l,z in zip(a,b,lim,r):
                c=num(x)+num(y)
                if sat:c=min(hi,max(lo,c))
                c&=m
                want.append((z if action in (0,2) else -c if action==1 else 0) if num(c)>num(l) else c)
            assert p.execute(pp,packed(a,w),packed(b,w),replace=packed(r,w),bound=packed(lim,w))==packed(want,w)
            checks+=n
# FP32 exact finite grid including signed zero (POST clipping never silently normalizes -0).
fp=packet('FMULV.POST',FMT=2,SEL=0x11,ACT=3)
fc=packet('FADDV.POSTCMP',FMT=2,F=2,EBOUND=2,REL=4,ACT=0)
def packf(a):return int.from_bytes(struct.pack('<4f',*a),'little')
for i in range(1024):
    xs=[rng.choice([-0.,0.,rng.randrange(-256,257)/8.]) for _ in range(4)]
    ys=[rng.choice([-0.,0.,rng.randrange(-256,257)/8.]) for _ in range(4)]
    hi=[2.,-2.,1.,-1.]
    want=[0. if x*y<0 else x*y for x,y in zip(xs,ys)]
    assert p.execute(fp,packf(xs),packf(ys))==packf(want)
    want=[l if x+y>l else x+y for x,y,l in zip(xs,ys,hi)]
    assert p.execute(fc,packf(xs),packf(ys),replace=packf(hi),bound=packf(hi))==packf(want)
    checks+=8
for q in (packet('SUBV.POST',W=3,SEL=0x24,ACT=3),packet('ADDV.POST',W=0,F=1,SEL=0x11,ACT=3),packet('FADDV.POST',FMT=2,SEL=0x24,ACT=3)):
    try:p.execute(q,0)
    except ValueError:checks+=1
    else:raise AssertionError('unsupported/reserved field was accepted')
print(checks,'direct lane-value and legality checks passed')
