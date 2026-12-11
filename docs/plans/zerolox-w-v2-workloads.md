# ZLX-3 W/C v2 workload corpus

This is a semantic/Density suite, not a microarchitecture simulation. A
problem defines an independent Python oracle, a hand-written encoded W/C
program, and when useful a decomposition with equivalent semantics.
Each is executed by the actual provisional emulator. The problems are
scalar, not vector/Arena. The corpus is a targeted investigation, not a
statistically representative application mix or a claim of optimal code.

## Reproduce

```sh
python -m experiments.tobe.wide.workloads_v2 --cases 1024
python -m experiments.tobe.wide.workloads_v2 --cases 1024 --json > /tmp/zlx3-workloads.json
python -m unittest discover -s experiments/tobe/wide/tests -t .
```

The default seed is 20261206. Each problem uses its own semantic domain
(integer edges and random bit patterns; small integers to exercise ties;
finite dyadic FP inputs, explicit special-value and conversion domains;
valid nonzero divisors). The 110 problems include 100 initial kernels and
10 additional missing-operation/conversion/guard probes. The oracle
checks all returned W values or selected predicate/status/R results.
Unit tests separately cover raw encodings and broader C status semantics.

Registers and explicit literal operands are preloaded equally for primary
and baseline programs, so bytes and counts exclude constant loads, ABI
setup and return. The literal column exposes this optimization assumption.
Temp W/C counts are allocated IDs, not peak live registers. Counts include
encoded branches and software-loop instructions; dynamic retired ranges
are measured across the test inputs. There is no cycle/uop timing model.

The later W integer arithmetic revision replaces the multiplication and
quotient/remainder primary software loops with native uniform instructions;
the old loops remain executable baselines. The following historical run
predates those changes and the later scalar libm ports.

## Measured run (1024 cases per problem)

- 110 problems; 112,640 primary and 29,696 baseline input executions.
- All 142,336 oracle comparisons passed.
- 61 encoded major/minor forms exercised in primary programs.
- 238 static instructions and 1,036 bytes in all primary kernels.
- 29 matched decomposition comparisons: 94 → 32 static instructions
  (66.0% fewer), 426 → 184 bytes (56.8% fewer).
- The matched subset deliberately targets fused forms and must not be
  interpreted as a 56.8% reduction across general programs.
- 48 emulator and assembler test methods passed, including corpus smoke.

| Category | Problems | Static instructions | Bytes |
|---|---:|---:|---:|
| Integer predicates | 20 | 20 | 120 |
| Selection | 15 | 47 | 196 |
| Integer arithmetic | 17 | 36 | 158 |
| Bit strings / crypto | 25 | 47 | 198 |
| FP predicates | 6 | 6 | 34 |
| FP arithmetic | 10 | 24 | 96 |
| Control / mixed | 10 | 21 | 98 |
| Gap probes | 7 | 37 | 136 |

## Opportunities to ADD, not just prune

These are candidate directions based on measured hand-written sequences,
not allocated opcodes or measured improvements. Multiple operations might
share an encoding. Before implementation, define ties, mixed widths, flags,
rounding, overflow, aliasing, and writeback semantics.

| Candidate | Evidence (current executable sequence) | Why investigate |
|---|---|---|
| W multiply / high-half product | W64 low product: 34 B, 9–451 retired | Basic scalar multiplication currently requires a software loop. |
| W divide / remainder / dual-result DIVREM | 66 B, 772–900 retired | Quotient and remainder computed together, including high divisors; nonzero-divisor domain. |
| Min/max, clamp, median3 | 8 / 16 / 28 B | Compare and selection can be fused into useful numeric-result instructions. |
| Compare-swap, absdiff | 12 / 16 B | Two-result sorting or conditional subtraction; inspect write ports and sign semantics. |
| Lexicographic comparison / selection | 28 B | Compare primary key and secondary tie breaker, then select; reusable P1/P2. |
| Rotate/shift-XOR combination | 20 B for two SHA-512 sigma kernels | Three transformed copies of one input, one reduction; candidate immediate counts. |
| Dynamic extract / insert | 16 / 28 B | Register-driven start and length, clipping at width. |
| Average / rounded shift / add-and-mask | 16 / 12 / 8 B | Common modular addressing and fixed-point combinations. |
| XOR-popcount / bit-floor / interleave | 8 / 20 / 12 B | Bitset metrics, allocation sizing, Morton codes. |
| FMA / dot2 / determinant | 8 / 12 / 12 B | Fused operations require a separate single-rounding specification; current measured sequences round after each instruction. |
| Squared difference accumulation | 20 B | Arithmetic reduction for small geometry kernels. |
| Guarded integer arithmetic | 14 B, 3–4 retired | Current conditional accumulator update requires a branch. |
| Predicate-based FP classification | 10 B | Existing descriptive compare plus C logic; direct classify predicate may be useful. |

