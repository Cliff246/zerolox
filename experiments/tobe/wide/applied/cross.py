"""Generate typed scalar entry points and an executable differential test corpus.
Run as python -m experiments.tobe.wide.applied.cross OUT.
Records are 32-bit kernel ID plus 96 little-endian uint64 slots. Outputs are
full 528-byte blocks, zero padded. Run each target with corpus.bin on stdin.
"""
import csv
import math
import random
import struct
import sys
from collections import Counter
from pathlib import Path
from .programs import kernels, fft, audio_block
from .run import Machine, ZLX3_V2, assemble, execute, inputs, fpbits

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(20261206)
reference = Path(__file__).with_name('kernels.c').read_text()
# Inline the pointer-based reference into each measured register-ABI function.
reference = reference.replace('void ', 'static inline __attribute__((always_inline)) void ')
# Clang on both targets implements int16_t conversion as signed low-half extraction.
reference = reference.replace('unsigned t=u&65535; return t>=32768 ? (int)t-65536 : (int)t;', 'return (int16_t)u;')
src = [reference, '#define ENTRY __attribute__((noinline,used))']
metrics = []
arms = []
names = []
corpus = (out/'corpus.bin').open('wb')
oracle = (out/'expected.bin').open('wb')

def emit(i, payload, expected):
    corpus.write(struct.pack('<I', i) + payload.ljust(768, b'\0'))
    oracle.write(expected.ljust(528, b'\0'))

types = {'u':'U','d':'double','f':'float'}
pack = {'u':'','f':'fb','d':'db'}
unpack = {'u':'','f':'f','d':'d'}
for i,k in enumerate(kernels):
    name = 'quad_update' if k.domain in ('sparse','dense') else k.name
    dom = k.domain
    args = (dom if set(dom)<=set('fd') else {'roots':'dd','sensor':'dddd','pcm':'u',
        'band':'dddu','meter':'ff','fir':'u'*16,'phase':'u'*6,
        'dense':'u'*8,'sparse':'u'*8}.get(dom,'uuuu'))
    result = ({'discriminant':'d','horner':'d','positive_bus':'f','limited_gain':'f',
       'feedback':'d','biquad':'fff','mid_side':'ff','magnitude2':'d','pcm_normalize':'f',
       'rounded_bus':'f','rounded_residual':'f','rounded_gain':'f','sensor_interval':'d'}
       .get(name,'u'*k.outputs))
    params = ', '.join(f'{types[t]} a{j}' for j,t in enumerate(args))
    raw = ', '.join(f'{pack[t]}(a{j})' for j,t in enumerate(args))
    returned = ', '.join(f'{unpack[t]}(y[{j}])' for j,t in enumerate(result))
    tag='result_'+name
    if name not in names:
        if len(result)>1:
            src.append('typedef struct { '+''.join(f'{types[t]} r{j};' for j,t in enumerate(result))+' } '+tag+';')
        else: tag=types[result]
        src.append(f'ENTRY {tag} reg_{name}({params}) {{ U x[]={{ {raw} }}, y[{len(result)}]; {name}(x,y); return ({tag}){{ {returned} }}; }}')
    passed=', '.join(f'{unpack[t]}(x[{j}])' for j,t in enumerate(args))
    arms.append(f'case {i}: {{ __auto_type r=reg_{name}({passed}); '+''.join(
        f'y[{j}]={pack[t]}('+('r' if len(result)==1 else f'r.r{j}')+');' for j,t in enumerate(result))+' break; }')
    names.append(name)
    code=assemble(k.code)
    retired = 0
    for j in range(256):
        x=inputs(dom,j,rng)
        y,count=execute(code,x,k.outputs,Counter(),Counter())
        retired += count
        emit(i,struct.pack('<'+'Q'*len(x),*x),struct.pack('<'+'Q'*len(y),*y))

    metrics.append((k.name,256,len(code),retired/256))

