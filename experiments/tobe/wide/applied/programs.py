"""Hand-lowered W kernels. Registers w20..w23 are scalar return values."""
from dataclasses import dataclass

@dataclass
class Kernel:
    name: str
    domain: str
    outputs: int
    code: str
    baseline: str = ''
    short_guard: str = ''

kernels = []
def kernel(name, domain, outputs, code, baseline='', short_guard=''):
    kernels.append(Kernel(name, domain, outputs, code.strip(), baseline.strip(), short_guard.strip()))

kernel('discriminant','ddd',1,'''
fmul.f64 w8,w1,w1,c0
fmul.f64 w9,w0,w29,c0
fma w9,w2,w8,w20,1
''')  # w29 = -4.0
kernel('horner','dddd',1,'''
fma w0,w3,w1,w8,1
fma w8,w3,w2,w20,1
''')
# Monic integral quadratics up to |b|=127, |c|=4096. Return exact doubled
# roots only when the nonnegative discriminant is a perfect square.
roots = ['movew w20,w31','movew w21,w31','movew w22,w31','fmul.f64 w8,w0,w0,c0','fma w29,w1,w8,w9,1',
         'fcmp.f64 w9,w31,c1','bc c1,4,#end',
         'movew w11,w31']
for j in reversed(range(8)):
    # Trial root bit j; convert to FP for exact squaring over this domain.
    roots += [f'get t0,{1<<j}','movein w12,t0','orw w11,w12,w13,5,c0',
              'movez t0,w13','itof.f64.u w14,t0','fmul.f64 w15,w14,w14,c0',
              'fcmp.f64 w15,w9,c1', 'selm w13,w11,w11,c1,19,0']
roots += ['movez t0,w11','itof.f64.u w14,t0','fmul.f64 w15,w14,w14,c0',
          'fcmp.f64 w15,w9,c1','bc.not c1,5,#end','movew w20,w30',
          'ftoi.f64.s t0,w0','movein w12,t0','bfextw w12,w12,5,c0,0,32,1',
          'negwu w12,w0,w13,3,1,c0','subwu w13,w11,w21,3,1,c0',
          'addwu w13,w11,w22,3,1,c0','end:']
kernel('monic_roots','roots',3,'\n'.join(roots))
kernel('positive_bus','ff',1,'faddpos w0,w1,w20,0,0,c0',
       'fadd.f32 w20,w0,w1,c1\nselw w20,w31,w20,c1,lt')
kernel('limited_gain','fff',1,'fmulpost w0,w1,w2,w2,w20,0,0,c0,4',
       'fmul.f32 w20,w0,w1,c0\nfcmp.f32 w20,w2,c1\nselw w20,w2,w20,c1,gt')
kernel('feedback','ffd',1,'fmamix w0,w1,w2,w20,0,0,1,1,0,c0',
       'fcvt.f64.f32 w8,w0\nfcvt.f64.f32 w9,w1\nfma w8,w9,w2,w20,1')
kernel('biquad','ffffffff',3,'''
fma w0,w1,w6,w20,0
fma w2,w0,w7,w8,0
xorw w4,w27,w9,3,c0
fma w9,w20,w8,w21,0
fmul.f32 w10,w3,w0,c0
xorw w5,w27,w9,3,c0
fma w9,w20,w10,w22,0
''')
kernel('fir8','fir',1,'movew w20,w31\n'+'\n'.join(
    line for i in range(8) for line in
    [f'qmul15 w{i},w{i+8},w16,c0','bfextw w16,w16,5,c0,0,16,1',
     'addwu w20,w16,w20,3,1,c0']))
kernel('mid_side','ff',2,'''
fadd.f32 w8,w0,w1,c0
fsub.f32 w9,w0,w1,c0
fmul.f32 w20,w8,w28,c0
fmul.f32 w21,w9,w28,c0
''')
kernel('magnitude2','dd',1,'fmul.f64 w8,w1,w1,c0\nfma w0,w0,w8,w20,1')
kernel('pcm_normalize','pcm',1,'''
bfextw w0,w8,3,c0,0,16,1
movez t0,w8
itof.f32.s w9,t0
fmul.f32 w20,w9,w26,c0
''')