Possible budget checks (not final encodings):

- Two-input min/max: header11 + W IDs15 + width2 + sign1 + C3 = 32.
- Three-input clamp/median: header11 + W IDs20 + width3 + sign1 + C3
  = 38 of 48, leaving 10 bits for mode/report options.
- Lexicographic select with four sources and one W destination:
  header11 + W IDs25 + width3 + sign1 + C3 = 43 of 48.
- Dynamic bit-field insertion: header11 + five W IDs25 + width3 + C3
  = 42 of 48. Define clipping and out-of-width operands.
- Uniform precision FP FMA: header11 + W IDs20 + format2 + rounding2
  + C3 = 38 of 48.
- Three transformed copies of one 64-bit W source (three 6-bit counts)
  and one W destination: header11 + W IDs10 + counts18 + width3 + C3
  = 45 of 48; three direction bits could fit, but arbitrary operation
  selectors would not. Restrict the family or use dedicated variants.

A smaller encoding can still be worse in an actual implementation;
nothing here assigns a latency or throughput to any instruction.

## Full workload inventory

Retired = observed min–max architectural instructions. Baseline columns
are only populated when an equivalent unfused implementation was tested.

| # | Problem | Ops | Bytes | Retired | Literals | Temp W/C | Unfused ops / B |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | closed interval membership | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 2 | open interval membership | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 3 | half-open array slice | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 4 | outside closed interval | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 5 | either sentinel matches | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 6 | different from both sentinels | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 7 | local maximum | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 8 | local minimum | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 9 | three-way agreement | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 10 | adjacent values distinct | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 11 | signed temperature bounds | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 12 | interval intersection | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 13 | disjoint intervals | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 14 | interval containment | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 15 | pairwise equality | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 16 | exclusive comparison outcomes | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 17 | sorted four ascending | 1 | 6 | 1 | 0 | 0/1 | 4 / 18 |
| 18 | strictly descending four | 1 | 6 | 1 | 0 | 0/1 | 4 / 18 |
| 19 | four identical values | 1 | 6 | 1 | 0 | 0/1 | 4 / 18 |
| 20 | signed monotonic sequence | 1 | 6 | 1 | 0 | 0/1 | 4 / 18 |
| 21 | unsigned minimum | 2 | 8 | 2 | 0 | 1/1 | — |
| 22 | unsigned maximum | 2 | 8 | 2 | 0 | 1/1 | — |
| 23 | signed minimum | 2 | 8 | 2 | 0 | 1/1 | — |
| 24 | signed maximum | 2 | 8 | 2 | 0 | 1/1 | — |
| 25 | clamp to interval | 4 | 16 | 4 | 0 | 2/2 | — |
| 26 | median of three | 7 | 28 | 7 | 0 | 4/3 | — |
| 27 | minimum of three | 4 | 16 | 4 | 0 | 2/2 | — |
| 28 | maximum of three | 4 | 16 | 4 | 0 | 2/2 | — |
| 29 | absolute unsigned difference | 4 | 16 | 4 | 0 | 3/1 | — |
| 30 | compare-swap ascending | 3 | 12 | 3 | 0 | 2/1 | — |
| 31 | first nonzero fallback | 2 | 8 | 2 | 1 | 1/1 | — |
| 32 | select range-member or default | 2 | 10 | 2 | 0 | 1/1 | — |
| 33 | lexicographic key winner | 6 | 28 | 6 | 0 | 1/5 | — |
| 34 | zero on underflowing subtraction | 1 | 6 | 1 | 0 | 1/0 | — |
| 35 | signed sign selection | 2 | 8 | 2 | 1 | 1/1 | — |
| 36 | 128-bit addition | 2 | 10 | 2 | 0 | 2/1 | — |
| 37 | 128-bit subtraction | 2 | 10 | 2 | 0 | 2/1 | — |
| 38 | unsigned 8-bit saturating brightness | 1 | 6 | 1 | 0 | 1/0 | — |
| 39 | signed 16-bit audio saturation | 1 | 6 | 1 | 0 | 1/0 | — |
| 40 | signed saturating absolute magnitude | 1 | 6 | 1 | 0 | 1/0 | — |
| 41 | signed wrapping negation | 1 | 4 | 1 | 0 | 1/0 | — |
| 42 | overflow-safe floor average | 4 | 16 | 4 | 1 | 4/0 | — |
| 43 | round up to 64-byte alignment | 2 | 8 | 2 | 2 | 2/0 | — |
| 44 | round down to page boundary | 1 | 4 | 1 | 1 | 1/0 | — |
| 45 | modulo power-of-two ring advance | 2 | 8 | 2 | 1 | 2/0 | — |
| 46 | unsigned rounded divide by 16 | 3 | 12 | 3 | 2 | 3/0 | — |
| 47 | signed 12-bit field extension | 1 | 6 | 1 | 0 | 1/0 | — |
| 48 | subtract with zero-crossing absolute | 2 | 8 | 2 | 0 | 2/0 | — |
| 49 | high-byte update of packed scalar | 1 | 6 | 1 | 0 | 0/0 | — |
| 50 | fixed-point signed rescale toward negative infinity | 1 | 4 | 1 | 1 | 1/0 | — |
| 51 | SHA choose | 1 | 6 | 1 | 0 | 1/0 | 3 / 12 |
| 52 | SHA majority | 1 | 6 | 1 | 0 | 1/0 | 4 / 16 |
| 53 | SHA-512 big sigma zero | 5 | 20 | 5 | 3 | 5/0 | — |
| 54 | SHA-512 schedule sigma one | 5 | 20 | 5 | 3 | 5/0 | — |
| 55 | popcount parity | 2 | 8 | 2 | 1 | 2/0 | — |
| 56 | isolate lowest set bit | 2 | 8 | 2 | 0 | 2/0 | — |
| 57 | clear lowest set bit | 2 | 8 | 2 | 1 | 2/0 | — |
| 58 | fill below lowest set bit | 2 | 8 | 2 | 1 | 2/0 | — |
| 59 | Hamming distance | 2 | 8 | 2 | 0 | 2/0 | — |
| 60 | network byte order conversion | 1 | 4 | 1 | 0 | 1/0 | — |
| 61 | reverse a binary codeword | 1 | 4 | 1 | 0 | 1/0 | — |
| 62 | extract IPv4 header version | 1 | 6 | 1 | 0 | 1/0 | — |
| 63 | replace color alpha field | 1 | 6 | 1 | 0 | 1/0 | — |
| 64 | indexed allocation mark | 1 | 4 | 1 | 0 | 1/0 | — |
| 65 | indexed allocation release | 1 | 4 | 1 | 0 | 1/0 | — |
| 66 | toggle indexed feature flag | 1 | 4 | 1 | 0 | 1/0 | — |
| 67 | rotate fixed-width 24-bit word | 1 | 4 | 1 | 0 | 1/0 | — |
| 68 | extract crossing 64-bit boundary | 1 | 6 | 1 | 0 | 1/0 | — |
| 69 | polynomial product halves | 2 | 8 | 2 | 0 | 2/0 | — |
| 70 | Morton encode two 32-bit coordinates | 3 | 12 | 3 | 2 | 3/0 | — |
| 71 | Morton decode coordinates | 2 | 8 | 2 | 2 | 2/0 | — |
| 72 | bit width for allocation sizing | 2 | 8 | 2 | 1 | 2/0 | — |
| 73 | integer bit floor including zero | 5 | 20 | 5 | 3 | 4/1 | — |
| 74 | all required permissions | 1 | 4 | 1 | 0 | 0/1 | — |
| 75 | no forbidden permission | 1 | 4 | 1 | 0 | 0/1 | — |
| 76 | FP closed range | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 77 | FP local maximum | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 78 | FP unordered-or-out-of-range | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 79 | FP interval intersection | 1 | 6 | 1 | 0 | 0/1 | 3 / 14 |
| 80 | FP ordered four | 1 | 6 | 1 | 0 | 0/1 | 4 / 18 |
| 81 | FP maximum | 2 | 8 | 2 | 0 | 1/1 | — |
| 82 | FP minimum | 2 | 8 | 2 | 0 | 1/1 | — |
| 83 | FP multiply then add | 2 | 8 | 2 | 0 | 2/0 | — |
| 84 | FP dot product of two lanes | 3 | 12 | 3 | 0 | 3/0 | — |
| 85 | 2x2 determinant | 3 | 12 | 3 | 0 | 3/0 | — |
| 86 | linear interpolation | 3 | 12 | 3 | 0 | 3/0 | — |
| 87 | 2D squared distance | 5 | 20 | 5 | 0 | 5/0 | — |
| 88 | FP midpoint | 2 | 8 | 2 | 1 | 2/0 | — |
| 89 | FP absolute value | 1 | 4 | 1 | 1 | 1/0 | — |
| 90 | mixed FP32/FP64 threshold | 1 | 4 | 1 | 0 | 0/1 | — |
| 91 | unsigned addition overflow | 1 | 4 | 1 | 0 | 1/1 | — |
| 92 | signed addition overflow | 1 | 4 | 1 | 0 | 1/1 | — |
| 93 | unsigned subtraction borrow | 1 | 4 | 1 | 0 | 1/1 | — |
| 94 | carry and independent bound check | 2 | 10 | 2 | 0 | 1/2 | 3 / 14 |
| 95 | conditional XOR update | 3 | 12 | 3 | 0 | 1/1 | 4 / 14 |
| 96 | choose when exactly first comparison matches | 2 | 12 | 2 | 0 | 1/1 | — |
| 97 | exactly one of three independent tests | 4 | 18 | 4 | 0 | 0/4 | — |
| 98 | two-of-three comparator quorum | 4 | 18 | 4 | 0 | 0/4 | — |
| 99 | signed byte compared with unsigned word | 1 | 6 | 1 | 0 | 0/1 | — |
| 100 | floating overflow-or-independent-threshold | 2 | 10 | 2 | 0 | 0/2 | — |
| 101 | software W64 multiplication | 10 | 34 | 9–451 | 2 | 3/1 | — |
| 102 | software W64 quotient and remainder | 18 | 66 | 772–900 | 4 | 5/4 | — |
| 103 | dynamic bit-field extraction | 4 | 16 | 4 | 1 | 4/0 | — |
| 104 | dynamic bit-field insertion | 7 | 28 | 7 | 1 | 7/0 | — |
| 105 | mixed FP64 plus FP32 to FP32 | 1 | 4 | 1 | 0 | 1/0 | — |
| 106 | FP64 narrow to FP32 | 1 | 4 | 1 | 0 | 1/0 | — |
| 107 | FP32 widen to FP64 | 1 | 4 | 1 | 0 | 1/0 | — |
| 108 | checked FP64 to signed R32 | 1 | 4 | 1 | 0 | 0/0 | — |
| 109 | finite FP classification | 2 | 10 | 2 | 0 | 0/2 | — |
| 110 | conditional accumulator update | 4 | 14 | 3–4 | 0 | 1/1 | — |

The JSON output also includes the opcode histogram and the per-problem candidate note.
