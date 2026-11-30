# Local R64 emulator experiment

The C emulator on this branch uses 64-bit R storage, staged writes,
ALU and compare operands, and the register accessor API. The instruction
decoder still reads the same parcels. The PC and effective addresses are
32 bits, memory operands are 8, 16, or 32 bits, and the return-address
stack slot is four bytes. This tests one possible execution model.

## Findings

| Area | Result |
|---|---|
| Register storage alone | The upper half still disappears through the move, operand, or staged-write paths. A minor move of 0x100000001 produces 1 on the storage-only build. |
| Signed operations | Signed compares, branches, and arithmetic right shifts use bit 63. A zero-extended 0x80000000 now compares greater than zero. Sign-extending 32 bits produces 0xffffffff80000000. |
| Shifts and bit fields | The prototype consumes six count bits for register shifts and two-parcel immediate shifts. The one-parcel shift still has only five count bits in its encoding. The existing two-parcel extb and sext immediate fields can represent indices through 63 and widths through 64. |
| Constants and saves | get32 still loads an unsigned 32-bit constant. push32/pop32 preserve only the low half. Calls restore only 32 bits of the saved return pointer. The experiment adds no full-register load or spill form. |
| Address space | A base with upper bits set aliases to its low 32-bit address. This follows the test's address-width assumption and requires a policy for a real R64 profile. |
| Tooling | The C register getter and setter now use a 64-bit host ABI. The existing R32 ctypes differential check still expects the R32 ABI. The R64 probe binds each version explicitly. |

The stock C build matches the Python R32 reference on 2,784 generated
one-instruction cases across 87 forms. Running the same cases through
the full-width C prototype gives 2,534 identical outcomes, 139 changes
limited to register upper halves, and 111 changes visible in low register
bits or control flow. The latter include 26 signed branches, 32 signed
register comparisons, and 53 shifts. These counts describe this corpus
and the experiment's width rules.

The R64 CLI smoke test prints 4294967296 after shifting 1 left by 32.
The probe passes 19 directed cases and ran without undefined-behavior
sanitizer findings. CMake was unavailable in the test environment.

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
