"""Independent directed and randomized value checks of actual packet encodings."""
import random
from immediate_ops import execute, NEW
from formats import BY_NAME, encode, decode
rng=random.Random(262412)
def run(op,fields,a,b=None):
    packet=encode(BY_NAME[op],dict(A=3,D=7,**fields))
    assert decode(packet)[0].name==op
    return execute(packet,a,b)

def packed(xs,w):
    return int.from_bytes(b''.join((int(x)%(1<<w)).to_bytes(w//8,'little') for x in xs),'little')
checks=0
# Exhaust all unsigned 8-bit immediate values and all inputs, across all relation masks.
for imm in range(256):
    for start in range(0,256,16):
        xs=list(range(start,start+16));a=packed(xs,8)
        flags=[(1 if x<imm else 2 if x==imm else 4) for x in xs]
        for rel in range(8):
            want=sum(int(bool(r&rel))<<j for j,r in enumerate(flags))
            assert run('CMP8IV.R',dict(IMM=imm,REL=rel),a)==want;checks+=1
        assert run('CMP8IV.W',dict(IMM=imm,S=0),a)==sum(r<<(4*j) for j,r in enumerate(flags));checks+=1
# Every width, signedness, and count source; test extremes and oversized counts.
for wcode,w in enumerate((8,16,32)):
    n=128//w;m=(1<<w)-1
    for s in (0,1):
        lo,hi=(-(1<<(w-1)),(1<<(w-1))-1) if s else (0,m)
        imin,imax=max(lo,-32768 if s else 0),min(hi,32767 if s else 65535)
        for i in range(512):
            xs=[rng.choice([lo,hi,0,1,max(lo,-1),rng.randint(lo,hi)]) for _ in range(n)];a=packed(xs,w)
            imm=rng.choice([imin,imax,0,rng.randint(imin,imax)])
            for rel in range(8):
                flags=[1 if x<imm else 2 if x==imm else 4 for x in xs]
                assert run('CMPIV.R',dict(W=wcode,S=s,IMM=imm&65535,REL=rel),a)==sum(int(bool(r&rel))<<j for j,r in enumerate(flags));checks+=1
            assert run('CMPIV.W',dict(W=wcode,S=s,IMM=imm&65535),a)==sum(r<<(4*j) for j,r in enumerate(flags));checks+=1
            if w==8:
                assert run('CMP8IV.W',dict(S=s,IMM=imm&255),a)==sum(r<<(4*j) for j,r in enumerate(flags));checks+=1
            counts=[rng.choice([0,1,w-1,w,w+1,63]) for _ in xs]
            for cm in range(3):
                count=rng.choice([0,1,w-1,w,w+1,63,(1<<32)-1,1<<60 if cm==2 else 1<<31])
                ys=counts if cm==0 else [count]*n
                arg=packed(ys,w) if cm==0 else count
                want=packed([max(lo,min(hi,x*2**min(c,w+1))) for x,c in zip(xs,ys)],w)
                assert run('SATSHLV',dict(W=wcode,S=s,CM=cm,B=9),a,arg)==want;checks+=1
            count=i%64
            assert run('SATSHLIV',dict(W=wcode,S=s,COUNT=count),a)==packed([max(lo,min(hi,x*2**count)) for x in xs],w);checks+=1
            ys=[rng.randrange(m+1) for _ in xs];b=packed(ys,w)
            for d in (0,1):
                c=count%w
                # Independent bit-string extraction from the two adjacent lanes.
                want=[]
                for x,y in zip(xs,ys):
                    bx=f'{x&m:0{w}b}';by=f'{y:0{w}b}'
                    z=(by+bx)[w-c:2*w-c] if d else (bx+by)[c:c+w]
                    want.append(int(z,2))
                assert run('FSHIV',dict(B=9,W=wcode,DIR=d,COUNT=count),a,b)==packed(want,w);checks+=1
for name,fields,a,b in [
    ('CMPIV.R',dict(W=0,S=0,IMM=256,REL=7),0,None),
    ('CMPIV.W',dict(W=0,S=1,IMM=128),0,None),
    ('CMPIV.R',dict(W=3,S=0,IMM=0,REL=7),0,None),
    ('SATSHLV',dict(W=0,S=0,CM=3,B=9),0,0),
    ('FSHIV',dict(W=3,DIR=0,COUNT=0,B=9),0,0)]:
    try:run(name,fields,a,b);raise AssertionError('accepted illegal operand')
    except ValueError:checks+=1
print('Immediate and shift packet checks passed:',checks)