for opname, gated, controller in [('add','gated_mix','integrate'),('sub','gated_delta','remove_bias'),
                                   ('neg','polarity','reverse_phase'),('abs','gated_peak','rectify')]:
    unary = opname in ('neg','abs')
    b = 'w0' if unary else 'w1'
    bd = 0 if unary else 9
    basic=f'{opname}wu w0,{b},w20,1,1,c2'
    for rich,name in [(False,gated),(True,controller)]:
        prep='movew w20,w3\n'
        prep+=('cmpwu w2,w31,w0,3,0,c1' if rich else 'pcmpw w2,w31,c1,3,0,4')+'\n'
        mode='gc' if rich else 'gp'
        guard=f'{opname}{mode} w0,{b},w20,9,{bd},9,c1,'+('20,0,c2,34' if rich else '0,0,c2')
        alt=prep+f'bc.not c1,{6 if rich else 0},#done\n'+basic+'\ndone:\n'
        tail='\nselp w30,w31,w21,c2,0,0' if rich else ''
        if rich:alt+='selm w30,w31,w21,c2,34,0'
        short = ''
        if rich:
            short = (f'movew w20,w3\npcmpw w2,w31,c1,3,0,4\n'
                     f'{opname}gp w0,{b},w20,9,{bd},9,c1,0,0,c2\n'
                     'selm w30,w31,w21,c2,34,0')
        kernel(name,'control',1+rich,prep+guard+tail,alt,short)

for name,op,mask,bound in [('release_floor','sub',1,31),('ceiling_mix','add',4,2),
                            ('inverted_ceiling','neg',4,2),('bounded_peak','abs',4,2)]:
    b='w0' if op in ('neg','abs') else 'w1'
    kernel(name,'control',1,f'{op}postcmp w0,{b},w{bound},w{bound},w20,1,1,c0,{mask},0',
           f'{op}wu w0,{b},w20,1,1,c0\npcmpw w20,w{bound},c1,1,1,{mask}\nselp w{bound},w20,w20,c1,0,0')
for name,op in [('checked_cursor','add'),('checked_debit','sub')]:
    kernel(name,'raw',1,f'movew w20,w3\n{op}keepw w0,w1,w20,3,0,c0',
           f'{op}wu w0,w1,w20,3,0,c1\nselw w20,w3,w20,c1,carry')
for name,op in [('narrow_mix','add'),('narrow_delta','sub')]:
    kernel(name,'control',1,f'{op}postx w0,w1,w2,w20,9,9,8,c0')
for name,op in [('first_channel','ctzw'),('redundant_sign','clsw'),('active_low','notw')]:
    kernel(name,'raw',1,f'{op} w0,w20,5,c0')
for name,op in [('agreement','xnorw'),('permitted','ornw')]:
    kernel(name,'raw',1,f'{op} w0,w1,w20,5,c0')

