# Cross-ISA audit: fixed V128, including older SIMD architectures

This is a benchmark-only addition to the 334-form V128 proposal. No
opcode, format, memory, atomic, cache or frontend RTL changes.

## Reproduce

From this directory, with Python 3.11+, llvmlite 0.50.0 (LLVM 22),
GCC, readelf and objdump:

    python3 compare_workloads.py
    python3 operation_sequences.py
    python3 tuned_cross.py
    python3 tuned_x86.py

Cross objects and assembly are generated in compiled/, sequence-compiled/
and tuned-cross/. These build products need not be stored in git. The CSVs
include target mnemonic traces. The tuned x86 test runs only if the host
advertises the required AVX-512 and SSE4.2 features.

## Profiles

SSE4.1 Penryn, AVX2 Haswell, AVX-512 Ice Lake client, AArch64 NEON,
AArch64 SVE2-enabled (fixed vectors, may select NEON instructions),
RV64GCV minimum VLEN=128, PowerPC G4 AltiVec, POWER8 VSX,
MIPS64r5 N64 MSA, SPARC V9 Niagara4 VIS3-enabled. Logical block size
is fixed at 128 bits throughout; no claim about max throughput of wider
SIMD machines, their scalable vectors or Arena.

## Results

- workload-comparison.csv joins the current V lowering (288 macros over
  31 kernels) to 308 actual target translations out of 310 requested.
  MIPS MSA LLVM 22 crashes on PNG average and Paeth shuffle selection;
  separate compiler processes recover 29 valid results. Blanks mean
  compiler failure, **not** missing ISA capability.
- sequence-comparison.csv: 12 additional register-resident sequences,
  15 actual encoded ZLX packets, across 10 targets (120 translations).
  All 6,144 cases agreed between independent Python expected values,
  decoded ZLX packet values, and native LLVM JIT results. Legal dynamic
  indices and finite exact FP test inputs; no trap or exception claims.
- tuned-x86-counts.csv: five real intrinsics lowered by GCC 14, all
  5,120 extra native/reference cases passed. Includes VPDPBUSD,
  VPCMPESTRM, VPCONFLICTD and VFPCLASSPS. This makes the comparison
  against x86 materially fairer than generic LLVM expansion.
- tuned-cross-counts.csv: explicit target intrinsics for row sums and
  grouped SAD on NEON/SVE2-enabled, AltiVec/VSX, MSA, successfully
  compiled. Cross target intrinsics were not executed on their hardware.
  MIPS N64 vector return/argument ABI adds four or six scalar/vector
  transfers: the actual MSA arithmetic is two/three operations.
- workload-target-counts.csv and sequence-target-counts.csv have the
  instruction mnemonics, symbol size, configuration and helper-call
  count; status JSON records compiler errors and successful counts.

| Operation | ZLX macros | Tuned x86 body | NEON | AltiVec | MSA computational only |
|---|---:|---:|---:|---:|---:|
| Four rows of four byte sums | 1 | 5 | 2 | 2 | 2 |
| Four rows of four byte SADs | 1 | 7 | 3 | 5 | 3 |
| Byte-set membership | 1 | 4 | — | — | — |
| Earlier duplicate lane map | 1 | 1 | — | — | — |
| Nonfinite FP32 raw mask | 1 | 2 | — | — | — |

A dash means no hand-tuned translation yet. x86 body counts include
literal setup and ABI moves; MSA computational-only counts exclude
GPR/vector ABI transfers (total bodies 6 and 9 respectively). The
grouped sums have four full-width unsigned results, not one scalar SAD.
AltiVec vsum4ubs saturates but cannot saturate for these inputs with a
zero accumulator. Native x86 membership uses explicit-length equal-any
string comparison, including embedded zero bytes. Generic LLVM greatly
overstates the cost of this operation on x86; **do not use generic
scalarized counts as an ISA lower bound**.

ZLX selected-lane FMA is one 6-byte macro; NEON generates FMLA by element
plus a return-register move, so it already has equivalent arithmetic
coverage. ZLX's dynamic two-index lane comparison delivers a raw C
relation group in one packet; other ISAs must construct an equivalent
observable relation value in this test (may not need all three relation
bits in a real workload). Treat that count as a specific semantic contract,
not a generic compare performance claim.

SPARC: the LLVM backend with VIS3 enabled compiled all generic kernels,
but almost entirely scalarizes ordinary fixed-vector IR. VIS operations
are traditionally 64-bit, so a fixed 128-bit block is naturally wider.
The LLVM build exposes no SPARC VIS target intrinsic and failed an inline
VIS assembly object probe (no assembler parser for that target).
The VIS3-enabled columns are compiler baselines, not a genuine tuned VIS
instruction comparison. Hand-assembled VIS kernels and execution on a
suitable emulator or machine are a future test, along with MIPS/PowerPC
execution and more efficient RVV/SVE2 lowering.

## Accounting and limitations

The 31 workload kernels count V LOAD/STORE and modeled R/W setup/returns
without implementing the memory contract; their counts are estimates of
encoded macros and exclude literal bytes and return. Competitor symbol
bytes include return and may contain ABI metadata (POWER ELFv2 adds a
12-byte traceback table). Register sequences contain no V memory ops,
but competitor function bodies may include ABI register moves/spills,
RVV configuration, delay-slot operations, or helper calls. x86 SSE
without FMA can call a library routine, so static counts do not bound
runtime. Neither suite measures cycles, area, timing, uops, or interrupt
and fault behavior. All cross targets are compiled, not executed;
only the host JIT and x86 intrinsics have native value verification.

## Next tests

- A hand-tuned SPARC VIS path and older MIPS paired-single vs MSA profiles.
- Loop-carried register-resident kernels, including GUARD/POST with
  rich W responses and explicit R/W/V transfers, using equal ABI and
  preloaded constants to separate register-state cost from compute.
- Do not freeze candidate HISTV, CONFLICTV, grouped reductions or
  composite conditions on macro density alone. Measure required uop
  expansion, lane-routing and crossbank-port pressure in an RTL model.
- Revisit RGB luma, image threshold and Jacobi; they still require
  more operations than selected competing translations. Finish V memory
  separately and test interrupt boundaries only once execution exists.
