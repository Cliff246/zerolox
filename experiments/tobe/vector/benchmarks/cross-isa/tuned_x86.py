"""Actual x86 intrinsics avoid confusing LLVM generic lowering with ISA limits."""
import subprocess,re,ctypes,random,csv
from operation_sequences import P,cases,data,size
from compare_workloads import write_csv
names=['tile_row_sum','tile_row_sad','byte_set_membership','duplicate_dependencies4','nonfinite_fp32_mask']
src=P/'tuned_x86.c';obj=P/'tuned_x86.o';so=P/'tuned_x86.so'
flags=['gcc','-O3','-march=icelake-client']
subprocess.run(flags+['-c',str(src),'-o',str(obj)],check=True)
subprocess.run(flags+['-shared','-fPIC',str(src),'-o',str(so)],check=True)
asm=subprocess.check_output(['objdump','-d','--no-show-raw-insn',str(obj)],text=True);(P/'tuned_x86.s').write_text(asm)
sym={}
for line in subprocess.check_output(['readelf','-sW',str(obj)],text=True).splitlines():
    p=line.split()
    if len(p)>=8 and p[3]=='FUNC' and p[-1] in names:sym[p[-1]]=int(p[2])
ops={n:[] for n in names};current=None
for line in asm.splitlines():
    m=re.match(r'^[0-9a-f]+ <([^>]+)>:',line)
    if m:current=m[1];continue
    if current not in names:continue
    m=re.match(r'^\s*([0-9a-f]+):\s+([a-z][a-z0-9]*)(?:\s|$)',line)
    if m and int(m[1],16)>=0:
        op=m[2]
        if op not in ('ret','retq','nop','nopl','nopw','data16','cs','xchg'):ops[current].append(op)
# Use actual CPUID features to avoid illegal instructions on unsupported hosts.
import vtest
l=vtest.binding();feat=l.get_host_cpu_features();run=all(feat.get(k,False) for k in ('avx512f','avx512vl','avx512cd','avx512dq','avx512vnni','sse4.2'))
rng=random.Random(20261225);rows=[]
lib=ctypes.CDLL(str(so)) if run else None
for n in names:
    k=cases[n];count=0
    if run:
        fn=getattr(lib,'check_'+n);fn.argtypes=[ctypes.c_void_p]*(len(k['types'])+1);fn.restype=None
        for i in range(1024):
            a=data(k,rng,i);out=ctypes.create_string_buffer(size(k['ret']));ins=[ctypes.create_string_buffer(x.to_bytes(size(t),'little')) for x,t in zip(a,k['types'])]
            fn(out,*ins);assert int.from_bytes(out.raw,'little')==k['ref'](a),(n,a,out.raw.hex(),hex(k['ref'](a)));count+=1
    rows.append(dict(kernel=n,instructions=len(ops[n]),symbol_bytes=sym[n],mnemonics=' '.join(ops[n]),native_value_tests=count))
write_csv(P/'tuned-x86-counts.csv',rows)
print(rows)
