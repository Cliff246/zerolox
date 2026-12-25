# POST-aware clipping and correction

No new majors (334 V forms). This adds an optional value-model subset and
conservative compiler selection patterns, not a production execution backend.
Run from benchmarks/ with Python 3.11+, llvmlite 0.50.0 for the cross tests:

    python3 test_post_ops.py
    python3 workload_map.py --optimized --immediate --audit-forms --post
    python3 post-comparison/compare.py

The original VTest workload code and encoded results without --post are
unchanged. Compare post-comparison.csv (12 targeted kernels) and
existing-workload-comparison.csv (31 earlier workload kernels).
post-packets.json records the previous, improved ordinary/no-POST, and
POST-aware packet sequences. The target-counts.csv lists real LLVM assembly
mnemonic traces. The original ten competing profiles and ABI accounting
are described in ../cross-isa/README.md. Cross-compiled target code is not
executed (besides the host LLVM JIT reference test).

## Semantics tested

Selectors follow the previous W C group layout, not an invented vector
predicate register:
- SEL=0x11: G1 LESS, against zero, **after wrapping or saturation**.
- SEL=0x24: G2 CARRY, including unsigned subtract borrow per W typed_result.
  It is not the wrapped sign: 0-255 wraps to +1 as a u8; borrow is still
  asserted. Zero-on-borrow is exactly unsigned saturating subtraction.
- POSTCMP compares the computed, typed wrapped/saturated candidate with
  the explicitly encoded EBOUND; F is the explicit correction source.
- ACT=0 replace, ACT=1 negate, ACT=2 use explicit base F, ACT=3 zero.
  F is reserved zero for ACT=1/3. A condition is evaluated once from fresh
  candidate/status, not from a previous architectural condition or a
  second hidden evaluation of the producer.
- The reference model covers six basic integer producers and seven
  finite FP32 producers, two forms apiece. Integer G1/G2 and FP G1 only.
  Tests exercise the selected subset; not all 26 modeled forms, all legal
  option combinations, FP modes, SNaN/NaN, exception/status effects, or
  Q POST are verified. No architectural exception/interrupt simulation.
- The optimizer is for pure SSA value expressions; it is not an IR with
  intervening architectural side effects. Reordering potentially trapping
  operations across real memory or architectural effects is not justified
  by this benchmark.

All 65,536 unsigned byte input pairs checked for zero-on-borrow,
arbitrary replacement on borrow, and signed wrapped subtract-absolute
value. Added randomized 8/16/32-bit wrapped/saturated POSTCMP and finite
FP32 relation/sign-zero tests. 233,475 directed lane-value and legality
checks passed (not 233,475 complete packet tests).

## Focused kernels

12 kernels, 1,024 cases each on previous / improved ordinary / POST-aware
packet blocks = 36,864 packet/reference executions passed. 6,144 native
LLVM JIT/reference checks also passed. 120/120 cross target compiled
translations.

| Kernel | Previous macros | Improved ordinary | POST-aware |
|---|---:|---:|---:|
| Unsigned difference clip | 7 | 4 | 4 |
| Unsigned borrow replace | 7 | 7 | 5 |
| Signed subtract-abs | 5 | 5 | 4 |
| Signed add-ReLU | 7 | 6 | 4 |
| Signed add-upper clamp | 7 | 6 | 5 |
| Signed multiply-window | 10 | 8 | 7 |
| Signed two-bound clamp | 8 | 6 | 6 |
| FP32 FMA-ReLU | 9 | 9 | 5 |
| FP32 multiply-upper clip | 7 | 7 | 5 |
| FP32 subtract-window | 12 | 12 | 9 |
| Arbitrary correction | 8 | 8 | 6 |
| Signed standalone ReLU | 5 | 4 | 4 |
| Total | 92 | 82 | 64 |

All count modeled V memory transfers and literal construction but exclude
return. Nonmemory macros: 52 -> 42 -> 24. Encoded bytes excluding return:
414 -> 346 -> 282. The improved ordinary column enables SAT, MIN/MAX and
MASKFILL selection with POST disabled, to isolate POST's benefit.

Comparison examples (compiled static instructions excluding return;
compiler and prototype ABI accounting may differ):
- Signed subtract-abs: V 4, AVX-512 4, NEON 5, MSA 7, VSX 7.
- Signed add upper clip: V 5, AVX-512 4, NEON 6, MSA 6, VSX 6.
- FMA-ReLU: V 5, AVX-512 6, NEON 7, MSA 8, VSX 9.
- General arbitrary correction: V 6, AVX-512 5, NEON 8, MSA 8, VSX 8.
X86/ARM etc can be further hand tuned; do not assume generic LLVM gives
their minimum static count. SPARC counts are untuned VIS3-enabled
compiler outputs, mostly scalarized. No speed or uop cost is measured.

## Existing workloads

31 kernels, 7,936 reference executions pass with POST-aware selection.
288 -> 280 macros, 1,232 -> 1,210 encoded bytes excluding returns.
Two changed: PNG Paeth 43 -> 37 macros (184 -> 172 bytes), replacing six
SUBV+ABSV pairs with six SUBV.POST; image threshold 7 -> 5 macros
(30 -> 20 bytes), selecting MASKFILLV instead of two literal broadcasts
and SELECTV. The latter is a normal opcode optimization, not POST.

## Takeaways

A one-sided clip immediately after arithmetic often fits the existing
POST or POSTCMP (one 6-byte integer/ordinary FP producer; FMA POST is
8 bytes). A standalone ordinary clip can be shorter as MAXV/MINV.
Unsigned subtraction to zero is already a 4-byte saturating SUBV; no need
for the longer POST packet. General two-bound clipping uses two distinct
tests: POSTCMP plus MINV/MAXV or another correction. Candidate CLAMPV can
still collapse a standalone two-bound clamp into one 6-byte macro, but
requires the bounds, and its execution/uop cost remains unmeasured.
No new clipping opcodes recommended until this selection and the actual
backend are evaluated.
