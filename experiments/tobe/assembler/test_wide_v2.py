import unittest
import zlx3_w_exp_v1 as v1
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
                else:args.append('0')
            source=name+' '+', '.join(args)
            obj=v2.assemble(source)
            code=v2.build_image(obj)
            self.assertEqual(len(code),2*form.parcels)
            self.assertEqual(int.from_bytes(code[:2],'little')>>6,form.opcode)
            Machine(code,ZLX3_V2,memory_size=64).step()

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
        with self.assertRaises(Error):v1.build_image(obj)
        with self.assertRaises(Error):v2.build_image(v1.assemble('movew w0, w1'))

    def test_bad_fields(self):
        for source in ('pcmpw w0, w1, c8, 0, 0, 1',
                       'pcmpw w0, w1, c1, 4, 0, 1',
                       'bcpat c1, 1, 1, 0, 3',
                       'selw w0, w1, w2, c1, overflow'):
            with self.assertRaises(Error):v2.build_image(v2.assemble(source))
