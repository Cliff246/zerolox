"""Compare fixed 128-bit blocks on multiple competing CPU profiles.
Run each compiler child separately to survive incomplete LLVM backends.
Source kernels and V counts are the current audit revision.
"""
import collections,csv,json,re,subprocess,sys
from pathlib import Path
P=Path(__file__).resolve().parent
B=P.parent
sys.path.insert(0,str(B))
import vtest
TARGETS={
 'sse41':('x86_64-unknown-linux-gnu','penryn','+sse4.1',''),
 'avx2':('x86_64-unknown-linux-gnu','haswell','',''),
 'avx512':('x86_64-unknown-linux-gnu','icelake-client','',''),
 'neon':('aarch64-unknown-linux-gnu','generic','+neon',''),
 'sve2':('aarch64-unknown-linux-gnu','generic','+neon,+sve,+sve2',''),
 'rvv':('riscv64-unknown-linux-gnu','generic-rv64','+m,+a,+f,+d,+c,+v,+zvl128b','lp64d'),
 'altivec':('powerpc-unknown-linux-gnu','g4','+altivec',''),
 'vsx':('powerpc64le-unknown-linux-gnu','pwr8','+altivec,+vsx',''),
 'msa':('mips64el-unknown-linux-gnuabi64','mips64r5','+msa,+fp64',''),
 'vis3':('sparcv9-unknown-linux-gnu','niagara4','+vis,+vis2,+vis3',''),
}
RET={'ret','retq','blr','retl','return'}
def instructions(asm,names,target):
    ins=collections.defaultdict(list);current=None
    for line in asm.splitlines():
        if re.match(r'^\w+:',line):
            current=line.split(':')[0] if line.split(':')[0] in names else None
        if line.startswith(('.Lfunc_end','.size')):current=None
        if current is None:continue
        # SPARC uses ! comments; ARM # is an immediate not a comment.
        line=line.split('//',1)[0].split('!',1)[0]
        if target not in ('neon','sve2','vis3'):line=line.split('#',1)[0]
        m=re.match(r'^\s+([a-z][a-z0-9_.]*)\s*(.*?)\s*$',line)
        if m:
            op,args=m.groups()
            if op in RET or (target=='msa' and op=='jr' and '$ra' in args):continue
            ins[current].append((op,args))
    return ins
def compile_target(target,source,names,output):
    l=vtest.binding()
    triple,cpu,features,abi=TARGETS[target]
    tm=l.Target.from_triple(triple).create_target_machine(cpu=cpu,features=features,opt=3,abiname=abi,reloc='pic',codemodel='small')
    m=l.parse_assembly(source);m.triple=triple;m.data_layout=str(tm.target_data);m.verify()
    tune=l.create_pipeline_tuning_options(speed_level=3);pb=l.create_pass_builder(tm,tune);pm=pb.getModulePassManager();pm.run(m,pb);m.verify()
    asm=tm.emit_assembly(m);(output/(target+'.s')).write_text(asm);obj=output/(target+'.o');obj.write_bytes(tm.emit_object(m))
    ins=instructions(asm,set(names),target)
    syms={}
    for line in subprocess.check_output(['readelf','-sW',str(obj)],text=True).splitlines():
        p=line.split()
        if len(p)>=8 and p[3]=='FUNC' and p[-1] in names:syms[p[-1]]=int(p[2])
    rows=[]
    for n in names:
        assert n in syms and n in ins,(target,n,'missing symbol or body')
        ops=ins[n]
        calls=sum(o in ('call','callq','bl','jal','jalr') or (o=='b' and '__' in a) for o,a in ops)
        cfg=sum(o in ('vsetivli','vsetvli','vsetvl') for o,a in ops)
        rows.append(dict(kernel=n,target=target,instructions=len(ops),symbol_bytes=syms[n],helper_calls=calls,rvv_config=cfg,mnemonics=' '.join(o for o,_ in ops)))
    return rows
def write_csv(path,rows):
    with path.open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    prog=vtest.parse(B/'workloads.vt')
    ks=[k for k in prog.kernels.values() if k.V==128]
    names=[k.name for k in ks]
    out=P/'compiled';out.mkdir(exist_ok=True)
    if len(sys.argv)>1:
        t=sys.argv[1];selected=ks if len(sys.argv)==2 else [k for k in ks if k.name==sys.argv[2]]
        selected_names=[k.name for k in selected]
        if len(sys.argv)>2:out=out/t/sys.argv[2];out.mkdir(parents=True,exist_ok=True)
        # Native intrinsics already provided by vtest for supported target profiles.
        recipe={'avx512':'avx512vbmi','sve2':'neon'}.get(t,t)
        rows=compile_target(t,vtest.build(selected,recipe),selected_names,out)
        write_csv(out/(t+'.csv'),rows);return
    rows=[];failed={}
    for t in TARGETS:
        p=subprocess.run([sys.executable,__file__,t],capture_output=True,text=True)
        if p.returncode:
            failed[t]={'whole_module':p.stderr[-1000:],'kernels':{}}
            d=[]
            for n in names:
                q=subprocess.run([sys.executable,__file__,t,n],capture_output=True,text=True)
                if q.returncode:failed[t]['kernels'][n]=q.stderr[-500:]
                else:d+=list(csv.DictReader((out/t/n/(t+'.csv')).open()))
            rows+=d
            print('isolated',t,len(d),'of',len(names),'kernels',flush=True);continue
        d=list(csv.DictReader((out/(t+'.csv')).open()));rows+=d
        print('compiled',t,len(d),flush=True)
    write_csv(P/'workload-target-counts.csv',rows)
    v={r['kernel']:r for r in csv.DictReader((B/'v-workload-counts-opt-imm-audit.csv').open())}
    idx={(r['kernel'],r['target']):r for r in rows}
    good=[t for t in TARGETS if any(r['target']==t for r in rows)]
    joined=[]
    for n in names:
        r=dict(kernel=n,v_macros=v[n]['macros'],v_bytes_ex_return=v[n]['bytes_without_return'],v_literal_bytes=v[n]['literal_pool_bytes'])
        for t in good:
            q=idx.get((n,t),{})
            for k in ('instructions','symbol_bytes','helper_calls','rvv_config'):r[t+'_'+k]=q.get(k,'')
        joined.append(r)
    write_csv(P/'workload-comparison.csv',joined)
    (P/'workload-status.json').write_text(json.dumps(dict(kernels=len(ks),targets=good,failed=failed,records=len(rows)),indent=2)+'\n')
if __name__=='__main__':main()
