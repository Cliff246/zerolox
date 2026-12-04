"""Compare stock R32 and experimental R64 C emulators on identical bytes."""
import argparse
import ctypes as ct
import random
from collections import Counter

from experiments.cpus.frontends.zerolox import major, minor, raw
from experiments.tobe.wide.tests.differential_zerolox import CMachine, CMemory, bind, vectors


class Emulator:
    def __init__(self, path, bits, *, native_addresses=False):
        library = ct.CDLL(path)
        machine_ptr = ct.POINTER(CMachine)
        register = ct.c_uint64 if bits == 64 else ct.c_uint32
        self.new = bind(library, 'ZLX_EMU_init_Machine', machine_ptr)
        self.free = bind(library, 'ZLX_EMU_free_Machine', None, machine_ptr)
        self.step = bind(library, 'ZLX_EMU_step_Machine', None, machine_ptr)
        self.set_r = bind(library, 'ZLX_EMU_set_regiser__CPU', None, ct.c_void_p, ct.c_uint8, register)
        self.get_r = bind(library, 'ZLX_EMU_get_register__CPU', register, ct.c_void_p, ct.c_uint8)
        address_type = ct.c_uint64 if native_addresses else ct.c_uint32
        self.get_pc = bind(library, 'ZLX_EMU_get_pc__CPU', address_type, ct.c_void_p)
        self.native_addresses = native_addresses

    def run(self, code, registers, memory_image=b'', steps=1, *, base=0, entry=0):
        machine = self.new()
        try:
            cpu = machine.contents.cpu
            memory = ct.cast(machine.contents.memory, ct.POINTER(CMemory)).contents.data
            if self.native_addresses:
                # Rebase the test window and place the initial PC inside it.
                ct.cast(machine.contents.memory, ct.POINTER(Window)).contents.base = base
                ct.cast(cpu, ct.POINTER(NativeCPU)).contents.pc = base + entry
            if memory_image:
                ct.memmove(memory, bytes(memory_image), len(memory_image))
            ct.memmove(ct.addressof(memory.contents) + entry, code, len(code))
            for reg, value in registers.items():
                self.set_r(cpu, reg, value)
            for _ in range(steps):
                self.step(machine)
            return (self.get_pc(cpu), tuple(self.get_r(cpu, i) for i in range(32)),
                    bytes(memory[:len(memory_image)]))
        finally:
            self.free(machine)


class Window(ct.Structure):
    _fields_ = CMemory._fields_ + [('base', ct.c_uint64)]


class NativeCPU(ct.Structure):
    _fields_ = [('registers', ct.c_uint64 * 32), ('pc', ct.c_uint64)]


def imm(op, left, right, value):
    return raw(major(op, left), ((value & 2046) << 5) | (right << 1) | (value & 1))


def directed(candidate, storage_only=None):
    mask = (1 << 64) - 1
    hi = 1 << 32
    sign = 1 << 63
    cases = (
        ('minor move', raw(minor(0, 9, 8)), {8: hi + 1}, 9, hi + 1),
        ('minor add', raw(minor(1, 8, 9)), {8: hi - 1, 9: 1}, 1, hi),
        ('add forwards full-width ac', raw(major('add', 8), (10 << 11) | (8 << 6) | (9 << 1)),
         {1: hi, 8: 0, 9: 2}, 10, hi + 2),
        ('addi sign extends', imm('addi', 8, 9, -1), {8: 0}, 9, mask),
        ('andi sign extends', imm('andi', 8, 9, -1), {8: hi + 5}, 9, hi + 5),
        ('long shift by 32', imm('slli', 8, 9, 32), {8: 1}, 9, hi),
        ('signed shift uses bit 63', imm('srai', 8, 9, 1), {8: sign}, 9, 3 << 62),
        ('extract bit 63', imm('extb', 8, 9, 63), {8: sign}, 9, 1),
        ('sign extend bit 31', imm('sext', 8, 9, 32), {8: 1 << 31}, 9, 0xffffffff80000000),
        ('sext width 64', imm('sext', 8, 9, 64), {8: sign + 3}, 9, sign + 3),
        ('get32 zero extends', raw(major('get32', 9), 65535, 65535), {9: mask}, 9, hi - 1),
        ('shift wraps to 64', imm('slli', 8, 9, 63), {8: 2}, 9, 0),
    )
    for name, code, registers, dest, expected in cases:
        actual = candidate.run(code, registers)[1][dest]
        assert actual == expected, (name, hex(actual), hex(expected))
        if storage_only and name in ('minor move', 'minor add', 'add forwards full-width ac',
                                     'addi sign extends', 'andi sign extends', 'long shift by 32',
                                     'signed shift uses bit 63', 'sign extend bit 31'):
            before = storage_only.run(code, registers)[1][dest]
            assert before != actual, name
            print(f'Storage-only {name}: {before:#x} → {actual:#x}')

    assert candidate.run(imm('blt', 8, 9, 4), {8: 1 << 31, 9: 0})[0] == 4
    assert candidate.run(imm('blt', 8, 9, 4), {8: sign, 9: 0})[0] == 8
    assert candidate.run(imm('beq', 8, 9, 4), {8: hi, 9: 0})[0] == 4
    assert candidate.run(raw(minor(0x14, 0, 4)), {4: hi - 1, 6: hi - 1})[1][4] == hi

    image = bytearray(512)
    image[256:260] = b'\xff' * 4
    ld = raw(major('ld', 8), (2 << 9) | (9 << 1))
    assert candidate.run(ld, {8: 256}, image)[1][9] == hi - 1
    push_pop = raw(major('push32', 8), major('pop32', 9))
    _, regs, memory = candidate.run(push_pop, {2: 448, 8: hi + 5}, image, steps=2)
    assert regs[2] == 448 and regs[9] == 5 and memory[444:448] == b'\x05\0\0\0'

    # A native call uses an eight-byte slot even in the low address space.
    call_return = raw(major('bcall21', 0), 2, major('jret', 9))
    pc, regs, _ = candidate.run(call_return, {1: hi + 7, 2: 448, 3: hi + 8}, image, steps=2)
    assert pc == 4 and regs[2] == 448 and regs[3] == hi + 8 and regs[9] == hi + 7
    print(f'{len(cases) + 7} directed R64 cases passed')


