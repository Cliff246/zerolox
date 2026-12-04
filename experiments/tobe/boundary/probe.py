"""Exercise the R32 view in one native Zerolox C emulator."""
import argparse
from contextlib import contextmanager
import ctypes as ct
import random
import subprocess
import sys

from experiments.cpus.frontends.zerolox import family, major, minor, raw
from experiments.tobe.r64.probe import CMachine, Emulator, NativeCPU, Window, bind, vectors


READ = 1
WRITE = 2
EXECUTE = 4
BASE = 0x180000000
BUFFER = 0x4000
LOCAL_CODE = 0x1000
LOCAL_DATA = 0x80000000
LOCAL_STACK = 0x9000


class Mapping(ct.Structure):
    _fields_ = [
        ('address', ct.c_uint32),
        ('backing_address', ct.c_uint64),
        ('size', ct.c_uint64),
        ('permissions', ct.c_uint),
    ]


def memory_op(op, base, register, width):
    return major(op, base), (width << 9) | (register << 1)


ROUTINE = raw(
    major('bcall21', 0), 4,          #  0: call 8
    major('jret', 13), 0,            #  4: return to native code
    *memory_op('ld', 8, 9, 2),       #  8: load the shared word
    family(4, 17, 9),                # 12: compact shift by 17
    *memory_op('st', 8, 9, 2),       # 14: update the shared word
    minor(0, 1, 9),                  # 18: return the low word in ac
    major('jret', 0),                # 20: return to the R32 caller
    major('b21', 31), 0xfff5,        # 22: alternate entry, branch to 0
)


class NativeMachine:
    def __init__(self, library, machine):
        self.library = library
        self.machine = machine
        self.cpu = machine.contents.cpu
        self.memory = ct.cast(machine.contents.memory, ct.POINTER(Window)).contents
        self.memory.base = BASE
        ct.cast(self.cpu, ct.POINTER(NativeCPU)).contents.pc = BASE
        self.data = ct.addressof(self.memory.data.contents)

    def write(self, offset, data):
        ct.memmove(self.data + offset, data, len(data))

    def read(self, offset, size):
        return ct.string_at(self.data + offset, size)

    def get(self, register):
        return self.library.get_r(self.cpu, register)

    def set(self, register, value):
        self.library.set_r(self.cpu, register, value)

    @property
    def pc(self):
        return self.library.get_pc(self.cpu)

    @property
    def r32(self):
        return self.library.is_r32(self.machine)

    def enter(self, entry, continuation, mappings):
        entries = (Mapping * len(mappings))(*(Mapping(*mapping) for mapping in mappings))
        return self.library.enter(self.machine, entry, continuation, entries, len(entries))

    def step(self):
        self.library.step(self.machine)


class BoundaryEmulator(Emulator):
    def __init__(self, path):
        super().__init__(path, 64, native_addresses=True)
        library = ct.CDLL(path)
        machine_pointer = ct.POINTER(CMachine)
        self.enter = bind(library, 'ZLX_EMU_enter_r32_Machine', ct.c_bool,
                          machine_pointer, ct.c_uint32, ct.c_uint64,
                          ct.POINTER(Mapping), ct.c_size_t)
        self.is_r32 = bind(library, 'ZLX_EMU_is_r32_Machine', ct.c_bool, machine_pointer)

    @contextmanager
    def context(self):
        machine = self.new()
        try:
            yield NativeMachine(self, machine)
        finally:
            self.free(machine)


def configure_view(machine, code, backing):
    machine.write(backing, code)
    machine.set(2, LOCAL_STACK + 64)
    return [
        (LOCAL_CODE, BASE + backing, len(code), READ | EXECUTE),
        (LOCAL_DATA, BASE + BUFFER, 8, READ | WRITE),
        (LOCAL_STACK, BASE + backing + 0x100, 64, READ | WRITE),
    ]


