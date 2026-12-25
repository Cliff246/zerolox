"""Lower workload VTest SSA to actual provisional V128 packets.
A small independently dispatched functional subset, not a production compiler.
R/W-only setup, memory stores, and literal materialization are modeled macros.
"""
import csv, json, collections, random, math, copy, sys
from pathlib import Path
import vtest as vt
if not Path(__file__).with_name("formats.py").exists():
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import formats as fmt
import immediate_ops as immops
import audit_ops as auditops
import post_ops as postops
from post_lowering import optimize_post
P=Path(__file__).resolve().parent
WDT=(8,16,32,64)
def width(w):return WDT.index(w)
def lane_ty(w,fp=False,s=False):return vt.Ty('v','f' if fp else 's' if s else 'u',w,128)
def bs(val,n):return int(val & ((1<<(8*n))-1)).to_bytes(n,'little')
def regbank(t):
    return 'V' if t.k=='v' else 'W' if t.k=='m' or t.w>32 or t.fp else 'R'
def raw(v,t):return int.from_bytes(vt.encode(v,t),'little')
def typed(v,t):return vt.decode(bs(v,t.storage//8),t)
REL={'lt':1,'eq':2,'le':3,'gt':4,'ne':5,'ge':6,'unord':8}
BIN={'add':'ADDV','sub':'SUBV','mul':'MULV','min':'MINV','max':'MAXV','and':'ANDV','or':'ORV','xor':'XORV','sat.add':'ADDV','sat.sub':'SUBV'}
ROUTE={'zip.lo':'ZIPLV','zip.hi':'ZIPHV','unzip.even':'UZPEV','unzip.odd':'UZPOV','trn.even':'TRNEV','trn.odd':'TRNOV','join.lo':'JOINLV','join.hi':'JOINHV','align':'ALIGNV'}
RED={'reduce.sum':'SUMV','reduce.min':'MINREDV','reduce.max':'MAXREDV','reduce.and':'ANDREDV','reduce.or':'ORREDV','reduce.popcnt':'POPCNTREDV','dot':'DOTREDV'}
class Block:
 def __init__(self,k,audit_forms=False):
    self.k=k;self.audit_forms=audit_forms;self.reg={};self.free={b:list(range(1,32)) for b in 'RVW'};self.steps=[];self.const={};self.pointer={};self.inputs={};self.outputs=[];self.literal={};self.bcasts={};self.splat_count=0
    self.uses=collections.Counter(x for i in k.code for x in i.args if x in k.types);self.uses.update(k.outs)
    for a in k.args:
        b=regbank(a.t);r=self.take(a.name,b)
        if a.passing=='mem':
            p=self.ptr('in:'+a.name);self.emit('LDV',BASE=p,D=r,DISP=0);self.inputs[a.name]=('mem',p)
        else:self.inputs[a.name]=(b,r)
    for n in k.outs:self.pointer['out:'+n]=self.alloc('R')
    for i in k.code:
        self.ins(i)
        for a in i.args:
            if a in self.uses:
                self.uses[a]-=1
                if not self.uses[a]:
                    if a in self.reg:self.release(a)
                    if a in self.bcasts:self.give('V',self.bcasts.pop(a))
    for n in k.outs:
        b,r=self.reg[n];p=self.pointer['out:'+n]
        if b=='V':self.emit('STV',BASE=p,D=r,DISP=0)
        else:self.pseudo('STORE_'+b,4 if b=='R' else 4,bank=b,reg=r,ptr=p,nbytes=k.types[n].storage//8)
        self.outputs.append((n,p))
 def ptr(self,key):
    if key not in self.pointer:self.pointer[key]=self.alloc('R')
    return self.pointer[key]
 def alloc(self,b):
    assert self.free[b],(self.k.name,b)
    return self.free[b].pop(0)
 def give(self,b,r):self.free[b].append(r);self.free[b].sort()
 def take(self,n,b):
    r=self.alloc(b);self.reg[n]=(b,r);return r
 def release(self,n):
    b,r=self.reg.pop(n);self.give(b,r)
 def pseudo(self,name,size,**v):self.steps.append((name,size,v,None))
 def emit(self,name,**kwargs):
    f=fmt.BY_NAME[name];v={k:0 for k,w in f.fields};assert set(kwargs)<=set(v),(name,kwargs)
    v.update(kwargs);packet=fmt.encode(f,v);assert fmt.decode(packet)==(f,v)
    self.steps.append((name,len(packet),v,packet))
 def scalar(self,n):
    if n in self.reg:return self.reg[n]
    t=self.k.types[n];value=self.const[n];r=self.take(n,'R')
    # R raw literal construction, no numerical FP operation in R. Conservative GET16/GET32.
    rv=raw(value,t);self.pseudo('GET16' if rv<=65535 else 'GET32',4 if rv<=65535 else 6,reg=r,value=rv)
    return self.reg[n]
 def vec(self,n,t):
    if self.k.types[n].k=='v':return self.reg[n][1]
    if n not in self.bcasts:
        d=self.alloc('V')
        imm=self.literal_imm(n,13) if self.audit_forms and not t.fp else None
        if imm is not None:
            value,sign=imm;self.emit('BCASTIV',D=d,W=width(t.w),IMM=value,S=sign)
        else:
            b,r=self.scalar(n);self.emit(b+'V',A=r,D=d,W=width(t.w),MODE=1)
        self.bcasts[n]=d;self.splat_count+=1
    return self.bcasts[n]
 def literal_imm(self,n,bits):
    if n not in self.const or self.k.types[n].fp:return None
    t=self.k.types[n];value=vt.num(self.const[n],t)
    if 0<=value<1<<bits:return (value,0)
    if -(1<<(bits-1))<=value<0:return (value&((1<<bits)-1),1)
    return None
 def ins(self,i):
    t,o,a=i.t,i.op,i.args;b=regbank(t);w=width(t.w)
    if o=='const':self.const[i.name]=vt.norm(float(a[0]) if t.fp else int(a[0],0),t);return
    d=self.take(i.name,b)
    if o=='post.fused':
        name,selector,action=[x[1:] for x in a[-3:]];selector=int(selector);action=int(action);src=a[:-3]
        f=fmt.BY_NAME[name];fields=dict(D=d,ACT=action,F=0)
        for key in ('A','B','E'):
            if key in dict(f.fields):fields[key]=self.vec(src.pop(0),t)
        fields.update(FMT=w) if t.fp else fields.update(W=w,S=int(t.sint))
        if action in (0,2):fields['F']=self.vec(src.pop(0),t)
        if name.endswith('POSTCMP'):fields.update(EBOUND=self.vec(src.pop(0),t),REL=selector)
        else:fields['SEL']=selector
        assert not src
        self.emit(name,**fields)
    elif o=='maskfill.fused':
        mb,mr=self.reg[a[0]];self.emit('MASKFILLV',A=mr,D=d,W=w,K=int(mb=='W'),SEL=1 if mb=='W' else 0,INV=int(a[1]))
    elif o=='splat':
        imm=self.literal_imm(a[0],13) if self.audit_forms and not t.fp else None
        if imm is not None:
            value,sign=imm;self.emit('BCASTIV',D=d,W=w,IMM=value,S=sign)
        else:
            bb,r=self.scalar(a[0]);self.emit(bb+'V',A=r,D=d,W=w,MODE=1)
        self.splat_count+=1
    elif o in BIN or o=='fma':
        if self.audit_forms and self.k.types[a[0]].k=='v' and self.k.types[a[1]].k=='s':
            if t.fp and o in ('mul','fma') and a[1] in self.reg and self.reg[a[1]][0]=='W' and (o!='fma' or self.k.types[a[2]].k=='v'):
                fields=dict(A=self.reg[a[0]][1],B=self.reg[a[1]][1],D=d,FMT=w)
                if o=='fma':fields['E']=self.reg[a[2]][1]
                self.emit('FMULV.S' if o=='mul' else 'FMAV.S',**fields);return
            if not t.fp and o=='mul':
                bb,r=self.scalar(a[1]);self.emit('MULV.S',A=self.reg[a[0]][1],B=r,D=d,W=w,S=int(t.sint),BANK=int(bb=='W'));return
            if not t.fp and o in ('add','sub','and','or','xor'):
                imm=self.literal_imm(a[1],8)
                if imm is not None:
                    value,sign=imm
                    self.emit(o.upper()+'IV',A=self.reg[a[0]][1],D=d,W=w,IMM=value,S=sign);return
        # All ordinary V operands are vectors; even scalar coefficients need an explicit splat.
        args=[self.vec(x,t) for x in a];name=BIN[o] if o in BIN else 'FMAV'
        if t.fp and o!='fma':name='F'+name
        fields=dict(A=args[0],B=args[1],D=d)
        if o=='fma':fields['E']=args[2]
        if t.fp:fields['FMT']=w
        else:
            fields['W']=w
            if name not in ('ANDV','ORV','XORV'):fields.update(S=int(t.sint),SAT=int(o.startswith('sat.')))
        self.emit(name,**fields)
    elif o in ('abs','neg'):
        name=('F' if t.fp else '')+('ABSV' if o=='abs' else 'NEGV')
        fields=dict(A=self.reg[a[0]][1],D=d)
        fields.update(FMT=w) if t.fp else fields.update(W=w,S=int(t.sint))
        self.emit(name,**fields)
    elif o in ('shr','shl','rol','ror'):
        name={'shr':'SAR' if t.sint else 'SHR','shl':'SHL','rol':'ROL','ror':'ROR'}[o]
        if a[1] in self.const and int(self.const[a[1]])<64:
            self.emit(name+'IV',A=self.reg[a[0]][1],D=d,W=w,COUNT=int(self.const[a[1]]))
        else:
            bb,r=self.scalar(a[1]) if self.k.types[a[1]].k=='s' else self.reg[a[1]]
            self.emit(name+'V',A=self.reg[a[0]][1],B=r,D=d,W=w,CM={'V':0,'R':1,'W':2}[bb])
    elif o in ROUTE:
        name=ROUTE[o];fields=dict(A=self.reg[a[0]][1],B=self.reg[a[1]][1],D=d)
        fields.update(OFF=int(a[2])*t.w//8) if o=='align' else fields.update(W=w)
        self.emit(name,**fields)
    elif o=='shuffle':
        idx=list(map(lambda x:int(x,0),a[2:]))
        if idx==[j for i0 in range(0,16,4) for j in (i0+3,i0+2,i0+1,i0)] and t.w==8:
            self.emit('REVBYTEV',A=self.reg[a[0]][1],D=d,W=2)
        else:
            # The draft SHUFFLEV's exact immediate patterns are not defined.
            # General indexed shuffle, including literal setup.
            p=self.ptr('literal:'+i.name);iv=self.alloc('V')
            self.literal[p]=bytes(idx);self.emit('LDV',BASE=p,D=iv,DISP=0)
            self.emit('PERM2V',A=self.reg[a[0]][1],B=self.reg[a[1]][1],E=iv,D=d,W=w,OOR=0);self.give('V',iv)
    elif o=='permute':self.emit('PERMV',A=self.reg[a[0]][1],B=self.reg[a[1]][1],D=d,W=w,OOR=0)
    elif o.startswith('widen.'):
        q=self.k.types[a[0]]
        self.emit('EXTLV' if o=='widen.lo' else 'EXTHV',A=self.reg[a[0]][1],D=d,W=width(q.w),S=int(q.sint))
    elif o.startswith('pack.'):
        q=self.k.types[a[0]];self.emit('PACKV',A=self.reg[a[0]][1],B=self.reg[a[1]][1],D=d,W=width(q.w),AS=int(q.sint),DS=int(t.sint),SAT=int(o=='pack.sat'))
    elif o=='sad.fused':
        q=self.k.types[a[0]];self.emit('SADREDV',A=self.reg[a[0]][1],B=self.reg[a[1]][1],D=d,W=width(q.w),AS=0,BS=0)
    elif o=='avg.fused':
        self.emit('AVGV',A=self.reg[a[0]][1],B=self.reg[a[1]][1],D=d,W=w,S=0,ROUND=0)
    elif o in ('cmp3.fused','cmp4.fused'):
        q=self.k.types[a[0]];name=('F' if q.fp else '')+('CMP3V.' if o=='cmp3.fused' else 'CMP4V.')+b
        if o=='cmp3.fused':fields=dict(A=self.reg[a[0]][1],B=self.reg[a[1]][1],E=self.reg[a[2]][1],D=d,R1=int(a[3]),R2=int(a[4]),TRUTH=8,ADJ=0)
        else:fields=dict(A=self.reg[a[0]][1],B=self.reg[a[1]][1],E=self.reg[a[2]][1],F=self.reg[a[3]][1],D=d,R1=int(a[4]),R2=int(a[5]),TRUTH=8)
        fields.update(FMT=width(q.w)) if q.fp else fields.update(W=width(q.w),S=int(q.sint))
        self.emit(name,**fields)
    elif o.startswith('cmpi.'):
        q=self.k.types[a[0]];value=int(a[1]);rel=o[5:]
        short=q.w==8 and (not q.sint or rel=='rel')
        name='CMP8IV' if short else 'CMPIV'
        fields=dict(A=self.reg[a[0]][1],IMM=value&((255 if short else 65535)))
        if not short:fields.update(W=width(q.w),S=int(q.sint))
        if rel=='rel':
            if short:fields['S']=int(q.sint)
            self.emit(name+'.W',D=d,**fields)
        elif b=='R':self.emit(name+'.R',D=d,REL=REL[rel],**fields)
        else:
            m=self.alloc('R');self.emit(name+'.R',D=m,REL=REL[rel],**fields)
            self.emit('MEXPAND',A=m,D=d,W=w,PAT=1);self.give('R',m)
    elif o.startswith('cmp.'):

        q=self.k.types[a[0]];name='FCMPV' if q.fp else 'CMPV'
        fields=dict(A=self.reg[a[0]][1],B=self.reg[a[1]][1]);fields.update(FMT=w) if q.fp else fields.update(W=w,S=int(q.sint))
        if o=='cmp.rel':self.emit(name+'.W',D=d,**fields)
        elif b=='R':self.emit(name+'.R',D=d,REL=REL[o[4:]],**fields)
        else:
            # .W emits relation, NOT an arbitrary P0 boolean nibble.
            m=self.alloc('R');self.emit(name+'.R',D=m,REL=REL[o[4:]],**fields);self.emit('MEXPAND',A=m,D=d,W=w,PAT=1);self.give('R',m)
    elif o.startswith('mask.') and o in ('mask.and','mask.or','mask.xor','mask.not'):
        self.pseudo('MASK_'+o[5:].upper(),4,bank=b,A=self.reg[a[0]][1],B=self.reg[a[1]][1] if len(a)>1 else 0,D=d)
    elif o=='select':
        mb,mr=self.reg[a[0]];fields=dict(A=self.reg[a[1]][1],B=self.reg[a[2]][1],D=d,M=mr,W=w)
        if mb=='W':fields['SEL']=int(a[3],0)
        self.emit('SELECTV.'+mb,**fields)
    elif o in ('mask.count','mask.first'):
        mb,mr=self.reg[a[0]]
        self.emit('COUNTMASKV' if o=='mask.count' else 'FIRSTMASKV',A=mr,D=d,W=width(self.k.types[a[0]].w),K=int(mb=='W'),SEL=int(a[1],0) if len(a)==2 else 0)
    elif o=='dot' or o.startswith('reduce.'):
        q=self.k.types[a[0]];name=RED[o];fields=dict(A=self.reg[a[0]][1],D=d)
        if q.fp:
            name='FDOTREDV' if o=='dot' else 'FSUMV';fields.update(SF=width(q.w),DF=width(t.w),FUSED=0) if o=='dot' else fields.update(SF=width(q.w),DF=width(t.w))
        elif o=='dot':fields.update(W=width(q.w),AS=int(q.sint),BS=int(q.sint))
        else:fields.update(W=width(q.w),S=int(q.sint))
        if o=='dot':fields['B']=self.reg[a[1]][1]
        self.emit(name,**fields)
    else:raise ValueError(o)
 def run(self,values):
    rs={b:{} for b in 'RVW'};mem=dict(self.literal)
    for a,v in zip(self.k.args,values):
        b,r=self.inputs[a.name]
        if b=='mem':mem[r]=vt.encode(v,a.t)
        else:rs[b][r]=raw(v,a.t)
    def rd(b,r):return rs[b][r]
    def wr(b,r,v):rs[b][r]=int(v)&((1<<{'R':32,'W':64,'V':128}[b])-1)
    def vec(r,t):return typed(rd('V',r),t)
    def put(r,t,v):wr('V',r,raw([vt.norm(x,t.scalar()) for x in v],t))
    for name,size,fields,p in self.steps:
        v=fmt.decode(p)[1] if p else fields
        if name=='LDV':wr('V',v['D'],int.from_bytes(mem[v['BASE']],'little'));continue
        if name=='STV':mem[v['BASE']]=bs(rd('V',v['D']),16);continue
        if name.startswith('STORE_'):mem[v['ptr']]=bs(rd(v['bank'],v['reg']),v['nbytes']);continue
        if name.startswith('GET'):wr('R',v['reg'],v['value']);continue
        if name.startswith('MASK_'):
            x=rd(v['bank'],v['A']);y=rd(v['bank'],v['B']) if name!='MASK_NOT' else 0;z={'MASK_AND':x&y,'MASK_OR':x|y,'MASK_XOR':x^y,'MASK_NOT':~x}[name];wr(v['bank'],v['D'],z);continue
        w=WDT[v.get('W',v.get('FMT',0))];t=lane_ty(w,'FMT' in v,bool(v.get('S',0)));n=t.n;d=v.get('D')
        if name in ('RV','WV'):
            x=rd(name[0],v['A'])&vt.bitmask(w);put(d,t,[x]*n);continue
        if name in ('PERMV','PERM2V'):
            xs=vec(v['A'],t);iv=vec(v['B' if name=='PERMV' else 'E'],t)
            if name=='PERM2V':xs+=vec(v['B'],t)
            put(d,t,[xs[j] if j<len(xs) else 0 for j in iv]);continue
        if name=='ALIGNV':
            x=bs(rd('V',v['A']),16)+bs(rd('V',v['B']),16);wr('V',d,int.from_bytes(x[v['OFF']:v['OFF']+16],'little'));continue
        if name in set(ROUTE.values())-{'ALIGNV'}:
            op=next(a for a,b in ROUTE.items() if b==name);xs=vec(v['A'],t)+vec(v['B'],t);put(d,t,[xs[j] for j in vt.indices(op,n,[])]);continue
        if name=='REVBYTEV':
            x=bs(rd('V',v['A']),16);wr('V',d,int.from_bytes(b''.join(x[j:j+w//8][::-1] for j in range(0,16,w//8)),'little'));continue
        if name in ('EXTLV','EXTHV'):
            src=vec(v['A'],t);dst=lane_ty(2*w,False,t.sint);off=0 if name=='EXTLV' else dst.n;put(d,dst,[vt.num(x,t) for x in src[off:off+dst.n]]);continue
        if name=='PACKV':
            src=lane_ty(w,False,bool(v['AS']));dst=lane_ty(w//2,False,bool(v['DS']))
            nums=[vt.num(x,src) for x in vec(v['A'],src)+vec(v['B'],src)]
            put(d,dst,[vt.clamp(x,dst) if v['SAT'] else x for x in nums]);continue
        if name.startswith(('CMP3V.','FCMP3V.','CMP4V.','FCMP4V.')):
            def rel(x,y):
                x,y=vt.num(x,t),vt.num(y,t);return int(x<y)|int(x==y)<<1|int(x>y)<<2|int(t.fp and (math.isnan(x) or math.isnan(y)))<<3
            xs=vec(v['A'],t);ys=vec(v['B'],t);zs=vec(v['E'],t)
            ws=vec(v['F'],t) if 'F' in v else zs
            xx=zs if 'F' in v else xs
            hits=[int(bool(rel(a,b)&v['R1']) and bool(rel(c,e)&v['R2'])) for a,b,c,e in zip(xs,ys,xx,ws)]
            stride=4 if name.endswith('.W') else 1;wr(name[-1],d,sum(x<<(j*stride) for j,x in enumerate(hits)));continue
        if name in postops.NEW:
            args={key:rd('V',v[field]) for key,field in [('b','B'),('e','E'),('bound','EBOUND')] if field in v}
            if v['ACT'] in (0,2):args['replace']=rd('V',v['F'])
            wr('V',d,postops.execute(p,rd('V',v['A']),**args));continue
        if name=='MASKFILLV':
            m=rd('W' if v['K'] else 'R',v['A']);stride=4 if v['K'] else 1
            put(d,t,[vt.bitmask(w) if bool((m>>(stride*j))&(v['SEL'] if v['K'] else 1))^bool(v['INV']) else 0 for j in range(n)]);continue
        if name in auditops.NEW:
            # This workload compiler only emits value-only integer immediates
            # and scalar multiply/FMA from this extension.
            aa=rd('V',v['A']) if 'A' in v else 0
            bb=rd('W' if name in ('FMULV.S','FMAV.S') or v.get('BANK')==1 else 'R',v['B']) if 'B' in v else 0
            ee=rd('V',v['E']) if 'E' in v else 0
            wr('V',d,auditops.execute(p,aa,bb,ee));continue
        if name.startswith('CMP') and name in immops.NEW:
            wr(name[-1],d,
               immops.execute(p,rd('V',v['A'])));continue
        if name in ('CMPV.R','CMPV.W','FCMPV.R','FCMPV.W'):

            xs=vec(v['A'],t);ys=vec(v['B'],t);rel=[]
            for x,y in zip(xs,ys):
                x=vt.num(x,t);y=vt.num(y,t);un=t.fp and (math.isnan(x) or math.isnan(y))
                bits=int(x<y)|int(x==y)<<1|int(x>y)<<2|int(un)<<3
                rel.append(bits if name.endswith('.W') else int(bool(bits&v['REL'])))
            stride=4 if name.endswith('.W') else 1;wr(name[-1],d,sum(x<<(i*stride) for i,x in enumerate(rel)));continue
        if name=='MEXPAND':
            m=rd('R',v['A']);wr('W',d,sum((v['PAT'] if m>>j&1 else 0)<<(4*j) for j in range(n)));continue
        if name.startswith('SELECTV.'):
            m=rd(name[-1],v['M']);stride=4 if name.endswith('W') else 1
            hit=[bool((m>>(stride*j))&(v.get('SEL',1))) for j in range(n)]
            put(d,t,[a if h else b for a,b,h in zip(vec(v['A'],t),vec(v['B'],t),hit)]);continue
        if name in ('COUNTMASKV','FIRSTMASKV'):
            mb='W' if v['K'] else 'R';m=rd(mb,v['A']);stride=4 if v['K'] else 1
            hit=[bool(m>>(stride*j)&(v['SEL'] if v['K'] else 1)) for j in range(n)]
            wr('R',d,sum(hit) if name=='COUNTMASKV' else next((j for j,h in enumerate(hit) if h),n));continue
        if name=='FDOTREDV':
            t=lane_ty(WDT[v['SF']],True);xs=vec(v['A'],t);ys=vec(v['B'],t);q=vt.Ty('s','f',WDT[v['DF']],128);z=vt.fp(xs[0]*ys[0],q.w)
            for a,b in zip(xs[1:],ys[1:]):z=vt.fp(z+vt.fp(a*b,q.w),q.w)
            wr('W',d,raw(z,q));continue
        if name in ('SUMV','DOTREDV','SADREDV','POPCNTREDV','MINREDV','MAXREDV','ANDREDV','ORREDV'):
            if name=='DOTREDV':t=lane_ty(w,False,bool(v['AS']))
            xs=vec(v['A'],t)
            if name=='DOTREDV':
                ys=vec(v['B'],lane_ty(w,False,bool(v['BS'])));z=sum(vt.num(a,t)*vt.num(b,lane_ty(w,False,bool(v['BS']))) for a,b in zip(xs,ys))
            elif name=='SADREDV':z=sum(abs(a-b) for a,b in zip(xs,vec(v['B'],t)))
            elif name=='POPCNTREDV':z=sum(a.bit_count() for a in xs)
            elif name=='SUMV':z=sum(vt.num(a,t) for a in xs)
            else:raise AssertionError(name)
            wr('W',d,z);continue
        if name in ('NEGV','ABSV','FNEGV','FABSV'):
            put(d,t,[(-vt.num(x,t) if 'NEG' in name else abs(vt.num(x,t))) for x in vec(v['A'],t)]);continue
        if name in ('SHLIV','SHRIV','SARIV','ROLIV','RORIV','SHLV','SHRV','SARV','ROLV','RORV'):
            xs=vec(v['A'],t);cs=[v['COUNT']]*n if 'COUNT' in v else (vec(v['B'],t) if v['CM']==0 else [rd('R' if v['CM']==1 else 'W',v['B'])]*n)
            def shift(x,y):
                if name.startswith('SHL'):return x<<y if y<w else 0
                if name.startswith('SHR'):return x>>min(y,w)
                if name.startswith('SAR'):return vt.signed(x,w)>>min(y,w)
                y=y%w if name.startswith('ROL') else (-y)%w;return x<<y|x>>(w-y)
            put(d,t,[shift(x,y) for x,y in zip(xs,cs)]);continue
        xs=vec(v['A'],t);ys=vec(v['B'],t);zs=vec(v['E'],t) if name=='FMAV' else [0]*n
        def mathop(x,y,z):
            x,y=vt.num(x,t),vt.num(y,t)
            if name=='FMAV':return vt.fp_fma(x,y,z,w)
            op=name.removeprefix('F') if t.fp else name
            if op=='AVGV':r=(x+y)//2
            elif op=='ADDV':r=x+y
            elif op=='SUBV':r=x-y
            elif op=='MULV':r=x*y
            elif op=='MINV':r=min(x,y)
            elif op=='MAXV':r=max(x,y)
            elif op=='ANDV':r=x&y
            elif op=='ORV':r=x|y
            elif op=='XORV':r=x^y
            else:raise AssertionError(name)
            return vt.clamp(r,t) if v.get('SAT') else r
        put(d,t,[mathop(x,y,z) for x,y,z in zip(xs,ys,zs)])
    return [vt.decode(mem[p],self.k.types[n]) for n,p in self.outputs]
def optimize(k):
    # Exact, local patterns in the original typed SSA; no unsupported scalar math.
    k=copy.deepcopy(k)
    by={i.name:i for i in k.code};uses=collections.Counter(a for i in k.code for a in i.args);uses.update(k.outs)
    dead=set()
    for i in k.code:
        a=i.args
        if i.op=='reduce.sum' and len(a)==1:
            d=by.get(a[0])
            if d and d.op=='sub' and uses[d.name]==1:
                hi,lo=[by.get(x) for x in d.args]
                if hi and lo and hi.op=='max' and lo.op=='min' and hi.args==lo.args and uses[hi.name]==uses[lo.name]==1 and not d.t.sint:
                    dead.update([hi.name,lo.name,d.name]);i.op='sad.fused';i.args=hi.args
        elif i.op=='mask.and':
            x,y=[by.get(z) for z in a]
            if x and y and x.op.startswith('cmp.') and y.op.startswith('cmp.') and uses[x.name]==uses[y.name]==1:
                if x.op[4:] in REL and y.op[4:] in REL and k.types[x.args[0]]==k.types[y.args[0]]:
                    dead.update([x.name,y.name]);same=x.args[0]==y.args[0]
                    i.op='cmp3.fused' if same else 'cmp4.fused'
                    i.args=(x.args+[y.args[1]] if same else x.args+y.args)+[str(REL[x.op[4:]]),str(REL[y.op[4:]])]
        elif i.op=='pack.trunc':
            h=[by.get(z) for z in a]
            if all(z and z.op=='shr' and uses[z.name]==1 for z in h):
                sums=[by.get(z.args[0]) for z in h];shifts=[by.get(z.args[1]) for z in h]
                if all(z and z.op=='add' and uses[z.name]==1 for z in sums) and all(z and z.op=='const' and z.args==['1'] for z in shifts):
                    lo,hi=[[by.get(z) for z in u.args] for u in sums]
                    if all(z and z.op=='widen.lo' and uses[z.name]==1 for z in lo) and all(z and z.op=='widen.hi' and uses[z.name]==1 for z in hi) and [z.args for z in lo]==[z.args for z in hi] and not i.t.sint:
                        dead.update(z.name for z in h+sums+lo+hi);i.op='avg.fused';i.args=[z.args[0] for z in lo]
    k.code=[i for i in k.code if i.name not in dead]
    return k
def optimize_immediates(k):
    # Use a constant splat only as an immediate when its exact literal fits.
    # Retain shared splats if any surviving user still needs the vector.
    by={i.name:i for i in k.code};dead=set()
    for i in k.code:
        if not i.op.startswith('cmp.') or i.op[4:] not in (*REL,'rel'):continue
        left,right=i.args
        t=k.types[left]
        if t.fp:continue
        splat=by.get(right)
        if not splat or splat.op!='splat':continue
        c=by.get(splat.args[0])
        if not c or c.op!='const':continue
        v=vt.num(vt.norm(int(c.args[0],0),c.t),c.t)
        lo,hi=(-32768,32767) if t.sint else (0,65535)
        if not lo<=v<=hi:continue
        i.op='cmpi.'+i.op[4:];i.args=[left,str(v)];dead.add(right)
    uses=collections.Counter(x for i in k.code for x in i.args);uses.update(k.outs)
    k.code=[i for i in k.code if i.name not in dead or uses[i.name]]
    return k
def main():
 p=vt.parse(P/'workloads.vt');rows=[];packets={};tests=0
 optim='--optimized' in sys.argv; immediate='--immediate' in sys.argv; audit_forms='--audit-forms' in sys.argv; post='--post' in sys.argv
 if immediate and not optim:raise ValueError('--immediate requires --optimized')
 for original in p.kernels.values():
    if original.V!=128:continue
    k=optimize(original) if optim else original
    if post:k=optimize_post(k)
    if immediate:k=optimize_immediates(k)
    rng=random.Random(0xA2026) # identical input stream per block on both variants
    b=Block(k,audit_forms);cnt=collections.Counter(x[0] for x in b.steps)
    for j in range(256):
        ins=vt.gen_args(rng,original,j);got=b.run(ins);want=vt.ref(original,ins)
        if [vt.encode(v,k.types[n]) for v,n in zip(got,k.outs)]!=[vt.encode(v,k.types[n]) for v,n in zip(want,k.outs)]:
            def eq(x,y):
                if isinstance(x,list):return all(eq(a,b) for a,b in zip(x,y))
                return x==y or isinstance(x,float) and isinstance(y,float) and math.isnan(x) and math.isnan(y)
            assert all(eq(x,y) for x,y in zip(got,want)),(k.name,j,got,want)
        tests+=1
    rows.append({'kernel':k.name,'macros':len(b.steps),'bytes_without_return':sum(x[1] for x in b.steps),'v_macros':sum(x[3] is not None for x in b.steps),'scalar_setup_or_store':sum(x[3] is None for x in b.steps),'broadcasts':b.splat_count,'literal_pool_bytes':sum(len(v) for v in b.literal.values()),'packet_counts':json.dumps(dict(sorted(cnt.items())))})
    packets[k.name]=[dict(op=n,bytes=s,fields=f,encoding=p.hex() if p else None) for n,s,f,p in b.steps]
 suffix=('-opt' if optim else '')+('-imm' if immediate else '')+('-audit' if audit_forms else '')+('-post' if post else '')
 with (P/('v-workload-counts'+suffix+'.csv')).open('w') as f:
    wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
 (P/('v-workload-packets'+suffix+'.json')).write_text(json.dumps(packets,indent=1)+'\n');print('V packet workloads:',len(rows),'cases passed:',tests,'emitted V packets:',sum(r['v_macros'] for r in rows),'optimized:',optim)
if __name__=='__main__':main()
