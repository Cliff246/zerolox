import unittest
import zlx3_w_exp_v2 as v2
from model import Error
from experiments.tobe.wide.encoding_v2 import FORMS
from experiments.tobe.wide.zerolox_reference import Machine,ZLX3_V2
from experiments.tobe.wide.zerolox_wide_v2 import Condition

class V2AssemblerTest(unittest.TestCase):
    def test_every_form_assembles(self):
        for name,form in FORMS.items():
            args=[]
            for k,n in form.fields:
                if k in ('c','cs') or name.startswith('pbool') and k in ('a','b','e'):args.append('c0')
                elif k in ('a','b','d','e','f'):args.append('w0')
                elif k=='base':args.append('z0')
                else:args.append('0')
            source=name+' '+', '.join(args)
            obj=v2.assemble(source)
            code=v2.build_image(obj)
            self.assertEqual(len(code),2*form.parcels)
            self.assertEqual(int.from_bytes(code[:2],'little')>>6,form.opcode)
            Machine(code,ZLX3_V2,memory_size=64).step()

    def test_master_transfer_minor_spellings(self):
        build = lambda src: v2.build_image(v2.assemble(src))
        for opcode, canonical, alias in (
            (0x16,'mvw w2,w1','movew w2,w1'),
            (0x17,'wmv t0,w2','movez t0,w2'),
            (0x18,'wmvw w3,t0','movein w3,t0'),
        ):
            code = build(canonical)
            self.assertEqual(code,build(alias))
            self.assertEqual(len(code),2)
            self.assertEqual(int.from_bytes(code,'little')>>11,opcode)
        cpu = Machine(build('mvw w2,w1\nwmv t0,w2\nwmvw w3,t0'), ZLX3_V2)
        cpu.wide.registers[1] = 0xfedcba9876543210
        cpu.run()
        self.assertEqual(cpu.wide.registers[2],0xfedcba9876543210)
        self.assertEqual(cpu.read_r(8),0x76543210)
        self.assertEqual(cpu.wide.registers[3],0x76543210)

    def test_inherited_r_and_w_memory(self):
        code = v2.build_image(v2.assemble("""
            get t0, 0x100
            get a0, 13
            get a1, 27
            mv01 a1,a0
            mv01r t1,t2
            icx t1,t2
            icy t2,t1
            ldsw.8 w0,[t0,1]
            movwt w0,w1,8,9,c1
            ldsw.24 w2,[t0,3]
            ldw.48 w3,[t0,6]
            fldw.f32 w4,[t0,12]
            stwx.48 w3,[t0,20]
            fstw.f32 w4,[t0,26]
            movez a0,w0
        """))
        cpu = Machine(code,ZLX3_V2,memory_size=512)
        cpu.wide.registers[1] = 0x123456789abc0000
        cpu.memory[0x100:0x110] = bytes.fromhex('00 80 00 01 00 80 12 34 56 78 9a bc 01 00 80 7f')
        cpu.run()
        self.assertEqual([cpu.read_r(i) for i in range(4,8)],[27,13,13,27])
        self.assertEqual(cpu.read_r(24),0xffffff80)
        self.assertEqual(cpu.wide.registers[:5],[0xffffffffffffff80,0x123456789abcff80,
            0xffffffffff800001,0xbc9a78563412,0x7f800001])
        self.assertEqual(cpu.wide.read_c(1),Condition.LESS|Condition.NEGATIVE)
        self.assertEqual(cpu._u_exceptions,0)
        self.assertEqual(cpu.memory[0x114:0x11e],bytes.fromhex('12 34 56 78 9a bc 01 00 80 7f'))

    def test_typed_moves_and_load_aliases(self):
        build = lambda src: v2.build_image(v2.assemble(src))
        self.assertEqual(build('fldw.f64 w1,[t0,-1]'),build('ldw.64 w1,[t0,-1]'))
        self.assertEqual(build('fstw.f32 w1,[t0]'),build('stw.32 w1,[t0]'))
        signed = build('ldsw.16 w1,[t0,-1]')
        raw = build('ldw.16 w1,[t0,-1]')
        self.assertEqual(signed[2:],raw[2:])
        self.assertEqual(signed[0]&63,raw[0]&63)
        cpu = Machine(build('movwt w0,w1,3,0,c1'),ZLX3_V2)
        cpu.wide.registers[:2] = [0x12345678,0xabcdef00]
        cpu.step()
        self.assertEqual(cpu.wide.registers[1],0xabcdef78)
        self.assertEqual(cpu.wide.read_c(1),Condition.GREATER|Condition.CARRY|Condition.SIGNED_OVERFLOW)
        from experiments.tobe.wide.zerolox_reference import Fault
        cpu = Machine(build('ldwx.48.s w1,[t0,-1]'),ZLX3_V2,memory_size=64)
        cpu.wide.registers[1] = 0x1234
        with self.assertRaises(Fault):
            cpu.step()
        self.assertEqual(cpu.wide.registers[1],0x1234)
        with self.assertRaises(Error):
            build('ldsw.8 w0,[t0,256]')

    def test_uniform_multiply(self):
        code = v2.build_image(v2.assemble("""
            mullowu w0,w1,w2,0,1,c1
            mulhiwu w0,w1,w3,0,1,c2
            mulhiwu w0,w1,w4,0,0,c3
        """))
        self.assertEqual(len(code), 12)
        cpu = Machine(code, ZLX3_V2)
        cpu.wide.registers[:2] = [0xfe, 3]
        cpu.run()
        self.assertEqual(cpu.wide.registers[2:5], [0xfa, 0xff, 2])
        self.assertEqual(cpu.wide.read_c(1), Condition.LESS|Condition.NEGATIVE|Condition.CARRY)

    def test_divide_remainder_and_guards(self):
        code = v2.build_image(v2.assemble("""
            divwu w0,w1,w2,0,1,c1
            remwu w0,w1,w3,0,1,c2
            mullogp w0,w1,w4,8,0,9,c0,0,1,c3
            remgc w0,w1,w5,8,0,9,c0,0,1,c4,34
        """))
        self.assertEqual(len(code), 22)
        cpu = Machine(code,ZLX3_V2)
        cpu.wide.registers[:2] = [249,3]
        cpu.run()
        self.assertEqual(cpu.wide.registers[2:6], [254,255,65515,65535])
        self.assertEqual(cpu.wide.read_c(4),Condition.LESS|Condition.NEGATIVE|Condition.P0)

    def test_guard_saturation_assembler_compatibility(self):
        old='addgp w0,w1,w2,8,8,8,c0,0,1,c1'
        build=lambda src:v2.build_image(v2.assemble(src))
        self.assertEqual(build(old),build(old+',0'))
        self.assertNotEqual(build(old),build(old+',1'))
        cpu=Machine(build(old+',1'),ZLX3_V2)
        cpu.wide.registers[:3]=[127,1,0xbb00]
        cpu.step()
        self.assertEqual(cpu.wide.registers[2],0xbb7f)
        self.assertEqual(cpu.wide.read_c(1),Condition.GREATER|Condition.SIGNED_OVERFLOW)

    def test_program(self):
        source="""
get t0, 7
get t1, 9
movein w0, t0
movein w1, t1
pcmpw w0, w1, c1, 0, 0, 1
bcpat c1, 1, 1, 0, #yes
get a0, 100
b #end
yes:
addwu w0, w1, w2, 0, 0, c2
movez a0, w2
end:
"""
        obj=v2.assemble(source)
        code=v2.build_image(obj)
        cpu=Machine(code,ZLX3_V2).run()
        self.assertEqual(cpu.read_r(24),16)
        self.assertEqual(cpu.wide.read_c(1),Condition.P0)
        with self.assertRaises(Error):
            v2.build_image(dict(obj, target='zlx3-w-exp-v1'))

    def test_scalar_fp_spelling(self):
        for alias, raw in [('fdiv.f32 w2,w0,w1', 'fdiv w0,w1,w2,0,0,c0'),
                           ('fsqrt.f64.rup w3,w1,c7', 'fsqrt w1,w3,1,3,c7')]:
            self.assertEqual(v2.build_image(v2.assemble(alias)),v2.build_image(v2.assemble(raw)))

    def test_contextual_condition_sets(self):
        from experiments.tobe.wide.zerolox_fp import Status
        C = Condition
        build = lambda src: v2.build_image(v2.assemble(src))
        self.assertEqual(build('fcmpw.f64 w0,w1,c1'), build('fcmp.f64 w0,w1,c1'))
        for source, a, b, expected in (
            ('fdiv.f32 w2,w0,w1,c1', 0x3f800000, 0, C.GREATER|C.INF|C.FP_DIVZERO),
            ('fmul.f32 w2,w0,w1,c1', 0x7f7fffff, 0x40000000, C.GREATER|C.INF|C.FP_OVERFLOW|C.INEXACT),
            ('fmul.f32 w2,w0,w1,c1', 1, 0x3f000000, C.EQUAL|C.FP_UNDERFLOW|C.INEXACT),
            ('fcmpw.f32 w0,w1,c1', 0x7f800001, 0, C.NAN|C.UNORDERED|C.FP_INVALID),
            ('qcmpw w0,w1,c1', 0xffff, 0, C.LESS),
            ('qmul15 w0,w1,w2,c1', 1, 16384, C.EQUAL|C.ZERO|C.Q_INEXACT),
            ('qmul15 w0,w1,w2,c1', 0x8000, 0x8000, C.GREATER|C.Q_SATURATED),
        ):
            with self.subTest(source=source, a=a, b=b):
                cpu=Machine(build(source),ZLX3_V2)
                cpu.wide.registers[:2]=[a,b]
                cpu.wide.write_c(1,0xffff)
                cpu.step()
                self.assertEqual(cpu.wide.read_c(1),expected)
                if source.startswith('q'):
                    self.assertEqual(cpu._u_exceptions,0)
        cpu=Machine(build("""
            fmul.f32 w2,w0,w1,c1
            selw w3,w0,w1,c1,overflow
            addwu w4,w4,w4,0,0,c1
        """),ZLX3_V2)
        cpu.wide.registers[:2]=[0x7f7fffff,0x40000000]
        cpu.run()
        self.assertEqual(cpu.wide.registers[3],0x7f7fffff)
        self.assertEqual(cpu.wide.read_c(1),C.EQUAL|C.ZERO)
        self.assertEqual(cpu._u_exceptions,Status.OVERFLOW|Status.INEXACT)

    def test_predicates_from_local_and_cross_context_flags(self):
        C = Condition
        src = """
            fmul.f32 w2,w0,w1,c1
            addwu w3,w4,w5,0,0,c2
            pbool3 c1,10,c2,10,c1,8,c1,0xfe
            selp w0,w1,w6,c1,0,0
        """
        cpu = Machine(v2.build_image(v2.assemble(src)), ZLX3_V2)
        cpu.wide.registers[:5] = [0x7f7fffff,0x40000000,0,255,1]
        cpu.step()
        self.assertEqual(int(cpu.wide.read_c(1)) & 15,0)
        old=cpu.wide.read_c(1)
        cpu.step()
        self.assertEqual(int(cpu.wide.read_c(2)) & 15,0)
        cpu.step()
        # P0 = any(overflow, integer carry, invalid), P1/P2/P3 are inputs.
        self.assertEqual(cpu.wide.read_c(1),old|C.P0|C.P1|C.P2)
        self.assertEqual(cpu.wide.read_c(2),C.EQUAL|C.ZERO|C.CARRY)
        cpu.step()
        self.assertEqual(cpu.wide.registers[6],0x7f7fffff)

    def test_bad_fields(self):
        for source in ('pcmpw w0, w1, c8, 0, 0, 1',
                       'pcmpw w0, w1, c1, 4, 0, 1',
                       'bcpat c1, 1, 1, 0, 3',
                       'selw w0, w1, w2, c1, 0x8'):
            with self.assertRaises(Error):v2.build_image(v2.assemble(source))


