import json
import unittest
from assembler import Error, assemble, link
from image import build_image

class DesignCases(unittest.TestCase):
    def test_provisional_paired_moves(self):
        for opcode, op in enumerate(('mv01', 'mv01r', 'icx', 'icy'), 27):
            for first, second in (('a1', 'a0'), ('z0', 'a3'), ('t0', 's0')):
                from model import REGISTERS
                expected = ((opcode << 11) | (REGISTERS[first] << 6) |
                            (REGISTERS[second] << 1) | 1).to_bytes(2, 'little')
                self.assertEqual(build_image(assemble(f'{op} {first}, {second}')), expected)
                self.assertEqual(build_image(assemble(f'm.{op} {first}, {second}')), expected)
            with self.assertRaises(Error):
                build_image(assemble(f'{op} t0', target='zerolox1-emu-v6'))
            with self.assertRaises(Error):
                build_image(assemble(f'{op} t0, t1', target='zerolox1-emu-v5'))
        with self.assertRaises(Error):
            build_image(assemble('mv01r s0, s0'))
        build_image(assemble('mv01r z0, z0'))

    def test_current_memory_spelling(self):
        pairs = [
            ('ld t1, [t0, 5]', 'ld.8 t1, [t0, 5]'),
            ('lda [t0, 5]', 'm.lda.8 [t0, 5]'),
            ('ald t1, [5]', 'm.ald.8 t1, [ac, 5]'),
            ('stsa [5]', 'm.stsa.8 5'),
            ('ld+a [t4{1}]', 'm.ldplus.8 t4, 1'),
            ('st+a.32 [s0{-1}]', 'm.stplus.32 s0, -1'),
            ('jret', 'jret ac'),
            ('push8 t1', 'push.8 t1'),
        ]
        for current, legacy in pairs:
            with self.subTest(current=current):
                self.assertEqual(build_image(assemble(current)), build_image(assemble(legacy)))
        for invalid in ('ld+a [t4, 1]', 'ld+a [t4{1}, 5]', 'ld+a [t4{0}]', 'lda t0, 5'):
            with self.subTest(invalid=invalid), self.assertRaises(Error):
                build_image(assemble(invalid))

    def test_post_increment_bytes(self):
        for op, raw in (('ld+a', 'ldplus'), ('st+a', 'stplus')):
            for width in (8, 16, 32):
                size = width // 8
                for units in (-4, -2, -1, 1, 2, 3, 4, 8):
                    delta = units * size
                    source = f'{op}.{width} [t4{delta:+}]'
                    expected = build_image(assemble(f'm.{raw}.{width} t4, {units}'))
                    with self.subTest(source=source):
                        self.assertEqual(build_image(assemble(source)), expected)
                        self.assertEqual(build_image(assemble(f'{op}.{width} [t4{{{units}}}]')), expected)
                for sign, units in (('+', 1), ('-', -1)):
                    self.assertEqual(build_image(assemble(f'{op}.{width} [t4{sign}]')),
                                     build_image(assemble(f'm.{raw}.{width} t4, {units}')))
        self.assertEqual(build_image(assemble('STEP = 8\nld+a.32 [t4+$STEP]')),
                         build_image(assemble('m.ldplus.32 t4, 2')))
        for invalid in ('ld+a.32 [t4+1]', 'ld+a.16 [t4-3]', 'st+a.8 [t4+0]',
                        'ld+a [t4+5]', 'ld+a [t4++2]', 'ld+a [t4]', 'ld+a [t4, 1]'):
            with self.subTest(invalid=invalid), self.assertRaises(Error):
                build_image(assemble(invalid))

    def test_retired_pointer_spellings(self):
        for source in (
            'ld.p t0, [t1]', 'n.st.p t0, [t1]', 'ld.24 t0, [t1]',
            'm.lda.p [t0]', 'm.ald.p t0, [ac]', 'ldsa.p [sp]',
            'ld+a.p [t0{1}]', 'm.stplus.p t0, 1',
            'pushp t0', 'n.push.p t0', 'n.popp t0', 'pop.p t0',
        ):
            with self.subTest(source=source), self.assertRaises(Error):
                assemble(source)

    def test_current_branch_selection_and_forward_reference(self):
        for selector, alias, comparison in (
            (0, 'bxeqc', 'beq ix, cx'), (1, 'bxneqc', 'bneq cx, ix'),
            (2, 'byeqc', 'beq iy, cy'), (3, 'byneqc', 'bneq iy, cy'),
        ):
            expected = build_image(assemble(f'm.bieqc {selector}, 2'))
            self.assertEqual(build_image(assemble(f'{alias} 2')), expected)
            self.assertEqual(build_image(assemble(f'{comparison}, #done\ndone:')), expected)
        self.assertEqual(link(assemble('beq ix, cx, 256'))[0][0][1:3], (4, 'beq'))
        # The initial layout puts the target at 256. Shrinking mv makes it fit.
        source = 'bxeqc #done\nmv ac, t0\n!db "' + 'x' * 247 + '"\ndone:'
        self.assertEqual(link(assemble(source))[1]['done']['value'], 252)

    def test_iterator_update_aliases(self):
        for pair in ('x', 'y'):
            for comparison, raw in (('eqc', 'bieqc+'), ('neqc', 'bineqc+')):
                for sign in ('+', '-'):
                    alias = f'b{pair}{comparison}{sign}'
                    for displacement in (-256, 0, 254):
                        expected = build_image(assemble(f'{raw} {pair}{sign}, {displacement}'))
                        with self.subTest(alias=alias, displacement=displacement):
                            self.assertEqual(len(expected), 2)
                            self.assertEqual(build_image(assemble(f'{alias} {displacement}')), expected)
                            self.assertEqual(build_image(assemble(f'm.{alias} {displacement}')), expected)
                    self.assertEqual(build_image(assemble(f'{alias} #done\ndone:')),
                                     build_image(assemble(f'{raw} {pair}{sign}, 2')))
                    for invalid in ('', '2, 4', '3', '-258', '256'):
                        with self.subTest(alias=alias, invalid=invalid), self.assertRaises(Error):
                            build_image(assemble(f'{alias} {invalid}'))
                    with self.assertRaises(Error):
                        build_image(assemble(f'{alias} 2', target='zerolox1'))

    def test_current_get_and_versioned_objects(self):
        obj = assemble('get t0, 44\nget ac, -1\nget t0, 256\nget t0, 65536')
        self.assertEqual(obj['syntax'], 'zerolox-source-v1')
        self.assertEqual(obj['target'], 'zerolox1-emu-v7')
        self.assertEqual([entry[1] for entry in link(obj)[0]], [2, 2, 4, 6])
        self.assertNotEqual(build_image(obj), build_image(dict(obj, target='zerolox1')))
        self.assertNotEqual(build_image(obj), build_image(dict(obj, target='zerolox1-emu-v6')))
        with self.assertRaisesRegex(Error, 'unsupported ISA target'):
            build_image(dict(obj, target='unknown'))

    def test_line_comments(self):
        plain = 'm.get8 t0, 7\nld.16 ac, [t0, (1 + 2) * 2]\n'
        expected = build_image(assemble(plain))
        for marker in (';', '//', '/:'):
            source = (f'{marker} comment-only line\n'
                      f'm.get8 t0, 7 {marker} ignored, [ operands\n'
                      f'ld.16 ac, [t0, (1 + 2) * 2]{marker} EOF comment')
            with self.subTest(marker=marker):
                obj = assemble(source)
                self.assertEqual(build_image(obj), expected)
                self.assertEqual([r['line'] for r in obj['records']], [2, 3])
                self.assertEqual(assemble(marker)['records'], [])

    def test_comment_markers_in_literals(self):
        self.assertEqual(build_image(assemble('!db "// /: ;" // comment')),
                         b'// /: ;\0')
        self.assertEqual(build_image(assemble("!db '/', ':', ';' /: comment")),
                         b'/:;')
        self.assertEqual(build_image(assemble(r'!db "say \"//\" /:" // comment')),
                         b'say "//" /:\0')

    def test_selection_and_roundtrip(self):
        source = 'add ac, r8, r9\nadd r8, ac, r9\nadd r8, r9, r10\nld.16 ac, [r8, 3s]\nld.16 ac, [r8, 3]\nld.32 ac, [r8, -8]\n'
        obj = assemble(source)
        a = link(obj)
        self.assertEqual(a, link(json.loads(json.dumps(obj))))
        self.assertEqual([x[2] for x in a[0]], ['m.add','m.adda','n.add','m.lda.16','n.ld.16','n.ld.32'])

    def test_form_constraint_is_preserved(self):
        records=assemble('add ac, t0, t1\nm.add t0, t1\nn.add ac, t0, t1')['records']
        self.assertEqual([(r['operation'],r['form']) for r in records],
                         [('add',None),('add','m'),('add','n')])
        self.assertEqual([x[2] for x in link(assemble('add ac, t0, t1\nm.add t0, t1\nn.add ac, t0, t1'))[0]],
                         ['m.add','m.add','n.add'])

    def test_strict_minor_and_types(self):
        for source in ('m.lda.16 [r8, 3]', 'X = r1 + 10\nld.8 ac, [r8, $X]', 'ld.8 ac, [r8, r9]'):
            with self.subTest(source=source), self.assertRaises(Error): link(assemble(source))

    def test_bytes_and_branch(self):
        listing, symbols = link(assemble('start:\nb #start\n!db "hi"\nend:\n'))
        self.assertEqual(listing[0][:3], (0,2,'m.b'))
        self.assertEqual(symbols['end']['value'], 5)

    def test_odd_instruction_rejected(self):
        with self.assertRaisesRegex(Error, 'odd byte index'):
            link(assemble('!db 1\nadd ac, r8, r9'))

    def test_data_and_alignment(self):
        _, symbols = link(assemble('COUNT = 3\n!db { 65, 66, 0 }\n%align 4\nword:\n!dw { 0b1010, $COUNT * 10 + 5 }\nend:\n'))
        self.assertEqual(symbols['word']['value'], 4)
        self.assertEqual(symbols['end']['value'], 12)

    def test_string_rules(self):
        for source in ('!dw "hello"', '!db "é"', '!db 256', '!dw 4294967296', '!db u8"hi"'):
            with self.subTest(source=source), self.assertRaises(Error): link(assemble(source))
        _, symbols = link(assemble('!db "A\\xff"\nend:'))
        self.assertEqual(symbols['end']['value'], 3)

    def test_reserve_bytes(self):
        source = ('FRAME_CAPACITY = 1518\n'
                  'b #start\n'
                  'start:\nget a0, &ethernet_frame\n'
                  '%align 4\nethernet_frame:\n'
                  '!rb $FRAME_CAPACITY\n'
                  'ethernet_frame_end:\n!db 0xAB\n'
                  '!rb (2 + 3) * 2\n!rb 0\nend:\n')
        obj = json.loads(json.dumps(assemble(source)))
        _, symbols = link(obj)
        image = build_image(obj)
        start = symbols['ethernet_frame']['value']
        end = symbols['ethernet_frame_end']['value']
        self.assertEqual(start % 4, 0)
        self.assertEqual(end - start, 1518)
        self.assertEqual(image[start:end], bytes(1518))
        self.assertEqual(image[end:], b'\xab' + bytes(10))
        self.assertEqual(symbols['end']['value'], len(image))
        self.assertEqual(build_image(assemble('!rb 1518')), bytes(1518))

    def test_reserve_bytes_errors(self):
        for source in ('!rb', '!rb 1, 2', '!rb -1', '!rb $UNDEFINED', '!rb "hello"', '!db 1518'):
            with self.subTest(source=source), self.assertRaises(Error):
                build_image(assemble(source))
        with self.assertRaisesRegex(Error, 'odd byte index'):
            build_image(assemble('!rb 1\nget a0, 1'))

    def test_memory_forms_and_forward_data(self):
        source = ('ld.16 t0, [ac, 2s]\n'
                  'st.16 ac, [t0, 2s]\n'
                  'st.16 t0, [ac, 2s]\n'
                  'st.16 t0, [t1, -1]\n'
                  '!dw &end\nend:\n')
        listing, symbols = link(assemble(source))
        self.assertEqual([x[2] for x in listing],
                         ['m.ald.16', 'm.sta.16', 'm.ast.16', 'n.st.16'])
        self.assertEqual(symbols['end']['value'], 14)

    def test_example_program(self):
        from pathlib import Path
        source = Path(__file__).with_name('program.zlx').read_text()
        listing, symbols = link(assemble(source))
        self.assertGreater(len(listing), 10)
        self.assertEqual(symbols['values']['value'] % 4, 0)

    def test_image_bytes(self):
        image = build_image(assemble('m.get8 t0, 7\nm.geta -1\n!db "A"\n!dw 0x12345678'))
        self.assertEqual(image, bytes.fromhex('0f 28 ff 27 41 00 78 56 34 12'))

    def test_invalid_image_does_not_succeed(self):
        with self.assertRaises(Error):
            build_image(assemble('m.lda.16 [t0, 3]'))

    def test_emulator_programs_if_available(self):
        import os, subprocess, tempfile
        from pathlib import Path
        emulator = os.environ.get('ZEROLOX_EMULATOR')
        if not emulator: self.skipTest('set ZEROLOX_EMULATOR to a built C emulator')
        cases = [
            ('get a0, 11\nget a1, 12\nmv01 a1, a0\nmv01r t0, t1\nicx z0, a1\nicy a0, a1\n', 6, {24:12,25:11,8:12,9:11,4:0,6:11,5:12,7:11}),
            ('get t4, 80\nget ac, 41\nst+a [t4{1}]\naddi t4, -1\nld+a [t4{1}]\nbeq ix, cx, #done\nget ac, 99\ndone:\n', 6, {1:41,12:81}),
            ('get t0, 80\nget ac, 0x12345678\nst+a.32 [t0+12]\nget t1, 80\nld+a.32 [t1-8]\n', 5, {1:0x12345678,8:92,9:72}),
            ('m.get8 t0, 7\nm.get8 t1, 3\nadd ac, t0, t1\nadd t2, ac, t1\nadd t3, t0, t1\n', 5, {1:10, 10:13, 11:10}),
            ('m.get8 t0, 64\nm.get8 t1, 123\nst.8 t1, [t0]\nld.8 ac, [t0]\n', 4, {1:123}),
            ('m.geta 0\nbeqz #target\nm.geta 99\ntarget:\nm.geta 7\n', 3, {1:7}),
            ('m.get8 t0, 80\nm.get8 t1, 77\nst.8 t1, [t0, -1]\nld.8 ac, [t0, -1]\n', 4, {1:77}),
            ('m.geta 80\nm.get8 t1, 42\nst.8 t1, [ac, 2]\nld.8 t2, [ac, 2]\n', 4, {10:42}),
            ('m.get8 t0, 12\nm.get8 t1, 5\nsub ac, t0, t1\nsub t2, t0, t1\nxor t3, t0, t1\nand t4, t0, t1\nor t5, t0, t1\n', 7, {1:7,10:7,11:9,12:4,13:13}),
            ('m.get8 t0, 12\nm.get8 t1, 2\nsll t2, t0, t1\nsrl t3, t0, t1\nsra t4, t0, t1\n', 5, {10:48,11:3,12:3}),
            ('n.get32 t0, 0x12345678\nn.get16 t1, 65535\naddi t2, t1, -2\naddi t2, 1\naddi t2, -1\n', 5, {8:0x12345678,9:65535,10:65533}),
            ('m.get8 t0, 12\nslli t1, t0, 2\nsrli t2, t0, 1\nxori t3, t0, 3\nori t4, t0, 3\nandi t5, t0, 3\n', 6, {9:48,10:6,11:15,12:15,13:0}),
            ('m.get8 t0, 5\nm.get8 t1, 5\nbeq t0, t1, #target\nm.geta 99\ntarget:\nm.geta 7\n', 4, {1:7}),
            ('m.get8 t0, 90\nmv sp, t0\nm.get8 t1, 77\npush.8 t1\npop.8 t2\n', 5, {2:90,10:77}),
            ('m.get8 t0, 80\nm.geta 41\nm.stplus.8 t0, 1\nm.geta 42\nm.stplus.8 t0, 1\nm.get8 t0, 80\nm.ldplus.8 t0, 1\n', 7, {1:41,8:81}),
        ]
        with tempfile.TemporaryDirectory() as directory:
            image_path=Path(directory)/'image.bin'
            for source, steps, expected in cases:
                with self.subTest(source=source):
                    image_path.write_bytes(build_image(assemble(source)))
                    result=subprocess.run([emulator,str(image_path),str(steps)],check=True,capture_output=True,text=True)
                    registers=dict(line.split('=',1) for line in result.stdout.splitlines() if line.startswith('r'))
                    for register,value in expected.items(): self.assertEqual(int(registers[f'r{register}']),value)

    def test_emulator_ram_dump_if_available(self):
        import os, subprocess, tempfile
        from pathlib import Path
        emulator = os.environ.get('ZEROLOX_EMULATOR')
        if not emulator: self.skipTest('set ZEROLOX_EMULATOR to a built C emulator')
        source = 'get t0, 0x100\nget ac, 0xAB\nsta.8 [t0]\n'
        image = build_image(assemble(source))
        with tempfile.TemporaryDirectory() as directory:
            image_path = Path(directory)/'image.bin'
            dump_path = Path(directory)/'ram.bin'
            image_path.write_bytes(image)
            for args in ([str(image_path), '3', '--dump-memory', str(dump_path)],
                         ['--dump-memory', str(dump_path), str(image_path), '3', 'none']):
                subprocess.run([emulator, *args], check=True, capture_output=True)
                ram = dump_path.read_bytes()
                self.assertEqual(len(ram), 1024 * 1024)
                self.assertEqual(ram[:len(image)], image)
                self.assertEqual(ram[0x100], 0xAB)
                self.assertEqual(ram[len(image):0x100], bytes(0x100-len(image)))
                self.assertEqual(ram[0x101:], bytes(len(ram)-0x101))
            for args in (['--dump-memory'], ['--dump-memory', str(dump_path), '--dump-memory', str(dump_path)],
                         [str(image_path), '0', '--dump-memory', directory]):
                result = subprocess.run([emulator, *args], capture_output=True)
                self.assertNotEqual(result.returncode, 0)

    def test_all_extra_forms_encode(self):
        import extra
        samples={
            'bcall10':'2', 'm.bcall10':'-2', 'blink10':'2', 'm.blink10':'-2', 'bcall21':'2', 'blink21':'-2', 'b21':'2', 'm.get5':'a0, 16', 'get5':'a0, -16', 'get16':'t0, 42', 'get32':'t0, 42', 'addi':'t0, t1, -1',
            **{x:'t0, t1, 1' for x in extra.IMM},
            **{x:'t0, t1, 2' for x in extra.BRANCH},
            **{x:'t0' for x in extra.ONE},
            **{x:'t0.8, t1.16, t2.32' for x in extra.STACK_TRIPLET},
            **{prefix+x:'t0, t1' for x in extra.PAIR_MOVES for prefix in ('', 'm.')},
            **{x:'t0, 7' for x in ('inc','dec','getpos','getneg')},
            **{x:'x+, 2' for x in extra.ITER},
            **{'m.'+x:'y-, 2' for x in extra.ITER},
            **{'m.'+x+'.'+w:'0' for x in ('ldsa','stsa') for w in extra.WIDTH},
            **{'m.'+x+'.'+w:'t0, 1' for x in ('ldplus','stplus') for w in extra.WIDTH},
            'm.bieqc':'0, 2','m.bteqa':'t0, 2','m.btneqa':'t0, 2',
        }
        for op in sorted(extra.names()):
            args=samples.get(op, samples.get(op.removeprefix('n.')))
            with self.subTest(op=op):
                self.assertIsNotNone(args)
                self.assertGreaterEqual(len(build_image(assemble(op+' '+args))),2)

if __name__ == '__main__': unittest.main()



