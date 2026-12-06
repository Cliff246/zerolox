"""Regenerate comparison assembly and ELF symbol sizes with LLVM 19.1. Requires readelf. Run in a scratch directory."""
import ctypes as c, subprocess,re
L=c.CDLL('libLLVM.so.19.1');P=c.c_void_p;C=c.c_char_p;I=c.c_int
def fn(n,ret,*args):
 f=getattr(L,'LLVM'+n);f.restype=ret;f.argtypes=args;return f
def mk(name,body,args='i32 %a,i32 %b,i32 %c,i32 %d'):
 return f'define i32 @{name}({args}) {{\n{body}\n}}\n'
ir=''
ir+=mk('sha_sigma','%r1=call i32 @llvm.fshr.i32(i32 %a,i32 %a,i32 7)\n%r2=call i32 @llvm.fshr.i32(i32 %a,i32 %a,i32 18)\n%r3=lshr i32 %a,3\n%t=xor i32 %r1,%r2\n%v=xor i32 %t,%r3\nret i32 %v')
ir+=mk('sha_choose','%x=and i32 %a,%b\n%n=xor i32 %a,-1\n%y=and i32 %n,%c\n%v=xor i32 %x,%y\nret i32 %v')
ir+=mk('sorted4','%p=icmp ule i32 %a,%b\n%q=icmp ule i32 %b,%c\n%t=icmp ule i32 %c,%d\n%u=and i1 %p,%q\n%r=and i1 %u,%t\n%v=zext i1 %r to i32\nret i32 %v')
ir+=mk('mod16','%x=add i32 %a,%b\n%y=mul i32 %x,%c\n%z=add i32 %y,%d\n%v=and i32 %z,65535\nret i32 %v')
ir+='define i128 @add128(i128 %a,i128 %b) { %v=add i128 %a,%b\nret i128 %v }\n'
ir+='define i64 @fir2(i32 %a,i32 %b,i32 %c,i32 %d) { %a1=sext i32 %a to i64\n%b1=sext i32 %b to i64\n%c1=sext i32 %c to i64\n%d1=sext i32 %d to i64\n%x=mul i64 %a1,%b1\n%y=mul i64 %c1,%d1\n%z=add i64 %x,%y\n%v=ashr i64 %z,15\nret i64 %v }\n'
ir+='declare i32 @llvm.fshr.i32(i32,i32,i32)\n'
for name,tr,cpu,feat,ret in [('RISCV',b'riscv64',b'generic-rv64',b'+m,+zbb',4),('RISCV',b'riscv64',b'generic-rv64',b'+m,+zbb,+c',2),('AArch64',b'aarch64',b'generic',b'',4)]:
 for ext in ['TargetInfo','Target','TargetMC','AsmPrinter']:fn('Initialize'+name+ext,None)()
 src=ir.replace('i32 %a,i32 %b,i32 %c,i32 %d','i32 signext %a,i32 signext %b,i32 signext %c,i32 signext %d').encode()
 ctx=fn('ContextCreate',P)();buf=fn('CreateMemoryBufferWithMemoryRangeCopy',P,C,c.c_size_t,C)(src,len(src),b'kernels');mod=P();err=C();t=P()
 assert not fn('ParseIRInContext',I,P,P,c.POINTER(P),c.POINTER(C))(ctx,buf,c.byref(mod),c.byref(err)),err.value
 assert not fn('GetTargetFromTriple',I,C,c.POINTER(P),c.POINTER(C))(tr,c.byref(t),c.byref(err))
 tm=fn('CreateTargetMachine',P,P,C,C,C,I,I,I)(t,tr,cpu,feat,3,0,0)
 fn('SetTarget',None,P,C)(mod,tr)
 opts=fn('CreatePassBuilderOptions',P)()
 e=fn('RunPasses',P,P,C,P,P)(mod,b'default<O2>',tm,opts)
 assert not e
 for mode,path in [(0,b'pred.s'),(1,b'pred.o')]:
  assert not fn('TargetMachineEmitToFile',I,P,P,C,I,c.POINTER(C))(tm,mod,path,mode,c.byref(err)),err.value
 print(tr,feat)
 for line in subprocess.check_output(['readelf','-Ws','pred.o']).decode().splitlines():
  if ' FUNC ' in line:
   f=line.split();print(f[-1],int(f[2])-ret)
 print(open('pred.s').read())
