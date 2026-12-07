# CPU test suite

This replaces the initial `zlx3_plan/zlx3.py` scaffold with shared definitions in
`base.py` and the previously tested reference simulation split by responsibility.
When integrating into the repository, remove `experiments/cpus/zlx3_plan/zlx3.py`
after copying this directory's files. No remote repository changes are included.

## Structure

- `base.py`: original 6+5+7+7+7 microinstruction layout, typed operands,
  packet builder, frontend/backend protocols. The 32-bit word is the operation
  encoding; a Packet carries simulator metadata and literal allocations separately.
- `frontends/`: Zerolox R32 binary translation, an RV32I subset, direct packets,
  and frontend publication settings.
- `backends/`: five-stage ordered reference model and backend settings.
- `settings.py`: machine configurations combining a frontend and backend.
- `tests/`: original tests plus independent frontend/backend integration tests.

Run from repository root:

```sh
python -m unittest discover -s experiments/cpus/tests -t . -v
```

Example (RV32I ADDI x8,x0,7):

```python
from experiments.cpus.settings import RV32_DUAL
from experiments.cpus.frontends.settings import FrontendSettings
cpu = RV32_DUAL.build(bytes.fromhex('13047000'),
                     settings=FrontendSettings(packets_per_cycle=2)).run()
print(cpu.registers[8], cpu.cycles, cpu.retired, cpu.uops)
for row in cpu.trace:
    print(row)
```

## Model contract and limits

D -> II -> EX -> MEM -> WB. In-order issue, configurable issue width 1/2,
EX/MEM forwarding, one memory operation per issue batch, group-atomic modeled
architectural writes, no prediction. Both lanes currently have identical
capabilities. Frontend publication rate counts architectural packets, not fetched
bytes; it is not a real fetch/decode timing model. The 8-uop queue excludes the
publisher staging buffer and other sideband state. Actual packet metadata,
allocation hardware, hazard control and pipeline latches require RTL design.

The reference operation set is 32-bit with 32 registers, register zero, 32
immediate slots and 32 latch slots. The original `ParamaterType` spelling and
opcode numbering are preserved. The fixed conventions are intentionally not a
universal representation of every ISA (e.g. flags, arbitrary register counts,
W64, FP, system operations and more addressing forms need extensions).

RV32I subset: integer ALU, immediate ALU, upper-immediate, loads/stores,
conditional branches, JAL/JALR. Not a compliance implementation: no M, C,
CSR, FENCE, system instructions, trap/interrupt delivery or full alignment/fault
behavior. Zerolox binary frontend follows the earlier reference translator;
not exhaustively validated against the C emulator. No real cache, stack unit,
multicycle numerical units, or asymmetric P/C implementation is modeled yet.
Results are only cycle-accurate for these defined reference timing rules.

## ZLX-2 system-control reference

`backends/system.py` is a functional, single-threaded architectural experiment
using the existing Zerolox binary frontend for ordinary operations. System
operations are symbolic two-byte fixtures at chosen PCs, not allocated opcodes.
Run `python3 -m unittest experiments.cpus.tests.test_system -v`.

Provisional operations: syscall, sercall, brk, eret, getk, setk, wait, irqack,
sync, cache (clean, dirty, invalidate, flush, fill), publish. K register indices
are test-local. Cache operations are privileged for this experiment; invalidate
can discard dirty data, flush writes it back. Cache is optional, write-back,
FIFO replacement, configurable 8/16/32/64-byte lines, no latency claims.
Memory checks use physical base and exclusive limit, not address translation.
Trap vectors are base + 4*cause; synchronous faults save faulting PC, explicit
calls save next PC; external IRQ and timer save the interrupted PC.
The KSP register exchanges with R2 on user-to-kernel entry/return.
Nested exceptions halt rather than overwrite the single trap frame.
Timer is counted in functional steps, not hardware clocks.
The three aligned pages around PC exclude instruction publication even in
kernel mode; ordinary data stores remain legal. The separate instruction
view is an abstract visibility model rather than hardware storage.
Publication is kernel-mediated provisionally. No TLB, SMP, hardware aliasing,
DMA, or precise cache timings. SystemFrontend saturates to UINT32_MAX and
then checks instruction alignment; the legacy timing frontend retains its
existing last-even-address saturation for backwards-compatible tests.

### ZLX-2 R32 arithmetic

Seven symbolic three-register forms: `mul`, `mulhi/mulhiu`, `div/divu`,
`rem/remu` execute in either privilege mode. `mul` returns the product modulo
2^32, independent of signedness; there is no separate `mulu`. High multiply
selects the high 32 bits of the signed or unsigned 64-bit product. Signed quotient truncates toward zero (remainder has dividend
sign). Provisional arithmetic faults: divide/remainder by zero and signed
quotient overflow (INT_MIN / -1) trap without modifying the destination;
INT_MIN % -1 returns zero. No binary opcode allocation or arithmetic timing
is committed. Randomized differential tests cover both signednesses.

### ZLX-2 paging probe (standalone experiment)

The functional system backend still uses base/limit protection. This separate
probe explores a compact MMU without assigning architectural registers or
opcodes or changing ZLX-1. It assumes 20-bit byte addresses on both sides
of translation, 4 KiB pages, a 16-bit external bus and 32-bit cache interface
(provisional bus assumptions, not modeled timings), and 256 KiB of installed
RAM. A flat page table occupies 512 bytes: 256 two-byte little-endian PTEs,
with an 8-bit physical frame number, valid bit 15, writable bit 14, and other
bits reserved. Unmapped pages, absent RAM, and out-of-range addresses fault.
Multi-byte stores validate every byte before committing any data.

The FIFO translation cache compares hardware refill (one PTE read per miss)
with an abstract software refill trap performing the same lookup. The trace
contains 12,288 references, including two repeatedly accessed pages.

| Total working-set pages | 4 entries | 8 entries | 16 entries |
| --- | ---: | ---: | ---: |
| 6 | 6,828 | 6 | 6 |
| 14 | 6,828 | 5,268 | 14 |

The counts are misses/PTE reads; software refill also takes one trap per
miss. They are not measured execution times or transistor costs. No integrated
MMU, page execution permission, DMA, or cache coherence is claimed here.

Run `python3 -m unittest experiments.cpus.tests.test_paging_probe -v` for
the assertions, or `python3 experiments/cpus/tests/test_paging_probe.py` for
the trace counts.
