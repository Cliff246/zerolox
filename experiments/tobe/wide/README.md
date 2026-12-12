# Zerolox Python bench

This instruction-level bench reuses the Zerolox R decoder in
[`experiments/cpus`](../../cpus/README.md). The `zlx1`
profile runs the existing R32 flat-image encoding. The experimental `zlx3-v2`
profile adds 32 W64 registers and eight C names. It can run the same R images
and rejects reserved W encodings on ZLX-1.

Requires Python 3.10 or later. Run from the repository root.

```sh
python -m experiments.tobe.wide.zerolox_bench --trace
python -m experiments.tobe.wide.zerolox_bench program.bin --generation zlx1 --sp 0x10000 --trace
python -m unittest discover -s experiments/tobe/wide/tests -t . -v
```

The machine stops at the end of the loaded image and faults on an instruction
fetch outside that range. Data accesses use the full memory allocation. The
bench reports retired instructions and executed parcels. Cycle timing,
interrupts, and system devices are outside this model.

## Writing a W test program

```python
from experiments.tobe.wide.zerolox_reference import Machine, ZLX3_V2
from experiments.tobe.assembler.wide import encode_integer, encode_select

image = (
    encode_integer("cmpw", 0, 1, 2, signed=True, condition=1)
    + encode_select(3, 1, 2, 1, 2)  # test 2 selects on less-than
)
cpu = Machine(image, ZLX3_V2, trace=True)
cpu.wide.registers[1:3] = [0x80, 0x7f]  # signed 8-bit -128 and 127
cpu.run()
assert cpu.wide.registers[3] == 0x80
assert cpu.parcels == 5
```

See the [combined R/W/C/U inventory](../../../docs/plans/zerolox-zlx3-inventory.md)
for the full inherited and added ISA. See the [W/C instruction inventory](../../../docs/plans/zerolox-w-v2.md) for encodings and condition semantics.

## Verification

- The unit suite runs the existing timing-model tests plus the new architectural
  tests, covering generation faults, FP special values and mixed rounding,
  carry/borrow chains, partial writes, W memory, and C control flow.
- The optional differential runner compares 2,912 instruction cases across 91 R
  opcode forms with the pinned C emulator. From the Zerolox repo root, build a
  reference shared object on Linux with:

  ```sh
  cc -shared -fPIC -O2 -Isrc/mylibrary -Isrc/zerolox/commons \
    src/mylibrary/MY_commons.c src/zerolox/commons/isa/ISA_zerolox.c \
    src/zerolox/emulator/EMU__CPU.c src/zerolox/emulator/EMU_Machine.c \
    src/zerolox/emulator/EMU_Memory.c -o /tmp/zerolox-reference.so
  python -m experiments.tobe.wide.tests.differential_zerolox /tmp/zerolox-reference.so
  ```

The raw W parcel encoders live beside the experimental Python assembler
in [`experiments/tobe/assembler/wide.py`](../assembler/wide.py).

## Mixed R/W/C programs

