# Zerolox W experiment v1

This is the reference for the Python bench's `zlx3-w-exp-v1` encodings
and its `zerolox-wide-source-v1` assembler syntax. The structured JSON
format is `zerolox-wide-experiment-object-v1`. R instructions in these
images use the [`zerolox1-emu-v6` encoding](../../../docs/wire-forms.md).
The C emulator remains the reference for the confirmed R ISA. A future
C implementation can use these examples and byte vectors to reproduce
or deliberately revise the experimental W behavior.

## Assemble and run

From the repository root:

```sh
python experiments/tobe/assembler/zlx3_w_exp_v1.py --version
python experiments/tobe/assembler/zlx3_w_exp_v1.py \
  experiments/tobe/wide/programs/mixed_call.zlx \
  --object /tmp/mixed-call.json -o /tmp/mixed-call.bin --run --trace
python -m experiments.tobe.wide.zerolox_bench \
  /tmp/mixed-call.bin --generation zlx3 --trace
```

The original [Python assembler](../assembler/README.md) selects its own
R-only target and object format. The two entry points check their object
tags. Flat images carry only bytes, so select the profile explicitly
when using one with the bench. The W profile executes the same R parcels
alongside W and C forms. The ZLX-1 profile faults at the first W
instruction it reaches.

R and W share labels, constants and data directives. An immediate
`#label` means the byte displacement from the first parcel of the
instruction. `&label` is the absolute byte address and `$NAME` reads
a constant. `!db`, `!dw`, `%align` and `@jumpto` use the R assembler's
layout. `!dw` writes 32-bit words, so a raw binary64 literal uses its
low word first. Assembly reports invalid operands and out-of-range
branches with the source name and line.

## Architectural state in the bench

| Bank | v1 behavior |
|---|---|
| R | 32 bits per register. R supplies addresses, the stack pointer, and the regular branches and calls. |
| W | `w0–w31`, 64 bits each. All 32 names are writable. FP results fill low W bits and clear unused high bits. Sized integer writes preserve bits outside the destination chunk. |
| C | `c0–c7`, 16 bits each. `c0` reads as zero and discards writes. Compare and arithmetic overwrite the selected writable C value. Moves and stack operations copy the raw bitfield. |
| U | Each machine instance models one thread with sticky FP exceptions. FP arithmetic accrues its exception bits even when it has no C destination or targets `c0`. `rdexc` reads the accumulator into R. The architectural U register index and clearing interface are open. |

The runner starts with zeroed registers and memory, loads the flat
image at the selected base, and stops at the end of the image. A bad
fetch or out-of-bounds data access faults. The trace shows retired
instructions and their parcels. These are functional counts.

## Opcode map

All parcels are 16 bits and little-endian in the image. P1 is the
first parcel. A major's P1 is `[opcode10][F5][0]`. The experimental
major class is `0x09` and the subclass selects the operation and
parcel count. These values are local to v1.

### Floating point

| Operation | Two-parcel mixed | Two-parcel FP32 + C | Two-parcel FP64 + C |
|---|---:|---:|---:|
| `fadd` | `0x120` | `0x121` | `0x122` |
| `fsub` | `0x123` | `0x124` | `0x125` |
| `fmul` | `0x126` | `0x127` | `0x128` |

P1.F is the left W source. P2 is
`[mode[5:1]][W destination5][right W source5][mode[0]]`.
For mixed FP, mode holds two-bit selectors at [1:0] for left,
[3:2] for right and [5:4] for destination. Selector 0 is FP32,
1 is FP64, and 2–3 fault. In uniform FP, mode [2:0] selects C
and [5:3] must be zero. Without an explicit C operand, the
assembler uses the mixed opcode. Its default precision is FP32.

```asm
fmul.f64 w3, w1, w2, c1
fadd.mix w4:f32, w3:f64, w5:f32
```

Mixed arithmetic evaluates the two operands in their declared formats
and rounds the result once to the destination format. The bench uses
round-to-nearest, ties-to-even, with tininess detected after rounding.
An exact subnormal is classified as subnormal without underflow.
Inexact tiny results set underflow and inexact. Overflow sets overflow
and inexact. The bench canonicalizes NaNs. Signaling NaNs, zero times
infinity, and invalid infinity addition or subtraction set invalid.
Quiet NaNs propagate as a canonical quiet NaN. A negative zero retains
its sign bit and classifies as equal to zero.

### Sized integers

| Major | Parcels | Operation |
|---|---:|---|
| `0x129` | 3 | `addw` |
| `0x12A` | 3 | `subw` |
| `0x12B` | 3 | `negw` |
| `0x12C` | 3 | `absw` |
| `0x12D` | 3 | `cmpw` |
| `0x12E` | 3 | `adcw` |
| `0x12F` | 3 | `sbbw` |

P1.F is the left W source. P2 is
`[00][C destination3][W destination5][right W source5][mode16]`.
P3 holds mode [15:0]. The mode fields are:

| Bits | Meaning |
|---|---|
| 3:0, 7:4, 11:8 | Left, right, and destination chunk descriptors |
| 12 | Signed arithmetic or comparison |
| 13 | Saturate the result |
| 16:14 | Input C register for `adcw` or `sbbw` |

A chunk descriptor's low three bits encode 8, 16, 32, or 64 with
values 0–3. Bit 3 chooses the adjacent high chunk at an offset
equal to its width. For example, `8hi` is bits 15:8. `64hi`
faults on W64. Unspecified source syntax chunks use `64lo`.
Unary ops require zero in the right-source and right-descriptor
fields. `cmpw` requires zero in the destination and destination
descriptor fields and has no saturation mode. Operations other
than `adcw` or `sbbw` require zero in the input C field.

