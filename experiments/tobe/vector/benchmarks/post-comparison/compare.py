"""Post-aware V lowering versus existing lowering and ten other ISAs.
Memory ABI modeled as in the previous lab, no new instructions.
"""
from pathlib import Path
import sys,csv,json,random,subprocess,collections
P=Path(__file__).resolve().parent
B=P.parent
sys.path[:0]=[str(B),str(B/'cross-isa')]
import vtest as vt
from workload_map import Block,optimize,optimize_immediates,optimize_post
from compare_workloads import TARGETS,compile_target,write_csv
def main():
    prog=vt.parse(B/'post-workloads.vt');ks=list(prog.kernels.values());names=list(prog.kernels)
    out=P/'compiled';out.mkdir(exist_ok=True)
    if len(sys.argv)>1:
        t=sys.argv[1];selected=ks if len(sys.argv)==2 else [prog.kernels[sys.argv[2]]]
        ns=[k.name for k in selected]
        if len(sys.argv)>2:out=out/t/ns[0];out.mkdir(parents=True,exist_ok=True)
        recipe={'avx512':'avx512vbmi','sve2':'neon'}.get(t,t)
        write_csv(out/(t+'.csv'),compile_target(t,vt.build(selected,recipe),ns,out));return
    native,_=vt.verify(prog,512,20261224,recipes=True)
    results=[];packets={};tests=0
    for original in ks:
        base=Block(optimize_immediates(optimize(original)),True)
        ordinary=Block(optimize_immediates(optimize_post(optimize(original),allow_post=False)),True)
        post=Block(optimize_immediates(optimize_post(optimize(original))),True)
        rng=random.Random(20261224)
        for j in range(1024):
            a=vt.gen_args(rng,original,j)
            if j%16==0:
                # Directed integer endpoints and FP signed zero where applicable.
                for i,arg in enumerate(original.args):
                    if arg.t.fp:
                        a[i]=[0.,-0.,1.,-1.]
            want=[vt.encode(x,original.types[n]) for x,n in zip(vt.ref(original,a),original.outs)]
            for b in (base,ordinary,post):
                got=[vt.encode(x,original.types[n]) for x,n in zip(b.run(a),original.outs)]
                assert got==want,(original.name,j,a,b.steps,got,want)
                tests+=1
        def size(b):return sum(x[1] for x in b.steps)
        def compute(b):return sum(x[0] not in ('LDV','STV') and not x[0].startswith('STORE_') for x in b.steps)
        results.append(dict(kernel=original.name,baseline_macros=len(base.steps),ordinary_macros=len(ordinary.steps),new_macros=len(post.steps),baseline_bytes=size(base),ordinary_bytes=size(ordinary),new_bytes=size(post),baseline_nonmemory=compute(base),ordinary_nonmemory=compute(ordinary),new_nonmemory=compute(post),post_ops=' '.join(x[0] for x in post.steps if '.POST' in x[0]),packets=' '.join(x[0] for x in post.steps)))
        packets[original.name]=dict(baseline=[dict(op=n,bytes=s,fields=f,encoding=p.hex() if p else None) for n,s,f,p in base.steps],ordinary=[dict(op=n,bytes=s,fields=f,encoding=p.hex() if p else None) for n,s,f,p in ordinary.steps],optimized=[dict(op=n,bytes=s,fields=f,encoding=p.hex() if p else None) for n,s,f,p in post.steps])
    print(tests,'packet/reference execution checks passed',flush=True)
    (P/'post-packets.json').write_text(json.dumps(packets,indent=1)+'\n')
    rows=[];failed={}
    for t in TARGETS:
        q=subprocess.run([sys.executable,__file__,t],capture_output=True,text=True)
        if q.returncode:
            failed[t]={'whole_module':q.stderr[-1000:],'kernels':{}}
            for n in names:
                p=subprocess.run([sys.executable,__file__,t,n],capture_output=True,text=True)
                if p.returncode:failed[t]['kernels'][n]=p.stderr[-500:]
                else:rows+=list(csv.DictReader((out/t/n/(t+'.csv')).open()))
        else:rows+=list(csv.DictReader((out/(t+'.csv')).open()))
        print('compiled',t,sum(r['target']==t for r in rows),'/',len(names),flush=True)
    ix={(r['kernel'],r['target']):r for r in rows}
    for r in results:
        for t in TARGETS:
            for key in ('instructions','symbol_bytes','helper_calls','rvv_config'):
                r[t+'_'+key]=ix.get((r['kernel'],t),{}).get(key,'')
    write_csv(P/'post-comparison.csv',results);write_csv(P/'target-counts.csv',rows)
    (P/'status.json').write_text(json.dumps(dict(kernels=len(ks),native_checks=native,packet_checks=tests,records=len(rows),failed=failed),indent=2)+'\n')
if __name__=='__main__':main()
