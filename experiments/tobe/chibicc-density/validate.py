import ctypes as C,sys,random
from pathlib import Path
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'assembler'))
BASE=str(HERE/'baseline.zlx')
OPT=str(HERE/'optimized.zlx')
from syntax import assemble
from image import build_image
from linker import link
class CPU(C.Structure):_fields_=[('r',C.c_uint32*32),('pc',C.c_uint32)]
class Mem(C.Structure):_fields_=[('buf',C.POINTER(C.c_uint8)),('size',C.c_uint64)]
class Machine(C.Structure):_fields_=[('cpu',C.POINTER(CPU)),('mem',C.POINTER(Mem))]
e=C.CDLL(str(HERE/'emu.so'));e.ZLX_EMU_init_Machine.restype=C.POINTER(Machine);e.ZLX_EMU_step_Machine.argtypes=[C.POINTER(Machine)];e.ZLX_EMU_free_Machine.argtypes=[C.POINTER(Machine)]
m=e.ZLX_EMU_init_Machine();cpu=m.contents.cpu.contents;ram=m.contents.mem.contents.buf
regs=[14,15,16,17,18,19,20,21,22,23,4,6,5,7]
def word(op,d,w,mask):return ((op<<6)|(d<<1)).to_bytes(2,'little')+(((mask>>9)<<11)|(w<<9)|(mask&511)).to_bytes(2,'little')
for w in range(3):
 for mask in range(16384):
  sp=0x80000;cpu.pc=0
  for r in range(32):cpu.r[r]=0x12345600+r
  cpu.r[0]=0;cpu.r[2]=sp
  C.memmove(ram,word(0x3b,24,w,mask)+word(0x3c,25,w,mask),8)
  e.ZLX_EMU_step_Machine(m)
  assert cpu.r[24]==0x12345601 and cpu.r[2]==sp-mask.bit_count()*(1<<w)
  for r in regs:cpu.r[r]=0
  e.ZLX_EMU_step_Machine(m)
  assert cpu.r[25]==0x12345601 and cpu.r[2]==sp
  for i,r in enumerate(regs):assert cpu.r[r]==((0x12345600+r)&((1<<(8<<w))-1) if mask>>i&1 else 0)
print('stack14 exhaustive roundtrip',3*16384)
for f in [BASE,OPT]:
 o=assemble(open(f).read(),'test');l,s=link(o);b=build_image(o);print(f,sum(x[1] for x in l),len(b),s['Ltokenize'])
e.ZLX_EMU_free_Machine(m)
import struct,re
@lru_cache(maxsize=2)
def image(f):
 o=assemble(open(f).read(),'test');l,s=link(o);return build_image(o),{k:v['value'] for k,v in s.items()}
