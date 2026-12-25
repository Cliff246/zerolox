"""Provisional value-only model for audit-extension packets.

Inputs are snapshots of the explicitly selected banks (packed V or raw
R/W scalar). Outputs are full register values (tuple for INTERSECT).
No memory, U exception flags, traps, timing, or interrupt simulation.
FP32 finite/default rounding subset only except raw FCLASS.
"""
import ctypes,ctypes.util,math,struct
from formats import decode,F,AUDIT_START
NEW={f.name for f in F[AUDIT_START:]}
WIDTHS=(8,16,32)
lib=ctypes.CDLL(ctypes.util.find_library('m') or None)
fmaf=lib.fmaf;fmaf.argtypes=[ctypes.c_float]*3;fmaf.restype=ctypes.c_float
def mask(w):return (1<<w)-1
def sx(x,w):
    x&=mask(w);return x-(1<<w) if x>>(w-1) else x
def lanes(a,w):return [(a>>(i*w))&mask(w) for i in range(128//w)]
def packed(a,w):return sum((x&mask(w))<<(i*w) for i,x in enumerate(a))
def numeric(x,w,s):return sx(x,w) if s else x&mask(w)
def bounds(w,s):return (-(1<<(w-1)),(1<<(w-1))-1) if s else (0,mask(w))
def sat(x,w,s):lo,hi=bounds(w,s);return min(hi,max(lo,x))
def index(i,n):
    # Full R32 unsigned value; no low-bit masking to lane count.
    if not 0<=i<n:raise ValueError('lane index out of range')
    return i
def fp32(x):return struct.unpack('<f',struct.pack('<I',x&0xffffffff))[0]
def rawfp(x):return struct.unpack('<I',struct.pack('<f',x))[0]
def finite(x):
    f=fp32(x)
    if not math.isfinite(f):raise ValueError('nonfinite FP policy not implemented')
    return f
def classes(x):
    sign=(x>>31)&1;ex=(x>>23)&255;frac=x&0x7fffff
    nan=ex==255 and frac!=0;inf=ex==255 and frac==0
    sub=ex==0 and frac!=0;zero=ex==0 and frac==0;norm=0<ex<255
    qnan=nan and bool(frac&0x400000);snan=nan and not qnan
    return sum(int(z)<<i for i,z in enumerate((nan,inf,sub,norm,zero,sign,snan,qnan)))
def relation(x,y):return 1 if x<y else 4 if x>y else 2
def execute(packet,a=0,b=0,e=0,i=0,j=0):
    form,v=decode(packet);op=form.name
    if op not in NEW:raise ValueError('not an audit-extension operation')
    if op.startswith('F') or (op=='CMPVL' and v['T']):
        if v.get('FMT',v.get('W'))!=2:raise ValueError('only FP32 enabled in this model')
        if v.get('RM',0)!=0:raise ValueError('non-default FP rounding pending')
        x=lanes(a,32);y=lanes(b,32);z=lanes(e,32)
        if op=='FCLASSV.R':return sum(bool(classes(q)&v['SELECT'])<<k for k,q in enumerate(x))
        if op=='FCLASSV.W':
            out=[]
            for q in x:
                c=classes(q);nan=c&1;zero=c&16;sign=c&32
                rel=8 if nan else 2 if zero else 1 if sign else 4
                out.append((0,rel,0,c&7)[v['G']])
            return packed(out,4)
        if op=='CMPVL':
            if v['S']:raise ValueError('S reserved for FP compare')
            xx=finite(x[index(i,len(x))]);yy=finite(y[index(j,len(y))])
            return relation(xx,yy)<<4 if v['C'] else 0
        if op in ('FMULV.S','FMULV.L','FMAV.S','FMAV.L'):
            scalar=finite((b&0xffffffff) if op.endswith('.S') else y[index(v['INDEX'],4)])
            out=[]
            for k,q in enumerate(x):
                f=finite(q)
                if op.startswith('FMAV'):
                    zz=finite(z[k]);signs=v['SIGNS']
                    out.append(rawfp(fmaf(-f if signs&2 else f,scalar,-zz if signs&1 else zz)))
                else:out.append(rawfp(f*scalar))
            return packed(out,32)
        if op=='FGETEXPV':
            out=[]
            for q in x:
                f=finite(q)
                if f==0:raise ValueError('zero exponent policy pending')
                ex=math.frexp(abs(f))[1]-1
                out.append(rawfp(float(ex)) if v['MODE'] else ex)
            return packed(out,32)
        if op=='FGETMANTV':
            if v['SIGN']==3:raise ValueError('reserved sign selector')
            out=[]
            for q in x:
                f=finite(q)
                if f==0:raise ValueError('zero mantissa policy pending')
                m,e0=math.frexp(abs(f));m*=2;ex=e0-1
                if v['INTERVAL']==1 or (v['INTERVAL']==2 and m>=1.5) or (v['INTERVAL']==3 and ex&1):m*=0.5
                if v['SIGN']==2 or (v['SIGN']==0 and q>>31):m=-m
                out.append(rawfp(m))
            return packed(out,32)
        if op=='FSCALEV':
            out=[]
            for q,qq in zip(x,y):
                f=finite(q);exp=sx(qq,32) if v['EINT'] else math.floor(finite(qq))
                if abs(exp)>256:raise ValueError('extreme FP scale policy pending')
                out.append(rawfp(math.ldexp(f,exp)))
            return packed(out,32)
        if op=='FCLAMPV':
            out=[]
            for q,lo,hi in zip(x,y,z):
                q,lo,hi=finite(q),finite(lo),finite(hi)
                if lo>hi:raise ValueError('inverted bounds')
                out.append(rawfp(min(max(q,lo),hi)))
            return packed(out,32)
        raise AssertionError(op)
    if v.get('W',0)>=len(WIDTHS):raise ValueError('width outside V128')
    w=WIDTHS[v['W']];n=128//w;m=mask(w);x=lanes(a,w);y=lanes(b,w);z=lanes(e,w)
    if op=='INDEXV':
        start=sx(v['A'],5) if v['AI'] else a&0xffffffff
        step=sx(v['B'],5) if v['BI'] else b&0xffffffff
        return packed([start+k*step for k in range(n)],w)
    if op=='BCASTIV':return packed([numeric(v['IMM'],13,v['S'])]*n,w)
    if op in ('ADDIV','SUBIV','ANDIV','ORIV','XORIV'):
        val=numeric(v['IMM'],8,v['S'])
        return packed([{'ADDIV':q+val,'SUBIV':q-val,'ANDIV':q&val,'ORIV':q|val,'XORIV':q^val}[op] for q in x],w)
    if op=='MATCHV.R':return sum((int(q in y)^v['INV'])<<k for k,q in enumerate(x))
    if op=='CONFLICTV':
        if n>w:raise ValueError('bitmap cannot fit lane')
        return packed([sum((q==p)<<j0 for j0,p in enumerate(x[:k])) for k,q in enumerate(x)],w)
    if op=='HISTV':
        if v['MODE']==3:raise ValueError('reserved histogram mode')
        return packed([sum(q==p for p in (y if v['MODE']==0 else y[:k+1] if v['MODE']==1 else y[:k])) for k,q in enumerate(x)],w)
    if op=='INTERSECTV.R':
        if v['D']==v['E']:raise ValueError('duplicate destination')
        return (sum((q in y)<<k for k,q in enumerate(x)),sum((q in x)<<k for k,q in enumerate(y)))
    if op in ('WADDV','WSUBV'):
        if w==32:raise ValueError('widened 64-bit lane unavailable')
        ix=(range(n//2),range(n//2,n),range(0,n,2),range(1,n,2))[v['PART']]
        return packed([numeric(x[k],w,v['AS'])+(1 if op=='WADDV' else -1)*numeric(y[k],w,v['BS']) for k in ix],2*w)
    if op in ('ADDHNV','SUBHNV','NARROWV'):
        if w==8:raise ValueError('narrowed four-bit lane unavailable')
        dw=w//2
        if op=='NARROWV':
            return packed([sat(numeric(q,w,v['AS']),dw,v['DS']) if v['SAT'] else q for q in x],dw)
        bias=(1<<(dw-1)) if v['ROUND'] else 0
        return packed([((q+(1 if op=='ADDHNV' else -1)*p+bias)&m)>>dw for q,p in zip(x,y)],dw)
    if op=='HALFSUBV':
        def half(t):
            q,r=divmod(t,2)
            return q+int(r and (v['ROUND']==1 and t<0 or v['ROUND']==2 or v['ROUND']==3 and q&1))
        return packed([half(numeric(q,w,v['S'])-numeric(p,w,v['S'])) for q,p in zip(x,y)],w)
    if op=='CLAMPV':
        out=[]
        for q,lo,hi in zip(x,y,z):
            q,lo,hi=(numeric(vv,w,v['S']) for vv in (q,lo,hi))
            if lo>hi:raise ValueError('inverted bounds')
            out.append(min(max(q,lo),hi))
        return packed(out,w)
    if op in ('SADGROUPV','SUMGROUPV'):
        if v['DW']>=3:raise ValueError('destination width outside V128')
        dw=WIDTHS[v['DW']];g=2<<v['GROUP']
        if n%g or (n//g)*dw>128:raise ValueError('group/result shape illegal')
        if op=='SUMGROUPV':
            signed=v['S'];lo,hi=bounds(w,signed);dlo,dhi=bounds(dw,signed)
            if g*lo<dlo or g*hi>dhi:raise ValueError('destination cannot hold full group sum')
            vals=[numeric(q,w,signed) for q in x]
        else:
            alo,ahi=bounds(w,v['AS']);blo,bhi=bounds(w,v['BS'])
            if g*max(abs(alo-bhi),abs(ahi-blo))>mask(dw):raise ValueError('destination cannot hold full group SAD')
            vals=[abs(numeric(q,w,v['AS'])-numeric(p,w,v['BS'])) for q,p in zip(x,y)]
        return packed([sum(vals[k:k+g]) for k in range(0,n,g)],dw)
    if op=='VEXTX':
        if v['BANK'] and v['SIGN']:raise ValueError('W sign extension reserved')
        return numeric(x[index(i,n)],w,v['SIGN'])&mask(64 if v['BANK'] else 32)
    if op=='VINSX':
        x[index(i,n)]=b&m;return packed(x,w)
    if op=='SPLATVX':return packed([x[index(i,n)]]*n,w)
    if op=='CMPVL':
        if v['T']:raise AssertionError('FP path above')
        q=numeric(x[index(i,n)],w,v['S']);p=numeric(y[index(j,n)],w,v['S'])
        return relation(q,p)<<4 if v['C'] else 0
    if op in ('MULV.S','MACV.S'):
        p=numeric(b,w,v['S'])
        vals=[numeric(q,w,v['S'])*p+(numeric(t,w,v['S']) if op=='MACV.S' else 0) for q,t in zip(x,z)]
        return packed([sat(q,w,v['S']) if v['SAT'] else q for q in vals],w)
    raise AssertionError(op)
