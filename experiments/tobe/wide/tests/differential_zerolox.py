"""Compare every implemented R opcode against a locally built C emulator."""
import argparse
import ctypes as ct
import random

from experiments.cpus.frontends.zerolox import MAJOR, family, major, minor, raw
from ..zerolox_reference import Machine


class CMachine(ct.Structure):
    _fields_ = [('cpu', ct.c_void_p), ('memory', ct.c_void_p)]


class CMemory(ct.Structure):
    _fields_ = [('data', ct.POINTER(ct.c_uint8)), ('size', ct.c_uint64)]


def bind(library, name, result, *arguments):
    function = getattr(library, name)
    function.argtypes = arguments
    function.restype = result
    return function


def vectors(rng):
    for _ in range(32):
        for cls in range(2, 9):
            yield f'class {cls:02x}', raw(family(cls, rng.randrange(1 if 4 <= cls <= 6 else 0, 32), 8))
        for opcode in range(31):
            if opcode in (0x16, 0x17, 0x18):
                continue
            if 9 <= opcode <= 16:
                a = rng.randrange(3) * 8 + rng.randrange(8)
                if opcode <= 12:
                    a = (a & ~7) | rng.randrange(8)
            else:
                a = rng.randrange(32)
            b = rng.randrange(32) if opcode >= 27 else 8
            if opcode == 28 and a == b and a != 0:
                b = 0
            yield f'minor {opcode:02x}', raw(minor(opcode, a, b))
        for op in MAJOR:
            if op in ('pushp', 'popp', 'reserved'):
                continue
            left = 8
            second = rng.randrange(65536)
            if op in ('j', 'jcall', 'jlink', 'jret', 'addpc',
                      'push8', 'push16', 'push32', 'pop8', 'pop16', 'pop32',
                      'anda', 'aand', 'ora', 'aor', 'xora', 'axor'):
                yield op, raw(major(op, left))
                continue
            if op in ('ld', 'st'):
                second = (second & ~0x600) | (rng.randrange(3) << 9)
            elif op in ('push3', 'pop3'):
                regs = rng.sample((0, 1, 3, 8, 9, 10, 11, 12, 31), 3)
                left, right, dest = regs
                widths = sum(rng.randrange(3) << (2 * i) for i in range(3))
                second = ((widths >> 1) << 11) | (dest << 6) | (right << 1) | (widths & 1)
            elif op in ('sext', 'extb'):
                value = rng.randrange(1, 33) if op == 'sext' else rng.randrange(32)
                second = ((value >> 1) << 6) | (second & 62) | (value & 1)
            elif op in ('add', 'sub', 'sll', 'srl', 'sra', 'xor', 'or', 'and', 'andn',
                        'clt', 'cge', 'cltu', 'cgeu', 'ceq', 'cneq'):
                move = 31
                dest = rng.randrange(2, 31)
                right = rng.randrange(32)
                left = rng.choice((1, 31, rng.randrange(32)))
                second = (dest << 11) | (move << 6) | (right << 1) | rng.randrange(2)
            parcels = (second, rng.randrange(65536)) if op == 'get32' else (second,)
            yield op, raw(major(op, left), *parcels)


def compare(shared_object):
    rng = random.Random(20261129)
    library = ct.CDLL(shared_object)
    machine_ptr = ct.POINTER(CMachine)
    new = bind(library, 'ZLX_EMU_init_Machine', machine_ptr)
    free = bind(library, 'ZLX_EMU_free_Machine', None, machine_ptr)
    step = bind(library, 'ZLX_EMU_step_Machine', None, machine_ptr)
    set_r = bind(library, 'ZLX_EMU_set_regiser__CPU', None,
                 ct.c_void_p, ct.c_uint8, ct.c_uint32)
    get_r = bind(library, 'ZLX_EMU_get_register__CPU', ct.c_uint32, ct.c_void_p, ct.c_uint8)
    get_pc = bind(library, 'ZLX_EMU_get_pc__CPU', ct.c_uint32, ct.c_void_p)
    tested = set()
    count = 0
    for name, code in vectors(rng):
        initial_memory = code + rng.randbytes(2048 - len(code))
        py = Machine(code, memory_size=len(initial_memory))
        py.memory[:] = initial_memory
        py.registers[:] = [0] + [rng.getrandbits(32) for _ in range(31)]
        # Valid unaligned data addresses, stack space, and aligned indirect targets.
        py.registers[1:4] = [1051, 1600, 32]
        py.registers[8] = 1024
        c = new()
        try:
            memory = ct.cast(c.contents.memory, ct.POINTER(CMemory)).contents.data
            ct.memmove(memory, initial_memory, len(initial_memory))
            for i, value in enumerate(py.registers):
                set_r(c.contents.cpu, i, value)
            py.step()
            step(c)
            expected = (get_pc(c.contents.cpu),
                        [get_r(c.contents.cpu, i) for i in range(32)],
                        bytes(memory[:len(initial_memory)]))
            actual = (py.pc, py.registers, bytes(py.memory))
            if actual != expected:
                diffs = [(i, hex(left), hex(right))
                         for i, (left, right) in enumerate(zip(actual[1], expected[1]))
                         if left != right]
                raise AssertionError(
                    f'{name} {code.hex()}: PC Python/C {actual[0]:#x}/{expected[0]:#x}, '
                    f'registers Python/C {diffs}, memory equal {actual[2] == expected[2]}'
                )
        finally:
            free(c)
        tested.add(name)
        count += 1
    print(f'{count} R instruction cases across {len(tested)} opcode forms matched C')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shared_object')
    compare(parser.parse_args().shared_object)
