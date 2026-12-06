# W extension — working design ledger

This is a tracking document, not an allocation of new opcodes. The
provisional ZLX-3 W/C v2 emulator and its exact form inventory remain the
reference for implemented experimental behavior.

## Count today

The current experimental inventory has **99 encoded forms** (96 major
forms and three transfer minors), excluding the base R ISA. Count each
encoding once, not each precision, mask, rounding mode or signedness
value as a separate opcode.

| Family | Implemented forms | Notes |
|---|---:|---|
| W integer arithmetic and descriptive compares | 12 | 7 sized and 5 compact; includes two compare forms |
| Scalar bit strings | 33 | 32 operations including two C-only bit tests; plus guarded binary bit form |
| FP arithmetic and descriptive compares | 16 | 14 arithmetic encodings, 2 compare encodings |
| Numerical conversions | 3 | R integer ↔ W FP, W FP precision conversion |
| Compound predicate/Boolean forms | 13 | 11 numerical predicate forms, 2 C Boolean forms |
| Branch/select consumers | 8 | 3 retained, 5 added |
| W/C/U memory, state and transfers | 10 | 2 memory, 5 C/U state, 3 transfer minors |
| Explicit fixed-point arithmetic | 0 | Planned, not implemented |
| Fixed integer POST | 4 | Add/subtract with preserve or substitute on range failure |
| General POST | 0 | Planned, not implemented |
| **Total** | **99** | |

See [the exact wire inventory](zerolox-w-v2.md) for individual opcodes.

## Four numerical families

Separate semantics from wire forms. Uniform and mixed forms stay distinct;
saturation and rounding are numerical-result semantics, not a second
programmable ALU.

| Family | Uniform | Mixed | Result processing | Status |
|---|---|---|---|---|
| Integer | Shared width/sign | Independent width/sign per operand | Wrap or saturation | Compact + sized shared-sign forms implemented; independently signed arithmetic still planned |
| FP | Shared format | Independent formats | Round once to destination format | FP32/64 add/sub/mul, FMA and conversions implemented; FP16/128 reserved for W128 |
| Bitwise | Shared scalar bit-string width | Independent widths only where useful | Bit-field/shift/rotate semantics; partial writes | 32 candidate ops plus guarded form implemented provisionally |
| Fixed point | Shared fractional scale | Independent fractional scales | Widen intermediate, rescale, round, wrap or saturate | Explicit arithmetic family still planned |

Common arithmetic gaps: integer multiply (including product selection),
division/remainder; FP divide and sqrt; mixed integer conversion and
width/sign rules; fixed-point multiply/accumulate and rounded rescale.
Numerical min/max/clamp/median and fused combinations are workload
candidates, not automatically allocated opcodes.

## Orthogonal instruction forms

- Normal compact and extended arithmetic.
- Optional descriptive C report; C0 discards.
- Guarded execution: skipped operation preserves destinations and C/U.
  Experimental bit guard exists; generalized arithmetic and guarded
  condition production are not implemented.
- POST: compute normal numerical result (including wrap/saturation/
  rounding), generate descriptive conditions, evaluate one predicate,
  choose one fixed correction; report before correction. Branch on
  POST match is an optional longer form.
- POST proposed sizes: common fixed 2-parcel encodings, extended 3-parcel,
  general 4-parcel, branch-capable 5-parcel (up to 8 parcels supported by
  ISA). Four fixed integer POST forms are implemented provisionally.
- Proposed correction set: keep, preserve destination, replace with
  independent source, use comparison bound, zero, negate, absolute;
  reserve final action. Decide NEG/ABS overflow and FP signed-zero policy.
  The fixed integer forms write match to P0. Decide its use for general POST, conversion of corrected result and local
  FP exception consumption before freezing semantics.

Ordinary saturation remains a compact numerical mode; arbitrary-bound
POST clamping is additional. Comparisons, standalone selection, and
standalone abs/neg are not redundant.

## V inheritance

V can reuse the arithmetic semantic library per lane, not necessarily
the scalar W wire encodings. No independently mixed lane sizes within
an ordinary V operation. Choose a common lane type, element size,
rounding/saturation mode, then apply per-lane operations with predicate
mapping. W scalar compound conditions and result selection are a starting
point, not a mandate to duplicate every W encoding in V. Cross-lane
reductions, permutations, widening/narrowing conversions and lane masks
need their own designs. Arena is a separate large-vector execution model.

## Testing ledger

| Level | Measure | Do not conflate |
|---|---|---|
| Functional | Independent oracle, edge cases, raw encodings, C/U effects, aliases, guard/POST and faults | Correctness is not performance |
| Density | Real emitted bytes, static instructions, literal/ABI costs, comparable workloads | One fused opcode does not imply one operation |
| Dynamic | Retired instructions, paths, architectural register pressure | Not cycles or µops |
| Decode pressure | Parcels fetched, length distributions, decoder work, modeled instruction bandwidth | Not measured hardware clock rate |
| µop lowering | Explicit dependency graph, µop count, temporary values, read/write needs, branch/commit dependencies | An implementation choice |
| Microarchitecture | Resource/port count, issue width, scheduling, latency, throughput, interrupt boundaries, area | Separate models per ZLX generation |

Already available: [110 executable workloads](zerolox-w-v2-workloads.md),
[assembly listings](zerolox-w-v2-workload-assembly.md), and
[T4 design crosswalk](zerolox-w-v2-t4-review.md). The saved suite has
142,336 checked executions including unfused alternatives with zero
mismatch; 61 encoded forms covered by its primary programs. Existing
encoding and emulator tests cover additional forms.

Next milestone: settle numerical family semantics and missing basic
arithmetic, then prototype generalized guard/POST using T4-derived
workloads, comparing against ordinary decompositions. Keep opcode counts,
implemented forms, proposals and workload coverage separate as the ISA grows.

## 2008 W128 uniform floating-point reservations

The 1989 W extension supports f32 and f64. The 2008 W128 extension
adds f16 and f128 to the uniform forms in line with IEEE 754-2008.
Fourteen provisional companion majors each use one format bit, with 0 selecting
f16 and 1 selecting f128. In the fadd/fsub/fmul status companions, mode
bit 5 selects width alongside the existing rounding and condition fields.

| Majors | Forms in opcode order |
| --- | --- |
| 0x191, 0x193, 0x195 | fadd, fsub, fmul |
| 0x197–0x199 | fma, fdiv, fsqrt |
| 0x19a–0x19b | faddpos, fmulpost |
| 0x19c–0x19d | pcmp4f, pchainf |
| 0x19e–0x19f | itof, ftoi (FP side) |
| 0x1a3–0x1a4 | scalar unary and binary groups |

These slots remain reserved on ZLX-3. Regular mixed fadd/fsub/fmul already
carry two bits per operand. Mixed forms with independent one-bit fields need
a separate design for cross-width combinations. Whole-W select has no FP
format field.
