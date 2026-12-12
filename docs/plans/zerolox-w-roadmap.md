# W extension — working design ledger

This is a tracking document, not an allocation of new opcodes. The
provisional ZLX-3 W/C v2 emulator and its exact form inventory remain the
reference for implemented experimental behavior.

## Count today

The current experimental inventory has **155 active encoded forms** (152
major forms and three transfer minors), excluding the base R ISA. Fourteen
W128 FP majors are reserved separately. Count encodings once, not each
precision, mask, rounding mode or signedness value as a separate opcode.
See [the exact wire inventory](zerolox-w-v2.md).

## Four numerical families

| Family | Implemented | Outstanding |
|---|---|---|
| Integer | Uniform add/sub/neg/abs/compare, multiply low/high, divide/remainder; mixed predicate and condition guards for add/sub/neg/abs and the four product/division operations; sized ADC/SBB | Typed MOV/conversion, carry-in guard if useful, POST coverage |
| FP | FP32/64 add/sub/mul/div/sqrt, fused multiply-add signs, reciprocal/rsqrt/round/neg/abs/min/max/rem/mod, conversion and comparison; mixed GP/GC add/sub/mul/div/sqrt/recip/rsqrt | Broader POST, optional FMA guards and mixed formats for remaining applicable operations |
| Bitwise | 32 scalar forms and binary bit guard | Workload-driven gaps, e.g. dynamic extract/insert; not compulsory |
| Fixed point | Q15 multiply and compact POST; uniform Q comparison/MOV-POST and QMUL/QDIV GP/GC (8/16/32-bit, arbitrary binary point); integer ADD/SUB/NEG/ABS | Rescaling/conversions and accumulation rules |

## Orthogonal instruction forms

- Two-parcel uniform arithmetic, optional C output (C0 discards).
- Three-parcel mixed predicate guard is also the unconditional mixed
  arithmetic form: C0 with inverted predicate makes execution unconditional.
  All integer GP/GC forms now carry a wrap/saturate bit.
  Do not introduce a redundant mixed regular encoding.
- Four-parcel mixed condition guard reads a C group and can produce P0
  from fresh descriptive conditions. Skipped guards preserve D, C and U.
  Both GP and GC now support seven FP operations, sharing the same layout
  with independent source/destination FP formats and U.rm or explicit rounding.
- POST computes the operation, generates conditions, then applies a
  correction before writeback. Comparison masks can test the computed
  result against an explicit bound; status-based triggers can test fresh
  arithmetic status. Publish pre-correction status and P0=match.
- Implemented integer POST: fixed add/sub range forms and uniform
  comparison POST for add/sub/neg/abs. Scalar FP add/mul and Q15 POST exist.
- Implemented typed MOV-POST across integer, FP and uniform Q, supporting
  comparison or freshly generated status triggers.
- Still needed: product/division POST and general arithmetic status-triggered POST;
  mixed comparison POST only where justified by workload/parcel budget.
  The original T4 MOV-POST covers integer min/max and clamping without
  separate numerical majors. Retain existing ABS; no new dedicated
  MIN/MAX/CLAMP is assumed. Branching POST remains open, not a priority.
- Keep operation and instruction length in the major opcode. Reuse field
  layouts rather than adding a bespoke decode path for each intrinsic.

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

Next milestone: finish integer and FP POST coverage, settle typed MOV
and fixed-point semantics, and measure general forms against T4-derived
workloads and ordinary decompositions. Keep opcode counts,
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
