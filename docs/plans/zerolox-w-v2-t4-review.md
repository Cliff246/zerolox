# T4 as inspiration for Zerolox W

Source inspected: the saved `t4_rich_conditions(6).zip` experiment,
specifically `ternary_isa.py`, `status_test.py`, `kernels.c`,
`t4_assembly.txt`, `results.txt`, and `README.txt`. T4 is a toy semantic
ISA independent of Zerolox, not a fixed encoding to inherit.
The saved rich-condition run reports 92,084 cases, zero mismatches
against native C. It is a historical saved result, not a new run.

## December 11 follow-up: current W branch audit

The original nine T4 kernels are now expressible as W sequences; exact
single-instruction coverage is not identical. Affine upper/lower
correction and threshold-preserve, conditional negation, compare-swap,
compound interval predicates and FP min/max NaN/zero semantics have W
counterparts. MOV-POST is still absent, so a second standalone bound
correction needs compare/select. FP two-path arithmetic and guarded
reciprocal still need branch equivalents until FP guards exist. General
fixed-point rescale/rounding remains a sequence; Q15 multiply is a special
case. Integer product/division GP/GC and saturation are implemented.

In the rich-condition extension, five of nine kernels have the required
local primitives (negative, classify, zero_nan, checked, int_flags).
Two_conditions can use branches, but still lacks native FP guards. Three require local FP exception discrimination beyond the
current C status (overflow, div_errors, tiny_inexact). Sticky U is not a
substitute for per-operation status without isolation. This is a semantic
inspection, not a new differential kernel run. No change to the intentional
C/U split is proposed implicitly.

## Subsequent experimental updates

The contextual C layout now reports all five FP exceptions locally,
while retaining P0–P3 across contexts and sticky exceptions in U.
Mixed FP GP/GC cover add/sub/mul/div/sqrt/recip/rsqrt, suppressing
all architectural writes and FP exceptions on a skipped guard.
The T4 two-path arithmetic and guarded reciprocal now have direct
W forms; the overflow, div_errors and tiny_inexact kernels can use
local C flags. Typed MOV-POST now supports integer, FP and Q1.15 comparison or
status triggers. Remaining gaps are general arithmetic status-triggered
POST and generalized fixed-point rescale/rounding. The tables below
describe the historical design review rather than the latest inventory.

## Design connections (historical crosswalk)

| Concept | T4 | Provisional W/C v2 |
|---|---|---|
| Descriptive comparison | LT/EQ/GT/UN in writable C0–C3 | Eight C registers; C0 discard, four C nibbles |
| Arithmetic result conditions | Optional C destination; relation to zero and local status | Arithmetic C destination, classification and integer status |
| Boolean combinations | Select/branch/guard masks; no separate predicates in original T4 | P0 primary; P1–P3 supplementary; truth-table and fused comparison forms |
| Guard | Execute on match; suppress instruction writes on false | Experimental bit guard skips on match; generalized arithmetic/FP guards outstanding |
| Result stage | Optional compare result to bound, then replace/negate/preserve | Not implemented as a general operation; saturation and separate select exist |
| FP exceptions | Local INVALID/DIVZERO/OVERFLOW/UNDERFLOW/INEXACT in C | Sticky U exceptions; INEXACT also in C |
| Instruction bytes | Hypothetical 4-byte base/guard, 6-byte POST | Real provisional 16-bit parcels; review syntax independent of encoding |

T4's key insight was **combining operation, condition and optional
correction**, not just more opcodes. In the original interpreter an
arithmetic instruction computes its result, writes optional status
describing the uncorrected value, then tests a post-result compare and
conditionally replaces, negates, or preserves the destination. This is
a useful candidate for a special result-stage form, distinct from
predicating whether the operation executes at all. The extended
rich-status experiment does not exercise POST; its new nine kernels
focus on local status and guards.

Guard polarity differs. T4 executes when the selected C-mask matches;
Zerolox's experimental skip-on-match semantics suppress the operation.
A T4 mask cannot universally be translated by complementing it:
multi-bit descriptive status is not one-hot. Use explicit match inversion
where needed.

## Three T4 cases, in review assembly

The T4 spellings below are semantically illustrative. The Zerolox
spellings use the same temporary review notation as the
[110-workload listing](zerolox-w-v2-workload-assembly.md), not final
assembler syntax. ABI/return instructions omitted on both sides for
comparison of the operation body. These are design translations, not
new benchmark results.

