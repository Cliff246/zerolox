# V128 equivalence and comparison lab

Baseline: provisional V128 table in the parent directory, commit
4ce6b31a2cf46e1829d585061b8cd143af3930b8. R32/W64/V128 only;
existing 16-bit parcel lengths and opcode assignments unchanged.

## Reproduce

From this directory, with Python 3.11+ and llvmlite 0.50.0 (LLVM 22):
```sh
python3 -m pip install llvmlite==0.50.0
python3 compile_workloads.py
python3 workload_map.py
python3 workload_map.py --optimized
python3 probe_ops.py
gcc -O3 -mavx2 -mfma -mbmi -mbmi2 -mpopcnt -c tuned_x86.c -o tuned_x86.o
gcc -O3 -mavx2 -mfma -mbmi -mbmi2 -mpopcnt -shared -fPIC tuned_x86.c -o tuned_x86.so
objdump -d tuned_x86.o > tuned_x86.s
python3 tuned_check.py
```

The native tests require an AVX2/FMA-capable x86 host; cross compilation doesn't.
Cross targets are SSE4.1, Haswell AVX2/FMA, Ice Lake AVX-512/VBMI,
AArch64 NEON, RV64GCV (minimum VLEN=128), and little-endian Power8 VSX.
The same fixed 128-bit logical block is used on all targets, not the
maximum vector length of their hardware.

## Results and accounting

* `comparison.csv`: 31 kernel translations including a rich-mask variant.
  LLVM emits real assembly/object files in `cross-workload/`; the V
  side uses actual provisional packet encodings for 303 vector macros in
  the optimized translation. Scalar setup/store macros are modeled.
* `v-workload-packets-opt.json`: each provisional packet and its encoded
  bytes, plus explicitly unencoded scalar setup and stores.
* `v-workload-counts*.csv`: naive and pattern-aware V results. 7,936
  randomized reference checks per variant, not hardware execution.
* `op-summary.csv`: 249 representative operation forms lowered to six
  targets, 1,494 translation records; values are static instruction
  counts excluding return. Helper calls and branch sequences can make
  counts understate dynamic work; no latency/uop claim. `probe_ops.py`
  regenerates full mnemonics and assembly. `op-untested.csv` covers
  the 42 omitted forms with reasons. Probes are not exhaustive across
  widths, rounding modes, masks, or special values.
* `tuned_x86.csv`: 9 hand-tuned intrinsic kernels, with 36,864 result
  checks. Avoid treating general LLVM scalarization as an ISA deficiency.
  Native LLVM JIT separately passed 7,936 workload/reference checks.
  Cross-target assembly was emitted, not executed on each architecture.

V packet counts exclude call/return, prologue and spills; argument and
literal-pool addresses are assumed available and some scalar arguments
are already in registers. V byte counts exclude literal-pool contents
(listed separately) and return. Competitor counts exclude return but can
include ABI overhead and RVV configuration; competitor symbol byte sizes
include return and may include ABI metadata. This is not a cycle benchmark
or fully equal ABI/density comparison. Fixed-point, FP rounding, and
masked-fault semantics are not fully finalized. GP/GC/POST probes compare
representative output values, not strict exceptions or interrupt behavior.

## Design conclusions

1. The main gap is **scalar and selected-lane arithmetic**, not another
   vector arithmetic family. NEON's by-element FMUL/FMLA avoids explicit
   splats. V transform4 has 16 explicit broadcasts; SGEMM row and FIR4
   each have four; SAXPY has one. Adding W-scalar FMULV/FMAV (4/6 bytes)
   plus selected-V-lane forms (6/6 bytes) could, after selecting operands,
   remove those broadcasts: 40->24, 14->10, 13->9, and 5->4 macros
   respectively. These are projections; proposed forms not encoded or
   tested. V-source lane index costs five bits. Add integer variants
   selectively for widening MAC/pixel/filter workloads.
2. Small immediate compare/arithmetic forms: JSON classification pays
   six scalar literal and six splat setups. Prioritize common compare
   immediates (equality against byte literals) and scalar register
   operands; preserve R dense masks and W four-bit conditions. Don't
   duplicate all 291 forms. General compare-immediate is a 6-byte
   candidate; a specialized byte EQ can fit four.
3. Dynamic R-sourced lane index for extract/insert/broadcast. Existing
   VR/VW/INSERTV/SPLATV use an immediate index. PERMV can substitute at
   greater index setup cost. Define out-of-range behavior.
4. Finish compact immediate shuffle modes and rounded narrow semantics.
   PERMV/PERM2V already provide general data routing. RGB->luma 33
   macros vs NEON 19 and AVX2 14: investigate widening MAC and compact
   rounding/narrowing patterns, including half-up vs nearest-even.
   AVGV is already a candidate, not a new op; unsigned floor average
   reduces PNG average from 15 to 7 macros with verified results.
5. Keep native reductions into W; tuned x86 SAD is 5 instructions vs
   four V macros; exact signed i16 dot is 19 vs four. Those macro ops
   may expand into substantial uop sequences. Existing dense mask
   comparisons, rich W compare, saturating/fixed-point ops, popcount and
   lane routing are worth retaining.
6. Finalize COMPRESSV/EXPANDV/PREFIXV and masked memory separately.
   Gather/scatter/restart/side effects require a precise contract for
   macro-boundary interrupt behavior and faults. Do not infer fault
   semantics from result-only LLVM transforms. Keep very large vector
   and tile workloads in Arena, not in V128.

No opcode or format changes were made in this lab. Source and test seeds
are retained for follow-up RTL and richer target-aware compiler tests.

## Immediate/shift follow-up

The original 291-form comparison is retained as a baseline. The parent
inventory now includes seven append-only forms, documented in
../IMMEDIATE-SHIFT.md. Run `python3 workload_map.py --optimized --immediate`
to select the new immediate compares; outputs use -opt-imm and do not
overwrite the historical results. The operation probe intentionally
remains pinned to the original 291 rows. New forms are validated by
`python3 ../test_immediate_ops.py`. In 31 workloads, 7,936 checks passed;
JSON structural classification 25->13 macros (100->52 bytes), newline
counting 6->4 (24->16 bytes). No change to variable byte search.

## Audit shortlist extension

Run `python3 workload_map.py --optimized --immediate --audit-forms` to
select the new scalar multiply/FMA and literal arithmetic/broadcast
forms. Outputs use -opt-imm-audit; older results are preserved. All
31 blocks / 7,936 reference tests passed. See ../AUDIT-EXTENSION.md
for results and limitations. The new integer and FP value reference
subsets are individually exercised by ../test_audit_ops.py.

## Broader cross-ISA profiles

See [cross-isa/README.md](cross-isa/README.md) for the 334-form revision
comparison including MIPS MSA, SPARC VIS3-enabled, PowerPC AltiVec/VSX,
SVE2-enabled, SSE/AVX, NEON and RVV. New decoded-packet sequences and
tuned intrinsics expose generic compiler lowering pitfalls. No ISA
allocation changes.

## POST-aware instruction selection

See [post-comparison/README.md](post-comparison/README.md). Enable
`--post` after `--optimized --immediate --audit-forms` to use existing
POST/POSTCMP, saturation and mask-fill patterns. The direct tests and
targeted cross-ISA test suite are separate from historical results.
