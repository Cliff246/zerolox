"""Representative, value-semantic V128 -> LLVM -> target ISA lowering.
Register-value ABI; counts static, not dynamic execution or uops. Undefined
formats, strict exceptions/faults, and unresolved policies explicitly excluded.
"""
from llvmlite import ir
import vtest, csv, re, collections, pathlib, json, sys
P=pathlib.Path(__file__).resolve().parent
table=P/'v-formats.csv'
if not table.exists():table=P.parent/'v-formats.csv'
R=list(csv.DictReader(table.open()))[:291]  # freeze original comparison inventory; new forms have separate tests
I=ir.IntType; F32=ir.FloatType()
def V(w,n=None,fp=False):return ir.VectorType(F32 if fp else I(w),n or 128//w)
def c(t,x):return ir.Constant(t,x)
def vc(t,x):return c(t,[c(t.element,x)]*t.count)
def zero(t):return c(t,None)
def width(t):return 32 if isinstance(t.element,ir.FloatType) else t.element.width
def shuffle(b,x,y,ix):return b.shuffle_vector(x,y,c(V(32,len(ix)),ix))
def call(b,name,t,args):
 m=b.function.module
 if name not in m.globals:ir.Function(m,ir.FunctionType(t,[x.type for x in args]),name=name)
 return b.call(m.globals[name],args)
def intr(b,name,x,extra=()):
 t=x.type;sz='f32' if isinstance(t.element,ir.FloatType) else 'i'+str(t.element.width)
 return call(b,'llvm.'+name+'.v'+str(t.count)+sz,t,[x,*extra])
def pack(b,p,rich=False):
 n=p.type.count
 if rich:
    k=b.zext(p,V(4,n));return b.zext(b.bitcast(k,I(4*n)),I(64))
 return b.zext(b.bitcast(p,I(n)),I(32))
def unpack(b,m,n,rich=False):
 if rich:
    x=b.bitcast(b.trunc(m,I(4*n)),V(4,n));return b.icmp_unsigned('!=',b.and_(x,vc(x.type,3)),zero(x.type))
 return b.bitcast(b.trunc(m,I(n)),V(1,n))
def relation(b,x,y,fp,rich=False):
 cmp=b.fcmp_ordered if fp else b.icmp_signed
 lt=cmp('<',x,y);eq=cmp('==',x,y);gt=cmp('>',x,y)
 if not rich:return lt
 v=V(4,x.type.count)
 f=b.or_(b.or_(b.zext(lt,v),b.shl(b.zext(eq,v),vc(v,1))),b.shl(b.zext(gt,v),vc(v,2)))
 if fp:f=b.or_(f,b.shl(b.zext(b.fcmp_unordered('uno',x,y),v),vc(v,3)))
 return b.zext(b.bitcast(f,I(4*x.type.count)),I(64))
def clamp(b,x,dst,signed=True):
 t=x.type;w=dst.element.width;lo=-(1<<(w-1)) if signed else 0;hi=(1<<(w-(1 if signed else 0)))-1
 f=b.icmp_signed;z=b.select(f('<',x,vc(t,lo)),vc(t,lo),x);z=b.select(f('>',z,vc(t,hi)),vc(t,hi),z);return b.trunc(z,dst)
def rnd_q15(b,p,t):
 # exact signed intermediate; floor quotient with nonnegative remainder, nearest-even
 q=b.ashr(p,vc(p.type,15));r=b.and_(p,vc(p.type,32767));half=vc(p.type,16384)
 inc=b.or_(b.icmp_unsigned('>',r,half),b.and_(b.icmp_unsigned('==',r,half),b.icmp_unsigned('!=',b.and_(q,vc(p.type,1)),zero(p.type))))
 return clamp(b,b.add(q,b.zext(inc,p.type)),t)
def alu(b,op,args):
 x=args[0];t=x.type;z=zero(t);w=width(t);f=isinstance(t.element,ir.FloatType)
 y=args[1] if len(args)>1 else None
 if op in ('ADDV','SUBV','MULV','ANDV','ORV','XORV','ANDNV','ORNV','XNORV','DIVV','REMV'):
    if op=='ANDNV':return b.and_(x,b.not_(y))
    if op=='ORNV':return b.or_(x,b.not_(y))
    if op=='XNORV':return b.not_(b.xor(x,y))
    return {'ADDV':b.add,'SUBV':b.sub,'MULV':b.mul,'ANDV':b.and_,'ORV':b.or_,'XORV':b.xor,'DIVV':b.sdiv,'REMV':b.srem}[op](x,y)
 if op=='MULHIV':
    dw=V(w*2,t.count);return b.trunc(b.ashr(b.mul(b.sext(x,dw),b.sext(y,dw)),vc(dw,w)),t)
 if op in ('MINV','MAXV'):return b.select(b.icmp_signed('<' if op=='MINV' else '>',x,y),x,y)
 if op in ('NEGV','NOTV'):return b.neg(x) if op=='NEGV' else b.not_(x)
 if op=='ABSV':return b.select(b.icmp_signed('<',x,z),b.neg(x),x)
 if op=='ABDIFFV':return b.sub(b.select(b.icmp_unsigned('>',x,y),x,y),b.select(b.icmp_unsigned('<',x,y),x,y))
 if op=='AVGV':return b.add(b.and_(x,y),b.lshr(b.xor(x,y),vc(t,1)))
 if op=='MACV':return b.add(b.mul(x,y),args[2])
 if op in ('FADDV','FSUBV','FMULV','FDIVV','FREMV','FMODV'):
    if op=='FMODV':return b.frem(x,y)  # fmod semantics; FREMV IEEE remainder separate and excluded in main
    return {'FADDV':b.fadd,'FSUBV':b.fsub,'FMULV':b.fmul,'FDIVV':b.fdiv,'FREMV':b.frem}[op](x,y)
 if op in ('FMINV','FMAXV'):return intr(b,'minnum' if op=='FMINV' else 'maxnum',x,[y])
 if op=='FMAV':return intr(b,'fma',x,[y,args[2]])
 if op=='FNEGV':return b.fneg(x)
 if op=='FABSV':return intr(b,'fabs',x)
 if op=='FROUNDV':return intr(b,'roundeven',x)
 if op=='FSQRTV':return intr(b,'sqrt',x)
 if op=='FRECIPV':return b.fdiv(vc(t,1.0),x)
 if op=='FRSQRTV':return b.fdiv(vc(t,1.0),intr(b,'sqrt',x))
 if op in ('QMULV','QMUL15V','QMACV'):
    dt=V(32,t.count);p=b.mul(b.sext(x,dt),b.sext(y,dt))
    if op=='QMACV':p=b.add(p,b.shl(b.sext(args[2],dt),vc(dt,15)))
    return rnd_q15(b,p,t)
 if op=='QDIVV':
    dt=V(32,t.count);a=b.shl(b.sext(x,dt),vc(dt,15));q=b.sext(y,dt);q0=b.sdiv(a,q);r=b.srem(a,q);zr=zero(dt)
    neg=b.icmp_signed('<',b.xor(a,q),zr)
    ar=b.select(b.icmp_signed('<',r,zr),b.neg(r),r);aq=b.select(b.icmp_signed('<',q,zr),b.neg(q),q)
    twice=b.shl(ar,vc(dt,1));inc=b.or_(b.icmp_unsigned('>',twice,aq),b.and_(b.icmp_unsigned('==',twice,aq),b.icmp_unsigned('!=',b.and_(q0,vc(dt,1)),zr)))
    delta=b.select(neg,vc(dt,-1),vc(dt,1));return clamp(b,b.add(q0,b.select(inc,delta,zr)),t)
 if op in ('POPCNTV','CLZV','CTZV','REVBITV','REVBYTEV'):
    names={'POPCNTV':'ctpop','CLZV':'ctlz','CTZV':'cttz','REVBITV':'bitreverse','REVBYTEV':'bswap'}
    return intr(b,names[op],x,[c(I(1),0)] if op in ('CLZV','CTZV') else [])
 if op=='CLSV':
    z=b.xor(x,b.ashr(x,vc(t,w-1)));return b.sub(intr(b,'ctlz',z,[c(I(1),0)]),vc(t,1))
 raise KeyError(op)
def fn(m,name,ret,types,build):
 f=ir.Function(m,ir.FunctionType(ret,types),name=name);b=ir.IRBuilder(f.append_basic_block('entry'))
 r=build(b,list(f.args));b.ret(r)
def tuple_res(b,x,m):
 st=ir.LiteralStructType([x.type,m.type]);v=b.insert_value(zero(st),x,0);return b.insert_value(v,m,1)
def reduce_sum(b,x,op='add'):
 t=x.type;z=b.extract_element(x,c(I(32),0))
 for i in range(1,t.count):z=getattr(b,op)(z,b.extract_element(x,c(I(32),i)))
 return z
def bounds_safe(b,x,idx):
 n=x.type.count;it=idx.type;hit=b.icmp_unsigned('<',idx,c(it,n));i=b.select(hit,idx,c(it,0));return b.select(hit,b.extract_element(x,i),zero(x.type.element))
def mkprobe(m,r):
 name=r['operation'];family=r['family'];label='v_'+re.sub(r'[^a-z0-9]+','_',name.lower())
 base=name.split('.')[0];fp=base.startswith('F') and base not in ('FSHV','FIRSTMASKV');q=base.startswith('Q');t=V(16 if q else 32,fp=fp)
 tag='ordinary values; representative width; FP default rounding, finite/special value behavior not exhaustive'
 args=None;ret=None;build=None
 arity=1 if base in ('NEGV','ABSV','FNEGV','FABSV','FSQRTV','FRECIPV','FRSQRTV','FROUNDV','NOTV','POPCNTV','CLZV','CTZV','CLSV','REVBITV','REVBYTEV','MOVV','FMOVV','QMOVV') else 3 if base in ('FMAV','MACV','QMACV','LOG3V') else 2
 if family in ('integer','float','fixed','bitwise','bitcount','multiply'):
    if base in ('ADCV','SBBV','FREMV','FMALV','FMAHV','FDOTV','DOTV','QRESCALEV','QPACKV'):return 'unfinalized or profile-specific semantics; see workload/new comparisons'
    if base in ('MULLV','MULHV','MACLV','MACHV'):
        src=V(16);dst=V(32);args=[src,src]+([dst] if base.startswith('MAC') else []);ret=dst
        def build(b,a):
            off=0 if base.endswith('LV') else 4;xx=b.sext(shuffle(b,a[0],a[0],list(range(off,off+4))),dst);yy=b.sext(shuffle(b,a[1],a[1],list(range(off,off+4))),dst);z=b.mul(xx,yy);return b.add(z,a[2]) if len(a)==3 else z
    elif base=='LOG3V':
        args=[t]*3;ret=t;build=lambda b,a:b.or_(b.and_(a[0],a[1]),b.and_(b.or_(a[0],a[1]),a[2]));tag='representative majority truth table'
    else:args=[t]*arity;ret=t;build=lambda b,a:alu(b,base,a)
 elif family in ('guard-p','guard-c','post','response'):
    if base in ('BITV', 'QMUL15V') or base in ('MOVV','FMOVV','QMOVV') and family=='response':return 'special opcode/variant does not have scalar uniform reference in probe'
    # Ordinary FMA and integer arithmetic candidate; Q default Q1.15.
    scalar_m=I(32 if family=='guard-p' else 64);rich=family=='guard-c'
    if family.startswith('guard'):
        args=[t]*arity+[scalar_m,t];ret=t
        gcr=name.endswith('.GCR');ret=ir.LiteralStructType([t,I(64)]) if gcr else t
        def build(b,a):
            mask=unpack(b,a[arity],t.count,rich);safe=[]
            for j,x in enumerate(a[:arity]):
                # Inactive operands evaluated with harmless finite values; strict FP
                # status not promised by LLVM ordinary operations.
                s=vc(t,1.0 if fp else 1) if base in ('DIVV','REMV','FDIVV','QDIVV') and j==1 or base in ('FRECIPV','FRSQRTV') else zero(t)
                safe.append(b.select(mask,x,s))
            v=alu(b,base,safe);out=b.select(mask,v,a[-1])
            if gcr:
                zz=zero(t);cmp=b.fcmp_ordered if fp else b.icmp_signed
                flags=V(4,t.count);lo=b.zext(cmp('<',v,zz),flags);eq=b.shl(b.zext(cmp('==',v,zz),flags),vc(flags,1));hi=b.shl(b.zext(cmp('>',v,zz),flags),vc(flags,2));bits=b.or_(lo,b.or_(eq,hi))
                if fp:bits=b.or_(bits,b.shl(b.zext(b.fcmp_unordered('uno',v,zz),flags),vc(flags,3)))
                bits=b.select(mask,bits,zero(flags));w=b.zext(b.bitcast(bits,I(t.count*4)),I(64));return tuple_res(b,out,w)
            return out
        tag='lane mask, explicit merge, value lowering with safe inactive operands; GC optional W output disabled; GCR returns relation group; FP sticky flags NOT tested'
    elif family=='post':
        bound=name.endswith('.POSTCMP');args=[t]*arity+[t]+([t] if bound else []);ret=t
        def build(b,a):
            v=a[0] if base in ('MOVV','FMOVV','QMOVV') else alu(b,base,a[:arity])
            h=(b.fcmp_ordered if fp else b.icmp_signed)('<',v,a[-1] if bound else zero(t))
            return b.select(h,a[arity],v)
        tag='replace-on-less: original candidate negative or below bound; only value semantics, no general fresh status/FP traps'
    else:
        args=[t]*arity;ret=ir.LiteralStructType([t,I(64)])
        def build(b,a):
            x=alu(b,base,a);return tuple_res(b,x,relation(b,x,zero(t),fp,True))
        tag='V result plus W group-1 relation to zero; no general exception-status export'
 elif family=='compare':
    fp=base.startswith('F');q=base.startswith('Q');t=V(16 if q else 32,fp=fp)
    rich=name.endswith('.W');ret=I(64 if rich else 32);three='3V' in base;four='4V' in base or 'CHAIN' in base;combine='CMPC' in base
    args=[t]*(4 if four else 3 if three else 2)+([ret] if combine else [])
    def build(b,a):
        c0=(b.fcmp_ordered if fp else b.icmp_signed)('<',a[0],a[1])
        if three:c0=b.and_(c0,(b.fcmp_ordered if fp else b.icmp_signed)('<=',a[0],a[2]))
        if four:
            comp=b.fcmp_ordered if fp else b.icmp_signed
            c0=b.and_(c0,comp('<=',a[2],a[3]))
            if 'CHAIN' in base:c0=b.and_(c0,comp('<',a[1],a[2]))
        if combine:c0=b.and_(c0,unpack(b,a[-1],t.count,rich))
        if rich and not (three or four or combine):return relation(b,a[0],a[1],fp,True)
        return pack(b,c0,rich)
    tag='rich W full relation nibble for simple compare; compounded W uses Boolean P0'
 elif family=='shift':
    w=16;t=V(w);args=[t]+([] if 'IV' in base else [t]);ret=t
    if base in ('FSHV','RSHRV','RSHRIV'):return 'rounding/funnel variants pending dedicated translation'
    def build(b,a):
        x=a[0];y=vc(t,7) if len(a)==1 else a[1]
        if base.startswith(('ROL','ROR')):
            return intr(b,'fshl' if base.startswith('ROL') else 'fshr',x,[x,y])
        hit=b.icmp_unsigned('>=',y,vc(t,w));sh=b.and_(y,vc(t,w-1))
        z=b.shl(x,sh) if base.startswith('SHL') else b.ashr(x,sh) if base.startswith('SAR') else b.lshr(x,sh)
        return b.select(hit,b.ashr(x,vc(t,w-1)) if base.startswith('SAR') else zero(t),z)
 elif family=='route':
    t=V(8);n=t.count;ret=t;args=[t,t]
    maps={'ZIPLV':[j for i in range(n//2) for j in (i,n+i)],'ZIPHV':[j for i in range(n//2,n) for j in (i,n+i)],
          'UZPEV':list(range(0,n,2))+list(range(n,2*n,2)),'UZPOV':list(range(1,n,2))+list(range(n+1,2*n,2)),
          'TRNEV':[j for i in range(0,n,2) for j in (i,n+i)],'TRNOV':[j for i in range(1,n,2) for j in (i,n+i)],
          'JOINLV':list(range(n//2))+list(range(n,n+n//2)),'JOINHV':list(range(n//2,n))+list(range(n+n//2,2*n)),
          'ALIGNV':list(range(12,12+n)),'REVERSEV':list(range(n-1,-1,-1)),'ROTLANEV':list(range(3,n))+list(range(3))}
    if base in maps:
        unary=base in ('REVERSEV','ROTLANEV');args=[t] if unary else args
        build=lambda b,a:shuffle(b,a[0],a[0] if unary else a[1],maps[base])
    elif base in ('PERMV','TBLV','PERM2V'):
        args=[t]*(3 if base=='PERM2V' else 2)
        def build(b,a):
            z=zero(t)
            for j in range(n):
                i=b.extract_element(a[-1],c(I(32),j));x=bounds_safe(b,a[0],i)
                if base=='PERM2V':x=b.select(b.icmp_unsigned('>=',i,c(I(8),n)),bounds_safe(b,a[1],b.sub(i,c(I(8),n))),x)
                z=b.insert_element(z,x,c(I(32),j))
            return z
        tag='generic indexed LLVM IR, out-of-range zero; may scalarize, targeted table lookup workload separately'
    else:return 'unresolved immediate shuffle/compaction/scan mode; targeted workload gap'
 elif family=='conversion':
    if base in ('EXTLV','EXTHV'):
        t=V(16);ret=V(32);args=[t];off=0 if base=='EXTLV' else 4;build=lambda b,a:b.sext(shuffle(b,a[0],a[0],list(range(off,off+4))),ret)
    elif base=='PACKV':
        t=V(16);ret=V(8);args=[t,t];build=lambda b,a:shuffle(b,*[clamp(b,x,V(8,8)) for x in a],list(range(16)))
        tag='signed saturating narrowing example'
    elif base=='ITOFV':
        t=V(32);ret=V(32,fp=True);args=[t];build=lambda b,a:b.sitofp(a[0],ret)
    elif base=='FTOIV':
        t=V(32,fp=True);ret=V(32);args=[t];build=lambda b,a:b.fptosi(a[0],ret);tag='in-range conversion only, finite inputs; V saturating/NaN semantics not fixed'
    else:return 'mixed/nonenabled FP format or scale/rounding policy'
 elif family=='mask':
    t=V(32);n=t.count
    if base in ('SELECTV','SELECTPATV'):
        rich=name.endswith('.W') or base=='SELECTPATV';args=[t,t,I(64 if rich else 32)];ret=t
        build=lambda b,a:b.select(unpack(b,a[2],n,rich),a[0],a[1])
        if base=='SELECTPATV':
            def build(b,a):
                x=b.bitcast(b.trunc(a[2],I(4*n)),V(4,n));return b.select(b.icmp_unsigned('==',b.and_(x,vc(x.type,5)),vc(x.type,1)),a[0],a[1])
    elif base=='MTEST':args=[I(64)];ret=I(32);build=lambda b,a:pack(b,unpack(b,a[0],n,True))
    elif base=='MEXPAND':args=[I(32)];ret=I(64);build=lambda b,a:pack(b,unpack(b,a[0],n),True)
    elif base=='MASKFILLV':args=[I(32)];ret=t;build=lambda b,a:b.sext(unpack(b,a[0],n),t)
    elif base=='MASKGETV':args=[t];ret=I(32);build=lambda b,a:pack(b,b.icmp_signed('<',a[0],zero(t)))
    elif base in ('ANYV','ALLV','NONEV','COUNTMASKV','FIRSTMASKV','LASTMASKV'):
        args=[I(32)];ret=I(32)
        def build(b,a):
            x=b.and_(a[0],c(I(32),15))
            if base=='COUNTMASKV':return call(b,'llvm.ctpop.i32',I(32),[x])
            if base=='FIRSTMASKV':return call(b,'llvm.cttz.i32',I(32),[b.or_(x,c(I(32),16)),c(I(1),0)])
            if base=='LASTMASKV':return b.sub(c(I(32),31),call(b,'llvm.ctlz.i32',I(32),[x,c(I(1),0)]))
            return b.zext(b.icmp_unsigned('==' if base!='ANYV' else '!=',x,c(I(32),15 if base=='ALLV' else 0)),I(32))
        tag='four lanes; LAST no-hit=-1 example, sentinel not final; ANY/ALL/NONE scalar predicate ABI materialized'
    else:return 'mask mode not translated'
 elif family=='move':
    t=V(32);ret=t
    if base=='MOVV':args=[t];build=lambda b,a:a[0];tag='register copy may disappear through allocation'
    elif base in ('RV','WV'):
        args=[I(32) if base=='RV' else I(64)]
        def build(b,a):
            x=b.trunc(a[0],I(32)) if base=='WV' else a[0];return shuffle(b,b.insert_element(zero(t),x,c(I(32),0)),zero(t),[0]*4)
    elif base in ('VR','VW'):
        args=[t];ret=I(32 if base=='VR' else 64)
        build=lambda b,a:b.extract_element(a[0],c(I(32),2)) if base=='VR' else b.zext(b.extract_element(a[0],c(I(32),2)),ret)
    elif base=='SPLATV':args=[t];build=lambda b,a:shuffle(b,a[0],a[0],[2]*4)
    elif base=='INSERTV':args=[t,I(32)];build=lambda b,a:b.insert_element(a[0],a[1],c(I(32),2))
    elif base=='EXCHV':args=[t];build=lambda b,a:shuffle(b,a[0],a[0],[0,2,1,3])
    else:return 'move mode pending'
 elif family=='horizontal':
    t=V(32,fp=fp)
    if base in ('PAIRADDV','PAIRMINV','PAIRMAXV','FPAIRADDV','FPAIRMINV','FPAIRMAXV'):
        args=[t,t];ret=t
        def build(b,a):
            l=shuffle(b,a[0],a[1],[0,2,4,6]);h=shuffle(b,a[0],a[1],[1,3,5,7]);o=base.replace('PAIR','')
            return alu(b,o,[l,h])
    elif base=='WPAIRADDV':
        t=V(16);ret=V(32);args=[t];build=lambda b,a:b.add(b.sext(shuffle(b,a[0],a[0],[0,2,4,6]),ret),b.sext(shuffle(b,a[0],a[0],[1,3,5,7]),ret))
    elif base in ('SUMV','DOTREDV','SADREDV','POPCNTREDV','ANDREDV','ORREDV','XORREDV','MINREDV','MAXREDV','FSUMV','FDOTREDV','FMINREDV','FMAXREDV'):
        if base in ('DOTREDV','SADREDV'):t=V(16 if base=='DOTREDV' else 8)
        args=[t]*(2 if base in ('DOTREDV','SADREDV','FDOTREDV') else 1);ret=F32 if fp else I(64)
        def build(b,a):
            x=a[0]
            if fp:
                if base=='FDOTREDV':x=b.fmul(x,a[1])
                if base in ('FSUMV','FDOTREDV'):return reduce_sum(b,x,'fadd')
                z=b.extract_element(x,c(I(32),0))
                for j in range(1,t.count):
                    y=b.extract_element(x,c(I(32),j));z=b.select(b.fcmp_ordered('<' if base=='FMINREDV' else '>',z,y),z,y)
                return z
            if base=='DOTREDV':tt=V(64,t.count);x=b.mul(b.sext(x,tt),b.sext(a[1],tt))
            elif base=='SADREDV':tt=V(64,t.count);x=b.zext(alu(b,'ABDIFFV',a),tt)
            elif base=='POPCNTREDV':x=b.zext(intr(b,'ctpop',x),V(64,t.count))
            elif base=='SUMV':x=b.sext(x,V(64,t.count))
            if base in ('MINREDV','MAXREDV'):
                z=b.extract_element(x,c(I(32),0))
                for j in range(1,t.count):
                    y=b.extract_element(x,c(I(32),j));z=b.select(b.icmp_signed('<' if base=='MINREDV' else '>',z,y),z,y)
                return b.sext(z,I(64))
            z=reduce_sum(b,x,{'ANDREDV':'and_','ORREDV':'or_','XORREDV':'xor'}.get(base,'add'))
            return b.zext(z,I(64)) if z.type.width<64 else z
        tag='ordered FP accumulation or exact widened integer sum; FP min/max finite values, exception/NaN details pending'
    else:return 'horizontal variant not translated'
 elif family=='bittest':
    if base in ('BSETV','BCLRV','BTOGV','BGETV'):
        t=V(16);ret=t;args=[t,t]
        def build(b,a):
            x,y=a;m=b.shl(vc(t,1),b.and_(y,vc(t,15)))
            return {'BSETV':lambda:b.or_(x,m),'BCLRV':lambda:b.and_(x,b.not_(m)),'BTOGV':lambda:b.xor(x,m),'BGETV':lambda:b.and_(b.lshr(x,b.and_(y,vc(t,15))),vc(t,1))}[base]()
        tag='valid bit-index lanes; out-of-range handling not fixed'
    else:return 'test mode and destination representation not finalized'
 else:return 'memory/fault or specialised bitfield operation; see other probes'
 if args is None:return 'no representative'
 fn(m,label,ret,args,build)
 return label,tag
def main():
 m=ir.Module('v128-op-probes');rows=[];skip=[]
 for r in R:
    # Create each in independent module first to safely skip unsupported.
    mm=ir.Module('p')
    try:z=mkprobe(mm,r)
    except (KeyError,NotImplementedError,TypeError,AttributeError,ValueError) as e:z=f'not implemented in translator: {e}'
    if isinstance(z,str):skip.append({'operation':r['operation'],'family':r['family'],'reason':z});continue
    label,notes=z
    rows.append({'operation':r['operation'],'family':r['family'],'v_bytes':r['bytes'],'symbol':label,'notes':notes,'ir':str(mm)})
 l=vtest.binding();targets=['sse41','avx2','avx512vbmi','neon','rvv','vsx'];out=P/'op-probes';out.mkdir(exist_ok=True);records=[]
 # Combine modules using linker; independent functions avoid optimization across cases.
 valid=[]
 for r in rows:
    try:mm=l.parse_assembly(r['ir']);mm.verify();valid.append(r)
    except RuntimeError as e:skip.append({'operation':r['operation'],'family':r['family'],'reason':'LLVM verification rejected probe: '+str(e).splitlines()[0]})
 print('valid probes',len(valid),'untranslated',len(skip),flush=True)
 for target in targets:
    link=l.parse_assembly(valid[0]['ir'])
    for row in valid[1:]:link.link_in(l.parse_assembly(row['ir']))
    triple,tm=vtest.machine(l,target,128);link.triple=triple;link.data_layout=str(tm.target_data)
    tune=l.create_pipeline_tuning_options(speed_level=3);pb=l.create_pass_builder(tm,tune);pm=pb.getModulePassManager();pm.run(link,pb);link.verify()
    asm=tm.emit_assembly(link);(out/(target+'.s')).write_text(asm);(out/(target+'.ll')).write_text(str(link))
    ct=collections.Counter();calls=collections.Counter();current=None;names={r['symbol'] for r in valid};ops=collections.defaultdict(list)
    for line in asm.splitlines():
        if re.match(r'^\w+:',line):current=line.split(':')[0];current=current if current in names else None
        if line.startswith('.Lfunc_end'):current=None
        if current is None:continue
        line=line.split('//',1)[0].split('#',1)[0];mm=re.match(r'^\s+([a-z][a-z0-9_.]*)\s*(.*?)\s*$',line)
        if mm and mm[1] not in ('ret','retq','blr'):
            ct[current]+=1;ops[current].append(mm[1]);calls[current]+=int(mm[1] in ('call','callq','bl','jal','jalr') or (mm[1]=='b' and '__' in mm[2]))
    for row in valid:records.append({k:v for k,v in row.items() if k!='ir'}|{'target':target,'instructions':ct[row['symbol']],'calls':calls[row['symbol']],'mnemonics':' '.join(ops[row['symbol']])})
    print('compiled',target,len(valid),flush=True)
 for filename,data in [('op-probe-counts.csv',records),('op-untested.csv',skip)]:
    with (P/filename).open('w') as f:
        wr=csv.DictWriter(f,fieldnames=list(data[0]));wr.writeheader();wr.writerows(data)
 print('Representative translations',len(valid),'cross-target records',len(records),'untranslated',len(skip))
if __name__=='__main__':main()
