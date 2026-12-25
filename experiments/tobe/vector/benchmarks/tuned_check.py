import ctypes as c,random,re,csv,subprocess
from pathlib import Path
P=Path(__file__).resolve().parent
lib=c.CDLL(str(P/'tuned_x86.so'));rng=random.Random(816)
def arr(t,vs):return (t*len(vs))(*vs)
u8=c.c_uint8;i16=c.c_int16;u32=c.c_uint32;u64=c.c_uint64;i64=c.c_int64;f32=c.c_float
checks=0
for i in range(4096):
 a=[rng.randrange(256) for _ in range(16)];b=[rng.randrange(256) for _ in range(16)];z=[rng.randrange(256) for _ in range(16)];aa,bb,zz=[arr(u8,x) for x in (a,b,z)]
 d=u64();lib.tuned_sad(c.byref(d),aa,bb);assert d.value==sum(abs(x-y) for x,y in zip(a,b));checks+=1
 d=u64();lib.tuned_hamming(c.byref(d),aa,bb);assert d.value==sum((x^y).bit_count() for x,y in zip(a,b));checks+=1
 k=rng.randrange(256);d=u32();lib.tuned_byte_search(c.byref(d),aa,u8(k));assert d.value==next((j for j,x in enumerate(a) if x==k),16);checks+=1
 d=u32();lib.tuned_newline_count(c.byref(d),aa);assert d.value==a.count(10);checks+=1
 d=arr(u8,[0]*16);lib.tuned_lookup(d,aa,bb);assert list(d)==[a[x] if x<16 else 0 for x in b];checks+=1
 d=arr(u8,[0]*16);lib.tuned_rgba(d,aa);assert list(d)==[a[j] for i0 in range(0,16,4) for j in (i0+2,i0+1,i0,i0+3)];checks+=1
 d=arr(u8,[0]*16);lib.tuned_png_average(d,aa,bb,zz);left=(a+b)[12:28];assert list(d)==[(x-(l+q)//2)&255 for x,l,q in zip(b,left,z)];checks+=1
 def q15():return rng.choice([-32768,-32767,-1,0,1,32767]) if i%3==0 else rng.randrange(-32768,32768)
 a,b=([q15() for _ in range(8)] for _ in range(2))
 if i==0:a=b=[-32768]*8
 d=i64();lib.tuned_q15_dot(c.byref(d),arr(i16,a),arr(i16,b));assert d.value==sum(x*y for x,y in zip(a,b));checks+=1
 vals=[[rng.uniform(-10,10) for _ in range(4)] for z0 in range(4)]
 aa,ab,ba,bb=[arr(f32,x) for x in vals];d=u32();lib.tuned_aabb(c.byref(d),aa,ab,ba,bb);assert d.value==sum(int(x<=w and z<=y)<<j for j,(x,y,z,w) in enumerate(zip(aa,ab,ba,bb)));checks+=1
r=[];n=None
for line in (P/'tuned_x86.s').read_text().splitlines():
 m=re.match(r'^[0-9a-f]+ <(tuned_\w+)>:',line)
 if m:
    n={'function':m.group(1),'instructions_without_return':0};r.append(n);continue
 if n:
    m=re.match(r'^\s*[0-9a-f]+:\s+(?:[0-9a-f]{2}\s+)+(\w+)',line)
    if m and m.group(1) not in ('ret','retq','nop','nopl','nopw','data16','xchg'):n['instructions_without_return']+=1
    if m and m.group(1) in ('ret','retq'):n=None
sizes={}
for l in subprocess.check_output(['nm','-S',str(P/'tuned_x86.o')],text=True).splitlines():
 a=l.split()
 if len(a)==4 and a[3].startswith('tuned_'):sizes[a[3]]=int(a[1],16)
for x in r:x['symbol_bytes_including_return']=sizes[x['function']]
with (P/'tuned_x86.csv').open('w') as f:
 wr=csv.DictWriter(f,fieldnames=list(r[0]));wr.writeheader();wr.writerows(r)
print('Target-aware AVX2 checks passed:',checks);print(r)
