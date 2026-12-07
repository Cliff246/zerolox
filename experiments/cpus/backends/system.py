"""Functional ZLX-2 system reference; symbolic system ops, existing R32 packets."""
from enum import IntEnum
from ..base import MASK, O, T, sx
from ..frontends.zerolox import ZeroloxFrontend

class K(IntEnum):
    STATUS=0; EPC=1; ESTATUS=2; CAUSE=3; FAULTADDR=4; EVBASE=5
    KSP=6; MEMBASE=7; MEMLIMIT=8; MEMCTRL=9; IRQMASK=10; IRQPEND=11
    IRQCTRL=12; TIMER=13; TIMERCMP=14; TIMERCTRL=15; CYCLE=16
    CACHECTRL=17; CACHEINFO=18; CPUID=19; FEATURES=20; DEBUGCTRL=21
    DEBUGSTATUS=22

class Cause(IntEnum):
    SYSCALL=1; SERCALL=2; PRIVILEGE=3; MEMORY=4; ALIGN=5
    BREAK=6; STEP=7; TIMER=8; IRQ=9; NEAR_CODE=10; ILLEGAL=11; DIVZERO=12; DIVOVERFLOW=13

class Fault(Exception):
    def __init__(self,cause,address=0):
        self.cause=cause; self.address=address

class SystemFrontend(ZeroloxFrontend):
    clamp_pc = staticmethod(lambda value: max(0,min(MASK,value)))