def compact_shifts(candidate):
    value = 0x8000000180000001
    mask = (1 << 64) - 1
    signed = value - (1 << 64)
    for count in range(1, 32):
        results = (value << count, value >> count, signed >> count)
        for group, expected in enumerate(results, 4):
            code = raw((group << 11) | (count << 6) | (8 << 1))
            pc, registers, _ = candidate.run(code, {8: value})
            assert pc == 2 and registers[8] == expected & mask, (group, count)


def pc_saturation(candidate):
    backward = raw(minor(6, 31, 30))
    assert candidate.run(backward, {})[0] == 0

    base = 0xfffffffffffff000
    top_pc = 0xfffffffffffffffe
    image = bytes(4096)
    forward = raw(major('b21', 0), 4)
    assert candidate.run(forward, {}, image, base=base, entry=4092)[0] == top_pc
    move = raw(minor(0, 9, 8))
    assert candidate.run(move, {}, image, base=base, entry=4094)[0] == top_pc
    link_back = raw(minor(25, 31, 31))
    pc, registers, _ = candidate.run(link_back, {}, image, base=base, entry=4094)
    assert pc == top_pc - 2 and registers[3] == top_pc
    print('Native PC underflow, overflow, fallthrough and link saturation passed')


def high_addresses(candidate):
    value = 0x89abcdef01234567
    for base in (1 << 32, 0xfffffffffffff000):
        image = bytes(4096)
        st_ld = raw(major('st', 8), (3 << 9) | (9 << 1),
                    major('ld', 8), (3 << 9) | (10 << 1))
        pc, regs, memory = candidate.run(st_ld, {8: base + 4088, 9: value}, image,
                                         steps=2, base=base)
        assert pc == base + 8 and regs[10] == value
        assert memory[-8:] == value.to_bytes(8, 'little')

        # Stack triplets can preserve a full R64 alongside narrower values.
        widths = 3 | (1 << 4)
        stack_args = ((widths >> 1) << 11) | (10 << 6) | (9 << 1) | (widths & 1)
        stack = raw(major('push3', 8), stack_args, major('pop3', 8), stack_args)
        pc, regs, _ = candidate.run(stack, {2: base + 512, 8: value, 9: 0x1234, 10: 0x123456},
                                     image, steps=2, base=base)
        assert pc == base + 8 and regs[2] == base + 512
        assert regs[8:11] == (value, 0x34, 0x3456)

        # The backward displacement must sign-extend into the full PC.
        back = raw(major('b21', 31), 65535)
        assert candidate.run(back, {}, image, base=base, entry=32)[0] == base + 30

        jump = raw(major('j', 8))
        assert candidate.run(jump, {8: base + 128}, image, base=base)[0] == base + 128
        # Call at +0, return at +8, then resume at +4 with the original rp.
        call_return = raw(major('bcall21', 0), 4, 0, 0, major('jret', 9))
        pc, regs, memory = candidate.run(call_return, {1: value, 2: base + 512, 3: base + 64},
                                         image, steps=2, base=base)
        assert pc == base + 4 and regs[2:4] == (base + 512, base + 64) and regs[9] == value
        assert memory[504:512] == (base + 64).to_bytes(8, 'little')
    print('Native fetch, branch, jump, load/store, spills and call/return passed at both high bases')


def compare_legacy(stock, candidate):
    rng = random.Random(20261129)
    changes = Counter()
    upper_only = Counter()
    count = 0
    for name, code in vectors(rng):
        memory = code + rng.randbytes(2048 - len(code))
        registers = dict(enumerate([0] + [rng.getrandbits(32) for _ in range(31)]))
        registers.update({1: 1051, 2: 1600, 3: 32, 8: 1024})
        before = stock.run(code, registers, memory)
        after = candidate.run(code, registers, memory)
        if before != after:
            low_after = (after[0], tuple(value & 0xffffffff for value in after[1]), after[2])
            (upper_only if before == low_after else changes)[name] += 1
        count += 1
    print(f'{count} legacy cases: {sum(upper_only.values())} upper-half-only changes, '
          f'{sum(changes.values())} low-half or control-flow changes')
    print('Upper-half-only by form:', dict(sorted(upper_only.items())))
    print('Low-half or control-flow by form:', dict(sorted(changes.items())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stock')
    parser.add_argument('candidate')
    parser.add_argument('--storage-only')
    args = parser.parse_args()
    candidate = Emulator(args.candidate, 64, native_addresses=True)
    directed(candidate, Emulator(args.storage_only, 64) if args.storage_only else None)
    compact_shifts(candidate)
    pc_saturation(candidate)
    high_addresses(candidate)
    compare_legacy(Emulator(args.stock, 32), candidate)


if __name__ == '__main__':
    main()
