#!/usr/bin/env python3
"""VTest: small, typed, architecture-neutral SIMD experiment language."""
from __future__ import annotations
from dataclasses import dataclass
import argparse, collections, csv, ctypes, json, math, pathlib, random, re, shlex, struct, sys

class Error(ValueError): pass
def need(x, message):
    if not x: raise Error(message)

@dataclass(frozen=True)
class Ty:
    k:str; b:str; w:int; V:int
    @property
    def n(self): return self.V//self.w if self.k != 's' else 1
    @property
    def fp(self): return self.b=='f'
    @property
    def sint(self): return self.b=='s'
    @property
    def storage(self):
        return self.V if self.k=='v' else 32 if self.k=='p' else self.V//2 if self.k=='m' else self.w
    def __str__(self):
        return f'{self.k}.{self.w}' if self.k in ('m','p') else f'{self.b}{self.w}' if self.k=='s' else f'v.{self.b}{self.w}'
    def scalar(self): return Ty('s',self.b,self.w,self.V)

def ty(s,V):
    m=re.fullmatch(r'(p|m)\.(8|16|32|64)',s)
    if m:
        t=Ty(m[1],'u',int(m[2]),V); need(t.w<=V//4,f'illegal {s} in V{V}');return t
    m=re.fullmatch(r'(v\.)?([usf])(8|16|32|64|128)',s)
    need(m is not None,f'unknown type {s}')
    t=Ty('v' if m[1] else 's',m[2],int(m[3]),V)
    need(t.k=='s' or t.w<=V//4,f'four-lane minimum: illegal {s} in V{V}')
    if t.fp:
        need(t.w in (16,32,64),f'unsupported FP type {s}')
        if t.k=='v' and t.w==16: need(V==256,'FP16 vector requires V256 profile')
    return t

@dataclass
class Arg:
    name:str; t:Ty; passing:str
@dataclass
class Ins:
    name:str;t:Ty;op:str;args:list[str];line:int
@dataclass
class Kernel:
    name:str; V:int; args:list[Arg]; code:list[Ins]; outs:list[str]; types:dict[str,Ty]
@dataclass
class Program:
    kernels:dict[str,Kernel]; equiv:list[tuple[str,str]]

def literal(s):
    try:return int(s,0)
    except ValueError:return None

def validate(i,d):
    t,o,a=i.t,i.op,i.args
    def arity(n):need(len(a)==n,f'{o} expects {n} operands')
    def var(k):
        need(k<len(a) and a[k] in d,f'{o}: unknown operand {a[k] if k<len(a) else "missing"}')
        return d[a[k]]
    def same(k,ex):need(var(k)==ex,f'{o}: {a[k]} is {var(k)}, expected {ex}')
    def vec(x):need(x.k=='v',f'{o}: expected vector')
    def integer(x):need(not x.fp and x.k in ('v','s'),f'{o}: expected integer')
    def idx(k,N,constant=False):
        x=literal(a[k])
        if x is None:
            need(not constant,f'{o}: constant index required')
            q=var(k);need(q.k=='s' and not q.fp and q.w<=64,f'{o}: expected scalar index')
        elif constant:need(0<=x<N,f'{o}: index outside range')
    def mask(k,N):
        q=var(k);need(q.k in ('p','m') and q.n==N,f'{o}: incompatible mask {q}')
        return q
    if o=='const':
        arity(1);need(t.k=='s','constant must be scalar')
        try:
            x=float(a[0]) if t.fp else int(a[0],0)
            need(not t.fp or math.isfinite(x),'constant must be finite')
        except ValueError:raise Error('invalid scalar constant') from None
        return
    if o=='copy':arity(1);same(0,t);return
    if o=='splat':arity(1);vec(t);same(0,t.scalar());return
    if o=='broadcast':arity(2);vec(t);same(0,t);idx(1,t.n);return
    if o=='insert':
        arity(3);vec(t);same(0,t);same(1,t.scalar());idx(2,t.n);return
    if o=='place':
        arity(2);vec(t);same(0,t.scalar());idx(1,t.n);return
    if o in ('extract','extract.sx','extract.zx'):
        arity(2);v=var(0);vec(v);idx(1,v.n);need(t.k=='s','extract result is scalar')
        if v.fp or t.fp:need(o=='extract' and t==v.scalar(),'FP extraction is raw same-format')
        else:
            need(t.w>=v.w,'extract destination narrower than lane')
            if o=='extract':need(t.w==v.w,'use extract.sx or extract.zx for widening')
        return
    if o=='copylane':
        arity(4);vec(t);same(0,t);same(1,t);idx(2,t.n,True);idx(3,t.n,True);return
    if o in ('zip.lo','zip.hi','unzip.even','unzip.odd','trn.even','trn.odd','join.lo','join.hi'):
        arity(2);vec(t);same(0,t);same(1,t);return
    if o=='align':
        arity(3);vec(t);same(0,t);same(1,t);idx(2,t.n+1,True);return
    if o=='reverse':
        arity(1);vec(t);same(0,t);return
    if o=='swap':
        arity(3);vec(t);same(0,t);idx(1,t.n,True);idx(2,t.n,True);return
    if o=='shuffle':
        arity(2+t.n);vec(t);same(0,t);same(1,t)
        need(all(literal(x) is not None and -1<=literal(x)<2*t.n for x in a[2:]),'shuffle indices must be -1 or a valid source lane')
        return
    if o in ('permute','permute2'):
        arity(2 if o=='permute' else 3);vec(t);same(0,t)
        if o=='permute2':same(1,t)
        q=var(len(a)-1);vec(q);integer(q);need(q.n==t.n,'permutation requires one index per lane')
        return
    if o in ('half.lo','half.hi'):
        arity(1);vec(var(0));need(t.k=='s' and t.b=='u' and t.w==t.V//2,'half extraction result must be unsigned half-width scalar');return
    if o in ('half.place.lo','half.place.hi','half.join'):
        arity(2 if o=='half.join' else 1);vec(t)
        for j in range(len(a)):same(j,Ty('s','u',t.V//2,t.V))
        return
    if o in ('widen.lo','widen.hi'):
        arity(1);x=var(0);vec(x);vec(t);need(x.w*2==t.w and x.fp==t.fp,'widen needs a double-width vector destination');return
    if o in ('pack.trunc','pack.sat'):
        arity(2);x=var(0);vec(x);same(1,x);vec(t);need(x.w==2*t.w and x.fp==t.fp,'pack needs half-width destination')
        if x.fp:need(o=='pack.trunc','FP saturating pack not defined')
        return
    if o in ('add','sub','mul','min','max','and','or','xor','sat.add','sat.sub','shl','shr','rol','ror','fma'):
        arity(3 if o=='fma' else 2);vec(t);same(0,t)
        for j in range(1,len(a)):need(var(j) in (t,t.scalar()),f'{o}: scalar or matching vector expected')
        if o in ('min','max','and','or','xor','sat.add','sat.sub','shl','shr','rol','ror'):integer(t)
        if o=='fma':need(t.fp and t.w in (32,64),'FMA reference supports binary32/binary64')
        return
    if o in ('neg','not','popcnt','clz','ctz','abs'):
        arity(1);vec(t);same(0,t)
        if o not in ('neg','abs'):integer(t)
        return
    if o.startswith('cmp.'):
        arity(2);x=var(0);vec(x);same(1,x);need(t.k in ('p','m') and t.n==x.n,'compare requires matching predicate/mask')
        need(o[4:] in ('eq','ne','lt','le','gt','ge','unord','rel'),'unsupported comparison')
        if o=='cmp.rel':need(t.k=='m','relation response needs m mask')
        return
    if o in ('mask.and','mask.or','mask.xor','mask.not'):
        arity(1 if o=='mask.not' else 2);need(t.k in ('m','p'),'expected mask')
        for j in range(len(a)):same(j,t)
        return
    if o=='mask.test':
        arity(2);q=var(0);need(q.k=='m' and t.k=='p' and q.n==t.n,'mask.test needs m -> p')
        need(literal(a[1]) is not None and 0<=literal(a[1])<=15,'mask selector must be 0..15');return
    if o=='mask.to4':
        arity(1);q=var(0);need(q.k=='p' and t.k=='m' and q.n==t.n,'mask.to4 needs p -> m');return
    if o=='select':
        need(len(a) in (3,4),'select expects mask, true, false[, nibble test]');vec(t);q=mask(0,t.n);same(1,t);same(2,t)
        need((q.k=='p' and len(a)==3) or (q.k=='m' and len(a)==4 and literal(a[3]) is not None and 0<=literal(a[3])<=15),'m select needs 4-bit test, p select does not')
        return
    if o in ('mask.any','mask.all','mask.count','mask.first'):
        need(len(a) in (1,2),'mask reduction needs mask[, nibble test]');q=var(0);need(q.k in ('p','m') and t.k=='s' and not t.fp and t.w>=8,'mask reduction types')
        need((q.k=='p' and len(a)==1) or (q.k=='m' and len(a)==2 and literal(a[1]) is not None and 0<=literal(a[1])<=15),'m reduction requires 4-bit test')
        return
    if o in ('reduce.sum','reduce.min','reduce.max','reduce.and','reduce.or','reduce.popcnt','dot'):
        arity(2 if o=='dot' else 1);x=var(0);vec(x);need(t.k=='s','reduction returns scalar')
        if o=='dot':same(1,x)
        if o=='reduce.popcnt':integer(x);integer(t)
        else:need(t.fp==x.fp and t.w>=x.w,'reduction result must be compatible and at least lane-width')
        if o in ('reduce.and','reduce.or','reduce.min','reduce.max'):integer(x)
        return
    raise Error(f'unknown operation {o}')

def parse(path):
    ks={};eq=[];V=None;k=None
    for line,raw in enumerate(pathlib.Path(path).read_text().splitlines(),1):
        a=shlex.split(raw,comments=True)
        if not a:continue
        try:
            cmd=a[0]
            if cmd=='profile':
                need(k is None and len(a)==2 and a[1] in ('128','256'),'profile must be 128 or 256 outside kernel');V=int(a[1])
            elif cmd=='kernel':
                need(V is not None and k is None and len(a)==2,'kernel needs profile and name');need(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',a[1]) and a[1] not in ks,'invalid or duplicate kernel name')
                k=Kernel(a[1],V,[],[],[],{})
            elif cmd=='in':
                need(k is not None and not k.code and not k.outs and len(a) in (3,4),'in NAME TYPE [reg|mem] before code')
                n=a[1];t=ty(a[2],V);need(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',n) and n not in k.types,'invalid or duplicate input')
                default='reg' if ((t.k=='s' and t.w<=64 and not (t.fp and t.w==16)) or t.k=='p' or (t.k=='m' and t.storage<=64)) else 'mem'
                p=a[3] if len(a)==4 else default
                need(p in ('reg','mem') and (p!='reg' or (t.k!='v' and t.storage<=64 and not (t.fp and t.w==16))),'reg input needs scalar <=64 bits, not FP16')
                k.args.append(Arg(n,t,p));k.types[n]=t
            elif cmd=='let':
                need(k is not None and not k.outs and len(a)>=6 and a[3]=='=','let NAME TYPE = OP operands')
                n=a[1];need(re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',n) and n not in k.types,'invalid/duplicate name')
                t=ty(a[2],V);i=Ins(n,t,a[4],a[5:],line);validate(i,k.types);k.code.append(i);k.types[n]=t
            elif cmd=='out':
                need(k is not None and len(a)>1 and not k.outs and all(x in k.types for x in a[1:]),'out NAME [NAME...]');k.outs=a[1:]
            elif cmd=='end':
                need(k is not None and k.outs and len(a)==1,'end requires outputs');ks[k.name]=k;k=None
            elif cmd=='equiv':
                need(k is None and len(a)==3,'equiv name name');eq.append((a[1],a[2]))
            else:raise Error(f'unknown statement {cmd}')
        except (Error,IndexError) as e:raise Error(f'{path}:{line}: {e}') from None
    need(k is None and ks,'unterminated kernel or empty program')
    for a,b in eq:
        need(a in ks and b in ks,'unknown equivalence kernel')
        x,y=ks[a],ks[b]
        need([i.t for i in x.args]==[i.t for i in y.args] and [x.types[i] for i in x.outs]==[y.types[i] for i in y.outs],'equivalence signature mismatch')
    return Program(ks,eq)

# Reference semantics; integer data is always stored as raw nonnegative bits.
def bitmask(w):return (1<<w)-1
def signed(x,w):return x-(1<<w) if x&(1<<(w-1)) else x
def num(x,t):return signed(x,t.w) if t.sint else x
def fp(x,w):
    fmt={16:'e',32:'f',64:'d'}[w]
    try:return struct.unpack('<'+fmt,struct.pack('<'+fmt,x))[0]
    except OverflowError:return math.copysign(math.inf,x)
def norm(x,t):return fp(x,t.w) if t.fp else int(x)&bitmask(t.w)
def clamp(x,t):
    lo=-(1<<(t.w-1)) if t.sint else 0;hi=(1<<(t.w-int(t.sint)))-1
    return max(lo,min(hi,x))
def cast(x,src,dst):return norm(num(x,src),dst)
def zero(t):return 0.0 if t.fp else 0
def fp_fma(a,b,c,w):
    # libm correctly-rounded binary32/64 FMA; FP16 is not used in FMA tests.
    lib=ctypes.CDLL(None);fn=getattr(lib,'fma' if w==64 else 'fmaf');q=ctypes.c_double if w==64 else ctypes.c_float
    fn.argtypes=[q,q,q];fn.restype=q;return fp(fn(a,b,c),w)
def indices(op,n,args):
    if op=='zip.lo':return [j for i in range(n//2) for j in (i,n+i)]
    if op=='zip.hi':return [j for i in range(n//2,n) for j in (i,n+i)]
    if op=='unzip.even':return list(range(0,n,2))+list(range(n,2*n,2))
    if op=='unzip.odd':return list(range(1,n,2))+list(range(n+1,2*n,2))
    if op=='trn.even':return [j for i in range(0,n,2) for j in (i,n+i)]
    if op=='trn.odd':return [j for i in range(1,n,2) for j in (i,n+i)]
    if op=='join.lo':return list(range(n//2))+list(range(n,n+n//2))
    if op=='join.hi':return list(range(n//2,n))+list(range(n+n//2,2*n))
    if op=='align':return list(range(int(args[2],0),int(args[2],0)+n))
    if op=='reverse':return list(range(n-1,-1,-1))
    if op=='swap':
        out=list(range(n));i,j=int(args[1],0),int(args[2],0);out[i],out[j]=out[j],out[i];return out
    if op=='copylane':
        out=list(range(n));out[int(args[2],0)]=n+int(args[3],0);return out
    if op=='shuffle':return [int(x,0) for x in args[2:]]
    raise Error(op)
SHUFFLES={'zip.lo','zip.hi','unzip.even','unzip.odd','trn.even','trn.odd','join.lo','join.hi','align','reverse','swap','copylane','shuffle'}
def encode(v,t):
    if t.k=='v':return b''.join(encode(x,t.scalar()) for x in v)
    if t.k in ('m','p'):
        n=4 if t.k=='m' else 1
        return sum((x&bitmask(n))<<(i*n) for i,x in enumerate(v)).to_bytes(t.storage//8,'little')
    if t.fp:return struct.pack('<'+{16:'e',32:'f',64:'d'}[t.w],v)
    return (int(v)&bitmask(t.w)).to_bytes(t.w//8,'little')
def decode(b,t):
    if t.k=='v':
        w=t.w//8;return [decode(b[i*w:(i+1)*w],t.scalar()) for i in range(t.n)]
    if t.k in ('m','p'):
        v=int.from_bytes(b,'little');w=4 if t.k=='m' else 1;return [(v>>(i*w))&bitmask(w) for i in range(t.n)]
    if t.fp:return struct.unpack('<'+{16:'e',32:'f',64:'d'}[t.w],b)[0]
    return int.from_bytes(b,'little')
def ref(k,values):
    d=dict(zip((a.name for a in k.args),values));types=k.types
    for i in k.code:
        t,o,a=i.t,i.op,i.args
        def v(j):return d[a[j]]
        def q(j):return types[a[j]]
        def index(j):return literal(a[j]) if literal(a[j]) is not None else int(v(j))
        def mask(j,test):return [bool(x&test) for x in v(j)]
        if o=='const':r=norm(float(a[0]) if t.fp else int(a[0],0),t)
        elif o=='copy':r=v(0)
        elif o=='splat':r=[v(0)]*t.n
        elif o=='broadcast':
            idx=index(1);r=[v(0)[idx] if 0<=idx<t.n else zero(t)]*t.n
        elif o in ('insert','place'):
            r=list(v(0)) if o=='insert' else [zero(t)]*t.n
            idx=index(2 if o=='insert' else 1)
            if 0<=idx<t.n:r[idx]=v(1 if o=='insert' else 0)
        elif o.startswith('extract'):
            idx=index(1);x=v(0)[idx] if 0<=idx<q(0).n else zero(q(0))
            r=norm(signed(x,q(0).w) if o=='extract.sx' else x,t)
        elif o in SHUFFLES:
            x=v(0)+(v(1) if o not in ('reverse','swap') else v(0));r=[x[j] if j>=0 else zero(t) for j in indices(o,t.n,a)]
        elif o in ('permute','permute2'):
            x=v(0)+(v(1) if o=='permute2' else []);r=[x[j] if j<len(x) else zero(t) for j in v(len(a)-1)]
        elif o in ('half.lo','half.hi'):
            x=encode(v(0),q(0));b=t.w//8;r=decode(x[:b] if o=='half.lo' else x[b:],t)
        elif o.startswith('half.'):
            x=encode(v(0),q(0));z=bytes(len(x))
            b=x+encode(v(1),q(1)) if o=='half.join' else x+z if o=='half.place.lo' else z+x
            r=decode(b,t)
        elif o.startswith('widen.'):
            x=v(0);src=q(0);n=t.n;r=[cast(y,src.scalar(),t.scalar()) for y in x[:n]] if o.endswith('lo') else [cast(y,src.scalar(),t.scalar()) for y in x[n:]]
        elif o.startswith('pack.'):
            r=[norm(clamp(num(x,q(0)),t) if o.endswith('sat') else x,t) for x in v(0)+v(1)]
        elif o in ('add','sub','mul','min','max','and','or','xor','sat.add','sat.sub','shl','shr','rol','ror','fma'):
            xs=v(0);ys=v(1) if q(1).k=='v' else [v(1)]*t.n
            zs=(v(2) if q(2).k=='v' else [v(2)]*t.n) if o=='fma' else [0]*t.n
            r=[]
            for x,y,z in zip(xs,ys,zs):
                nx,ny=num(x,t),num(y,t)
                if o in ('add','sat.add'):z=nx+ny
                elif o in ('sub','sat.sub'):z=nx-ny
                elif o=='mul':z=nx*ny
                elif o=='min':z=min(nx,ny)
                elif o=='max':z=max(nx,ny)
                elif o=='and':z=x&y
                elif o=='or':z=x|y
                elif o=='xor':z=x^y
                elif o=='shl':z=x<<y if y<t.w else 0
                elif o=='shr':z=nx>>min(y,t.w)
                elif o in ('rol','ror'):
                    k0=y%t.w
                    if o=='ror':k0=(-k0)%t.w
                    z=(x<<k0)|(x>>(t.w-k0))
                elif o=='fma':z=fp_fma(x,y,z,t.w)
                r.append(norm(clamp(z,t) if o.startswith('sat.') else z,t))
        elif o in ('neg','not','popcnt','clz','ctz','abs'):
            r=[]
            for x in v(0):
                z={'neg':lambda:-num(x,t),'not':lambda:~x,'popcnt':lambda:x.bit_count(),'clz':lambda:t.w-x.bit_length(),'ctz':lambda:(x&-x).bit_length()-1 if x else t.w,'abs':lambda:abs(num(x,t))}[o]()
                r.append(norm(z,t))
        elif o.startswith('cmp.'):
            r=[];rel=o[4:]
            for x,y in zip(v(0),v(1)):
                x,y=num(x,q(0)),num(y,q(0));un=q(0).fp and (math.isnan(x) or math.isnan(y))
                vals={'eq':x==y,'ne':x!=y,'lt':x<y,'le':x<=y,'gt':x>y,'ge':x>=y,'unord':un}
                r.append((int(vals['lt'])|int(vals['eq'])<<1|int(vals['gt'])<<2|int(un)<<3) if rel=='rel' else int(vals[rel]))
        elif o in ('mask.and','mask.or','mask.xor','mask.not'):
            lim=1 if t.k=='p' else 15
            if o=='mask.not':r=[(~x)&lim for x in v(0)]
            else:r=[(x&y if o=='mask.and' else x|y if o=='mask.or' else x^y) for x,y in zip(v(0),v(1))]
        elif o=='mask.test':r=[int(x) for x in mask(0,int(a[1],0))]
        elif o=='mask.to4':r=list(v(0))
        elif o=='select':
            hit=mask(0,int(a[3],0) if len(a)==4 else 1);r=[x if h else y for h,x,y in zip(hit,v(1),v(2))]
        elif o.startswith('mask.'):
            hit=mask(0,int(a[1],0) if len(a)==2 else 1);r=norm(sum(hit) if o=='mask.count' else (next((j for j,h in enumerate(hit) if h),len(hit)) if o=='mask.first' else int(all(hit) if o=='mask.all' else any(hit))),t)
        elif o.startswith('reduce.') or o=='dot':
            src=q(0);xs=v(0)
            if o=='reduce.popcnt':r=norm(sum(x.bit_count() for x in xs),t)
            else:
                xs=[cast(x,src.scalar(),t) for x in xs]
                if o=='dot':xs=[norm(num(x,t)*num(cast(y,src.scalar(),t),t),t) for x,y in zip(xs,v(1))]
                if o in ('reduce.min','reduce.max'):
                    r=(min if o.endswith('min') else max)(xs,key=lambda x:num(x,t))
                else:
                    r=xs[0]
                    for x in xs[1:]:
                        r=norm(r&x if o=='reduce.and' else r|x if o=='reduce.or' else num(r,t)+num(x,t),t)
        else:raise Error(o)
        d[i.name]=r
    return [d[n] for n in k.outs]

# Target-neutral LLVM lowering. Explicit predicates and nibble masks are
# decomposed at the ABI boundary, not forced into a specific target register.
def build(ks,recipe_target=None):
    from llvmlite import ir
    ks=list(ks);mod=ir.Module(name='vtest')
    I=lambda n:ir.IntType(n)
    def et(t):return {16:ir.HalfType,32:ir.FloatType,64:ir.DoubleType}[t.w]() if t.fp else I(t.w)
    def it(t):
        return ir.VectorType(et(t),t.n) if t.k=='v' else ir.VectorType(I(1 if t.k=='p' else 8),t.n) if t.k in ('p','m') else et(t)
    def storage(t):return I(t.storage) if t.k in ('p','m') else it(t)
    def c(typ,n):return ir.Constant(typ,n)
    def vc(typ,n):return c(typ,[c(typ.element,n)]*typ.count)
    def maskconst(idx):return c(ir.VectorType(I(32),len(idx)),[c(I(32),j) for j in idx])
    def sh(b,x,y,idx):return b.shuffle_vector(x,y,maskconst(idx))
    def spl(b,x,n):
        vt=ir.VectorType(x.type,n);out=b.insert_element(c(vt,None),x,c(I(32),0));return sh(b,out,out,[0]*n)
    def castint(b,x,y,sx=False):
        if x.type==y:return x
        xw=x.type.element.width if isinstance(x.type,ir.VectorType) else x.type.width
        yw=y.element.width if isinstance(y,ir.VectorType) else y.width
        if xw>yw:return b.trunc(x,y)
        return b.sext(x,y) if sx else b.zext(x,y)
    def castnum(b,x,src,dst):
        y=it(dst)
        if x.type==y:return x
        if src.fp:return b.fpext(x,y) if dst.w>src.w else b.fptrunc(x,y)
        return castint(b,x,y,src.sint)
    def unpack(b,x,t):
        if t.k=='p':return b.bitcast(castint(b,x,I(t.n)),it(t))
        if t.k=='m':
            n=t.n//2;u=b.bitcast(castint(b,x,I(t.n*4)),ir.VectorType(I(8),n));lo=b.and_(u,vc(u.type,15));hi=b.lshr(u,vc(u.type,4));return sh(b,lo,hi,[j for i in range(n) for j in (i,n+i)])
        return x
    def pack(b,x,t):
        if t.k=='p':return castint(b,b.bitcast(x,I(t.n)),storage(t))
        if t.k=='m':
            n=t.n;lo=sh(b,x,x,list(range(0,n,2)));hi=sh(b,x,x,list(range(1,n,2)));y=b.or_(b.and_(lo,vc(lo.type,15)),b.shl(hi,vc(hi.type,4)));return castint(b,b.bitcast(y,I(n*4)),storage(t))
        return x
    def align(t):return min(t.storage//8,32) if t.k=='v' else min(max(t.storage//8,1),16)
    def intr(b,name,typ,xs,extras=()):
        suffix=(f'v{typ.count}' if isinstance(typ,ir.VectorType) else '')
        el=typ.element if isinstance(typ,ir.VectorType) else typ
        suffix+=f'i{el.width}' if isinstance(el,ir.IntType) else {ir.HalfType:'f16',ir.FloatType:'f32',ir.DoubleType:'f64'}[type(el)]
        full='llvm.'+name+'.'+suffix
        f=mod.globals.get(full)
        if f is None:f=ir.Function(mod,ir.FunctionType(typ,[x.type for x in xs]+[v.type for v in extras]),name=full)
        return b.call(f,list(xs)+list(extras))
    def cmp(b,rel,x,y,t):
        if rel=='unord':
            return b.fcmp_unordered('uno',x,y) if t.fp else c(ir.VectorType(I(1),t.n),None)
        op={'eq':'==','ne':'!=','lt':'<','le':'<=','gt':'>','ge':'>='}[rel]
        if t.fp:return (b.fcmp_unordered if rel=='ne' else b.fcmp_ordered)(op,x,y)
        return (b.icmp_signed if t.sint else b.icmp_unsigned)(op,x,y)
    def pred(b,x,t,test):
        return x if t.k=='p' else b.icmp_unsigned('!=',b.and_(x,vc(x.type,test)),c(x.type,None))
    def minmax(b,x,y,t,ismin):
        h=(b.icmp_signed if t.sint else b.icmp_unsigned)('<' if ismin else '>',x,y);return b.select(h,x,y)
    def call_named(b,name,typ,params):
        fn=mod.globals.get(name)
        if fn is None:fn=ir.Function(mod,ir.FunctionType(typ,[v.type for v in params]),name=name)
        return b.call(fn,params)
    def perm_recipe(b,t,x,y,idx,two):
        # Explicit optional target recipes. These are separate from portable
        # codegen and preserve zero-on-out-of-range lookup semantics.
        if recipe_target=='neon' and t.w==8:
            h=t.n//16
            chunks=[sh(b,z,z,list(range(16*j,16*(j+1)))) for z in ([x,y] if two else [x]) for j in range(h)]
            ir16=ir.VectorType(I(8),16);name=f'llvm.aarch64.neon.tbl{len(chunks)}.v16i8'
            out=[call_named(b,name,ir16,chunks+[sh(b,idx,idx,list(range(j*16,(j+1)*16)))]) for j in range(h)]
            return out[0] if h==1 else sh(b,out[0],out[1],list(range(32)))
        if recipe_target in ('avx512','avx512vbmi') and (t.w in (16,32,64) or (t.w==8 and recipe_target=='avx512vbmi')):
            vt=ir.VectorType(I(t.w),t.n);a=b.bitcast(x,vt) if x.type!=vt else x;z=b.bitcast(y,vt) if y.type!=vt else y
            name=f'llvm.x86.avx512.vpermi2var.{ {8:"qi",16:"hi",32:"d",64:"q"}[t.w] }.{t.V}'
            r=call_named(b,name,vt,[a,idx,z]);ok=b.icmp_unsigned('<',idx,vc(vt,t.n*(2 if two else 1)));r=b.select(ok,r,c(vt,None))
            return b.bitcast(r,x.type) if x.type!=vt else r
        return None
    for k in ks:
        outs=[k.types[n] for n in k.outs]
        fn=ir.Function(mod,ir.FunctionType(ir.VoidType(),[ir.PointerType()]*len(outs)+[storage(a.t) if a.passing=='reg' else ir.PointerType() for a in k.args]),name=k.name)
        b=ir.IRBuilder(fn.append_basic_block('entry'));d={}
        for j,a in enumerate(k.args):
            x=fn.args[len(outs)+j];x.name=a.name if a.passing=='mem' else a.name+'_reg'
            if a.passing=='mem':x=b.load(x,typ=storage(a.t),align=align(a.t))
            d[a.name]=unpack(b,x,a.t)
        for i in k.code:
            t,o,a=i.t,i.op,i.args;dst=it(t)
            def v(j):return d[a[j]]
            def q(j):return k.types[a[j]]
            def idx(j):
                n=literal(a[j])
                return c(I(64),n) if n is not None else castint(b,v(j),I(64))
            def ix(x,n):
                hit=b.icmp_unsigned('<',x,c(x.type,n));return b.select(hit,x,c(x.type,0)),hit
            def elem(x,j,n):
                safe,hit=ix(j,n);y=b.extract_element(x,safe);return b.select(hit,y,c(y.type,None))
            def bcast(j):return v(j) if q(j).k=='v' else spl(b,v(j),t.n)
            if o=='const':r=c(dst,float(a[0]) if t.fp else int(a[0],0)&bitmask(t.w))
            elif o=='copy':r=v(0)
            elif o=='splat':r=spl(b,v(0),t.n)
            elif o=='broadcast':r=spl(b,elem(v(0),idx(1),t.n),t.n)
            elif o in ('insert','place'):
                base=v(0) if o=='insert' else c(dst,None);val=v(1 if o=='insert' else 0);z,ok=ix(idx(2 if o=='insert' else 1),t.n);r=b.select(ok,b.insert_element(base,val,z),base)
            elif o.startswith('extract'):
                y=elem(v(0),idx(1),q(0).n);r=y if t.fp else castint(b,y,dst,o=='extract.sx')
            elif o in SHUFFLES:
                ii=indices(o,t.n,a);x=v(0);y=x if o in ('reverse','swap') else v(1);r=sh(b,x,y,[max(j,0) for j in ii])
                if -1 in ii:r=b.select(c(ir.VectorType(I(1),t.n),[c(I(1),j>=0) for j in ii]),r,c(dst,None))
            elif o in ('permute','permute2'):
                ivals=v(len(a)-1);two=o=='permute2';r=perm_recipe(b,t,v(0),v(1) if two else v(0),ivals,two)
                if r is None:
                    r=c(dst,None)
                    for j in range(t.n):
                        z=castint(b,b.extract_element(ivals,c(I(32),j)),I(64))
                        val=elem(v(0),z,t.n)
                        if two:
                            other=b.sub(z,c(I(64),t.n));val=b.select(b.icmp_unsigned('>=',z,c(I(64),t.n)),elem(v(1),other,t.n),val)
                        r=b.insert_element(r,val,c(I(32),j))
            elif o in ('half.lo','half.hi'):
                x=b.bitcast(v(0),I(t.V));x=b.lshr(x,c(x.type,t.V//2)) if o.endswith('hi') else x;r=b.trunc(x,dst)
            elif o.startswith('half.'):
                x=b.zext(v(0),I(t.V));other=b.zext(v(1),I(t.V)) if o=='half.join' else c(I(t.V),0)
                if o=='half.place.hi':x,other=other,x
                r=b.bitcast(b.or_(x,b.shl(other,c(I(t.V),t.V//2))),dst)
            elif o.startswith('widen.'):
                x=v(0);half=0 if o.endswith('lo') else t.n;y=sh(b,x,x,list(range(half,half+t.n)))
                r=b.fpext(y,dst) if t.fp else castint(b,y,dst,q(0).sint)
            elif o.startswith('pack.'):
                x=q(0);out=[]
                for j in range(2):
                    z=v(j)
                    if o=='pack.sat':
                        lo=-(1<<(t.w-1)) if t.sint else 0;hi=(1<<(t.w-int(t.sint)))-1
                        # Source numerical domain matters. Avoid comparing a negative lower bound as unsigned.
                        src_lo=-(1<<(x.w-1)) if x.sint else 0;src_hi=(1<<(x.w-int(x.sint)))-1
                        if lo>src_lo:z=minmax(b,z,vc(z.type,lo),x,False)
                        if hi<src_hi:z=minmax(b,z,vc(z.type,hi),x,True)
                    dt=ir.VectorType(et(t),x.n);out.append(b.fptrunc(z,dt) if t.fp else b.trunc(z,dt))
                r=sh(b,out[0],out[1],list(range(t.n)))
            elif o in ('add','sub','mul','min','max','and','or','xor','sat.add','sat.sub','shl','shr','rol','ror','fma'):
                x,y=v(0),bcast(1)
                if o=='fma':r=intr(b,'fma',dst,[x,y,bcast(2)])
                elif o.startswith('sat.'):r=intr(b,('s' if t.sint else 'u')+o[4:]+'.sat',dst,[x,y])
                elif o in ('min','max'):r=minmax(b,x,y,t,o=='min')
                elif o in ('rol','ror'):r=intr(b,'fshl' if o=='rol' else 'fshr',dst,[x,x,y])
                elif o in ('shl','shr'):
                    safe=b.and_(y,vc(dst,t.w-1));ok=b.icmp_unsigned('<',y,vc(dst,t.w))
                    f=b.shl if o=='shl' else b.ashr if t.sint else b.lshr
                    fill=b.ashr(x,vc(dst,t.w-1)) if o=='shr' and t.sint else c(dst,None)
                    r=b.select(ok,f(x,safe),fill)
                else:
                    f={'add':b.fadd if t.fp else b.add,'sub':b.fsub if t.fp else b.sub,'mul':b.fmul if t.fp else b.mul,'and':b.and_,'or':b.or_,'xor':b.xor}[o];r=f(x,y)
            elif o in ('neg','not','popcnt','clz','ctz','abs'):
                x=v(0)
                if o=='neg':r=b.fneg(x) if t.fp else b.neg(x)
                elif o=='not':r=b.not_(x)
                elif o=='popcnt':r=intr(b,'ctpop',dst,[x])
                elif o in ('clz','ctz'):r=intr(b,'ctlz' if o=='clz' else 'cttz',dst,[x],[c(I(1),0)])
                elif t.fp:r=intr(b,'fabs',dst,[x])
                else:r=b.select(b.icmp_signed('<',x,c(dst,None)),b.neg(x),x) if t.sint else x
            elif o.startswith('cmp.'):
                rel=o[4:];x,y=v(0),v(1);src=q(0)
                if rel=='rel':
                    r=c(dst,None)
                    for j,rel0 in enumerate(('lt','eq','gt','unord')):
                        z=b.zext(cmp(b,rel0,x,y,src),dst);r=b.or_(r,b.shl(z,vc(dst,j)))
                else:
                    r=cmp(b,rel,x,y,src)
                    if t.k=='m':r=b.zext(r,dst)
            elif o in ('mask.and','mask.or','mask.xor','mask.not'):
                if o=='mask.not':r=b.xor(v(0),vc(dst,1 if t.k=='p' else 15))
                else:r={'mask.and':b.and_,'mask.or':b.or_,'mask.xor':b.xor}[o](v(0),v(1))
            elif o=='mask.test':r=pred(b,v(0),q(0),int(a[1],0))
            elif o=='mask.to4':r=b.zext(v(0),dst)
            elif o=='select':r=b.select(pred(b,v(0),q(0),int(a[3],0) if len(a)==4 else 1),v(1),v(2))
            elif o.startswith('mask.'):
                y=pred(b,v(0),q(0),int(a[1],0) if len(a)==2 else 1);x=b.bitcast(y,I(q(0).n))
                if o=='mask.count':r=castint(b,intr(b,'ctpop',x.type,[x]),dst)
                elif o=='mask.first':r=castint(b,intr(b,'cttz',x.type,[x],[c(I(1),0)]),dst)
                else:r=b.zext(b.icmp_unsigned('==' if o=='mask.all' else '!=',x,c(x.type,bitmask(q(0).n) if o=='mask.all' else 0)),dst)
            elif o.startswith('reduce.') or o=='dot':
                src=q(0);xs=[]
                for j in range(src.n):
                    x=b.extract_element(v(0),c(I(32),j))
                    if o=='reduce.popcnt':x=castint(b,intr(b,'ctpop',x.type,[x]),dst)
                    else:x=castnum(b,x,src.scalar(),t)
                    if o=='dot':
                        y=castnum(b,b.extract_element(v(1),c(I(32),j)),src.scalar(),t);x=b.fmul(x,y) if t.fp else b.mul(x,y)
                    xs.append(x)
                r=xs[0]
                for x in xs[1:]:
                    if o in ('reduce.min','reduce.max'):r=minmax(b,r,x,t,o.endswith('min'))
                    elif o=='reduce.and':r=b.and_(r,x)
                    elif o=='reduce.or':r=b.or_(r,x)
                    else:r=b.fadd(r,x) if t.fp else b.add(r,x)
            else:raise Error(o)
            need(r.type==dst,f'lowering {k.name}:{i.line} produced {r.type}, expected {dst}')
            d[i.name]=r
        for j,n in enumerate(k.outs):
            fn.args[j].name='out_'+str(j);t=k.types[n];b.store(pack(b,d[n],t),fn.args[j],align=align(t))
        b.ret_void()
    return str(mod)

def binding():
    import llvmlite.binding as l
    l.initialize_all_targets();l.initialize_all_asmprinters()
    return l

def machine(l,target,V):
    info={
        'sse41':('x86_64-unknown-linux-gnu','penryn','+sse4.1',''),
        'avx2':('x86_64-unknown-linux-gnu','haswell','',''),
        'avx512':('x86_64-unknown-linux-gnu','skylake-avx512','',''),
        'avx512vbmi':('x86_64-unknown-linux-gnu','icelake-client','',''),
        'neon':('aarch64-unknown-linux-gnu','generic','+neon',''),
        'vsx':('powerpc64le-unknown-linux-gnu','pwr8','+altivec,+vsx',''),
        'rvv':('riscv64-unknown-linux-gnu','generic-rv64',f'+m,+a,+f,+d,+c,+v,+zvl{V}b','lp64d'),
    }
    if target=='host':triple=l.get_default_triple();cpu=l.get_host_cpu_name();features=l.get_host_cpu_features().flatten();abi=''
    else:need(target in info,f'unknown target {target}');triple,cpu,features,abi=info[target]
    tm=l.Target.from_triple(triple).create_target_machine(cpu=cpu,features=features,opt=3,abiname=abi,reloc='pic',codemodel='small')
    return triple,tm

def optimized(l,ks,target,recipes=False):
    V=ks[0].V;triple,tm=machine(l,target,V);recipe=target if recipes else None
    if recipe=='host':
        f=l.get_host_cpu_features()
        recipe='avx512vbmi' if f.get('avx512vbmi',False) and f.get('avx512vl',False) else 'avx512' if f.get('avx512f',False) and f.get('avx512bw',False) and f.get('avx512vl',False) else None
    m=l.parse_assembly(build(ks,recipe));m.triple=triple;m.data_layout=str(tm.target_data);m.verify()
    tuning=l.create_pipeline_tuning_options(speed_level=3);pb=l.create_pass_builder(tm,tuning);pm=pb.getModulePassManager();pm.run(m,pb);m.verify()
    return m,tm

def gen(rng,t,case):
    def lane():
        if t.fp:return fp(rng.randint(-128,128)/8,t.w)
        w=t.w
        if case%4==0:return rng.choice([0,1,bitmask(w),1<<(w-1),(1<<(w-1))-1])
        return rng.getrandbits(w)
    if t.k=='v':return [lane() for _ in range(t.n)]
    if t.k in ('p','m'):return [rng.randrange(2 if t.k=='p' else 16) for _ in range(t.n)]
    return lane()

def gen_args(rng,k,case):
    roles={}
    for i in k.code:
        a,o=i.args,i.op
        if o in ('permute','permute2'):roles[a[-1]]=('indices',i.t.n*(2 if o=='permute2' else 1))
        if o in ('broadcast','extract','extract.sx','extract.zx','insert','place'):
            pos=2 if o=='insert' else 1
            if a[pos] in k.types:
                n=k.types[a[0]].n if o.startswith('extract') else i.t.n
                roles[a[pos]]=('index',n)
        if o in ('shl','shr','rol','ror'):roles.setdefault(a[1],('shift',i.t.w))
    values=[]
    for a in k.args:
        if a.name in roles:
            role,limit=roles[a.name]
            def pick():
                return rng.choice([0,1,limit-1,limit,limit+1,bitmask(a.t.w),rng.randrange(limit+2)]) if case%3==0 else rng.randrange(limit+1)
            values.append([pick()&bitmask(a.t.w) for _ in range(a.t.n)] if a.t.k=='v' else pick()&bitmask(a.t.w))
        elif 'cmp_nan' in k.name and a.t.fp:
            values.append([rng.choice([float('nan'),-math.inf,math.inf,-0.0,0.0,1.5,-1.5]) for _ in range(a.t.n)])
        else:values.append(gen(rng,a.t,case))
    return values

def aligned(data):
    buf=ctypes.create_string_buffer(len(data)+32);addr=(ctypes.addressof(buf)+31)&~31
    ctypes.memmove(addr,data,len(data));return buf,addr
def ctype(t):
    if t.fp:return ctypes.c_float if t.w==32 else ctypes.c_double
    return {8:ctypes.c_uint8,16:ctypes.c_uint16,32:ctypes.c_uint32,64:ctypes.c_uint64}[t.storage]
def abi(k):
    return ctypes.CFUNCTYPE(None,*([ctypes.c_void_p]*len(k.outs)+[ctype(a.t) if a.passing=='reg' else ctypes.c_void_p for a in k.args]))
def jit_call(k,fn,values):
    keep=[];args=[];out=[]
    for n in k.outs:
        t=k.types[n];b,p=aligned(bytes(t.storage//8));keep.append(b);out.append((t,p));args.append(p)
    for a,v in zip(k.args,values):
        binary=encode(v,a.t)
        if a.passing=='reg':args.append(v if a.t.fp else int.from_bytes(binary,'little'))
        else:
            b,p=aligned(binary);keep.append(b);args.append(p)
    fn(*args)
    return [ctypes.string_at(p,t.storage//8) for t,p in out]
def verify(prog,cases,seed,recipes=False):
    l=binding();rng=random.Random(seed);total=0;engines=[]
    for V in (128,256):
        ks=[k for k in prog.kernels.values() if k.V==V]
        if not ks:continue
        m,tm=optimized(l,ks,'host',recipes);engine=l.create_mcjit_compiler(m,tm);engine.finalize_object();engines.append(engine)
        for k in ks:
            addr=engine.get_function_address(k.name);need(addr!=0,'JIT symbol missing');fn=abi(k)(addr)
            for j in range(cases):
                values=gen_args(rng,k,j)
                expected=[encode(v,k.types[n]) for v,n in zip(ref(k,values),k.outs)]
                actual=jit_call(k,fn,values)
                if expected!=actual:raise Error(f'{k.name} case {j}: input={values} expected={[x.hex() for x in expected]} actual={[x.hex() for x in actual]}')
                total+=1
    equivalences=0
    for a,b in prog.equiv:
        x,y=prog.kernels[a],prog.kernels[b]
        for j in range(cases):
            values=gen_args(rng,x,j)
            r1=[encode(v,x.types[n]) for v,n in zip(ref(x,values),x.outs)];r2=[encode(v,y.types[n]) for v,n in zip(ref(y,values),y.outs)]
            need(r1==r2,f'equivalence mismatch {a} vs {b}, inputs={values}');equivalences+=1
    print(f'{total} native JIT/reference cases and {equivalences} reference equivalence cases passed; seed={seed}')
    return total,equivalences

def compile_all(prog,path,targets,recipes=False):
    import subprocess
    l=binding();path.mkdir(parents=True,exist_ok=True);rows=[]
    for V in (128,256):
        ks=[k for k in prog.kernels.values() if k.V==V]
        if not ks:continue
        (path/f'v{V}.ll').write_text(build(ks))
        for target in targets:
            m,tm=optimized(l,ks,target,recipes);base=path/f'v{V}-{target}'
            base.with_suffix('.opt.ll').write_text(str(m))
            asm=tm.emit_assembly(m);base.with_suffix('.s').write_text(asm);obj=base.with_suffix('.o');obj.write_bytes(tm.emit_object(m))
            names={k.name:k for k in ks};counts=collections.Counter();cfg=collections.Counter();current=None
            for line in asm.splitlines():
                # Ignore assembly labels/directives; count actual emitted instructions except returns.
                if re.match(r'^\w+:',line):current=line.split(':')[0];current=current if current in names else None
                if line.startswith('.Lfunc_end'):current=None
                if current is None:continue
                line=line.split('//',1)[0] if target=='neon' else line.split('#',1)[0]
                mm=re.match(r'^\s+([a-z][a-z0-9_.]*)\s*(.*?)\s*$',line)
                if mm and mm[1] not in ('ret','retq','blr'):
                    counts[current]+=1
                    if mm[1] in ('vsetivli','vsetvli','vsetvl'):cfg[current]+=1
            symbols={}
            try:
                result=subprocess.run(['readelf','-sW',str(obj)],capture_output=True,text=True,check=True)
                for line in result.stdout.splitlines():
                    parts=line.split()
                    if len(parts)>=8 and parts[3]=='FUNC' and parts[-1] in names:symbols[parts[-1]]=int(parts[2])
            except (FileNotFoundError,subprocess.CalledProcessError):pass
            for k in ks:rows.append({'profile':V,'target':target,'lowering':'recipes' if recipes else 'portable','kernel':k.name,'dsl_ops':len(k.code),'instructions_ex_return':counts[k.name],'rvv_config':cfg[k.name],'symbol_bytes_including_return':symbols.get(k.name,'')})
    with (path/'counts.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(f'compiled {len(prog.kernels)} kernels to {len(targets)} targets; {len(rows)} records in {path}/counts.csv')
    return rows

def show(v,t):
    if t.k=='v':return [num(x,t) for x in v]
    if t.k in ('m','p'):return list(v)
    return num(v,t)

def main():
    ap=argparse.ArgumentParser(description=__doc__);sp=ap.add_subparsers(dest='cmd',required=True)
    c=sp.add_parser('check');c.add_argument('source',type=pathlib.Path);c.add_argument('--cases',type=int,default=64);c.add_argument('--seed',type=int,default=20261224);c.add_argument('--recipes',action='store_true')
    c=sp.add_parser('compile');c.add_argument('source',type=pathlib.Path);c.add_argument('--out',type=pathlib.Path,default=pathlib.Path('results'));c.add_argument('--targets',default='sse41,avx2,neon,rvv');c.add_argument('--recipes',action='store_true')
    c=sp.add_parser('run');c.add_argument('source',type=pathlib.Path);c.add_argument('kernel');c.add_argument('inputs',help='JSON object with input names')
    a=ap.parse_args()
    try:
        p=parse(a.source)
        if a.cmd=='check':need(a.cases>0,'positive case count required');verify(p,a.cases,a.seed,a.recipes)
        elif a.cmd=='compile':compile_all(p,a.out,a.targets.split(','),a.recipes)
        else:
            k=p.kernels[a.kernel];inp=json.loads(a.inputs);values=[]
            for x in k.args:
                y=inp[x.name];t=x.t
                if t.k!='s':need(isinstance(y,list) and len(y)==t.n,f'{x.name}: expected {t.n} lanes')
                v=[norm(z,t.scalar()) for z in y] if t.k=='v' else [(int(z)&(15 if t.k=='m' else 1)) for z in y] if t.k in ('m','p') else norm(y,t)
                values.append(v)
            print(json.dumps({n:show(y,k.types[n]) for n,y in zip(k.outs,ref(k,values))},indent=2))
    except (Error,KeyError,ValueError) as e:ap.exit(2,f'error: {e}\n')
if __name__=='__main__':main()