def run(f,source):
 b,labels=image(f)
 m=e.ZLX_EMU_init_Machine();cpu=m.contents.cpu.contents;ram=m.contents.mem.contents.buf;addr=C.addressof(ram.contents);C.memset(ram,0,1048576);C.memmove(ram,b,len(b))
 def read(p,n=4):return int.from_bytes(C.string_at(addr+p,n),'little')
 def write(p,v,n=4):C.memmove(addr+p,int(v&((1<<(8*n))-1)).to_bytes(n,'little'),n)
 def string(p):return C.string_at(addr+p)
 heap=0x20000;trace=[];output=[]
 def alloc(n):
  nonlocal heap
  p=heap;heap+=(n+3)&~3;return p
 def host(name):
  a=list(cpu.r[24:32]);p,q,n=a[:3];v=0
  if name=='Lcalloc':v=alloc(p*q)
  elif name=='Lstrlen':v=len(string(p))
  elif name=='Lmemcmp':v=(C.string_at(addr+p,n)>C.string_at(addr+q,n))-(C.string_at(addr+p,n)<C.string_at(addr+q,n))
  elif name=='Lstrncmp':v=(string(p)[:n]>string(q)[:n])-(string(p)[:n]<string(q)[:n])
  elif name=='Lstrndup':
   v=alloc(q+1);C.memmove(addr+v,string(p)[:q]+b'\0',min(q,len(string(p)))+1)
  elif name=='Lstrtoul':
   z=re.match(rb'[0-9]+',string(p));v=int(z[0]) if z else 0
   if q:write(q,p+(len(z[0]) if z else 0))
  elif name=='Lmemset':C.memset(addr+p,q&255,n);v=p
  elif name=='Lisspace':v=int((p&255) in b' \t\n\r\v\f')
  elif name=='Lisdigit':v=int(48<=p<=57)
  elif name=='Lispunct':v=int(33<=p<=126 and not chr(p).isalnum())
  elif name in ('Lprintf','Lfprintf','Lvfprintf'):
   fmt=string(p if name=='Lprintf' else q)
   args=iter(a[(1 if name=='Lprintf' else 2):]); vals=[]
   for spec in re.findall(rb'%(?:%|d|s|\*s)',fmt):
    if spec==b'%%':continue
    if spec==b'%*s':vals.append(next(args));vals.append(string(next(args)))
    elif spec==b'%s':vals.append(string(next(args)))
    else:vals.append(C.c_int32(next(args)).value)
   output.append((name,fmt,tuple(vals)))
  elif name=='Lexit':raise RuntimeError(('exit',p,output[-5:]))
  else:raise RuntimeError(name)
  cpu.r[1]=cpu.r[24]=v&0xffffffff
  pc=cpu.r[3];cpu.r[3]=read(cpu.r[2]);cpu.r[2]+=4;cpu.pc=pc
 names=['calloc','strlen','memcmp','strncmp','strndup','strtoul','memset','isspace','isdigit','ispunct','printf','fprintf','vfprintf','exit']
 hooks={labels['L'+n]:'L'+n for n in names}
 C.memmove(addr+0x10000,source+b'\0',len(source)+1);write(0x11000,0x10000);write(0x11004,0x10000)
 cpu.pc=labels['Lmain'];cpu.r[2]=0xe0000;cpu.r[3]=0xf0000;write(cpu.r[2],0);cpu.r[24]=2;cpu.r[25]=0x11000
 try:
  for step in range(100000):
   if cpu.pc==0xf0000:return ('ok',cpu.r[1],output,step)
   if cpu.pc in hooks:host(hooks[cpu.pc])
   else:e.ZLX_EMU_step_Machine(m)
  return ('timeout',cpu.pc,output[-5:])
 except RuntimeError as ex:return ('error',str(ex))
 finally:e.ZLX_EMU_free_Machine(m)
for source in [b'{return 1;}',b'{return 2+3;}',b'{a=3;return a;}',b'{return 42;}']:
 print('source',source,flush=True)
 a=run(BASE,source);b=run(OPT,source)
 assert a[0]=='ok' and b[0]=='ok' and a[:3]==b[:3],(source,a,b)
 print('matched',a[3],b[3],flush=True)
rng=random.Random(4)
cases=[b'{if(1)return 3;else return 4;}',b'{a=1;while(a<3)a=a+1;return a;}',b'{for(a=0;a<3;a=a+1) a=a+1;return a;}',b'{return 1==2;}',b'{return 3>=2;}',b'{return -7;}',b'{return (1+2)*3;}',b'{abc_12=7;return abc_12;}',b'{return 7/2;}',b'{a=2;b=3;return a+b;}']
for i in range(80):
 a,b,c=[rng.randrange(1,100) for _ in range(3)];op=rng.choice(['+','-','*','/','==','!=','<','<=','>','>='])
 cases.append(f'{{x={a};y={b};return (x{op}y)+{c};}}'.encode())
passed=0;s0=s1=0
for case in cases:
 a=run(BASE,case);b=run(OPT,case)
 if a[0]=='ok' and b[0]=='ok' and a[:3]==b[:3]:passed+=1;s0+=a[3];s1+=b[3]
 else:print('MISMATCH',case,a,b,flush=True)
print('differential',passed,len(cases),'steps',s0,s1,flush=True)

assert passed == len(cases)
