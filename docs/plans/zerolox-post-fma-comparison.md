# Provisional scalar POST and FMA comparison

Bytes in register-resident kernel bodies. ZLX numbers are assembled instruction
lengths with C0 and free register allocation. Foreign numbers use LLVM 19,
default O3 IR optimization and aggressive target code generation, measured
from ELF symbol sizes minus the verified terminal return (x86 1 byte, Arm 4,
RV64GC 2). Internal moves and branches are included. Foreign code follows
the function ABI. A compact ZLX keep requires the old value in the destination;
add a 2-byte W move if allocation requires a separate result register. The
mixed form has its own fallback source. Timing and µop costs are unmeasured.

| Kernel | W v2 | AArch64 generic | RV64GC | x86-64 Haswell |
|---|---:|---:|---:|---:|
| Checked signed i64 add, preserve on overflow | 4 | 8 | 20 | 10 |
| Checked unsigned i64 subtract, preserve on borrow | 4 | 8 | 14 | 10 |
| i64 + low u8, substitute on i64 overflow | 6 | 8 | 24 | 11 |
| i64 − low u8, substitute on i64 overflow | 6 | 8 | 24 | 14 |
| Uniform FP32 FMA | 4 | 4 | 4 | 5 |
| Uniform FP64 FMA | 4 | 4 | 4 | 5 |
| FP32 × FP32 + FP64 → FP64 | 8 | 12 | 12 | 13 |

Use [the comparison IR](../../experiments/tobe/wide/programs/post_fma_compare.ll)
with opt -passes='default<O3>' and llc -O3 -filetype=obj. Targets were
aarch64-linux-gnu / generic, riscv64-linux-gnu / generic-rv64 with
+m,+a,+f,+d,+c, and x86_64-linux-gnu / haswell. The comparison observes
returned values at default FP rounding. Instruction-selected rounding, C
reports and U exception reads would require different comparison kernels.
On x86-64 the seven compiled kernels were also checked against emulator
execution with 4,096 inputs each, including boundary-biased mixed integers
and finite FP bit patterns. All 28,672 results matched. Arm and RISC-V were
cross-compiled for size. On Arm the first kernel is an adds followed by csel;
RV64GC lowers it to a multi-instruction sequence including a branch.