def round_trip(library):
    with library.context() as machine:
        machine.write(0, raw(*memory_op('st', 8, 9, 3)))
        machine.write(0x40, raw(*memory_op('ld', 8, 12, 3)))
        machine.set(8, BASE + BUFFER)
        machine.set(9, 0x1234567800000003)
        machine.step()

        first = configure_view(machine, ROUTINE, 0x1000)
        second = configure_view(machine, ROUTINE, 0x2000)
        expected = (0x1234567800060000, 0x1234567800000000)
        for index, (entry, mappings) in enumerate(((LOCAL_CODE, first), (LOCAL_CODE + 22, second))):
            machine.set(2, LOCAL_STACK + 64)
            machine.set(3, 0xe0000080)
            machine.set(8, LOCAL_DATA)
            machine.set(18, 0x1234567880000001)
            assert machine.enter(entry, BASE + 0x40, mappings)
            assert not machine.enter(entry, BASE + 0x40, mappings)
            assert machine.pc == entry and machine.r32
            assert machine.get(18) == 0xffffffff80000001
            assert machine.get(3) == 0xffffffff80000041
            trace = []
            for _ in range(12):
                if not machine.r32:
                    break
                trace.append(machine.pc - LOCAL_CODE)
                machine.step()
                if machine.r32 and machine.pc == LOCAL_CODE + 8:
                    backing = 0x1100 + index * 0x1000
                    assert machine.get(2) == LOCAL_STACK + 56
                    assert machine.read(backing + 56, 8) == bytes.fromhex('41000080800000e0')
                if machine.r32 and machine.pc == LOCAL_CODE + 18:
                    assert int.from_bytes(machine.read(BUFFER, 8), 'little') == expected[index]
            assert trace == ([22] if index else []) + [0, 8, 12, 14, 18, 20, 4]
            assert not machine.r32 and machine.pc == BASE + 0x40
            assert machine.get(3) == 0xffffffffe0000080
            assert machine.get(8) == 0xffffffff80000000
            assert machine.get(13) == (expected[index] & 0xffffffff)
            assert machine.get(18) == 0xffffffff80000001
            # The loader provides the native address again after R32 clobbers it.
            machine.set(8, BASE + BUFFER)
            machine.step()
            assert machine.pc == BASE + 0x44 and machine.get(12) == expected[index]
    print('One CPU entered two R32 views and resumed R64 with the same register bank and shared RAM.')


def odd_transfers(library):
    with library.context() as machine:
        for op in ('j', 'jlink', 'jcall'):
            mappings = configure_view(machine, raw(major(op, 9)), 0x1000)
            machine.set(9, 0xfeed)
            assert machine.enter(LOCAL_CODE, BASE + 0x40, mappings)
            machine.step()
            assert not machine.r32 and machine.pc == BASE + 0x40
            assert machine.get(2) == LOCAL_STACK + 60
    print('Odd j, jlink, and jcall all resumed the saved R64 PC.')


def split_mapping(library):
    with library.context() as machine:
        code = raw(*memory_op('st', 8, 9, 2), major('jret', 0))
        mappings = configure_view(machine, code, 0x1000)
        mappings[1:2] = [
            (LOCAL_DATA, BASE + BUFFER, 2, WRITE),
            (LOCAL_DATA + 2, BASE + BUFFER + 8, 2, WRITE),
        ]
        machine.set(8, LOCAL_DATA)
        machine.set(9, 0x12345678)
        assert machine.enter(LOCAL_CODE, BASE + 0x40, mappings)
        machine.step()
        assert machine.read(BUFFER, 2) == b'\x78\x56'
        assert machine.read(BUFFER + 8, 2) == b'\x34\x12'
        machine.step()

        aliases = mappings + [(0, BASE + 0x1000, 2, WRITE)]
        assert not machine.enter(LOCAL_CODE, BASE + 0x40, aliases)
        assert not machine.enter(LOCAL_CODE + 1, BASE + 0x40, mappings)
        assert not machine.enter(LOCAL_CODE, BASE + 0x41, mappings)
        assert not machine.r32 and machine.pc == BASE + 0x40
    print('Sparse access crossed adjacent mappings; invalid entry and executable aliases were rejected.')


