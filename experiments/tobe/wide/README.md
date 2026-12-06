# Zerolox Python bench

This instruction-level bench reuses the Zerolox R decoder in
[`experiments/cpus`](../../cpus/README.md). The `zlx1`
profile runs the existing R32 flat-image encoding. The experimental `zlx3`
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
from experiments.tobe.wide.zerolox_reference import Machine, ZLX3_EXPERIMENTAL
from experiments.tobe.assembler.wide import encode_integer, encode_select

image = (
    encode_integer("cmpw", 0, 1, 2, signed=True, condition=1)
    + encode_select(3, 1, 2, 1, 2)  # test 2 selects on less-than
)
cpu = Machine(image, ZLX3_EXPERIMENTAL, trace=True)
cpu.wide.registers[1:3] = [0x80, 0x7f]  # signed 8-bit -128 and 127
cpu.run()
assert cpu.wide.registers[3] == 0x80
assert cpu.parcels == 5
```

See the [v1 instruction reference](../../../documents/plans/zerolox-w-v1.md) for the complete
experimental wire map and assembler contract.

## Provisional W encodings

The bench uses experimental major classes `0x09` and `0x0a` and the three
reserved W-transfer minors.

| Encoding | Parcels | Operations |
|---|---:|---|
| Majors `0x120–0x128` | 2 | `fadd`, `fsub`, `fmul`, each with mixed, uniform FP32+C, and uniform FP64+C forms |
| Majors `0x129–0x12f` | 3 | `addw`, `subw`, `negw`, `absw`, `cmpw`, `adcw`, `sbbw` |
| Majors `0x130–0x133` | 2 | Bit-test C branch, W select, W load and store |
| Major `0x134` | 3 | `bcm`, full-mask C branch |
| Majors `0x135–0x137` | 1 | `cclr`, `cpush`, `cpop` |
| Major `0x138` | 2 | `cmov`, transfers among C and R |
| Major `0x139` | 1 | `rdexc`, read accrued FP exceptions from U |
| Majors `0x13a–0x13c` | 2 | Compact mixed FP32/FP64 add, subtract, and multiply with explicit rounding |
| Majors `0x13d–0x13f` | 2 | `itof`, `ftoi`, and `fcvt` numeric conversions |
| Major `0x140` | 2 | `fcmp`, FP compare with a 4-bit relation option |
| Major `0x141` | 3 | `fcmpm`, FP compare with a full 16-bit C mask |
| Minors `0x16–0x18` | 1 | W copy, low W bits to R, zero-extended R to W |

Mixed FP chooses the two source formats and result format independently.
The compact W64 form uses one bit per format and two bits for rounding.
The original mixed form uses two bits per format and rounds to nearest-even.
FP rounds once to the selected result format and zeroes the unused upper W bits. The model
canonicalizes NaNs and detects tininess after rounding. Arithmetic writes fresh
C status when the encoding has a C destination. Reads of `c0` are always zero,
and writes to `c0` are discarded.

Sized integer arithmetic extracts both source chunks, computes the exact
integer result, then wraps or saturates to the selected destination chunk.
Bits outside that chunk are preserved. Carry/borrow and signed overflow
independently report whether the unsigned and signed exact results fit
the destination chunk. The other status bits describe the value actually
written. `cmpw` writes an operand relation. Carry-in uses the selected C
register's carry/borrow bit.

The C branch can test any of the 16 C bits in either polarity. Compact
select's test codes 0–7 are equal, not equal, less, greater, unordered,
carry/borrow, signed overflow, and FP overflow.

The full-mask branch uses a 16-bit mask in P2 and a signed 16-bit parcel
displacement in P3. It branches on any selected bit being set. Invert
branches when all selected bits are zero. Displacements are relative to P1.

`cclr` zeros one C register. `cpush` and `cpop` use a two-byte
little-endian slot on the R stack. Push predecrements SP, pop postincrements
SP, and `cpop c0` discards the value while advancing SP. `cmov` supports
C to C, C to R with zero extension, and low 16 bits of R to C.

The bench tracks accrued FP exceptions in thread-local U state, including
for mixed FP and arithmetic targeting `c0`. `rdexc` is a provisional
read into R. Only FP exception bits accrue. C classification and C save,
restore, and clear operations are independent of U. The bench has one
thread per machine instance.

Fixed-point rescaling, guards, POST behavior, and an architectural
U register index remain open.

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
python experiments/tobe/assembler/zlx3_w_exp_v1.py \
  experiments/tobe/wide/programs/mixed_call.zlx --run --trace
python -m unittest discover -s experiments/tobe/assembler -p test_wide_v1.py -v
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
The original `zlx3` profile remains v1. See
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