### 1. Conditional fallback on negative multiplication result

T4 expresses the operation's condition directly.

```asm
mul p, a, b -> c0
sel p, fallback, p, c0, LT
```

W v2 already supports this use of descriptive arithmetic status:

```asm
fmul.rne w3:f64, w0:f64, w1:f64 -> c1
selm w3, w2, w3, c1.rel.mask(0x1)
```

or in a *proposed* result-stage form:

```asm
fmul.post.lt0.replace w3:f64, w0:f64, w1:f64, w2:f64
```

In the last example the arithmetic executes whether or not the
replacement is needed; FP exceptions must still accrue. That is not a
guarded instruction.

### 2. Classify result, choose separate fallback for NaN or infinity

T4:

```asm
mul p, a, b -> c0
sel p, bound, p, c0, INF
sel p, fallback, p, c0, NAN
```

W v2:

```asm
fmul.rne w4:f64, w0:f64, w1:f64 -> c1
selm w4, w3, w4, c1.fp.mask(0x2)
selm w4, w2, w4, c1.fp.mask(0x1)
```

The flags remain those of the original multiplication. No second
classification of the replacement value is needed.

### 3. Two independent decisions choose two arithmetic paths

T4 uses both condition registers to control execution. For an equivalent
W design the desired form is (hypothetical arithmetic guards):

```asm
pcmpf.f64 w0, w1, lt -> c1
pcmpf.f64 w2, w3, lt -> c2
fadd.f64 w8, w4, w5 @if(c1.p0)
fsub.f64 w8, w4, w5 @if(!c1.p0)
fmul.f64 w9, w4, w5 @if(c2.p0)
fdiv.f64 w9, w4, w5 @if(!c2.p0)
fadd.f64 w10, w8, w9
```

Neither arbitrary FP guards nor FP division exists in the current W
bench. Importantly, a suppressed division must not execute, update its
destination, or accrue FP exceptions. Computing both branches and
selecting afterward is not equivalent.

## Which earlier T4 problems should carry forward?

Original ternary interpreter's nine problems:

| T4 problem | Zerolox direction |
|---|---|
| affine_clip | multiply/add followed by range correction or clamp |
| threshold_update | result-dependent preserve-or-commit |
| conditional_negation | operation status + negation; result-stage abs/neg |
| hypot_order | compare-swap two values and their auxiliary keys |
| two_path_arithmetic | guarded add/sub/mul/div; suppress invalid alternative |
| fixed_point_round | signed wide product, range detection, correction and rounding |
| ray_intersection | several comparisons, arithmetic subexpressions, Boolean reductions |
| minimum_with_nan_zero | explicit signed-zero and NaN policy for FP min/max |
| atan_range_reduction | select coefficients, interval classification, guarded reciprocal |

Additional rich-condition kernels:

| T4 problem | W v2 status |
|---|---|
| negative | descriptive FP result + masked select exists |
| classify | INF/NAN condition bits + masked select exist |
| zero_nan | ZERO/NAN bits exist, FP divide missing |
| overflow | local overflow bit moved out of C; sticky U alone is not equivalent |
| div_errors | per-operation invalid/divide-by-zero moved out of C; FP divide missing |
| tiny_inexact | INEXACT and SUBNORMAL retained, but SUBNORMAL is not equivalent to underflow (including underflow-to-zero) |
| two_conditions | multiple C states exist; arithmetic guards and FP divide missing |
| checked | NAN/INF result-group condition and branch/select exist; FP divide missing |
| int_flags | CARRY and SIGNED_OVERFLOW are separately retained in one C |

An exact local FP-exception consumer needs a defined mechanism to
distinguish newly raised exceptions from prior sticky U state (e.g.
explicit local report or carefully specified U snapshot/clear protocol).
Do not revive the removed C exception bits implicitly.

## Implication for the next workload expansion

The current corpus covers ordered comparisons, selection, saturation,
fixed-point shift, arithmetic/condition combinations and multiple
independent tests, but largely uses finite exact FP operands for
arithmetic. T4 highlights three valuable extensions: real multi-stage
kernels (ray tests, atan reduction, fixed-point rounding); exceptional
FP cases with signed zeros, underflow and NaNs; and systematic tests of
guarded execution versus post-result correction. None requires us to
commit to a microarchitecture or final source syntax.