def fft(n, precision):
    """Unrolled forward radix-2 DIT; load input, twiddles and store output."""
    size=precision//8
    lines=[]
    for i in range(n):
        j=int(format(i,f'0{n.bit_length()-1}b')[::-1],2)
        for part in (0,1):
            lines += [f'ldw.{precision} w0,[t0,{(2*j+part)*size}]',
                      f'stw.{precision} w0,[t1,{(2*i+part)*size}]']
    span=2
    while span<=n:
        for start in range(0,n,span):
            for k in range(span//2):
                a=(start+k)*2*size
                b=a+span*size
                t=k*n//span*2*size
                for reg,base,off in [(0,'t1',a),(1,'t1',a+size),(2,'t1',b),(3,'t1',b+size)]:
                    lines.append(f'ldw.{precision} w{reg},[{base},{off}]')
                if k:
                    lines.extend([f'ldw.{precision} w4,[t2,{t}]',f'ldw.{precision} w5,[t2,{t+size}]'])
                    for dst,x,y in [(6,2,4),(7,3,5),(8,2,5),(9,3,4)]:
                        lines.append(f'fmul.f{precision} w{dst},w{x},w{y},c0')
                    lines.extend([f'fsub.f{precision} w2,w6,w7,c0',f'fadd.f{precision} w3,w8,w9,c0'])
                for reg,x,y,op,off in [(4,0,2,'fadd',a),(5,1,3,'fadd',a+size),
                                        (6,0,2,'fsub',b),(7,1,3,'fsub',b+size)]:
                    lines.extend([f'{op}.f{precision} w{reg},w{x},w{y},c0',
                                  f'stw.{precision} w{reg},[t1,{off}]'])
        span*=2
    return '\n'.join(lines)

kernel('sensor_interval','sensor',1,'''
movew w20,w3
fcmpm.f64 w0,w0,c1,0x3000
bcm c1,0x3000,#done
pcmp3f w1,w0,w2,c1,1,1,1,3,3,8,1
selp w0,w3,w20,c1,0,0
done:
''')
kernel('peak_hold','control',1,'''
abswu w0,w0,w8,1,1,c0
cmpwu w8,w1,w0,1,0,c1
selw w20,w8,w1,c1,gt
''')
kernel('packed_invert','raw',1,'movew w20,w0\nnegw.s w20:16hi,w0:16hi,c0')
kernel('choose_pcm','raw',1,'cmpw.s w0:16lo,w1:16hi,c1\nselw w20,w0,w1,c1,gt')
for name,op,af,bf in [('rounded_bus','fadd',32,64),('rounded_residual','fsub',64,32),
                        ('rounded_gain','fmul',64,32)]:
    kernel(name,'fd' if af==32 else 'df',1,f'{op}.mix.rne w20:f32,w0:f{af},w1:f{bf}')
kernel('probability_band','band',1,'''
movew w20,w3
pcmp3f w0,w1,w2,c1,1,1,1,3,1,8,1
bcpat c1,6,6,1,#done
get t0,2
movein w20,t0
done:
''')
kernel('fp_meter','meter',2,'''
fmul.f32 w20,w0,w1,c1
bcmg c1,51,1,#finite
movew w20,w31
finite:
rdexc t0
movein w21,t0
''')
# Competing conditional block schedules. Keep exactly the same inputs and outputs.
for density in ('sparse','dense'):
    prep=['pcmpw w2,w31,c1,3,0,4']+[f'movew w{20+i},w{4+i}' for i in range(4)]
    guarded=[f'addgp w{4+i},w1,w{20+i},9,9,9,c1,0,0,c0' for i in range(4)]
    branched=['bc.not c1,0,#done']+[f'addwu w{4+i},w1,w{20+i},1,1,c0' for i in range(4)]+['done:']
    kernel('quad_update_'+density,density,4,'\n'.join(prep+guarded),'\n'.join(prep+branched))

kernel('phase_wrap_tick','phase',2,'''
movew w20,w3
addwu w0,w1,w8,3,0,c1
subgc w4,w5,w20,9,0,9,c1,36,0,c2,34
selp w30,w31,w21,c2,0,0
''','''
movew w20,w3
addwu w0,w1,w8,3,0,c1
movew w21,w31
bc.not c1,10,#done
subw.u w20:16lo,w4:16lo,w5:8lo,c0
bfextw w20,w21,5,c0,15,1,0
done:
''')

def callback(spill):
    # Caller predicate survives a helper whose local result convention uses C1.
    save='cpush c1' if spill else 'cmov c3,c1'
    restore='cpop c1' if spill else 'cmov c1,c3'
    return f"""
get sp,1024
pcmpw w0,w31,c1,1,1,1
pcmpw w2,w31,c2,3,0,4
bcall21 #sample
selp w3,w31,w21,c1,0,0
b #end
sample:
{save}
cclr c1
bc.not c2,0,#report
cmpw.s w0:16lo,w1:16lo,c1
report:
cmov t0,c1
movein w20,t0
{restore}
jret a0
end:
"""
kernel('sample_callback','control',2,callback(True),callback(False))

def audio_block(n):
    lines=[]
    for i in range(n):
        lines.extend([f'ldw.32 w0,[t0,{4*i}]','fma w0,w1,w6,w8,0',
                      'fma w0,w2,w7,w9,0','fma w8,w4,w9,w6,0',
                      'fmul.f32 w10,w3,w0,c0','fma w8,w5,w10,w7,0',
                      f'stw.32 w8,[t1,{4*i}]'])
    return '\n'.join(lines)
