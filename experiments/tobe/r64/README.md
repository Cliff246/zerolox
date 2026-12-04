# Local R64 emulator experiment

The native prototype uses 64-bit R registers, PC, address arithmetic,
and return slots. It reuses the existing instruction parcels. Width code
3 selects an eight-byte memory operand. The explicit push32 and pop32
operations still transfer four bytes.

The [compact shift wire form](../../../docs/wire-forms.md#compact-immediate-shifts)
uses the same counts in R32 and R64. The native probe checks the full-width
effects of those parcels.

The emulator backs a bounded window of guest memory at a configurable
64-bit base. Tests can put code and data near the top of the address
space without allocating the whole address space on the host.

## Findings

| Area | Result |
|---|---|
| Register storage alone | The upper half still disappears through the move, operand, or staged-write paths. A minor move of 0x100000001 produces 1 on the storage-only build. |
| Signed ops and shifts | Native register and two-parcel immediate shifts consume six count bits. Compact shifts encode counts from 1 to 31 and operate on full native R64 values. Signed comparisons and arithmetic shifts use bit 63. The extb and sext fields already fit the wider ranges. |
| Constants and spills | get32 zero-extends. Width code 3 now loads and stores eight bytes in the sized forms. Explicit push32/pop32 still preserve just the low half. |
| Addresses | Native fetch, backward branches, indirect jumps, and loads/stores ran above 4 GiB and in a window ending at 0xffffffffffffffff. Relative branch displacements retain their encoded width and sign-extend into the PC. |
| Stack ABI | Calls store full 64-bit return pointers in eight-byte slots. Old binaries expecting four-byte return slots need the R32 execution profile. |
| W interaction | The W probe is still an R32/W64 experiment. R64/W64 can exchange a full raw value in one transfer. The existing low-chunk moves and integer/FP conversions need explicitly chosen widths for the native profile. |
| Tooling | The C register and PC accessors use a 64-bit host ABI. The probe binds R32 and R64 separately. It emits raw parcels for the native-width cases. |

## Differential results

The Python R32 reference matched the C emulator on all 2,784 generated
one-instruction cases across 87 opcode forms at `db82a45`.

| Comparison against R32 | Upper-register-half changes only | Low-register-half, PC, or memory differences |
|---|---:|---:|
| Early R64 data-path-only build | 139 | 111 |
| Native R64 against the original wrapping R32 baseline | 139 | 370 |
| Native R64 `c4660e4` against saturating R32 `db82a45` | 139 | 239 |

The 131 differences removed by matching the PC limit rules were branch
cases that previously wrapped. The remaining differences include signed
comparisons, shifts, and the eight-byte native call stack.

The native probe passed 19 directed cases, both PC limits, and checks in
two high-address windows with the undefined-behavior sanitizer enabled.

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
