"""New post-audit register-resident sequences, independent value references.
Exactly 128 logical bits per V operand, legal in-range dynamic indices.
The same values feed decoded ZLX packets and LLVM native execution.
"""
from pathlib import Path
import sys,random,ctypes,struct,csv,json,subprocess
P=Path(__file__).resolve().parent
sys.path[:0]=[str(P.parent),str(P.parent.parent)]
from llvmlite import ir
import formats as f
from audit_ops import execute
from compare_workloads import TARGETS,compile_target,write_csv
import vtest
I=ir.IntType; F=ir.FloatType()
def V(w):return ir.VectorType(I(w),128//w)
VF=ir.VectorType(F,4)
def C(t,x):return ir.Constant(t,x)
def vc(t,x):return C(t,[x]*t.count)
def ext(b,x,j):return b.extract_element(x,C(I(32),j))
def vec(b,t,x):
    y=C(t,None)
    for j,z in enumerate(x):y=b.insert_element(y,z,C(I(32),j))
    return y
def pack(xs,w):return sum((x&((1<<w)-1))<<(w*j) for j,x in enumerate(xs))
def unpack(x,w):return [(x>>(w*j))&((1<<w)-1) for j in range(128//w)]
def signed(x,w):return x-(1<<w) if x&(1<<(w-1)) else x
def pkt(name,**kw):
    form=f.BY_NAME[name]
    values={k:0 for k,_ in form.fields};values.update(kw)
    return f.encode(form,values)
def size(t):return 16 if isinstance(t,ir.VectorType) else t.width//8
def mask_pred(b,x):return b.zext(b.bitcast(x,I(x.type.count)),I(32))
def minmax(b,x,y,maxi=False,signed=True):
    cmp=b.icmp_signed if signed else b.icmp_unsigned
    return b.select(cmp('>' if maxi else '<',x,y),x,y)
cases={}
def add(name,types,ret,build,ref,zlx,packets,domain='raw'):
    cases[name]=dict(types=types,ret=ret,build=build,ref=ref,zlx=zlx,packets=packets,domain=domain)
# Pixel difference in lower eight lanes, clamp to u8 and zero remaining lanes.
p0=pkt('WSUBV',A=0,B=1,D=2,W=0,AS=0,BS=0,PART=0)
p1=pkt('NARROWV',A=2,D=3,W=1,AS=1,DS=0,SAT=1)
def diff(b,a):
    t=ir.VectorType(I(16),8);u=ir.VectorType(I(8),8)
    xs=[b.zext(b.shuffle_vector(x,x,C(ir.VectorType(I(32),8),list(range(8)))),t) for x in a]
    d=b.sub(*xs);d=minmax(b,minmax(b,d,vc(t,0),True),vc(t,255))
    ds=b.trunc(d,u);return b.shuffle_vector(ds,C(u,None),C(ir.VectorType(I(32),16),list(range(16))))
add('pixel_difference_clip',[V(8),V(8)],V(8),diff,
    lambda a:pack([max(0,x-y) for x,y in zip(unpack(a[0],8)[:8],unpack(a[1],8)[:8])],8),
    lambda a:execute(p1,execute(p0,*a)),[p0,p1])
# Rounded high-half sum. Modular source-width semantics including rounding.
p2=pkt('ADDHNV',A=0,B=1,D=2,W=1,ROUND=1)
def highn(b,a):
    t=V(16);u=ir.VectorType(I(8),8);x=b.add(b.add(*a),vc(t,128));x=b.trunc(b.lshr(x,vc(t,8)),u)
    return b.shuffle_vector(x,C(u,None),C(ir.VectorType(I(32),16),list(range(16))))
add('rounded_high_sum',[V(16),V(16)],V(8),highn,
    lambda a:pack([((x+y+128)&65535)>>8 for x,y in zip(*[unpack(z,16) for z in a])],8),
    lambda a:execute(p2,*a),[p2])
# Block statistics: 4x4 byte tile, four contiguous row sums/SADs.
p3=pkt('SUMGROUPV',A=0,D=1,W=0,DW=2,GROUP=1,S=0)
p4=pkt('SADGROUPV',A=0,B=1,D=2,W=0,DW=2,GROUP=1,AS=0,BS=0)
def group(b,a,sad):
    t=V(8);v=a[0]
    if sad:
        v=b.sub(minmax(b,v,a[1],True,False),minmax(b,v,a[1],False,False))
    # Explicit four-way lane columns, then vector widening and addition.
    # Avoid scalar extract chains, which give LLVM an unnecessarily poor recipe.
    cols=[]
    for j in range(4):
        cols.append(b.zext(b.shuffle_vector(v,v,C(ir.VectorType(I(32),4),list(range(j,16,4)))),V(32)))
    return b.add(b.add(cols[0],cols[1]),b.add(cols[2],cols[3]))
add('tile_row_sum',[V(8)],V(32),lambda b,a:group(b,a,False),
    lambda a:pack([sum(unpack(a[0],8)[k:k+4]) for k in range(0,16,4)],32),
    lambda a:execute(p3,*a),[p3])
add('tile_row_sad',[V(8),V(8)],V(32),lambda b,a:group(b,a,True),
    lambda a:pack([sum(abs(x-y) for x,y in zip(unpack(a[0],8)[k:k+4],unpack(a[1],8)[k:k+4])) for k in range(0,16,4)],32),
    lambda a:execute(p4,*a),[p4])
# Membership in a 16-byte dynamic set, raw dense bitmask.
p5=pkt('MATCHV.R',A=0,B=1,D=2,W=0,INV=0)
def member(b,a):
    t=V(8);acc=C(ir.VectorType(I(1),16),None)
    for j in range(16):
        y=b.shuffle_vector(a[1],a[1],C(ir.VectorType(I(32),16),[j]*16))
        acc=b.or_(acc,b.icmp_unsigned('==',a[0],y))
    return mask_pred(b,acc)
add('byte_set_membership',[V(8),V(8)],I(32),member,
    lambda a:sum((x in set(unpack(a[1],8)))<<j for j,x in enumerate(unpack(a[0],8))),
    lambda a:execute(p5,*a),[p5])
# Four IDs: frequency of each key in a four-lane block, and earlier conflict bitmap.
p6=pkt('HISTV',A=0,B=1,D=2,W=2,MODE=0)
p7=pkt('CONFLICTV',A=0,D=1,W=2)
def hist(b,a):
    r=C(V(32),None)
    for j in range(4):
        y=b.shuffle_vector(a[1],a[1],C(V(32),[j]*4))
        r=b.add(r,b.zext(b.icmp_unsigned('==',a[0],y),V(32)))
    return r
def conflict(b,a):
    xs=[ext(b,a[0],j) for j in range(4)]
    out=[]
    for j in range(4):
        r=C(I(32),0)
        for k in range(j):r=b.or_(r,b.shl(b.zext(b.icmp_unsigned('==',xs[j],xs[k]),I(32)),C(I(32),k)))
        out.append(r)
    return vec(b,V(32),out)
add('id_frequency4',[V(32),V(32)],V(32),hist,
    lambda a:pack([unpack(a[1],32).count(x) for x in unpack(a[0],32)],32),
    lambda a:execute(p6,*a),[p6],'ids')
add('duplicate_dependencies4',[V(32)],V(32),conflict,
    lambda a:pack([sum((x==y)<<k for k,y in enumerate(unpack(a[0],32)[:j])) for j,x in enumerate(unpack(a[0],32))],32),
    lambda a:execute(p7,*a),[p7],'ids')
# Moving a dynamically selected lane between vector registers via R.
p8=pkt('VEXTX',A=0,I=0,D=2,W=2,BANK=0,SIGN=0)
p9=pkt('VINSX',A=1,B=2,I=1,D=3,W=2,BANK=0)
def patch_ref(a):
    x,y,i,j=a;b=unpack(y,32);b[j]=unpack(x,32)[i];return pack(b,32)
add('dynamic_lane_transfer',[V(32),V(32),I(32),I(32)],V(32),
    lambda b,a:b.insert_element(a[1],b.extract_element(a[0],a[2]),a[3]),
    patch_ref,lambda a:execute(p9,a[1],execute(p8,a[0],i=a[2]),i=a[3]),[p8,p9],'index')
p10=pkt('CMPVL',A=0,B=1,I=0,J=1,C=1,W=2,S=1,T=0)
def cmp(b,a):
    x=b.extract_element(a[0],a[2]);y=b.extract_element(a[1],a[3])
    return b.select(b.icmp_signed('<',x,y),C(I(32),16),b.select(b.icmp_signed('==',x,y),C(I(32),32),C(I(32),64)))
def cmp_ref(a):
    x,y,i,j=a;q=signed(unpack(x,32)[i],32);r=signed(unpack(y,32)[j],32)
    return 16 if q<r else 32 if q==r else 64
add('dynamic_lane_compare',[V(32),V(32),I(32),I(32)],I(32),cmp,cmp_ref,
    lambda a:execute(p10,a[0],a[1],i=a[2],j=a[3]),[p10],'index')
# FP by-element FMA. Exact finite integer-valued test domain avoids FP exceptions.
p11=pkt('FMAV.L',A=0,B=1,E=2,D=3,FMT=2,RM=0,INDEX=2)
def fma(b,a):
    m=b.function.module;name='llvm.fma.v4f32'
    if name not in m.globals:ir.Function(m,ir.FunctionType(VF,[VF]*3),name=name)
    y=b.shuffle_vector(a[1],a[1],C(V(32),[2]*4))
    return b.call(m.globals[name],[a[0],y,a[2]])
def fma_ref(a):
    x,y,z=[struct.unpack('<4f',q.to_bytes(16,'little')) for q in a]
    return int.from_bytes(struct.pack('<4f',*[q*y[2]+r for q,r in zip(x,z)]),'little')
add('fma_selected_coefficient',[VF,VF,VF],VF,fma,fma_ref,
    lambda a:execute(p11,*a),[p11],'fp')
# Integer scalar affine transform: multiply by scalar, add compact literal.
p12=pkt('MULV.S',A=0,B=0,D=1,W=2,S=0,SAT=0,BANK=0)
p13=pkt('ADDIV',A=1,D=2,W=2,IMM=7,S=0)
def affine(b,a):
    s=vec(b,V(32),[a[1]]*4);return b.add(b.mul(a[0],s),vc(V(32),7))
add('scalar_affine4',[V(32),I(32)],V(32),affine,
    lambda a:pack([x*a[1]+7 for x in unpack(a[0],32)],32),
    lambda a:execute(p13,execute(p12,*a)),[p12,p13])
# Raw FP32 NaN/Inf membership, including signalling bit patterns.
p14=pkt('FCLASSV.R',A=0,D=0,FMT=2,SELECT=3)
def fclass(b,a):
    t=V(32);return mask_pred(b,b.icmp_unsigned('==',b.and_(a[0],vc(t,0x7f800000)),vc(t,0x7f800000)))
add('nonfinite_fp32_mask',[V(32)],I(32),fclass,
    lambda a:sum((x&0x7f800000==0x7f800000)<<k for k,x in enumerate(unpack(a[0],32))),
    lambda a:execute(p14,*a),[p14],'class')
def module(names,wrappers=False):
    m=ir.Module('sequences')
    for n in names:
        k=cases[n];fn=ir.Function(m,ir.FunctionType(k['ret'],k['types']),name=n)
        b=ir.IRBuilder(fn.append_basic_block('entry'));b.ret(k['build'](b,list(fn.args)))
        if wrappers:
            pt=ir.IntType(8).as_pointer()
            w=ir.Function(m,ir.FunctionType(ir.VoidType(),[pt]*(1+len(fn.args))),name='check_'+n)
            b=ir.IRBuilder(w.append_basic_block('entry'))
            args=[b.load(b.bitcast(p,t.as_pointer()),align=1) for p,t in zip(w.args[1:],k['types'])]
            b.store(b.call(fn,args),b.bitcast(w.args[0],k['ret'].as_pointer()),align=1);b.ret_void()
    return str(m)
def data(k,rng,c):
    d=k['domain']
    ans=[]
    for j,t in enumerate(k['types']):
        if d=='index' and j>=2:x=rng.randrange(4)
        elif d=='ids':x=pack([rng.randrange(5) for _ in range(4)],32)
        elif d=='fp':x=int.from_bytes(struct.pack('<4f',*[rng.randint(-1024,1024)/16 for _ in range(4)]),'little')
        elif d=='class':x=pack([rng.choice([0,0x80000000,0x7f800000,0xff800000,0x7fc00000,0x7f800001,rng.getrandbits(32)]) for _ in range(4)],32)
        else:x=rng.getrandbits(size(t)*8) if c%4 else pack([rng.choice([0,1,255,128,127]) for _ in range(16)],8)&((1<<(size(t)*8))-1)
        ans.append(x)
    return ans
def validate():
    l=vtest.binding();triple,tm=vtest.machine(l,'host',128)
    m=l.parse_assembly(module(cases,True));m.triple=triple;m.data_layout=str(tm.target_data);m.verify()
    e=l.create_mcjit_compiler(m,tm);e.finalize_object();rng=random.Random(20261224)
    total=0
    for n,k in cases.items():
        fn=ctypes.CFUNCTYPE(None,*([ctypes.c_void_p]*(1+len(k['types']))))(e.get_function_address('check_'+n))
        for c in range(512):
            a=data(k,rng,c);expected=k['ref'](a);got=k['zlx'](a)
            assert got==expected,(n,c,a,got,expected)
            ins=[ctypes.create_string_buffer(x.to_bytes(size(t),'little')) for x,t in zip(a,k['types'])]
            out=ctypes.create_string_buffer(size(k['ret']));fn(out,*ins)
            assert int.from_bytes(out.raw,'little')==expected,(n,c,a,out.raw.hex(),hex(expected))
            total+=1
    print(total,'decoded-packet and native LLVM value checks passed',flush=True)
    return total
def main():
    out=P/'sequence-compiled';out.mkdir(exist_ok=True)
    if len(sys.argv)>1:
        target=sys.argv[1];names=list(cases) if len(sys.argv)==2 else [sys.argv[2]]
        if len(sys.argv)>2:out=out/target/names[0];out.mkdir(parents=True,exist_ok=True)
        write_csv(out/(target+'.csv'),compile_target(target,module(names),names,out));return
    tests=validate();rows=[];failed={}
    for target in TARGETS:
        p=subprocess.run([sys.executable,__file__,target],capture_output=True,text=True)
        if p.returncode:
            failed[target]={'whole_module':p.stderr[-1000:],'kernels':{}}
            for n in cases:
                q=subprocess.run([sys.executable,__file__,target,n],capture_output=True,text=True)
                if q.returncode:failed[target]['kernels'][n]=q.stderr[-500:]
                else:rows+=list(csv.DictReader((out/target/n/(target+'.csv')).open()))
        else:rows+=list(csv.DictReader((out/(target+'.csv')).open()))
        print('sequences',target,sum(r['target']==target for r in rows),'/',len(cases),flush=True)
    write_csv(P/'sequence-target-counts.csv',rows);idx={(r['kernel'],r['target']):r for r in rows}
    results=[]
    for n,k in cases.items():
        p=k['packets'];r=dict(kernel=n,v_macros=len(p),v_bytes=sum(map(len,p)),v_ops=' '.join(f.decode(x)[0].name for x in p),v_packets=' '.join(x.hex() for x in p))
        for target in TARGETS:
            q=idx.get((n,target),{})
            for key in ('instructions','symbol_bytes','helper_calls','rvv_config'):r[target+'_'+key]=q.get(key,'')
        results.append(r)
    write_csv(P/'sequence-comparison.csv',results)
    (P/'sequence-status.json').write_text(json.dumps(dict(kernels=len(cases),value_tests=tests,records=len(rows),failed=failed),indent=2)+'\n')
if __name__=='__main__':main()