class SystemCPU:
    """One hardware thread; no pipeline timing claims. Status bit 0=kernel,
    bit 1=interrupt enable. Timer counts functional steps."""
    def __init__(self, code=b'', base=0, memory_size=65536, line_size=16, lines=8):
        if line_size <= 0 or line_size & (line_size-1) or lines < 0:
            raise ValueError('cache geometry')
        self.memory=bytearray(memory_size)
        if base<0 or base+len(code)>memory_size: raise ValueError('image bounds')
        self.memory[base:base+len(code)]=code
        self.instruction_view=bytearray(self.memory)
        self.pc=base; self.registers=[0]*32; self.k=[0]*32
        self.k[K.STATUS]=1; self.k[K.MEMLIMIT]=memory_size
        self.k[K.CACHEINFO]=line_size | (lines<<16); self.k[K.CPUID]=2
        self.line_size=line_size; self.lines=lines; self.cache={}
        self.waiting=False; self.in_exception=False; self.halted=False
        self.system_ops={}; self.retired=0; self.uops=0; self.cycles=0

    @property
    def kernel(self): return bool(self.k[K.STATUS]&1)

    @staticmethod
    def clamp_pc(value): return max(0,min(MASK,value))

    @staticmethod
    def near(pc,addr,size):
        p=pc>>12
        return addr>>12<=min(0xfffff,p+1) and (addr+size-1)>>12>=max(0,p-1)

    def check(self,addr,size):
        if size<=0 or addr<0 or addr+size>min(len(self.memory),MASK+1):
            raise Fault(Cause.MEMORY,addr)
        if not self.kernel and self.k[K.MEMCTRL]&1:
            if addr<self.k[K.MEMBASE] or addr+size>self.k[K.MEMLIMIT]:
                raise Fault(Cause.MEMORY,addr)

    def require_kernel(self):
        if not self.kernel: raise Fault(Cause.PRIVILEGE,self.pc)

    def line(self,addr):
        start=addr&-self.line_size
        if start not in self.cache:
            if len(self.cache)>=self.lines:
                old=next(iter(self.cache)); self.clean(old); del self.cache[old]
            self.cache[start]=[bytearray(self.memory[start:start+self.line_size]),False]
        return self.cache[start]

    def clean(self,start):
        if start in self.cache:
            data,dirty=self.cache[start]
            if dirty: self.memory[start:start+len(data)]=data
            self.cache[start][1]=False

    def load(self,addr,size):
        self.check(addr,size)
        if not self.lines or not self.k[K.CACHECTRL]&1:
            return int.from_bytes(self.memory[addr:addr+size],'little')
        return int.from_bytes(bytes(self.line(i)[0][i%self.line_size] for i in range(addr,addr+size)),'little')

    def store(self,addr,size,value):
        self.check(addr,size)
        raw=(value&((1<<(8*size))-1)).to_bytes(size,'little')
        if not self.lines or not self.k[K.CACHECTRL]&1:
            self.memory[addr:addr+size]=raw; return
        for i,b in enumerate(raw,addr):
            entry=self.line(i); entry[0][i%self.line_size]=b; entry[1]=True

    def cache_op(self,op,addr=0):
        self.require_kernel()
        if op=='sync':
            for start in list(self.cache): self.clean(start)
            return
        self.check(addr,1); start=addr&-self.line_size
        if op=='clean': self.clean(start)
        elif op=='dirty':
            if self.lines and self.k[K.CACHECTRL]&1: self.line(addr)[1]=True
        elif op=='invalidate': self.cache.pop(start,None)
        elif op=='flush':
            self.clean(start); self.cache.pop(start,None)
        elif op=='fill':
            if self.lines and self.k[K.CACHECTRL]&1: self.line(addr)
        else: raise Fault(Cause.ILLEGAL,self.pc)

    def publish_code(self,addr,size):
        self.require_kernel(); self.check(addr,size)
        if self.near(self.pc,addr,size): raise Fault(Cause.NEAR_CODE,addr)
        for start in list(self.cache):
            if start<addr+size and start+self.line_size>addr: self.clean(start)
        self.instruction_view[addr:addr+size]=self.memory[addr:addr+size]

    def trap(self,cause,address=0,resume=None):
        if self.in_exception: # no silent overwrite of the single exception frame
            self.halted=True; return
        self.k[K.EPC]=self.pc if resume is None else resume
        self.k[K.ESTATUS]=self.k[K.STATUS]; self.k[K.CAUSE]=int(cause)
        self.k[K.FAULTADDR]=address&MASK
        if not self.kernel: self.registers[2],self.k[K.KSP]=self.k[K.KSP],self.registers[2]
        self.k[K.STATUS]=1; self.in_exception=True; self.waiting=False
        self.pc=self.clamp_pc(self.k[K.EVBASE]+int(cause)*4)

    def tick(self):
        self.cycles+=1; self.k[K.CYCLE]=(self.k[K.CYCLE]+1)&MASK
        if self.k[K.TIMERCTRL]&1:
            self.k[K.TIMER]=(self.k[K.TIMER]+1)&MASK
            if self.k[K.TIMER]==self.k[K.TIMERCMP]:
                self.k[K.IRQPEND]|=1
                if self.k[K.TIMERCTRL]&2: self.k[K.TIMER]=0

    def system(self,op,*args):
        nextpc=self.clamp_pc(self.pc+2)
        if op in ('syscall','sercall','brk'):
            self.trap({'syscall':Cause.SYSCALL,'sercall':Cause.SERCALL,'brk':Cause.BREAK}[op],resume=nextpc)
            return
        if op in ('mul','mulhi','mulhiu','div','divu','rem','remu'):
            dst,src1,src2=args
            a,b=self.registers[src1]&MASK,self.registers[src2]&MASK
            if op != 'mul' and not op.endswith('u'): a,b=sx(a,32),sx(b,32)
            if op.startswith('mul'):
                value=a*b
                if op.startswith('mulhi'): value >>= 32
            else:
                if b==0: raise Fault(Cause.DIVZERO,self.pc)
                if a==-(1<<31) and b==-1 and op=='div':
                    raise Fault(Cause.DIVOVERFLOW,self.pc)
                q=abs(a)//abs(b)
                if (a<0)!=(b<0): q=-q
                value=q if op.startswith('div') else a-q*b
            if dst: self.registers[dst]=value&MASK
            self.pc=nextpc
            return
        self.require_kernel()
        if op=='eret':
            if not self.in_exception: raise Fault(Cause.ILLEGAL,self.pc)
            target=self.k[K.EPC]
            if target&1: raise Fault(Cause.ALIGN,target)
            if not self.k[K.ESTATUS]&1:
                self.registers[2],self.k[K.KSP]=self.k[K.KSP],self.registers[2]
            self.pc=target; self.k[K.STATUS]=self.k[K.ESTATUS]; self.in_exception=False
            return
        if op=='getk':
            dst,index=args
            if dst: self.registers[dst]=self.k[index]
        elif op=='setk':
            index,src=args
            if index in (K.CACHEINFO,K.CPUID,K.FEATURES,K.CYCLE): raise Fault(Cause.ILLEGAL,self.pc)
            value=self.registers[src]&MASK
            if index==K.CACHECTRL and self.k[index]&1 and not value&1:
                self.cache_op('sync'); self.cache.clear()
            self.k[index]=value
        elif op=='cache': self.cache_op(*args)
        elif op=='sync': self.cache_op('sync')
        elif op=='publish': self.publish_code(*args)
        elif op=='wait': self.waiting=True
        elif op=='irqack': self.k[K.IRQPEND]&=~args[0]
        else: raise Fault(Cause.ILLEGAL,self.pc)
        self.pc=nextpc

    def packet(self):
        # Existing binary decoder; only the current instruction is decoded.
        if self.pc&1: raise Fault(Cause.ALIGN,self.pc)
        self.check(self.pc,2)
        # Decoder receives at most eight parcels; validate actual length before execution.
        end=min(len(self.instruction_view),self.pc+16)&~1
        try:
            p=SystemFrontend(self.instruction_view[self.pc:end],base=self.pc).packet(self.pc)
        except (ValueError,NotImplementedError,IndexError):
            raise Fault(Cause.ILLEGAL,self.pc)
        if p is None: raise Fault(Cause.MEMORY,self.pc)
        self.check(self.pc,p.next_pc-self.pc)
        return p

    def execute_packet(self,p):
        regs=self.registers.copy(); latch=[0]*32; stores=[]; target=self.clamp_pc(p.next_pc)
        def read(x):
            t,i=x
            return {T.INVALID:0,T.REGISTER:regs[i],T.LATCH:latch[i],T.IMMEDIATE:p.constants[i] if i<len(p.constants) else 0}[t]
        for u in p.ops:
            a,b=read(u.src1),read(u.src2); o=u.op
            if o==O.ST:
                n=1<<u.extra; self.check(a,n); stores.append((a,n,b)); continue
            if o==O.LD:
                n=1<<u.extra; v=self.load(a,n)
                for addr,size,val in stores:
                    for j in range(size):
                        if a<=addr+j<a+n:
                            shift=8*(addr+j-a); v=(v&~(255<<shift))|(((val>>(8*j))&255)<<shift)
            elif o in (O.JMP,O.JMPC):
                if o==O.JMP or a: target=a if o==O.JMP else b
                continue
            else:
                v={O.ADD:lambda:a+b,O.SUB:lambda:a-b,O.SLL:lambda:a<<(b&31),O.SRL:lambda:a>>(b&31),O.SRA:lambda:sx(a,32)>>(b&31),O.CEQ:lambda:a==b,O.CNE:lambda:a!=b,O.CLT:lambda:sx(a,32)<sx(b,32),O.CGE:lambda:sx(a,32)>=sx(b,32),O.CLTU:lambda:a<b,O.CGEU:lambda:a>=b,O.AND:lambda:a&b,O.XOR:lambda:a^b,O.OR:lambda:a|b}[o]()
            t,i=u.dst
            if t==T.REGISTER and i: regs[i]=int(v)&MASK
            elif t==T.LATCH: latch[i]=int(v)&MASK
        if target&1: raise Fault(Cause.ALIGN,target)
        for addr,n,b in stores: self.store(addr,n,b)
        self.registers=regs; self.pc=target; self.uops+=len(p.ops)

    def step(self):
        if self.halted: return
        self.tick()
        pending=self.k[K.IRQPEND]&self.k[K.IRQMASK]
        if self.k[K.STATUS]&2 and pending and not self.in_exception:
            self.trap(Cause.TIMER if pending&1 else Cause.IRQ); return
        if self.waiting: return
        try:
            if self.pc&1: raise Fault(Cause.ALIGN,self.pc)
            self.check(self.pc,2)
            was_exception=self.in_exception
            if self.pc in self.system_ops: self.system(*self.system_ops[self.pc])
            else: self.execute_packet(self.packet())
            self.retired+=1
            if self.k[K.DEBUGCTRL]&1 and not self.in_exception and not was_exception: self.trap(Cause.STEP)
        except Fault as f: self.trap(f.cause,f.address)
