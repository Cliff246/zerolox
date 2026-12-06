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

See the [W/C instruction inventory](../../../docs/plans/zerolox-w-v2.md) for encodings and condition semantics.

## Verification

- The unit suite runs the existing timing-model tests plus the new architectural
  tests, covering generation faults, FP special values and mixed rounding,
  carry/borrow chains, partial writes, W memory, and C control flow.
- The optional differential runner compares 2,784 instruction cases across 87 R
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

The local draft profile has 114 forms. Its additional fixed-length majors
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
| 18e hex | qmul15 | 2 | Multiply two signed Q1.15 values, rescale with nearest-even rounding, saturate to signed 16 bits; preserve upper D. |

POST reports pre-correction status plus P0=match. FP POST accrues both
arithmetic and comparison exceptions in U. For Q multiply, C describes the
stored result plus signed overflow on saturation; U is unaffected. The
read-before-write rule covers aliased W and C operands. Skipped guards
preserve all architectural destinations. Reserved size codes fault even
when a guard would skip. Branching POST remains unallocated.
