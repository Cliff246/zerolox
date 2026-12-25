# Audit extension: provisional addition, not final opcode approval

All 33 shortlist entries from the AVX/SVE audit are allocated, plus
CMPVL (dual independently R-indexed V lanes -> C) and integer scalar
MULV.S/MACV.S (R or W source explicitly selected). INDEXV remains an
optional candidate; fixed V128/V256 does not require scalable index
generation. All **298 previous format rows are exactly unchanged**.
Memory/LOAD/STORE, atomics, cache, Arena, exceptions and real frontend
RTL are not modified. No 5-byte instruction.

## Major allocations

Use v-formats.csv or v-formats.md for all field layouts. Added 26 4-byte
and 10 6-byte forms. This fills eight prior six-byte holes and needs
two majors from the last previously unassigned 32-major family,
0x3e0..0x3ff, now six bytes. It leaves 30 six-byte majors in that
family, two compact V majors at 0x3de..0x3df and 18 eight-byte holes.
In total R+W+V occupy 770/1024 major slots, with 254 not assigned.
Original R/W reserved/unallocated slots are unchanged. All lengths
from valid old first parcels remain unchanged.

## CMPVL

A/B name V sources; I/J name R registers (both full unsigned R32 lane
indices), not immediate fields or additional V registers. C is 3 bits,
W is width code, S signed integer operand interpretation, T=0 integer,
T=1 FP (S=0 and W field is FMT). 27 payload bits plus 11-bit header =
38 bits, encoded using 3 parcels. C relation bits use existing C
positions LESS=16, EQUAL=32, GREATER=64, UNORDERED=128. C0 suppresses
write. On integer compare replace descriptive C and clear predicates.
FP relation/fault/sNaN status rules follow the eventual W/FP contract,
not yet fully implemented. The value model tests finite FP32 only.
Illegal dynamic lane indices must be detected before any write; exact
fault class pending. No implicit wrapping of R index.

## New value-level decisions for review

- VEXTX/ VINSX/ SPLATVX use full R lane index and reject out-of-range
  in the reference. R destination sign/zero extends; W destination
  preserves raw source sign bit location and zeros unused upper bits.
  Insertion reads explicit V base A and writes entire V D.
- Integer scalar multiply and MAC take B from R or W, selecting the
  low lane-width bits; S controls interpretation and SAT applies to
  the exact product or product+accumulator result. FMULV.S/FMAV.S
  take low same-format W scalar, .L takes immediate selected V lane.
  SIGNS maps bit1 negate product, bit0 negate accumulator, matching W.
- MATCHV.R tests membership (INV invert), HISTV mode 0 counts all B
  matches, 1 prefix including corresponding lane, 2 prefix excluding
  corresponding lane. CONFLICTV each output marks matching earlier
  lanes; reject width if lane bitmap cannot fit. INTERSECTV returns
  two distinct explicit R outputs. Commit visibility is both or none
  at interrupt-safe macro boundaries, not necessarily parallel writes.
- WADDV/WSUBV select low, high, even, odd source lanes with PART=0..3;
  independently signed operands; widen exact arithmetic and wrap to
  destination width. ADDHNV/SUBHNV high-half of modular source-width
  result with optional rounding bias before narrowing, compact into
  low output lanes, remaining bits zero. NARROWV single source,
  optional clamp, zero remainder. HALFSUBV exact widened difference
  halved with floor/toward-zero/up/nearest-even (ROUND=0..3).
- BCASTIV/ADDIV/SUBIV/ANDIV/ORIV/XORIV extend signed/unsigned immediate
  then wrap/truncate to lane width. INDEXV permits R start/step or
  signed imm5 per source, modular fixed-lane progression.
- Grouped SUM/SAD keep multiple results in V; GROUP=0..3 means 2/4/8/16.
  DW must hold worst-case exact group result and all destination lanes
  must fit V; otherwise illegal in the preliminary model.
  Scalar/global horizontal reductions still return W.
- FP class selection bits 0..7: NAN, INF, SUBNORMAL, NORMAL, ZERO,
  NEGATIVE (raw sign), SNAN, QNAN. Raw tests do not convert NaN or
  signal a numerical exception. W group layout matches scalar C:
  G0/G2 zero, G1 compare to zero (unordered for NaN), G3 NAN/INF/
  SUBNORMAL (inexact zero). FGETEXPV MODE=0 signed integer lane
  or 1 FP exponent. Provisional FGETMANTV interval 0 [1,2), 1
  [0.5,1), 2 [0.75,1.5), 3 alternate [0.5,2) by exponent parity;
  SIGN 0 preserve, 1 positive, 2 negative, 3 reserved. FSCALEV uses
  signed integer exponent or floor of FP exponent. FGETEXP/MANT,
  FSCALE, FCLAMP and FP comparison special cases, underflow/overflow,
  rounding and exception policies require review before enabling.
  Clamp requires ordered bounds; pending NaN policy not simulated.

## Validation

- python3 formats.py: 42,752 raw format encode/decode round trips,
  307 reserved-bit rejections, 334 truncation rejections, all 65,536
  first parcels checked; all 298 old rows preserved exactly.
- python3 test_audit_ops.py: 68,279 value/legality checks across all
  36 newly allocated majors. Integer/reference value-level semantics,
  raw FP32 classification including signaling NaN bit patterns,
  finite FP32 default rounding for arithmetic only. This is not a
  full FP exception model or RTL/FPGA benchmark.
- python3 test_immediate_ops.py: previous immediate/shift subset.
- cd benchmarks && python3 workload_map.py --optimized --immediate --audit-forms:
  31 workload kernels 7,936 reference checks passed. Uses new
  scalar multiply/FMA, integer immediates, compact broadcasts when
  fit. Counts include modeled scalar macros, no prologue/return,
  no uop or measured latency claims. Older results unchanged.

| Kernel | Prior V macros | New V macros |
|---|---:|---:|
| transform4 | 40 | 24 |
| sgEmm row4 | 14 | 10 |
| FIR4 | 13 | 9 |
| SAXPY | 5 | 4 |
| RGB luma | 33 | 28 |
| Particle step | 8 | 7 |
| Image threshold | 9 | 7 |
| Hash round | 11 | 9 |

## Review process
`python3 review-map.py` makes opcode-review.csv with every major slot,
bank, provisional length, mapped name (V and inherited W), validation
scope, and review state. R mnemonic/minor mapping still must be linked
to the authoritative R instruction inventory. R/W occupied header
sets are inherited from the experimental length-family remap, not
necessarily canonical encodings. Review semantics, operand legality,
bank dependencies, full write/cancel/fault behavior, assembler,
decoder/uop lowering, implementation and workload need for each form.
No instruction is declared finalized merely because its packet fits.
