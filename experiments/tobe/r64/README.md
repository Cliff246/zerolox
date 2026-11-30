# Local R64 emulator experiment

The native prototype uses 64-bit R registers, PC, address arithmetic,
and return slots. It reuses the existing instruction parcels. Width code
3 selects an eight-byte memory operand. The explicit push32 and pop32
operations still transfer four bytes.

The emulator backs a bounded window of guest memory at a configurable
64-bit base. Tests can put code and data near the top of the address
space without allocating the whole address space on the host.

## Findings

| Area | Result |
|---|---|
| Register storage alone | The upper half still disappears through the move, operand, or staged-write paths. A minor move of 0x100000001 produces 1 on the storage-only build. |
| Signed ops and shifts | Signed comparisons and arithmetic shifts use bit 63. Register and two-parcel immediate shifts consume six count bits. The compact shift has only five count bits. The extb and sext fields already fit the wider ranges. |
| Constants and spills | get32 zero-extends. Width code 3 now loads and stores eight bytes in the sized forms. Explicit push32/pop32 still preserve just the low half. |
| Addresses | Native fetch, backward branches, indirect jumps, and loads/stores ran above 4 GiB and in a window ending at 0xffffffffffffffff. Relative branch displacements retain their encoded width and sign-extend into the PC. |
| Stack ABI | Calls store full 64-bit return pointers in eight-byte slots. Old binaries expecting four-byte return slots need the R32 execution profile. |
| W interaction | The W probe is still an R32/W64 experiment. R64/W64 can exchange a full raw value in one transfer. The existing low-chunk moves and integer/FP conversions need explicitly chosen widths for the native profile. |
| Tooling | The C register and PC accessors use a 64-bit host ABI. The probe binds R32 and R64 separately. It emits raw parcels for the native-width cases. |

The stock C build matches the Python R32 reference on 2,784 generated
one-instruction cases across 87 forms. The earlier data-path-only R64
build changed 139 outcomes only in the upper register halves and 111
low-half or control-flow outcomes. The native build changes 139
upper-half-only outcomes and 370 low-half, control-flow, or memory
outcomes. The comparison includes PC rollover and the call stack.
These counts describe the corpus and the experiment's width rules.

The probe passed 19 directed R64 cases and high-address checks in
two windows under the undefined-behavior sanitizer. CMake was
unavailable in the test environment.

## Reproduce

Build the following shared library once from the stock worktree and
once from the experiment worktree. Set the output filename to an
absolute path for each build.

```sh
cc -shared -fPIC -O2 -Isrc/mylibrary -Isrc/zerolox/commons \
    src/mylibrary/MY_commons.c src/zerolox/commons/isa/ISA_zerolox.c \
    src/zerolox/emulator/EMU__CPU.c src/zerolox/emulator/EMU_Machine.c \
    src/zerolox/emulator/EMU_Memory.c -o /tmp/zerolox-r64.so
python -m experiments.tobe.r64.probe /tmp/zerolox-r32.so /tmp/zerolox-r64.so
```

The optional `--storage-only` shared library is the stock C emulator
with just the R array and getter/setter widened to 64 bits.
