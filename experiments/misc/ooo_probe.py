"""Test out-of-order issue using the shared Zerolox binary frontend.

From the repository root, run python3 -m experiments.misc.ooo_probe.
The matched strict and bypass configurations differ only in whether issue
can skip a blocked entry. Both retire architectural packets in order.
The experiment serializes memory operations and stops fetching at branches.
"""

from collections import deque
from dataclasses import dataclass
from random import Random

from experiments.cpus.base import O, T
from experiments.cpus.backends.in_order import InOrderBackend
from experiments.cpus.backends.settings import InOrderSettings
from experiments.cpus.frontends.settings import FrontendSettings
from experiments.cpus.frontends.zerolox import ZeroloxFrontend, family, major, minor, raw

MEMORY_OPS = (O.LD, O.ST)

def snapshot(cpu):
    return cpu.arch_pc, tuple(cpu.registers), bytes(cpu.memory)

class Reference(InOrderBackend):
    def __init__(self, frontend, settings):
        super().__init__(frontend, settings)
        self.history = []

    def writeback(self, work):
        super().writeback(work)
        if work.last:
            self.history.append(snapshot(self))

@dataclass(eq=False)
class Entry:
    work: object
    sources: tuple
    error: ValueError | None = None
    complete: bool = False

class Probe(InOrderBackend):
    """Eight-entry issue window with producer tags and a 12-entry reorder buffer."""

    def __init__(self, frontend, settings, bypass):
        super().__init__(frontend, settings)
        self.bypass = bypass
        self.window = []
        self.rob = deque()
        self.memory_order = deque()
        self.history = []
        self.issues = []
        self.finishes = []
        self.group_sizes = {}

    @property
    def done(self):
        return self.eof and not self.rob and not self.queue and not self.publisher

    def rename(self):
        # Capture each source before publishing the new destination producer.
        for _ in range(self.width):
            if not self.queue or len(self.window) == 8 or len(self.rob) == 12:
                break
            work = self.queue.popleft()
            sources = []
            for operand in (work.u.src1, work.u.src2):
                producer = self.pending.get(operand)
                sources.append(producer if producer is not None else self.get_paramater(*operand))
            entry = Entry(work, tuple(sources))
            self.rob.append(entry)
            self.window.append(entry)
            self.group_sizes[work.group] = self.group_sizes.get(work.group, 0) + 1
            if work.dest is not None:
                self.pending[work.dest] = entry
            if work.u.op in MEMORY_OPS:
                self.memory_order.append(entry)

    def execute_memory(self, entry):
        work = entry.work
        self.memory_order.popleft()
        try:
            super().memory_step(work)
        except ValueError as error:
            entry.error = error
        if work.store:
            work.group.stores.append(work.store)

    def tick_retire(self):
        for entry in self.wb:
            work = entry.work
            entry.complete = True
            self.finishes.append((self.cycles, work.group.packet.pc, work.u.op.name))

        retired_uops = 0
        while self.rob and retired_uops < self.width:
            group = self.rob[0].work.group
            size = self.group_sizes[group]
            if size != len(group.packet.ops):
                break
            entries = list(self.rob)[:size]
            if any(not entry.complete for entry in entries):
                break
            if retired_uops and retired_uops + size > self.width:
                break
            for entry in entries:
                if entry.error:
                    raise entry.error
            target = entries[-1].work.target
            if target is not None and target % self.frontend.instruction_alignment:
                raise ValueError("unaligned jump target")
            for entry in entries:
                work = entry.work
                dest = work.dest
                if dest is not None:
                    bank, index = dest
                    if bank == T.REGISTER:
                        self.registers[index] = work.value
                    if self.pending.get(dest) is entry:
                        del self.pending[dest]
                self.rob.popleft()
            for addr, data in group.stores:
                self.memory[addr:addr + len(data)] = data
            self.free_i.update(group.immed)
            self.free_l.update(group.latches)
            assert self.groups.pop(0) is group
            del self.group_sizes[group]
            self.arch_pc = group.packet.next_pc if target is None else target
            if group.packet.branch:
                self.pc = self.arch_pc
                self.block = False
            self.retired += 1
            self.uops += size
            retired_uops += size
            self.history.append(snapshot(self))

    def step(self):
        self.cycles += 1
        self.tick_retire()
        for entry in self.mem:
            if entry.work.u.op in MEMORY_OPS:
                self.execute_memory(entry)
        self.wb = self.mem
        for entry in self.ex:
            super().execute(entry.work)
        self.mem, self.ex = self.ex, []
        memory_issued = False
        # Memory operations retain program order, even when an ALU op bypasses one.
        for entry in self.window[:]:
            work = entry.work
            mem = work.u.op in MEMORY_OPS
            ready_memory = not mem or (not memory_issued and self.memory_order[0] is entry)
            values = tuple(
                (source.work.value if source.error is None else 0)
                if isinstance(source, Entry) else source for source in entry.sources
            )
            if not ready_memory or None in values:
                if self.bypass:
                    continue
                break
            work.a, work.b = values
            self.ex.append(entry)
            self.window.remove(entry)
            memory_issued |= mem
            self.issues.append((self.cycles, work.group.packet.pc, work.u.op.name))
            if len(self.ex) == self.width:
                break
        self.publish()
        self.rename()

def ld(dst, base, offset=0, width=2):
    off = offset & 511
    return [major('ld', base), ((off >> 4) << 11) | (width << 9) | (((off >> 1) & 7) << 6) | (dst << 1) | (off & 1)]

def st(src, base, offset=0, width=2):
    _, second = ld(src, base, offset, width)
    return [major('st', base), second]