class ScalarFloatReconciliationTest(unittest.TestCase):
    @staticmethod
    def execute(source, values, global_rm=0):
        code = v2.build_image(v2.assemble(source))
        cpu = Machine(code, ZLX3_V2)
        cpu.wide.registers[:len(values)] = values
        cpu.u_rounding = global_rm
        cpu.run()
        return cpu.wide.registers[0], cpu.wide.read_c(1), cpu._u_exceptions, len(code)

    def test_fused_signs_and_mixed_status(self):
        import struct
        def bits(value, fmt):
            return int.from_bytes(struct.pack('<' + fmt, value), 'little')
        for name, expect in [('fmadd', 11), ('fmsub', 1), ('fnmsub', -1), ('fnmadd', -11)]:
            for width, suffix in [('f32', 'f'), ('f64', 'd')]:
                args = [bits(i, suffix) for i in (2, 3, 5)]
                out, flags, _, size = self.execute(name+'.'+width+' w0,w0,w1,w2,c1', args)
                self.assertEqual((out, size), (bits(expect, suffix), 6))
                self.assertTrue(flags & (Condition.LESS if expect < 0 else Condition.GREATER))
            out, _, _, _ = self.execute(name+'.mix w0:f64,w0:f32,w1:f64,w2:f32,c1',
                [bits(2,'f'), bits(3,'d'), bits(5,'f')])
            self.assertEqual(out, bits(expect, 'd'))
        # (1+2^-23)*(1-2^-23)-1 would round to zero if decomposed.
        out, _, _, _ = self.execute('fmsub.f32 w0,w0,w1,w2', [0x3f800001,0x3f7ffffe,0x3f800000])
        self.assertEqual(out, bits(-2**-46,'f'))
        self.assertEqual(self.execute('fmadd.f32 w0,w0,w1,w2', [0,0,0])[3],4)

    def test_binary_and_unary(self):
        from experiments.tobe.wide.zerolox_fp import Status
        def run(op, values):
            args = 'w0,w0' + (',w1' if len(values)==2 else '') + ',c1'
            return self.execute(op+' '+args, values)
        for op, value in [('frem', 0xbf800000), ('fmod', 0x40400000)]:
            self.assertEqual(run(op+'.f32', [0x40e00000,0x40800000])[0],value)
        for op, zero in [('fmin',0x80000000), ('fmax',0)]:
            self.assertEqual(run(op+'.f32',[0,0x80000000])[0],zero)
            self.assertEqual(run(op+'.f32',[0x7f800001,1])[0:3:2],(1,Status.INVALID))
        for op, value in [('fneg',0xff800123), ('fabs',0x7f800123)]:
            self.assertEqual(run(op+'.f32',[0x7f800123])[0:3:2],(value,0))
        self.assertEqual(run('frecip.f32',[0x40000000])[0],0x3f000000)
        self.assertEqual(run('frsqrt.f32',[0x80000000])[0:3:2],(0xff800000,Status.DIVZERO))
        self.assertEqual(run('frsqrt.f32.rdn',[0x40000000])[0],0x3f3504f3)
        self.assertEqual(run('frsqrt.f32.rup',[0x40000000])[0],0x3f3504f4)
        self.assertEqual(run('fround.f32.rne',[0xbf000000])[0:3:2],(0x80000000,Status.INEXACT))
        with self.assertRaises(Error):
            run('fround.f32',[0])