The [versioned assembler](../assembler/README.md#experimental-zlx-3-w-assembler)
assembles the programs below into flat images and can run them directly.

```sh
python experiments/tobe/assembler/zlx3_w_exp_v2.py \
  experiments/tobe/wide/programs/mixed_call.zlx --run --trace
python -m unittest discover -s experiments/tobe/assembler -p test_wide_programs.py -v
```

| Program | Coverage |
|---|---|
| `transfers.zlx` | Unaligned W loads and stores, full W copy, low extraction, and zero extension from R |
| `condition_loop.zlx` | Backward C branch, inverted test, and R loop counter |
| `condition_stack.zlx` | Interleaved R/C stack slots, C moves and clear, and the `c0` sink |
| `fp_nonfinite.zlx` | FP status, full-mask branch, W select, and sticky U exceptions |
| `mixed_fp.zlx` | Mixed precision and direct rounding to FP32, plus a raw-bit round trip |
| `chunks_and_carry.zlx` | Partial writes, unsigned saturation, and carry input/output |
| `mixed_call.zlx` | R call and return around W compare/select with C save and restore |
| `joint_flags.zlx` | Simultaneous carry and signed overflow from an 8-bit add |

The programs assert their results after assembly and execution.
The joint-flags program checks that signed 8-bit `0x80 + 0x80`
wraps to zero and sets both carry and signed overflow.

## Provisional C v2 profile

Use `--generation zlx3-v2` for raw v2 images or
`experiments/tobe/assembler/zlx3_w_exp_v2.py --run` for v2 assembly.
See
[the v2 instruction inventory](../../../docs/plans/zerolox-w-v2.md)
for the additional forms, condition layout, exact bit budgets, and tests.

### Semantic workload corpus

`python -m experiments.tobe.wide.workloads_v2 --cases 1024` runs 110
encoded problems against independent reference calculations. Add `--json`
for machine-readable counts, coverage, and candidate instruction notes.
See [workload results and candidate additions](../../../docs/plans/zerolox-w-v2-workloads.md).
This is not a cycle model.

For human review, `python -m experiments.tobe.wide.workload_listing_v2`
decodes all 110 primary programs and the 29 baselines into temporary
assembly with byte offsets, raw parcels, and checked example inputs.
See [assembly listings](../../../docs/plans/zerolox-w-v2-workload-assembly.md)
and [T4 design crosswalk](../../../docs/plans/zerolox-w-v2-t4-review.md).

## Draft operations and workload usage

The local draft profile has 116 forms. Its additional fixed-length majors
are defined in encoding_v2.py with field names in assembler operand order.
Run the 110 hand-written kernels and print the per-encoding counts:

    python -m experiments.tobe.wide.workloads_v2 --cases 1024 --json > usage.json

In form_usage, sites counts occurrences in primary program images; retired
counts instructions reached, including guards whose condition was false.
Baselines and directed instruction tests are excluded from these counters.
A zero means the current primary programs never selected that encoding.

| Opcodes | Mnemonics (in opcode order) | Parcels | Behavior |
|---|---|---:|---|
| 180–183 hex | addgp, subgp, neggp, absgp | 3 | Execute if selected old Cs predicate XOR invert. Independent signed/width descriptors. Write wrapped low D and descriptive Cd. |
| 184–187 hex | addgc, subgc, neggc, absgc | 4 | Execute on old Cs group/mask XOR invert. Also set P0 from outsel tested on fresh descriptive status (predicate group is zero at this stage). |
| 188–18b hex | addpostcmp, subpostcmp, negpostcmp, abspostcmp | 3 | One common width/sign. Compare wrapped result to W[e]. On match replace with W[f], negate modulo width, or preserve D (actions 0,1,2). Action 3 reserved. |
| 18c hex | faddpos | 2 | Round sum, then replace an ordered negative result with +0. Negative zero survives. |
| 18d hex | fmulpost | 3 | Round product, compare with W[e] using relation mask, substitute W[f] on match. |
| 18f hex | fdiv | 2 | Scalar W[a] / W[b] to W[d], uniform FP32/FP64, explicit rounding, result status in C. |
| 190 hex | fsqrt | 2 | Scalar square root of W[a] to W[d], same format and rounding choices. Five unused high payload bits are reserved zero. |
| 18e hex | qmul15 | 2 | Multiply two signed Q1.15 values, rescale with nearest-even rounding, saturate to signed 16 bits; preserve upper D. |

POST reports pre-correction status plus P0=match. FP POST accrues both
arithmetic and comparison exceptions in C (operation-local) and U (sticky).
For Q multiply, C describes the rounded/saturated pre-correction result,
saturation and discarded fractional bits; U is unaffected.
The contextual 16-bit layouts and compare spellings are defined in
[the W/C v2 inventory](../../../docs/plans/zerolox-w-v2.md). The
read-before-write rule covers aliased W and C operands. Skipped guards
preserve all architectural destinations. Reserved size codes fault even
when a guard would skip. Branching POST remains unallocated.

Use destination-first scalar spelling such as `fdiv.f32 w2,w0,w1,c1` or
`fsqrt.f64.rup w2,w0,c1`. The default is nearest-even and omitted status
destinations select C0. The raw provisional assembler spelling accepts `fdiv w0,w1,w2,fmt,rounding,c1` and
`fsqrt w0,w2,fmt,rounding,c1` with numeric fields. Format 0 selects
FP32, 1 selects FP64. Rounding 0/1/2/3 selects nearest-even, toward zero,
toward negative infinity, or toward positive infinity. The operation writes
the rounded result (FP32 clears the high W bits), replaces the selected
condition register with descriptive status, and accrues exceptions in U.
C0 suppresses the condition write. NaNs use the existing canonical result
and signaling-NaN convention. Square root preserves negative zero.
Division uses the existing tininess-after-rounding rule. Execution latency,
unit sharing and internal iteration count are implementation choices.

### Scalar FP reconciliation experiment

| Major | Parcels | Assembly examples | Semantics |
| --- | --- | --- | --- |
| 0x15e | 2 | `fmadd.f32 w0,w1,w2,w3` | Existing uniform FMA, round with U.rm |
| 0x1a0 | 3 | `fnmsub.mix.rdn w0:f64,w1:f32,w2:f64,w3:f32,c2` | Four W IDs, four 2-bit widths, two sign controls, C output, rounding selector |
| 0x1a1 | 2 | `frsqrt.f32 w0,w1,c1`, `fround.f64.rtz w0,w1` | Uniform reciprocal, reciprocal square root, integral round, negate, absolute value |
| 0x1a2 | 2 | `frem.f64 w0,w1,w2,c1` | Uniform remainder, modulus, minimum, maximum |

The fused signs in mnemonic order fmadd/fmsub/fnmsub/fnmadd give
AB+E, AB−E, −AB+E, −AB−E. The product and sum are exact before rounding
once to the destination width. All four support uniform and independently
typed operands with optional C output. The legacy four-parcel fmamix still
decodes. The unary and binary groups also accept optional C output.
Widths are currently f32 and f64. The new rounding field encodes the four
existing explicit modes as 0–3 and U.rm as 4.

Frecip and frsqrt round the exact reciprocal or reciprocal square root once.
Fround requires an explicit mode, returns an integral FP value, preserves
the sign of zero and reports inexact for a changed finite input. Fneg and
fabs only edit the sign bit, preserving signaling NaNs and their payloads.
Frem uses the nearest-even integer quotient and fmod uses truncation toward
zero. Both preserve the dividend sign on exact zero. Fmin and fmax prefer a
numeric operand over one NaN, flag signaling NaNs, canonicalize two NaNs,
and order −0 below +0.

### Scalar libm problem group

The standard `python -m experiments.tobe.wide.workloads_v2 --cases 512 --json`
run includes 110 small kernels and 14 scalar libm hand implementations.
Each libm function counts once. The JSON records instruction bytes, constant
data bytes, mean retired instructions and the actual number of inputs checked.
At 512 cases the libm means use the original measurement inputs. At 2,560
cases all additional libm stress inputs participate in the suite mean. The
dedicated compiler comparison below always profiles the original 512 inputs.

The libm directory contains the musl 1.2.5 C sources for all 28 functions,
the value-test driver, the checked W assembly for the 14 ports, and reference
records from scalar AArch64 and RV64. Both native builds agreed on every
stored return value, treating NaNs as one class. Signed zero and every other
binary32 result are checked exactly. These fixtures cover return values;
errno, exceptions, NaN payloads and alternate rounding modes require their
own tests. The 14 C functions awaiting W ports remain available for compiler
correctness testing.

From the repo root, compare a compiled scalar W function with its hand
implementation (example using the hand sqrtf as a smoke test):

```sh
python -m experiments.tobe.wide.libm.compare sqrtf experiments/tobe/wide/libm/assembly/sqrtf.zlx
```

Both executions preload raw arguments in W0/W1 and return binary32 in W20.
T0 and T2 point to 4096 and 4352. Code starts at zero and falls through at
the end. Use `--data FILE` for a candidate's own constant pool, as a JSON
object mapping decimal byte addresses to hex byte strings. The comparison
checks 2,560 results per implementation before reporting function bytes,
constant bytes and mean retired instructions. Include any called helpers in
the candidate image. Caller setup, table alignment gaps and ABI overhead
are outside this measurement.

The native driver accepts little-endian triples (function ID, x bits, y bits)
on stdin and returns one binary32 word per triple on stdout. For a scalar
x86-64 Linux/musl smoke test with Zig:

```sh
(cd experiments/tobe/wide/libm && zig cc -target x86_64-linux-musl -O2 -ffp-contract=off -fno-vectorize -fno-slp-vectorize -fno-builtin -Dhidden= -Imusl/arch/generic -Imusl/src/internal driver.c musl/src/math/*.c -lm -o /tmp/zlx-libm)
python -m experiments.tobe.wide.libm /tmp/zlx-libm
```

Add future C functions to catalog.json with a stable ID, input arity, C
source path and reference records in ID order. A W assembly body and its
constant data register the function in the executable W suite.