def mov_imm(reg, value):
    return family(7, value, reg)

def add_imm(reg, value=1):
    return family(2, value, reg)

def run(words, setup=None, publication=2, fault=None, width=2):
    settings = InOrderSettings(issue_width=width, memory_size=256)
    frontend_settings = FrontendSettings(packets_per_cycle=publication)
    code = raw(*words)
    cpus = []
    for make_cpu in (
        lambda frontend: Reference(frontend, settings),
        lambda frontend: Probe(frontend, settings, False),
        lambda frontend: Probe(frontend, settings, True),
    ):
        cpu = make_cpu(ZeroloxFrontend(code, settings=frontend_settings))
        cpu.registers[2] = 192
        cpu.registers[8] = 64
        cpu.memory[64:80] = bytes(range(1, 17))
        if setup:
            setup(cpu)
        try:
            cpu.run(max_cycles=4000)
        except ValueError as error:
            assert fault and fault in str(error), str(error)
        else:
            assert fault is None
        cpus.append(cpu)
    ref, ordered, bypass = cpus
    for cpu in (ordered, bypass):
        assert ref.history == cpu.history, (words, ref.history, cpu.history)
        assert snapshot(ref) == snapshot(cpu)
        assert ref.retired == cpu.retired
    return cpus

def main():
    # ld r9,[r8]; addi r9,1 (RAW); mov r10,7 (independent).
    witness = ld(9, 8) + [add_imm(9), mov_imm(10, 7)]
    cpus = run(witness)
    assert cpus[2].issues == [(2, 0, 'LD'), (3, 6, 'ADD'), (4, 4, 'ADD')]
    assert cpus[2].registers[9:11] == [0x04030202, 7]
    for name, cpu in zip(('repo', 'strict', 'bypass'), cpus):
        print(name, cpu.cycles, 'issue', getattr(cpu, 'issues', None), 'WB', getattr(cpu, 'finishes', None),
              'retire next-PCs', [pc for pc, _, _ in cpu.history])

    def kernel(n):
        return sum((ld(9, 8) + [add_imm(9), add_imm(10), add_imm(11)] for _ in range(n)), [])

    fixed = {
        'witness': witness,
        'load/use plus independent work x32': kernel(32),
        'load/use chain x32': (ld(9, 8) + [add_imm(9)]) * 32,
        'independent ALU x128': [add_imm(9 + i % 12) for i in range(128)],
        # Older add waits for load and reads old ac. Younger geta writes ac.
        # Following add reads the new ac. Later r9 write tests WAW.
        'ac WAR and register WAW': ld(9, 8) + [minor(2, 14, 9), minor(4, 0, 7), minor(2, 15, 9), mov_imm(9, 5)],
        # Young SP update and ALU work can run before all stores are complete.
        'mixed width push3/pop3': [mov_imm(10, 13), major('push3', 8), 0x9292, major('pop3', 11),
                                   (18 << 11) | (13 << 6) | (12 << 1), add_imm(22)],
        'fused accumulator move/add': [minor(4, 0, 3), major('add', 8), (10 << 11) | (9 << 6) | (9 << 1),
                                        add_imm(20), add_imm(9), add_imm(10)],
        'overlapping store/load': ld(9, 8) + st(9, 8, 7, 0) + ld(10, 8, 6, 1) + [add_imm(22)],
        'same-packet post-update dependency': [0x7c11, add_imm(8), minor(2, 10, 8), add_imm(22)],
        'taken branch': ld(9, 8) + [minor(6, 0, 2), mov_imm(20, 7), mov_imm(21, 3)],
        'untaken branch': [minor(4, 0, 1), minor(7, 0, 2), mov_imm(20, 7), mov_imm(21, 3)],
        'call/return': [(26 << 11) | (3 << 1) | 1, (6 << 11) | (4 << 1) | 1, mov_imm(20, 7),
                        mov_imm(21, 11), major('jret', 22), mov_imm(23, 1)],
    }
    for name, words in fixed.items():
        ref, ordered, bypass = run(words)
        print(f'{name}: {ref.retired} retired, cycles repo/strict/OoO {ref.cycles}/{ordered.cycles}/{bypass.cycles}')
    for publication in (1, 2):
        for width in (1, 2):
            cpus = run(kernel(32), publication=publication, width=width)
            print('kernel sensitivity', publication, width, [cpu.cycles for cpu in cpus])
    for words, expected in (
        ([mov_imm(20, 17)] + ld(9, 8, 191) + [add_imm(9), mov_imm(21, 5)], 'memory fault'),
        ([mov_imm(20, 17), major('jret', 21)], 'unaligned jump'),
    ):
        cpus = run(words, setup=lambda cpu: cpu.registers.__setitem__(3, 1), fault=expected)
        assert all(cpu.registers[20:22] == [17, 0] and cpu.retired == 1 for cpu in cpus)
    rng = Random(20261129)
    for seed in range(500):
        program = []
        for _ in range(32):
            reg, other = rng.randint(9, 15), rng.randint(9, 15)
            width = rng.randrange(3)
            choices = (
                [mov_imm(reg, rng.randint(1, 31))],
                [add_imm(reg)],
                [minor(1, reg, other)],
                [minor(2, reg, other)],
                ld(reg, 8, rng.randrange(16), width),
                st(reg, 8, rng.randrange(16), width),
                [major('add', other), (reg << 11) | (20 << 6) | (other << 1)],
            )
            program.extend(rng.choice(choices))
        run(program)
    print('Passed 500 randomized 32-instruction programs, 16,000 retirement-state comparisons per backend.')

if __name__ == '__main__':
    main()
