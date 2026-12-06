"""Instruction-level R32 reference and experimental ZLX-3 W profile."""
from dataclasses import dataclass
from operator import add, and_, eq, ge, lt, ne, or_, sub, xor

from experiments.cpus.base import MASK, O, T, sx
from experiments.cpus.frontends.zerolox import ZeroloxFrontend, clamp_pc
from .encoding import TRANSFERS, WIDE_OPS
from .zerolox_wide import WideState
from .zerolox_wide_v2 import WideStateV2
from .encoding_v2 import V2_OPS


class Fault(ValueError):
    """An architectural instruction or memory fault with the faulting byte PC."""

    def __init__(self, pc, message):
        self.pc = pc
        super().__init__(f'{pc:#010x}: {message}')


@dataclass(frozen=True)
class Profile:
    name: str
    wide_bits: int = 0
    c_version: int = 1


ZLX1 = Profile('zlx1')
ZLX3_EXPERIMENTAL = Profile('zlx3', wide_bits=64)
ZLX3_V2 = Profile('zlx3-v2', wide_bits=64, c_version=2)
PROFILES = {profile.name: profile for profile in (ZLX1, ZLX3_EXPERIMENTAL, ZLX3_V2)}

ALU = {
    O.ADD: add, O.SUB: sub, O.AND: and_, O.OR: or_, O.XOR: xor,
    O.CEQ: eq, O.CNE: ne, O.CLTU: lt, O.CGEU: ge,
    O.CLT: lambda a, b: sx(a, 32) < sx(b, 32),
    O.CGE: lambda a, b: sx(a, 32) >= sx(b, 32),
    O.SLL: lambda a, b: a << (b & 31),
    O.SRL: lambda a, b: a >> (b & 31),
    O.SRA: lambda a, b: sx(a, 32) >> (b & 31),
}


class MemoryFrontend(ZeroloxFrontend):
    def __init__(self, image, base, memory):
        super().__init__(image, base=base)
        self.memory = memory

    def parcel(self, pc):
        if pc < self.base or pc + 2 > self.end or pc & 1:
            raise ValueError(f'bad fetch {pc:#x}')
        return int.from_bytes(self.memory[pc:pc + 2], 'little')


class Machine:
    """Run an image until PC reaches its end, or step one instruction at a time."""

    def __init__(self, image, profile=ZLX1, *, base=0, memory_size=1024 * 1024,
                 trace=False):
        if not 0 <= base <= MASK or not base + len(image) <= memory_size <= MASK + 1:
            raise ValueError('image does not fit in memory')
        self.profile = profile
        self.memory = bytearray(memory_size)
        self.memory[base:base + len(image)] = image
        self.frontend = MemoryFrontend(image, base, self.memory)
        self.registers = [0] * 32
        self.wide = (WideStateV2 if profile.c_version == 2 else WideState)(profile.wide_bits) if profile.wide_bits else None
        self._u_exceptions = 0  # Accrued FP exceptions for this thread.
        self.pc = base
        self.retired = 0
        self.parcels = 0
        self.trace = [] if trace else None

    @property
    def done(self):
        return self.pc == self.frontend.end

    def read_r(self, index):
        return self.registers[index] & MASK if index else 0

    def read_mem(self, address, size):
        self.check_mem(address, size)
        return int.from_bytes(self.memory[address:address + size], 'little')

    def check_mem(self, address, size):
        if not 0 <= address <= len(self.memory) - size:
            raise ValueError(f'memory access at {address:#x} ({size} bytes)')

    def step(self):
        if self.done:
            return False
        pc = self.pc
        try:
            first = self.frontend.parcel(pc)
            opcode = first >> 6
            wide_form = (TRANSFERS.get(first >> 11), 1) if first & 1 else WIDE_OPS.get(opcode)
            if not first & 1 and opcode in V2_OPS:
                if self.profile.c_version != 2:
                    raise ValueError('reserved W v2 instruction')
                wide_form = V2_OPS[opcode]
            if wide_form and wide_form[0] is not None:
                if self.wide is None:
                    raise ValueError('reserved W instruction')
                name, count = wide_form
                parcels = tuple(self.frontend.parcel(pc + 2 * i) for i in range(count))
                target = self.wide.execute(self, name, parcels)
            else:
                packet = self.frontend.packet(pc)
                count = (packet.next_pc - pc) // 2
                parcels = tuple(self.frontend.parcel(pc + 2 * i) for i in range(count))
                name = 'R'
                target = self._execute_r(packet)
        except (ValueError, NotImplementedError) as error:
            raise Fault(pc, str(error)) from error
        self.pc = clamp_pc(pc + 2 * count if target is None else target)
        self.retired += 1
        self.parcels += count
        if self.trace is not None:
            self.trace.append((pc, parcels, name, self.pc))
        return True

    def _execute_r(self, packet):
        writes = {}
        stores = []
        latches = [0] * packet.latches
        target = None

        def read(operand):
            kind, index = operand
            if kind == T.REGISTER:
                return writes.get(index, self.read_r(index))
            if kind == T.LATCH:
                return latches[index]
            if kind == T.IMMEDIATE:
                return packet.constants[index]
            return 0

        for uop in packet.ops:
            op = uop.op
            left, right = read(uop.src1), read(uop.src2)
            if op == O.JMP or op == O.JMPC:
                target = left if op == O.JMP else right if left else None
                continue
            if op == O.ST:
                size = 1 << uop.extra
                self.check_mem(left, size)
                stores.append((left, (right % (1 << (8 * size))).to_bytes(size, 'little')))
                continue
            if op == O.LD:
                size = 1 << uop.extra
                value = self.read_mem(left, size)
                # Preserve packet store order if a future R lowering mixes reads and writes.
                for address, data in stores:
                    for offset, byte in enumerate(data):
                        shift = 8 * (address + offset - left)
                        if 0 <= shift < 8 * size:
                            value = (value & ~(255 << shift)) | (byte << shift)
            else:
                value = int(ALU[op](left, right)) & MASK
            kind, index = uop.dst
            if kind == T.REGISTER and index:
                writes[index] = value
            if kind == T.LATCH:
                latches[index] = value
        if target is not None and target & 1:
            raise ValueError('unaligned jump target')
        for index, value in writes.items():
            self.registers[index] = value
        for address, data in stores:
            self.memory[address:address + len(data)] = data
        return target

    def run(self, max_steps=100_000):
        for _ in range(max_steps):
            if not self.step():
                return self
        if not self.done:
            raise RuntimeError(f'instruction limit at {self.pc:#x}')
        return self