def address_edges(library):
    with library.context() as machine:
        # A wrapped data address resolves at local zero; PC movement clamps.
        code = raw(major('ld', 8), (2 << 9) | (9 << 1) | 1,
                   major('b21', 0), 3, major('jret', 0))
        mappings = configure_view(machine, code, 0x1000)
        mappings[0] = (0xfffffff6, BASE + 0x1000, len(code), READ | EXECUTE)
        mappings.append((0, BASE + BUFFER, 4, READ))
        machine.write(BUFFER, bytes.fromhex('00000080'))
        machine.set(8, 0xffffffff)
        assert machine.enter(0xfffffff6, BASE + 0x40, mappings)
        machine.step()
        assert machine.get(9) == 0xffffffff80000000
        machine.step()
        assert machine.pc == 0xfffffffe
        machine.step()
        assert not machine.r32 and machine.pc == BASE + 0x40
    print('R32 data addresses wrapped locally and the PC saturated at its 32-bit limit.')


def fault_case(library, kind):
    with library.context() as machine:
        if kind == 'native-odd':
            machine.write(0, raw(major('j', 8)))
            machine.set(8, 1)
        else:
            op = 'st' if kind == 'cross-end' else 'ld'
            mappings = configure_view(machine, raw(*memory_op(op, 8, 9, 2)), 0x1000)
            if kind == 'cross-end':
                machine.set(8, LOCAL_DATA + 6)
            else:
                mappings[0] = (LOCAL_CODE, BASE + 0x1000, 4, EXECUTE)
                machine.set(8, LOCAL_CODE)
            assert machine.enter(LOCAL_CODE, BASE + 0x40, mappings)
        machine.step()
    raise AssertionError(f'{kind} did not fault')


def compare_reference(library, reference):
    rng = random.Random(20261129)
    count = 0
    with library.context() as machine:
        for name, code in vectors(rng):
            memory = code + rng.randbytes(2048 - len(code))
            registers = dict(enumerate([0] + [rng.getrandbits(32) for _ in range(31)]))
            registers.update({1: 1051, 2: 1600, 3: 32, 8: 1024})
            before = reference.run(code, registers, memory)
            machine.write(0, memory)
            machine.write(0x1000, raw(major('j', 31)))
            for reg, value in registers.items():
                machine.set(reg, value)
            mappings = [
                (0, BASE, len(code), READ | EXECUTE),
                (len(code), BASE + len(code), len(memory) - len(code), READ | WRITE),
                (0x1000, BASE + 0x1000, 2, EXECUTE),
            ]
            assert machine.enter(0, BASE + 0x2000, mappings), name
            # Compare the instruction on identical initial state after entering.
            machine.write(0, memory)
            for reg, value in registers.items():
                machine.set(reg, value)
            machine.step()
            actual = (machine.pc, tuple(machine.get(i) & 0xffffffff for i in range(32)),
                      machine.read(0, len(memory)))
            assert actual == before, (name, actual[:2], before[:2])
            for reg in range(32):
                low = machine.get(reg) & 0xffffffff
                assert machine.get(reg) == (low | (0xffffffff00000000 if low & 0x80000000 else 0))
            ct.cast(machine.cpu, ct.POINTER(NativeCPU)).contents.pc = 0x1000
            machine.set(31, 1)
            machine.step()
            assert not machine.r32
            count += 1
    print(f'{count} R32 cases matched the stock emulator with canonical shared-register writeback.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('r64')
    parser.add_argument('--r32-reference')
    faults = {
        'cross-end': 'memory access outside mapped window',
        'no-read': 'memory access outside mapped window',
        'native-odd': 'jump target must be parcel aligned',
    }
    parser.add_argument('--fault', choices=faults, help=argparse.SUPPRESS)
    args = parser.parse_args()
    library = BoundaryEmulator(args.r64)
    if args.fault:
        fault_case(library, args.fault)
        return
    round_trip(library)
    odd_transfers(library)
    split_mapping(library)
    address_edges(library)
    for kind, message in faults.items():
        result = subprocess.run(
            [sys.executable, '-m', __spec__.name, args.r64, '--fault', kind],
            capture_output=True, text=True, timeout=10, check=False,
        )
        assert result.returncode == 1 and message in result.stdout, result
    print('Cross-window writes, unreadable code, and native odd jumps faulted.')
    if args.r32_reference:
        compare_reference(library, Emulator(args.r32_reference, 32))


if __name__ == '__main__':
    main()
