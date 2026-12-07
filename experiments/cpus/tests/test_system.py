import unittest
from experiments.cpus.backends.system import SystemCPU,K,Cause,Fault
from experiments.cpus.base import MASK

class SystemTests(unittest.TestCase):
    def cpu(self):
        c=SystemCPU(); c.k[K.EVBASE]=0x8000; c.pc=0x2000
        return c

    def test_syscall_service_break_and_return(self):
        for op,cause in [('syscall',Cause.SYSCALL),('sercall',Cause.SERCALL),('brk',Cause.BREAK)]:
            c=self.cpu(); c.k[K.STATUS]=2; c.system_ops[c.pc]=(op,)
            c.step()
            self.assertEqual(c.k[K.CAUSE],cause)
            self.assertEqual(c.k[K.EPC],0x2002)
            self.assertTrue(c.kernel)
            c.system_ops[c.pc]=('eret',); c.step()
            self.assertEqual(c.pc,0x2002); self.assertFalse(c.kernel)

    def test_register_privilege_and_transfer(self):
        c=self.cpu(); c.registers[2]=0x1000
        c.system_ops[0x2000]=('setk',K.MEMBASE,2)
        c.system_ops[0x2002]=('getk',3,K.MEMBASE)
        c.step(); c.step(); self.assertEqual(c.registers[3],0x1000)
        c.k[K.STATUS]=0; c.system_ops[c.pc]=('getk',3,K.STATUS)
        c.step(); self.assertEqual(c.k[K.CAUSE],Cause.PRIVILEGE)

    def test_memory_and_precise_fault(self):
        c=self.cpu(); c.k[K.STATUS]=0; c.k[K.MEMCTRL]=1
        c.k[K.MEMBASE]=0x2000; c.k[K.MEMLIMIT]=0x3000
        c.store(0x2ffc,4,0x12345678)
        with self.assertRaises(Fault): c.store(0x2fff,2,0xffff)
        self.assertEqual(c.load(0x2ffc,4),0x12345678)
        # Real major ST encoding, r2 base and r3 source, width 32.
        c.instruction_view[0x2000:0x2004]=bytes.fromhex('44000604')
        c.registers[2]=0x3000; c.registers[3]=0xdeadbeef
        c.step(); self.assertEqual(c.k[K.CAUSE],Cause.MEMORY)
        self.assertEqual(c.k[K.EPC],0x2000)
        self.assertEqual(c.memory[0x3000:0x3004],bytes(4))

    def test_cache_geometry_and_operations(self):
        for geometry in (8,16,32,64):
            c=SystemCPU(line_size=geometry,lines=2); c.k[K.CACHECTRL]=1
            c.store(0x300,4,0x12345678)
            self.assertEqual(c.memory[0x300:0x304],bytes(4))
            self.assertEqual(c.load(0x300,4),0x12345678)
            c.cache_op('clean',0x300); self.assertEqual(c.memory[0x300:0x304],bytes.fromhex('78563412'))
            c.cache_op('dirty',0x300); self.assertTrue(c.cache[0x300][1])
            c.cache_op('flush',0x300); self.assertNotIn(0x300,c.cache)
            c.cache_op('fill',0x300); self.assertIn(0x300,c.cache)
            c.store(0x300,1,0xee); c.cache_op('invalidate',0x300)
            self.assertEqual(c.load(0x300,1),0x78)
            c.store(0x300,1,0xab); c.cache_op('sync')
            self.assertEqual(c.memory[0x300],0xab)

    def test_no_bullshit(self):
        c=self.cpu(); c.pc=0x2ffe
        for addr in (0x1000,0x2000,0x3000,0x0fff,0x3fff):
            c.store(addr,2,0xffff)
            with self.assertRaises(Fault) as e: c.publish_code(addr,2)
            self.assertEqual(e.exception.cause,Cause.NEAR_CODE)
        c.store(0x4000,2,0x1234); c.publish_code(0x4000,2)
        self.assertEqual(c.instruction_view[0x4000:0x4002],b'\x34\x12')
        self.assertFalse(c.near(0,MASK,1)); self.assertFalse(c.near(MASK,0,1))
        self.assertEqual(c.clamp_pc(-1),0); self.assertEqual(c.clamp_pc(MASK+2),MASK)
        c.pc=1; c.step(); self.assertEqual(c.k[K.CAUSE],Cause.ALIGN)

    def test_timer_wait_irq_and_debug(self):
        c=self.cpu(); c.k[K.STATUS]=3; c.k[K.IRQMASK]=1
        c.k[K.TIMERCTRL]=1; c.k[K.TIMERCMP]=3
        c.system_ops[c.pc]=('wait',)
        c.step(); c.step(); self.assertTrue(c.waiting)
        c.step(); self.assertEqual(c.k[K.CAUSE],Cause.TIMER)
        c.system_ops[c.pc]=('irqack',1); c.step()
        c.system_ops[c.pc]=('eret',); c.step()
        self.assertFalse(c.waiting); self.assertEqual(c.k[K.IRQPEND],0)
        c.k[K.DEBUGCTRL]=1; c.system_ops[c.pc]=('getk',2,K.CYCLE)
        c.step(); self.assertEqual(c.k[K.CAUSE],Cause.STEP)

    def test_existing_binary_decode(self):
        # get immediate into AC using minor opcode 4.
        c=SystemCPU(bytes.fromhex('0f20')); c.step()
        self.assertEqual(c.registers[1],7); self.assertEqual(c.pc,2)


    def test_kernel_stack_and_external_irq(self):
        c=self.cpu(); c.k[K.STATUS]=2; c.k[K.IRQMASK]=4
        c.registers[2]=0x4000; c.k[K.KSP]=0x9000
        c.k[K.IRQPEND]=4; c.step()
        self.assertEqual(c.k[K.CAUSE],Cause.IRQ)
        self.assertEqual(c.registers[2],0x9000)
        c.system_ops[c.pc]=('irqack',4); c.step()
        c.system_ops[c.pc]=('eret',); c.step()
        self.assertEqual(c.registers[2],0x4000)
        self.assertEqual(c.k[K.KSP],0x9000)
        self.assertEqual(c.pc,0x2000)

    def test_cacheless_and_eviction(self):
        c=SystemCPU(lines=0); c.k[K.CACHECTRL]=1
        c.store(0x100,1,42); self.assertEqual(c.memory[0x100],42)
        c.cache_op('fill',0x100); self.assertFalse(c.cache)
        c=SystemCPU(lines=1); c.k[K.CACHECTRL]=1
        c.store(0x100,1,42); c.load(0x200,1)
        self.assertEqual(c.memory[0x100],42)
        c.store(0x200,1,43); c.registers[4]=0
        c.system('setk',K.CACHECTRL,4)
        self.assertEqual(c.memory[0x200],43); self.assertFalse(c.cache)

    def test_saturation_decoder(self):
        from experiments.cpus.backends.system import SystemFrontend
        p=SystemFrontend(bytes.fromhex('0530'),base=0xfffffffe).packet(0xfffffffe)
        self.assertIn(MASK,p.constants)
        self.assertEqual(SystemCPU.clamp_pc(-20),0)


    def test_r32_multiply_divide(self):
        import random
        rng=random.Random(0x5a12)
        values=[0,1,2,0x7fffffff,0x80000000,0xffffffff,0xfffffffd]
        pairs=[(a,b) for a in values for b in values]
        pairs += [(rng.getrandbits(32),rng.getrandbits(32)) for _ in range(2000)]
        c=self.cpu(); c.k[K.STATUS]=0
        for a,b in pairs:
            for suffix in ('','u'):
                x,y=(a,b) if suffix else (a if a<2**31 else a-2**32,b if b<2**31 else b-2**32)
                expected={'mul':x*y,'mulhi':(x*y)//2**32}
                if y:
                    # Python floor division adjusted to truncation toward zero.
                    q=x//y
                    if (x<0)!=(y<0) and x%y: q+=1
                    expected['rem']=x-q*y
                    if not (x==-2**31 and y==-1): expected['div']=q
                for op,result in expected.items():
                    c.pc=0x2000; c.registers[4:6]=[a,b]
                    c.system(op if op=='mul' else op+suffix,6,4,5)
                    self.assertEqual(c.registers[6],result&MASK,(op,suffix,a,b))
                    self.assertEqual(c.pc,0x2002)

    def test_r32_arithmetic_faults_and_aliases(self):
        for op,b,cause in [('div',0,Cause.DIVZERO),('divu',0,Cause.DIVZERO),
                           ('rem',0,Cause.DIVZERO),('remu',0,Cause.DIVZERO),
                           ('div',MASK,Cause.DIVOVERFLOW)]:
            c=self.cpu(); c.k[K.STATUS]=0
            c.registers[4:7]=[0x80000000,b,123]
            c.system_ops[c.pc]=(op,6,4,5); c.step()
            self.assertEqual(c.k[K.CAUSE],cause)
            self.assertEqual(c.k[K.EPC],0x2000)
            self.assertEqual(c.registers[6],123)
        c=self.cpu(); c.registers[4:6]=[MASK,2]
        c.system('mul',4,4,5); self.assertEqual(c.registers[4],MASK-1)
        c.system('mul',0,4,5); self.assertEqual(c.registers[0],0)
        c.registers[4:6]=[0x80000000,MASK]
        c.system('rem',4,4,5); self.assertEqual(c.registers[4],0)

    def test_removed_unsigned_low_multiply(self):
        c=self.cpu(); c.k[K.STATUS]=1
        c.registers[4:7]=[MASK,2,123]
        c.system_ops[c.pc]=('mulu',6,4,5); c.step()
        self.assertEqual(c.k[K.CAUSE],Cause.ILLEGAL)
        self.assertEqual(c.registers[6],123)
