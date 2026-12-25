# V128: AVX-512 and SVE instruction-by-instruction audit

Baseline: Zerolox branch experiments/w64-v128, commit
e2b0579b3a9d2e527297a76545d50cc478c15ae6 (298 provisional forms). **No ISA
modification** in this audit; all proposed mnemonics below remain proposals.

## Inventory and reproducibility
- x86: iced-x86 1.22.0 instruction metadata, select all valid instructions
  requiring at least one AVX512* CPUID feature (including GFNI/VAES/VPCLMUL
  EVEX companions). Result: **1,796 encoded forms, 720 mnemonics**.
  Includes all 18 AVX512 feature groups present in this inventory,
  including discontinued ER/PF/4FMAPS/4VNNIW and newer FP16/BF16/VBMI2.
  Counts include alternate encodings, scalar forms, mask-register
  instructions and all packed widths; not counts of semantic primitives.
  AVX10/AMX and non-AVX512 forms not included.
- Arm: March 2026 A64 SVE alphabetical instruction index, hosted at
  https://www.scs.stanford.edu/~zyedidia/arm64/sveindex.html
  (2026-03_rel). Extract all **938 index rows** (601 mnemonic/name labels;
  includes grouped names and generic aliases like CMP<cc>/FRINT<r>).
  This includes SVE2 and later entries and shared features listed in the
  SVE index, not every individual encoding or the separate SME index.
  One FRINT generic-label row is explicitly included; all row IDs unique.
- Sources for technical semantics: Intel SDM Vol. 2, Intel Intrinsics
  Guide v3.6.9, Arm index and linked instruction pages. The audit uses
  mnemonic/encoding facts and original classifications, not copied
  instruction descriptions:
  https://www.intel.com/content/www/us/en/docs/intrinsics-guide/index.html
  https://www.scs.stanford.edu/~zyedidia/arm64/histcnt_z_p_zz.html
  https://www.scs.stanford.edu/~zyedidia/arm64/histseg_z_zz.html
  https://www.scs.stanford.edu/~zyedidia/arm64/match_p_p_zz.html
  https://www.scs.stanford.edu/~zyedidia/arm64/index_z_ii.html
  https://www.felixcloutier.com/x86/vpconflictd:vpconflictq
  https://www.felixcloutier.com/x86/vp2intersectd:vp2intersectq
  https://www.felixcloutier.com/x86/vfpclassps
  https://www.felixcloutier.com/x86/vgetexpps
  https://www.felixcloutier.com/x86/vscalefps

Reproduce (from this directory):
```sh
python3 -m pip install iced-x86==1.22.0
python3 extract_avx.py
python3 audit.py
python3 make_shortlist.py
```
The checked-in normalized form tables are `avx-form-audit.csv` and
`sve-form-audit.csv`. Join each rule and qualifier ID to
`audit-dictionary.json`. The script generates the full verbose
`avx-audit.csv`, `sve-audit.csv` and mnemonic-level tables; compact tables
are asserted to resolve losslessly to category, target, details, qualifiers.
The Arm source index labels are also retained as `sve-index.json`.
Every encoding row and every index row is classified. There is no default
"covered" category. Base rules group closely related semantic variants;
specific operand, predication and immediate variants contain overrides
or qualifications. This is a manual semantic review backed by complete
programmatic inventory/classification checks, NOT exhaustive execution
or a proof of bit-for-bit equivalence for every width, exception,
rounding mode, optional feature or masked memory encoding.

## Classification counts

| Category | AVX-512 encoding forms | SVE index rows |
|---|---:|---:|
| Direct value-level family | 756 | 147 |
| Compose from existing operations | 177 | 89 |
| Pending existing candidate/policy | 444 | 172 |
| Gap (including distinct operand forms) | 182 | 269 |
| Other bank / scalable machinery | 193 | 151 |
| Future type/shape feature | 9 | 87 |
| Optional specialist | 35 | 22 |
| Mixed grouped index entry | 0 | 1 |
| Total | 1796 | 938 |

75 of the SVE gap rows refer to memory operations. Remaining gaps are
not unique opcode counts; multiple widths, immediate/indexed and
predication variants refer to the same issue. AVX shape counts: 679
128-bit or scalar SIMD operand forms, 512 256-bit forms, 542 512-bit
forms and 63 mask/control forms. Shape is independent of semantic
classification. FP16/FP64 and 64-bit numeric lanes are profile-gated;
no obligation to build a 512-bit V bank. R/W mask logic and fixed-size
tail handling do not need a predicate-register architecture.

## Priority findings

