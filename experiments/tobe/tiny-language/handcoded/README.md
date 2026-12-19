# Hand-coded native compiler — first size pass

The original self-hosting reference is preserved in `../reference/`.
This is a second native ZLX-1 compiler **with 46 of the 63 compiler
procedures manually rewritten in assembly**. Its remaining procedures
are compiled from the original source at build time. Nothing in the ISA
or official assembler was changed.

| Measurement | Self-hosting reference | Hand-coded hybrid |
|---|---:|---:|
| Native executable, uncompressed | 20,610 B | 12,214 B |
| Example compilation instructions | 203,965 | 48,911 |
| Example compiler frame high water | 100 B | 36 B |
| Example compiler evaluation stack high water | 12 B | 20 B |
| Self-compilation instructions | 19,690,518 | 3,144,318 |
| Compiler global workspace | 4,058 B | 4,058 B |

The ROM is 40.7% smaller and fits in 12 KiB, but **does not meet the 4 KiB
target**. Instruction counts are emulator instruction counts, not cycles.
The compiler's externally visible loader ABI and generated code remain
the same. It recompiles the reference source into the exact 20,610-byte
self-hosting fixed point; it does not yet reproduce its own 12,214-byte
hybrid ROM without the assembly linker.

## Design

`core.zlx` is actual handwritten Zerolox source, assembled by the
experimental upstream v7 assembler. It uses the accumulator for transient
values, avoids the default frame prologue/epilogue for leaf functions,
and consumes ABI arguments directly from SP. The scanner and number
parser operate on register-resident pointers instead of repeatedly
loading and writing compiler locals. The emitter shares a register-based
parcel-writing routine; opcode construction and branch fixups use native
arithmetic. Name lookup walks compact symbol records and compares bytes
without a frame or per-character call. Postfix expressions use a
ROM-resident keyword dispatch table. The main parser initializes primitive
types directly from a ROM table.

The manual code and its tables are 4,342 bytes, including branch stubs.
The remaining 17 higher-level procedures are still emitted by the
reference C bootstrap frontend. These cover declarations, complex typed
references, procedure frames and calls, arithmetic lowering, and related
compiler operations. Further reductions require a more substantial
redesign of these routines and shared instruction templates, not merely
removing stack saves.

`build.py` assembles the handwritten procedures into a position-independent
block, then inserts that block and replaces selected procedure bodies in
the C bootstrap emitter. A small relocation table resolves calls from
handwritten code to remaining compiler procedures. The C frontend is used
only to build the ROM, not when it executes. The build is intentionally
pinned to the exact preserved reference sources because assembly depends
on the reference's private procedure ABI and global layout.

## Reproduce

From this directory:

```sh
python3 build.py /path/to/zerolox
./test.sh /path/to/zerolox
```

Verified with the v7 emulator and assembler at upstream commit
`c0ba3f09dd7e9752a169bfd492b001dc860cdbd1`.

The tests compare all four provided programs and the full compiler source
byte-for-byte against the self-hosting reference; execute the four
programs in the upstream CPU emulator; verify equivalent one-line source,
16 invalid input cases, every insufficient output capacity for a
44-byte program and its exact capacity; and check the runner's ROM,
input, output and global memory guards. See `test-results.txt` for the
measurements. This is a regression-tested experiment, not a formal
equivalence proof or a production compiler.