def stream_cases(name,code,n,w,extra,audio=False):
    idx=len(names)
    names.append(name)
    fmt='f' if w==32 else 'd'
    def blob(vals):return struct.pack('<'+fmt*len(vals),*vals)
    retired = 0
    for j in range(64):
        values=([0.]*n if j==0 else [1.]+[0.]*(n-1) if j==1 else
                [(-1.)**k for k in range(n)] if j==2 else [rng.uniform(-1,1) for _ in range(n)])
        state=([rng.uniform(-1,1),rng.uniform(-1,1)] if audio and j>=3 else [0.,0.]) if audio else extra
        data,side=blob(values),blob(state)
        cpu=Machine(code,ZLX3_V2,memory_size=8192)
        cpu.registers[8:11]=[4096,4608,5120]
        cpu.memory[4096:4096+len(data)]=data
        cpu.memory[5120:5120+len(side)]=side
        if audio:cpu.wide.registers[1:8]=[fpbits(v,32) for v in (.25,.125,.0625,.75,-.25,*state)]
        cpu.run()
        retired += cpu.retired
        ans=bytes(cpu.memory[4608:4608+len(data)])
        if audio:ans+=struct.pack('<II',*cpu.wide.registers[6:8])
        emit(idx,data+side,ans)
    metrics.append((name,64,len(code),retired/64))
    typ='float' if audio or w==32 else 'double'
    arms.append(f'case {idx}: {{ {typ} in[{n}],side[{len(state)}],res[{n}]; memcpy(in,x,sizeof in); memcpy(side,(char*)x+sizeof in,sizeof side); reg_{name}(in,res,side); memcpy(y,res,sizeof res); '+('memcpy((char*)y+sizeof res,side,sizeof side);' if audio else '')+' break; }')

src.append('ENTRY void reg_biquad_block64(float *restrict x,float *restrict y,float *restrict s){\n#pragma clang loop unroll(full)\nfor(int i=0;i<64;i++) filter_block(x+i,y+i,1,s);}')
stream_cases('biquad_block64',assemble(audio_block(64)),64,32,[],True)
for n in (8,16):
    for w in (32,64):
        name=f'fft{n}_fp{w}'
        t='float' if w==32 else 'double'
        src.append(f'ENTRY void reg_{name}({t} *restrict x,{t} *restrict y,{t} *restrict tw){{')
        for j in range(n):
            rev=int(f'{j:0{n.bit_length()-1}b}'[::-1],2)
            src.append(f'y[{2*j}]=x[{2*rev}]; y[{2*j+1}]=x[{2*rev+1}];')
        span=2
        while span<=n:
            for start in range(0,n,span):
                for k in range(span//2):
                    a=2*(start+k); b=a+span; tw=2*(k*n//span)
                    src.append(f'{{ {t} ar=y[{a}],ai=y[{a+1}],br=y[{b}],bi=y[{b+1}];')
                    if k:src.append(f'{t} re=br*tw[{tw}]-bi*tw[{tw+1}], im=br*tw[{tw+1}]+bi*tw[{tw}];br=re;bi=im;')
                    src.append(f'y[{a}]=ar+br;y[{a+1}]=ai+bi;y[{b}]=ar-br;y[{b+1}]=ai-bi;}}')
            span*=2
        src.append('}')
        tw=[fn(-2*math.pi*j/n) for j in range(n//2) for fn in (math.cos,math.sin)]
        stream_cases(name,assemble(fft(n,w)),2*n,w,tw)
src.extend(['#include <stdio.h>','int main(void){uint32_t id; U x[96], y[66]; while(fread(&id,4,1,stdin)==1){ if(fread(x,sizeof x,1,stdin)!=1)return 2; memset(y,0,sizeof y);switch(id){',*arms,'default:return 3;} if(fwrite(y,sizeof y,1,stdout)!=1)return 4;} return ferror(stdin)||fflush(stdout); }'])
(out/'bench.c').write_text('\n'.join(src)+'\n')
(out/'names.txt').write_text('\n'.join(names)+'\n')

with (out/'zlx.csv').open('w') as report:
    writer=csv.writer(report)
    writer.writerow(('kernel','cases','zlx_bytes','zlx_mean_instructions'))
    writer.writerows(metrics)