### 1. Cross-lane equality (new shared backend capability)
AVX-512 VP2INTERSECT returns two membership masks; VPCONFLICT produces
one mask per element of equal earlier elements. SVE MATCH/NMATCH tests
membership in each 128-bit segment; HISTSEG counts all matches in that
segment, HISTCNT counts matches through the corresponding lane in the
other vector. Existing CMP*, CMP3/4 and W condition groups compare
corresponding lanes, not arbitrary pairs. Proposed MATCHV.R, CONFLICTV,
HISTV, INTERSECTV.R. These can share equality comparisons and reducers.
E.g. a literal 16-byte membership lowering broadcasts each B byte,
compares all A lanes and ORs the masks: 16 SPLATV + 16 CMPV.R + 15 R OR
= 47 macros before loads/stores. Not a measured optimal compiler
lowering. A naive fully parallel comparator array is 16x16 byte
comparators at V128 and 32x32 at V256; implement with reused tiles/uops
if area/timing requires, not mandated single cycle. CONFLICT output lane
must be wide enough for its matching-position bitmap (16/32-bit initially,
no truncated 8-bit mask). Multiple-result INTERSECT should retire both
R masks at the same macro boundary, not promise simultaneous hardware
write.

### 2. Operand and lane routing
INDEXV (R/immediate start and step), broadcast compact immediate,
scalar W or selected V lane multiply/FMA, dynamic extract/insert/splat
index in R. Immediate ADD/SUB/AND/OR/XOR common encodings only, no blanket
immediate copies of every V operation. Current CMPIV, SATSHLIV and FSHIV
already handle their purpose. Finish SHUFFLEV control semantics, table
OOR policies, COMPRESSV/EXPANDV, prefix and masked splice, before
creating overlapping shuffle opcodes. TBLV alone cannot do TBX's
explicit fallback; add a mode or use compare/select.

### 3. Widening and narrowing, mixed signedness, DSP
WADDV/WSUBV (narrow-narrow widening and eventually wide+narrow;
support even/odd as well as low/high), ADDHNV/SUBHNV (rounded or
unrounded high-narrow), one-input narrow into full zero-filled output
and defined interleaved destination arrangement. Existing MULLV,
MULHV, MACLV, MACHV, DOTV and PACKV/RSHRPACKV cover much of multiply
and narrowing, but SVE even/odd parity isn't the same as current
contiguous source halves. Add exact mixed signed/unsigned saturating
addition separately if needed. Signed rounding, halving add/sub,
doubling/rounded high multiply and fused DSP MAC need exact intermediate
and ties rules (Q15 nearest-even vs tie-up is not interchangeable).
Signed count bidirectional shift with rounding/saturation is distinct
from SATSHLV's unsigned left count; prefer extension selectors in
existing rounded/shift forms if they fit. Global reductions should still
output W. Add grouped SUM/SAD into V only for multiple independent
partial sums; AVX VPSADBW is grouped, not identical to one SADREDV.
Sliding block SAD (VDBPSADBW) is lower priority.

### 4. FP utilities and precision modes
Native classification (selected R predicate / W four-bit class group),
exponent extraction, normalized mantissa, scale by a power of two
with correct exceptional behavior. Also scaled rounding, FP remainder/
range reduction options, number-preferring versus propagating NaN
min/max, signed zeros, reciprocal/rsqrt estimate accuracy and refinement
steps, ordered scalar FADDA vs tree reduction. Existing W C and V
response formats already support selected status groups; don't invent
another flags file, but a comparison isn't a full class test. Distinct
FP8 formats, FP16, BF16, FP64 must be generation/type specified. Complex
multiply/accumulate, alternating signs and special FP fixups are
secondary; ordinary FMA + routing can cover many while preserving
rounding contracts.

### 5. Intentional exclusions / deferred work
SVE's scalable length and predicate-as-counter state, MOVPRFX, FFR,
loop-tail/while masks: R/W masks and fixed lane count cover much of the
control, but explicit fixed tail-mask generation could help loops.
Fault-first/non-faulting access changes synchronous fault semantics.
Defer to memory/fault cleanup, along with narrowing stores, strided
interleaved 2/3/4-structure loads/stores and prefetch. Distinguish async
interrupt safe macro boundaries from faults. No copying SVE partial-fault
state blindly. V remains 128/256 only; large matrix operations belong in
Arena. Optional crypto (AES/SM4, GFNI, polynomial operations) and
52-bit big-integer multiply-accumulate should be separate choices;
CLMULV already a candidate. No need for 512-bit inline V or AVX's
destructive register-order opcode permutations.

## Format proposals (not assignments)
`shortlist.csv` contains 33 provisional field-budget examples.
Packet sizes calculated from the existing 11-bit header and 16-bit
parcels; no 5-byte instructions. Do not automatically allocate every
shortlist entry; operand formats and precise semantics must be reviewed
first. For each example, all data operands and outputs are explicit.
The current map has 28 free 4-byte majors, 8 free 6-byte majors, 18 free
8-byte majors in assigned V blocks, plus one unassigned family block.
All-or-nothing interrupt rule unchanged. No hardware area/timing,
throughput, opcode allocation or full runtime implementation claimed.
