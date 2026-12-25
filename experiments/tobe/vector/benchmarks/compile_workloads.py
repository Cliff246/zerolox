import vtest, pathlib
p=vtest.parse('workloads.vt');p.kernels={n:k for n,k in p.kernels.items() if k.V==128};p.equiv=[(a,b) for a,b in p.equiv if a in p.kernels and b in p.kernels]
vtest.compile_all(p,pathlib.Path('cross-workload'),['sse41','avx2','avx512vbmi','neon','rvv','vsx'],recipes=True)
vtest.verify(p,256,20261224,recipes=True)
