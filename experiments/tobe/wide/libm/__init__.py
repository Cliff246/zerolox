"""Single-precision libm compiler problems and hand-written W baselines."""
from functools import cache
from pathlib import Path
import gzip
import json
import struct

ROOT = Path(__file__).parent
CATALOG = json.loads((ROOT / 'catalog.json').read_text())
PROFILE_CASES = 512


def canonical(bits):
    return 0x7fc00000 if bits & 0x7fffffff > 0x7f800000 else bits


@cache
def vectors():
    data = gzip.decompress((ROOT / 'vectors.bin.gz').read_bytes())
    record = struct.Struct('<III')
    offset = 0
    groups = {}
    for name, entry in sorted(CATALOG.items(), key=lambda item: item[1]['id']):
        end = offset + entry['cases'] * record.size
        groups[name] = tuple(record.iter_unpack(data[offset:end]))
        offset = end
    if offset != len(data):
        raise ValueError('libm reference vector file has the wrong size')
    return groups


class HandKernel:
    def __init__(self, name, *, assembly=None, data=None):
        # The applied assembler imports workloads_v2, so initialize it at build time.
        from ..applied.run import assembler
        self.source = (assembly or ROOT / 'assembly' / (name + '.zlx')).read_text()
        obj = assembler.assemble(self.source)
        self.code = assembler.build_image(obj)
        self.bytes = len(self.code)
        self.parts = [self.code[pc:pc+size] for pc,size,_,_ in assembler.link(obj)[0] if size]
        layout = CATALOG[name]['data'] if data is None else data
        self.blobs = {int(address): bytes.fromhex(value) for address, value in layout.items()}
        end = self.bytes
        for address, blob in sorted(self.blobs.items()):
            if address < end or address + len(blob) > 8192:
                raise ValueError('constant data overlaps code, another block, or the end of memory')
            end = address + len(blob)
        self.result = (('w', 20, 32),)

    def execute(self, inputs, retired=None):
        from ..workloads_v2 import wire_key
        from ..zerolox_reference import Machine, ZLX3_V2
        cpu = Machine(self.code, ZLX3_V2, memory_size=8192, trace=retired is not None)
        cpu.wide.registers[:len(inputs)] = inputs
        cpu.registers[8], cpu.registers[10] = 4096, 4352
        for address, data in self.blobs.items():
            cpu.memory[address:address+len(data)] = data
        cpu.run()
        if retired is not None:
            retired.update(wire_key(words[0]) for _,words,_,_ in cpu.trace)
        return (canonical(cpu.wide.registers[20] & 0xffffffff),), cpu.retired


@cache
def answers(name):
    arity = CATALOG[name]['input_count']
    return {row[:arity]: row[2] for row in vectors()[name]}


def register(problem):
    from functools import partial
    for name, entry in CATALOG.items():
        if 'data' in entry:
            def oracle(*args, name=name):
                return answers(name)[args]
            problem('Scalar libm', name, entry['input_count'], partial(HandKernel, name),
                    oracle, domain='libm')