Operands are interpreted according to signedness and source width.
Evaluate the arithmetic, then wrap or clamp to the destination
width and merge that chunk into W. Arithmetic sets relation-to-zero
and zero/negative based on the written chunk. Compare writes only
the relation between its operands. Carry-in adds one and borrow-in
subtracts one when the input C carry bit is set.

```asm
addw.u.sat w3:8hi, w1:8lo, w2:8lo, c1
cmpw.s w1:8lo, w2:8lo, c2
adcw.u w4, w5, w6, c3, c1
```

**Known v1 mismatch with T4:** unsigned mode reports an out-of-range
result in carry/borrow, and signed mode reports it in signed overflow.
This prevents reporting both from the same operation. The directed
test for signed `0x80 + 0x80` at 8 bits expects a wrapped zero with
both bits set and currently records an expected failure.

### Branch, select, memory, and status

| Major | Parcels | Operation |
|---|---:|---|
| `0x130` | 2 | `bc` or `bc.not` tests one C bit |
| `0x131` | 2 | `selw` selects one complete W value |
| `0x132` | 2 | `ldw` zero-extends memory into W |
| `0x133` | 2 | `stw` stores low W bits |
| `0x134` | 3 | `bcm` or `bcm.not` tests a C mask |
| `0x135` | 1 | `cclr` zeros one C register |
| `0x136` | 1 | `cpush` saves one C register |
| `0x137` | 1 | `cpop` restores one C register |
| `0x138` | 2 | `cmov` copies among C and R |
| `0x139` | 1 | `rdexc` reads accrued FP exceptions into R |

- **`bc`:** P1.F holds a C ID in its low three bits. P2 is
  `[bit index4][invert1][parcel displacement11]`. Branch on the
  selected bit, or on it being clear with `.not`. Byte displacement
  is −2,048 through +2,046.
- **`bcm`:** P1 is `[opcode10][C3][invert1][0][0]`.
  P2 is the 16-bit mask and P3 is the signed 16-bit parcel
  displacement. The test is `(C & mask) != 0`. Invert tests for
  zero. Byte displacement is −65,536 through +65,534.
- **`selw`:** P1.F is the true W source. P2 uses the FP-style
  W destination and right-source slots, with the false W source
  in the right-source slot. Mode [2:0] holds C and [5:3] holds
  the test. Test codes 0 through 7 are `eq`, `ne`, `lt`, `gt`,
  `unordered`, `carry`, `signed_overflow`, and `overflow`. The
  `ne` test is an inversion of the equal bit.
- **`ldw`/`stw`:** P1.F is the R base. P2 is
  `[offset[8:4]][width2][offset[3:1]][W register5][offset[0]]`.
  Offset is in bytes, −256 through +255. The width codes 0–3
  select 8/16/32/64. The default width is 64. Effective addresses
  wrap at 32 bits, and unaligned data accesses use little-endian
  byte order.
- **`cclr`/`cpush`/`cpop`:** P1.F holds a low three-bit C ID.
  Push predecrements SP by two and stores a little-endian C value.
  Pop loads it and postincrements SP by two. A pop into `c0`
  consumes the slot. A memory fault preserves SP and C.
- **`cmov`:** P1.F holds the source register ID. P2 [5:1] is
  the destination ID and [7:6] is the direction. Direction 0
  is C to C, 1 is C to R with zero extension, and 2 is the low
  16 bits of R to C. C operands must fit in three bits. All
  other P2 bits must be zero.
- **`rdexc`:** P1.F holds an R destination. It reads the accrued
  U bits using the same bit positions as the C FP exception bits.

| Minor | Assembly | Transfer |
|---|---|---|
| `0x16` | `movew wD, wS` | Copy all 64 W bits |
| `0x17` | `movez rD, wS` | Copy low 32 W bits to R |
| `0x18` | `movein wD, rS` | Zero-extend R into W |

A transfer minor is `[opcode5][destination5][source5][1]`. R
writes to the zero register are discarded.

## C bit assignments

| Bits | Meaning |
|---|---|
| 0–3 | Less, equal, greater, unordered |
| 4–8 | NaN, infinity, zero, negative, subnormal |
| 9–13 | Invalid, divide by zero, FP overflow, underflow, inexact |
| 14–15 | Carry/borrow, signed overflow |

U accrues bits 9–13. FP divide by zero is reserved in this map for
a future FP divide opcode. C clears, moves, and stack operations
act on C independently of U accrual.

## Example and handoff checks

[`mixed_call.zlx`](programs/mixed_call.zlx) is a 48-byte image. R
calls a routine that saves `c1`, compares signed low bytes in W,
selects the lesser value, restores `c1`, and returns through R.
The final state is `a0=0x80`, `a1=4`, `sp=0x400`, `rp=0x20`.
Here are selected instructions from its trace:

| Byte PC | Parcels in fetch order | Source |
|---|---|---|
| `0x10` | `0D40 0005` | `bcall21 #choose` |
| `0x1A` | `4D82` | `cpush c1` |
| `0x20` | `4B42 0804 1000` | `cmpw.s w1:8lo, w2:8lo, c1` |
| `0x26` | `4C42 40C5` | `selw w3, w1, w2, c1, lt` |
| `0x2C` | `4DC2` | `cpop c1` |
| `0x2E` | `05B0` | `jret a0` |

The [program suite](README.md#mixed-rwc-programs) checks R↔W↔C
transfers, unaligned memory, branches in both directions, mixed
rounding, C stack sharing with R, and C/U independence. The C
handoff can compare both these byte vectors and the final machine
state. Further candidates include FP divide, compare, classify,
conversions and FMA, full-W fill from two R sources, high-half
extraction, expanded load formats, and W128.
