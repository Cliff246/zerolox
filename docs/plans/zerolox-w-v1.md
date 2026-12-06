# Zerolox W v1 plan

This is the reference for the Python bench's `zlx3-w-exp-v1` encodings
and its provisional `zerolox-wide-source-v1` assembler syntax. The
source spellings shown here are for the bench. The
[C assembler syntax parser](../../src/zerolox/commons/syntax/SYTX_syntax.c)
is the reference for currently implemented Zerolox source syntax and
form selection. The structured JSON
format is `zerolox-wide-experiment-object-v1`. R instructions in these
images use the [`zerolox1-emu-v6` encoding](../../docs/wire-forms.md).
The C emulator remains the reference for the confirmed R ISA. The
[R instruction inventory](../../docs/instructions.md) and
[R wire forms](../../docs/wire-forms.md) cover the base instructions
that can share an image with these experimental W, C, and U instructions.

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

The original [Python assembler](../../experiments/tobe/assembler/README.md) selects its own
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

## Parcel formats

All parcels are 16 bits and little-endian in the image. P1 is the
first parcel. A major's P1 is `[opcode10][F5][0]`. The experimental
major classes are `0x09` and `0x0A`. The class and subclass together
select the operation and parcel count. These values are local to v1.

Fields in the tables run from bit 15 on the left to bit 0 on the right.
A numeric suffix gives the field width. A subscript range such as
`mode[5:1]` is inclusive. `0` and `00` are required zero bits.
The major header `[opcode10]` is `[class5][subclass5]`.

| Instructions | P1 | P2 | P3 |
|---|---|---|---|
| FP arithmetic | `[opcode10][left W5][0]` | `[mode[5:1]][dest W5][right W5][mode[0]]` | |
| FP conversions | `[opcode10][source5][0]` | `[mode[5:1]][dest5][00000][mode[0]]` | |
| `fcmp` | `[opcode10][left W5][0]` | `[option4][dest C3][right W5][right format2][left format2]` | |
| `fcmpm` | `[opcode10][left W5][0]` | `[0000][dest C3][right W5][right format2][left format2]` | `[C mask16]` |
| Sized integers | `[opcode10][left W5][0]` | `[00][dest C3][dest W5][right W5][mode[16]]` | `[mode[15:0]]` |
| `bc` | `[opcode10][00][C3][0]` | `[bit index4][invert1][displacement11]` | |
| `bcm` | `[opcode10][C3][invert1][0][0]` | `[C mask16]` | `[displacement16]` |
| `selw` | `[opcode10][true W5][0]` | `[mode[5:1]][dest W5][false W5][mode[0]]` | |
| `ldw`, `stw` | `[opcode10][base R5][0]` | `[offset[8:4]][width2][offset[3:1]][W register5][offset[0]]` | |
| `cclr`, `cpush`, `cpop` | `[opcode10][00][C3][0]` | | |
| `cmov` | `[opcode10][source5][0]` | `[00000000][direction2][dest5][0]` | |
| `rdexc` | `[opcode10][dest R5][0]` | | |
| `movew`, `movez`, `movein` | `[opcode5][dest5][source5][1]` | | |

## Instruction inventory

Parcels | Instruction | Opcode | Options and behavior

majors:

    2 | fadd                 | 0x120 | Full mixed. Left, right and result formats are independent. Nearest-even.
    2 | fadd                 | 0x121 | Uniform FP32. C destination and rounding.
    2 | fadd                 | 0x122 | Uniform FP64. C destination and rounding.
    2 | fsub                 | 0x123 | Full mixed. Left, right and result formats are independent. Nearest-even.
    2 | fsub                 | 0x124 | Uniform FP32. C destination and rounding.
    2 | fsub                 | 0x125 | Uniform FP64. C destination and rounding.
    2 | fmul                 | 0x126 | Full mixed. Left, right and result formats are independent. Nearest-even.
    2 | fmul                 | 0x127 | Uniform FP32. C destination and rounding.
    2 | fmul                 | 0x128 | Uniform FP64. C destination and rounding.
    3 | addw                 | 0x129 | Add. Three chunk descriptors, signedness, optional saturation and C destination.
    3 | subw                 | 0x12A | Subtract. Three chunk descriptors, signedness, optional saturation and C destination.
    3 | negw                 | 0x12B | Negate. Source and destination chunks, signedness, optional saturation and C destination.
    3 | absw                 | 0x12C | Absolute value. Source and destination chunks, signedness, optional saturation and C destination.
    3 | cmpw                 | 0x12D | Compare. Two source chunks, signedness and C destination.
    3 | adcw                 | 0x12E | Add with carry. Options as addw, plus a C source for carry-in.
    3 | sbbw                 | 0x12F | Subtract with borrow. Options as subw, plus a C source for borrow-in.
    2 | bc, bc.not           | 0x130 | Test one of 16 C bits. Optional inversion. Signed 11-bit parcel displacement.
    2 | selw                 | 0x131 | Select a complete W value from two W sources. C source and 3-bit test.
    2 | ldw                  | 0x132 | Raw load, zero-extended. R base, signed 9-bit byte offset, 8/16/32/64-bit width.
    2 | stw                  | 0x133 | Store low W bits. R base, signed 9-bit byte offset, 8/16/32/64-bit width.
    3 | bcm, bcm.not         | 0x134 | Test any bit selected by a 16-bit C mask. Optional inversion. Signed 16-bit parcel displacement.
    1 | cclr                 | 0x135 | Clear one C register.
    1 | cpush                | 0x136 | Push one C register into a two-byte stack slot.
    1 | cpop                 | 0x137 | Pop one C register from a two-byte stack slot.
    2 | cmov                 | 0x138 | Direction 0 C to C, 1 C to R with zero extension, 2 low 16 bits of R to C. Direction 3 reserved.
    1 | rdexc                | 0x139 | Read sticky U floating-point exceptions into R.
    2 | fadd.mix             | 0x13A | Compact mixed add. Independent FP32/FP64 formats for both sources and destination, plus rounding.
    2 | fsub.mix             | 0x13B | Compact mixed subtract. Independent FP32/FP64 formats for both sources and destination, plus rounding.
    2 | fmul.mix             | 0x13C | Compact mixed multiply. Independent FP32/FP64 formats for both sources and destination, plus rounding.
    2 | itof                 | 0x13D | Signed or unsigned R32 to FP32/FP64 in W. Rounding defaults to nearest-even.
    2 | ftoi                 | 0x13E | FP32/FP64 in W to signed or unsigned R32. Rounding defaults to toward zero. Invalid inputs clamp, with NaN returning the integer maximum.
    2 | fcvt                 | 0x13F | W float to W float. Independent FP32/FP64 source and destination, in-place form and rounding. Format suffixes name destination then source.
    2 | fcmp                 | 0x140 | Two independent FP format fields and a C destination. A 4-bit option retains selected relation bits.
    3 | fcmpm                | 0x141 | Two independent FP format fields and a C destination. P3 masks the full 16-bit C result.

minors:

    1 | movew                | 0x16 | Copy all 64 bits from W to W.
    1 | movez                | 0x17 | Copy the low 32 bits from W to R.
    1 | movein               | 0x18 | Zero-extend R32 into W.

## Opcode assignments and behavior

The bench assigns 34 major opcodes (`0x120–0x141`) and three minor
opcodes (`0x16–0x18`). The tables below give the mnemonic and meaning
of each assignment.

### Floating point

| Operation | Mixed with full format selectors | Uniform FP32 + C | Uniform FP64 + C | Compact mixed W64 |
|---|---:|---:|---:|---:|
| `fadd` | `0x120` | `0x121` | `0x122` | `0x13A` |
| `fsub` | `0x123` | `0x124` | `0x125` | `0x13B` |
| `fmul` | `0x126` | `0x127` | `0x128` | `0x13C` |

All forms take two parcels. P1.F is the left W source. P2 is
`[mode[5:1]][W destination5][right W source5][mode[0]]`.
The full-selector form holds two-bit selectors at [1:0] for left,
[3:2] for right and [5:4] for destination.

| Selector | Format | First planned generation |
|---|---|---|
| `00` | IEEE binary32 | 1989 W64 |
| `01` | IEEE binary64 | 1989 W64 |
| `10` | IEEE binary16 | W128, reserved in W64 |
| `11` | IEEE binary128 | W128, reserved in W64 |

The 1989 W64 forms support binary32 and binary64. A reserved selector
in any operand position faults in v1. The later W128 generation adds
binary16 and binary128 together using the reserved selectors and its own
uniform FP opcodes for those formats.

The compact mixed form uses mode bits 0, 1, and 2 for left, right,
and destination precision respectively (0 is FP32, 1 is FP64).
Uniform FP uses mode [2:0] to select C. Both forms use mode [4:3]
for rounding, and mode bit 5 must be zero. The rounding codes are
`0 rne` (nearest-even), `1 rtz` (toward zero), `2 rdn` (toward
−∞), and `3 rup` (toward +∞).

The assembler selects compact mixed for `.mix` and uniform for
arithmetic with an explicit C operand. An unsuffixed or uniform-precision
instruction with neither C nor a rounding suffix uses the original mixed
opcode, which always rounds to nearest-even. The default precision is
FP32. The mixed forms accrue exceptions in U.

```asm
fmul.f64 w3, w1, w2, c1
fadd.mix.rup w4:f32, w3:f64, w5:f32
```

Mixed arithmetic evaluates the two operands in their declared formats
and rounds the result once to the destination format. Tininess is
detected after rounding.
An exact subnormal is classified as subnormal without underflow.
Inexact tiny results set underflow and inexact. Overflow sets overflow
and inexact. The bench canonicalizes NaNs. Signaling NaNs, zero times
infinity, and invalid infinity addition or subtraction set invalid.
Quiet NaNs propagate as a canonical quiet NaN. A negative zero retains
its sign bit and classifies as equal to zero. Exact cancellation produces
negative zero under `rdn`. Overflow returns infinity or the largest
finite magnitude according to the rounding direction and sign.

### Numeric conversions

| Major | Source and destination | Default rounding |
|---|---|---|
| `0x13D` | `itof.f32.s wD, rS`, convert signed or unsigned R32 to W float | `rne` |
| `0x13E` | `ftoi.f64.u rD, wS`, convert W float to signed or unsigned R32 | `rtz` |
| `0x13F` | `fcvt.f32.f64 wD, wS`, convert W float precision, destination format first | `rne` |

All three take two parcels and accept an explicit rounding suffix.
For `fcvt`, omitting the source register converts the destination in
place, for example `fcvt.f64.f32 w1`. P1.F is the source register and
P2 has the destination and mode in the same slots as arithmetic.
P2's right-source slot is zero. Mode bit 0 selects FP32/FP64 (the
source format for `fcvt`). Mode bit 1 selects unsigned/signed for
`itof` and `ftoi`, or FP32/FP64 destination for `fcvt`.
Mode [3:2] selects rounding and [5:4] must be zero.

Conversions accrue exceptions in U. `ftoi` rounds before checking
the integer range. An out-of-range result is clamped and reports
invalid, and NaN returns the destination integer maximum with invalid.
An in-range conversion reports inexact if it discards a nonzero
fraction. Float results clear unused upper W bits.

### Floating-point compares

| Major | Parcels | Assembly |
|---|---:|---|
| `0x140` | 2 | `fcmp w1:f32, w2:f64, c3, 0x7` |
| `0x141` | 3 | `fcmpm w1:f32, w2:f64, c3, 0x1008` |

P1.F is the left W source. P2 is
`[option4][C destination3][right W source5][right format2][left format2]`.
The format codes are 0 for FP32 and 1 for FP64. Codes 2 and 3 are reserved
for FP16 and FP128 and fault in W64. Assembly defaults unspecified operand
formats to FP32, or to the instruction's `.f32` or `.f64` suffix.

Compare produces one of less, equal, greater, or unordered, plus the
combined NaN, infinity, zero, negative, and subnormal classifications of
the operands. Signed zeros compare equal. A NaN makes the comparison
unordered. A signaling NaN also raises invalid.

For `fcmp`, option bits 0–3 retain the corresponding relation bits
(less, equal, greater, unordered). The default is `0xF`.
Classification and exception bits pass through. For `fcmpm`, option4
must be zero and P3 supplies a 16-bit mask over the whole C result.
Both forms replace the selected C register. U accrues invalid from a
signaling NaN independently of either mask or a `c0` destination.

### Sized integers

| Major | Operation | Before writing the destination |
|---|---|---|
| `0x129` | `addw` | Left + right |
| `0x12A` | `subw` | Left − right |
| `0x12B` | `negw` | −left |
| `0x12C` | `absw` | Absolute value of left |
| `0x12D` | `cmpw` | Compare left and right, write the relation to C |
| `0x12E` | `adcw` | Left + right + carry-in |
| `0x12F` | `sbbw` | Left − right − borrow-in |

P1.F is the left W source. P2 is
`[00][C destination3][W destination5][right W source5][mode[16]]`.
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

Arithmetic computes carry/borrow and signed overflow independently
before wrapping or saturation. For carry/borrow, read each source
chunk as unsigned and check the exact result against the unsigned
destination range. For signed overflow, interpret each source at its
own width as signed and check against the signed destination range.
Both calculations use the same carry or borrow input. The signed mode
selects the arithmetic interpretation used for the written result and
its relation to zero. An 8-bit `0x80 + 0x80` wraps to zero with both
carry and signed overflow set.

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

Common source forms are `bc c1, 12, #target`, `bcm c1, 0x1008, #target`,
`selw w5, w1, w2, c1, lt`, `ldw.32 w0, [a0, 4]`,
`stw.32 w0, [a0, 4]`, `cmov a0, c1`, and `rdexc a1`.
Branch displacements are signed and relative to P1. The target clamps
to the active PC range, with zero as the minimum and the highest
parcel-aligned address as the maximum.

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

#### Wide transfer names

The C ISA names these reserved minors `mvw` (move wide), `wmv`
(wide move), and `wmvw` (wide move wide). The bench currently gives
the transfers the source spellings and slot assignments below.
Use this table when comparing bench bytes with the C enum.

| Minor | C ISA reservation | Bench assembly | Bench transfer |
|---|---|---|
| `0x16` | `mvw` | `movew wD, wS` | Copy all 64 W bits |
| `0x17` | `wmv` | `movez rD, wS` | Copy low 32 W bits to R |
| `0x18` | `wmvw` | `movein wD, rS` | Zero-extend R into W |

A transfer minor is `[opcode5][destination5][source5][1]`. R
writes to the zero register are discarded.

## C bit assignments

| Slot | Bit | Mask | Meaning |
|---|---:|---:|---|
| 0 · Compare | 0 | `0x0001` | Less |
| | 1 | `0x0002` | Equal |
| | 2 | `0x0004` | Greater |
| | 3 | `0x0008` | Unordered |
| 1 · Integer status | 4 | `0x0010` | Zero |
| | 5 | `0x0020` | Negative |
| | 6 | `0x0040` | Carry/borrow |
| | 7 | `0x0080` | Signed overflow |
| 2 · FP result and precision | 8 | `0x0100` | NaN |
| | 9 | `0x0200` | Infinity |
| | 10 | `0x0400` | Subnormal |
| | 11 | `0x0800` | Inexact |
| 3 · FP exceptions | 12 | `0x1000` | Invalid operation |
| | 13 | `0x2000` | FP divide by zero |
| | 14 | `0x4000` | FP overflow |
| | 15 | `0x8000` | FP underflow |

FP operations can also produce zero and negative in slot 1. The four
slots let a future V instruction capture the same four-bit field from
each lane using a two-bit selector.

U accrues bits 11–15 at the same positions returned by `rdexc`.
FP divide by zero is reserved in this map for
a future FP divide opcode. C clears, moves, and stack operations
act on C independently of U accrual.

Earlier W bench images used a different order. Update raw flags,
condition bit indices, and masks before reassembling those programs.

## Example and handoff checks

[`mixed_call.zlx`](../../experiments/tobe/wide/programs/mixed_call.zlx) is a 48-byte image. R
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

The [program suite](../../experiments/tobe/wide/README.md#mixed-rwc-programs) checks R↔W↔C
transfers, unaligned memory, branches in both directions, mixed
rounding, C stack sharing with R, and C/U independence. The C
handoff can compare both these byte vectors and the final machine
state. Further candidates include FP divide, standalone classify,
and FMA, full-W fill from two R sources, high-half
extraction, expanded load formats, and W128.

## W integer arithmetic design priority

The experimental FP arithmetic forms are already relatively mature. The current design priority is W integer arithmetic.

Proposed two-parcel compact integer arithmetic uses three W register IDs, a shared two-bit width selector (8, 16, 32, or 64 bits, matching the V lane-width selector), one shared signedness bit, and a three-bit C destination. Both inputs and the destination use the selected width. Sized writes preserve the other destination bits. C0 discards the condition report. This uses all six option bits. Compact saturation encoding remains open.

For the extended forms, the working descriptor sizes are three bits for integer width alone and four bits for independently specified integer width and signedness. Integer reporting, predication, branching on the result, and result correction remain design work. These notes describe proposals beyond the existing bench encoding.

## Proposed C v2: condition and predicate layers (design plan)

This is an experimental direction, not the implemented v1 mapping above.
Retain the eight 16-bit C registers and the four groups of four bits:

| Group | Bits | Proposed meaning |
|---|---|---|
| 0 | 0–3 | P0, P1, P2, P3: independent true/false predicates |
| 1 | 4–7 | LT, EQ, GT, UNORDERED |
| 2 | 8–11 | ZERO, NEGATIVE, CARRY/BORROW, SIGNED_OVERFLOW |
| 3 | 12–15 | NAN, INF, SUBNORMAL, INEXACT |

Move dedicated FP exception reporting to U (invalid, divide-by-zero,
overflow, underflow); retain INEXACT in C as well as its accrued
representation in U. Preserve the existing v1 behavior until a new
profile is implemented; raw masks, consumers, and U's encoding need
explicit migration rather than silent reinterpretation.

### Two compare families

* Condition compares produce descriptive facts (LT/EQ/GT/UNORDERED).
* Predicate compares evaluate selected relationships and produce Boolean
  answers directly in P0–P3. Intermediate answers can be retained alongside
  the final answer: e.g. P1=(a<b), P2=(b<c), P3=(c<d),
  P0=P1&&P2&&P3. P0 is always the primary result; P1–P3 hold
  supplementary answers where defined, and unused predicate bits clear. Other forms can expose below/above/inside/outside
  for range checks. Exact output assignments are form-specific and TBD.
* C-to-C operations test selected facts in one or more C sources, combine
  the resulting Booleans, and produce predicates in a C destination.
* Mixed numeric/C operations combine a new comparison of two numerical
  sources with a selected fact from an existing C register.
* Unrelated condition groups should remain intact for targeted predicate
  writes; define write/clear behavior explicitly for each producing form.
  C0 remains the discard/zero register in the experimental profile.

No separate predicate register bank is required for this proposal.

### Consumption and pattern matching

A four-bit individual selector addresses any of 16 bits. A six-bit group
selector (group2 + mask4) reduces a selected group to a Boolean:
`hit = (group & mask) != 0`. This is logical any-hit, not a bitwise
combination of the original condition registers. Its inverse is none-hit.

Also explore masked exact-pattern matching for predicates:
`(predicates & care_mask) == (expected & care_mask)`.
For example care=0xF, expected=0x1 requires P0 true and P1–P3 false;
care=0x1, expected=0x1 ignores P1–P3. All-hit is the special case
expected=care. Any-hit and exact-pattern matching are distinct tests.
A general exact match needs eight immediate bits (care4 + expected4)
before any group/register selection; investigate compact common cases
and separate/extended forms instead of assuming it fits every consumer.
Hardware or a condition-producing instruction may precombine predicates
for simpler subsequent guards, branches and selects.

### Candidate three-parcel arithmetic/compare forms

* Three numerical sources and one C destination: compare a against b
  and c (or adjacent pairs), combine the results. Range checks, min/max
  determination, equality, clamp and median are benchmark candidates.
* Four numerical sources and one C destination: two independent pairwise
  comparisons with a combined predicate. A 48-bit candidate uses
  header11 + W sources20 + C destination3 + uniform width3 + sign1
  + comparison masks3+3 + Boolean truth table4 = 48 bits.
  This covers two comparisons and their combination, not three arbitrary
  comparisons. Three comparisons plus a final reduction can use dedicated
  operation encodings or constrained relations; arbitrary selectors and
  an arbitrary three-input truth table do not fit this same budget.
* Two numerical sources, one C input and one C destination: candidate
  header11 + W sources10 + C IDs6 + independent width/sign8 + relation
  mask3 + C selector6 + Boolean truth table4 = 48 bits.
* C-only three-source Boolean combination: evaluate individual facts first,
  then combine hits; explore a truth-table immediate and group-mask
  variants. Numerical min/max/clamp/median selection is a related but
  distinct result-producing family (four W IDs including destination).

The design goal is real density and useful throughput, not merely fewer
architectural instructions. Six-byte fused comparisons target replacing
two compact comparisons and a logical combine (12 bytes if each is four
bytes). Benchmark actual encodings against existing Zerolox R/W and
other ISAs, including compressed competitors, and count register pressure,
dependency chains, read ports, comparator resources, latency and
throughput. Check ties, signedness, mixed widths, overflow, NaNs, preserved
bits, C aliasing and U accrual. Earlier standalone semantic experiments
passed, but new encodings and emulator integration are not yet validated.
W is scalar; evaluate V separately with its two-bit element-size selector
and lane-specific predicate mapping. Retain or discard these proposals
according to measured benefit.

## Provisional W bit-manipulation inventory (review queue)

This is a design inventory, not a new encoder or implemented instruction
set. Reserve no minor opcodes here. The following are **candidate**
10-bit major opcode labels in a possible W class 0x0B (0x160–0x17F);
they do not overlap the W v1 bench's 0x120–0x141, but the global opcode
map and fetch lengths must be checked before assigning them. The numbers
are review identifiers and may move or collapse into shared forms.

W is one scalar bit string; none of these instructions imply independently
processed lanes. V should be designed separately using its 2-bit lane
size selector, reusing semantics where useful.

### Candidate opcode intents

| Candidate | Mnemonic | Intent | Initial parcels |
|---|---|---|---:|
| 0x160 | andw | A AND B | 2 |
| 0x161 | orw | A OR B | 2 |
| 0x162 | xorw | A XOR B | 2 |
| 0x163 | notw | Complement A | 2 |
| 0x164 | andnw | A AND NOT B | 2 |
| 0x165 | ornw | A OR NOT B | 2 |
| 0x166 | xnorw | NOT (A XOR B) | 2 |
| 0x167 | shlw | Logical left shift | 2 |
| 0x168 | shrw | Logical right shift | 2 |
| 0x169 | sarw | Arithmetic right shift, sign at selected width | 2 |
| 0x16A | rolw | Rotate left within selected width | 2 |
| 0x16B | rorw | Rotate right within selected width | 2 |
| 0x16C | clzw | Count leading zero bits | 2 |
| 0x16D | ctzw | Count trailing zero bits | 2 |
| 0x16E | popcntw | Count set bits | 2 |
| 0x16F | clsw | Count redundant leading sign bits | 2 |
| 0x170 | revbitw | Reverse bit positions | 2 |
| 0x171 | revbytew | Reverse byte order | 2 |
| 0x172 | bsetw | Set indexed bit | 2 |
| 0x173 | bclrw | Clear indexed bit | 2 |
| 0x174 | btogw | Toggle indexed bit | 2 |
| 0x175 | bgetw | Extract indexed bit as 0/1 | 2 |
| 0x176 | btstw | Test indexed bit into C.P0, no W result | 2 |
| 0x177 | masktstw | Test selected bits (any/all/none) into C.P0 | 2 |
| 0x178 | bfextw | Extract contiguous bit field, zero/sign extension option | 3 |
| 0x179 | bfinsw | Insert contiguous field into base value | 3 |
| 0x17A | fshw | Funnel shift across two sources, with direction option | 3 |
| 0x17B | log3w | Optional arbitrary three-input bitwise Boolean LUT | 3 |
| 0x17C | clmullow | Carryless/polynomial product low half | 2 |
| 0x17D | clmulhiw | Carryless/polynomial product high half | 2 |
| 0x17E | bdepositw | Scatter low source bits into mask-selected positions | 2 |
| 0x17F | bcompressw | Gather mask-selected bits into consecutive low positions | 2 |

Prioritize logical, shifts/rotates, counts, reversal, bit indexing, bit
tests and contiguous fields. Funnel shifts and polynomial multiplication
matter for W's multi-precision/cryptography role. Ternary logic, deposit
and compress are lower-priority experiments; assess benefit and hardware
cost before retaining. The first two register-count forms may share
families with operand complementation/direction options if they fit.
No need to automatically allocate independent opcodes for every C++
library function.

### C++ <bit> coverage and derived forms

C++20/23 reference: https://en.cppreference.com/w/cpp/header/bit .
RISC-V bit manipulation reference:
https://docs.riscv.org/reference/isa/unpriv/b-st-ext.html .

* rotl/rotr, countl_zero/countr_zero, popcount and byteswap map directly.
* countl_one/countr_one can complement the input then count; consider
  a unary complement-input option rather than separate opcodes.
* has_single_bit can be popcount==1, or a specialized predicate test;
  bit_width = width - clz (including zero); bit_floor/bit_ceil may be
  derived from bit_width and shifts. Test before adding dedicated forms.
  bit_ceil cannot represent the next power of two for all inputs; if
  implemented as a hardware convenience, specify its overflow behavior.
* bit_cast is a raw reinterpretation/transfer of equal-sized bits, not
  numerical conversion; endian is a property, not an arithmetic opcode.
* Sign extension, zero extension and narrowing belong with the existing
  sized transfer/conversion machinery; scaled/rounded/saturating shift
  forms overlap fixed point and arithmetic and should not be duplicated
  gratuitously.

### Candidate parcel budgets (not final wire placement)

Header is 11 bits; each W ID is 5; C ID is 3. Plain bit strings need
no signedness selector. Arithmetic right shift/CLS define their sign
by operation. Compact bit operations can therefore use the full 3-bit
W width selector (8,16,24,32,48,64,96,128), unlike compact arithmetic
which also needs signedness. Smaller W implementations reject widths
larger than their physical register.

| Form | Budget (bits) | Total |
|---|---|---:|
| binary W result, uniform width and optional C report | 11+15+3+3 | 32 |
| unary W result, width, C report | 11+10+3+3 | 27 of 32 |
| bit/mask test, two W sources, width, C destination | 11+10+3+3 | 27 of 32 |
| immediate extract, W source/destination, width, C, start7, length8, signed-extension1 | 11+10+3+3+7+8+1 | 43 of 48 |
| immediate insert, base/source/destination, width, C, start7, length8 | 11+15+3+3+7+8 | 47 of 48 |
| funnel with two data sources, count register and destination, width, C, direction | 11+20+3+3+1 | 38 of 48 |
| bitwise LUT3, three sources/destination, width, C, LUT8 | 11+20+3+3+8 | 45 of 48 |

Unary spare bits can cover input complement, result destination
descriptor or related options after review. Test forms have space for
any/all/none and inversion. Extended binary forms can have three
independent unsigned width descriptors (9 bits), optional skip-on-match
C source/group/mask (3+6), or C reporting. For example header11+W IDs15
+widths9+guard9+C destination3 =47 bits, leaving one spare. Determine
whether all three width descriptors are worthwhile; uniform sizing
should be the common compact case. Immediate and register-count shift
forms need a length-discriminating opcode or subform, not an ambiguous
choice inside the current 32-bit full-width binary format; explore
narrow-size immediate compact forms and full-width extended forms.

### Semantics to settle per opcode

* Sized inputs are low bits; output merges into low destination width
  preserving unrelated upper bits, unless a form explicitly fills or
  extends the complete destination. Define independent-width zero fill
  for logical ops if supported.
* Proposed total bit-string operations: logical shifts by count >= width
  yield zero, arithmetic right shifts yield the sign fill, rotates reduce
  count modulo selected width (not a power-of-two mask for 24/48/96).
  Counts are unsigned, with no implicit truncation to log2(width).
  Indexed bit operations outside width can return zero (get/test) or
  leave the value unchanged (set/clear/toggle). Field extraction/insertion
  clips to the selected width; define zero-length as zero/no change.
  These are proposals to avoid data-dependent faults, not finalized
  semantics. Reserved/malformed encodings can still fault.
* CLZ/CTZ of zero return selected width; CLS excludes the sign bit;
  byte reversal operates on the selected byte count. Count results are
  numerical scalars. Funnel boundary behavior and independent source
  widths need review. BCOMPRESS/BDEPOSIT are scalar bit movement, not V
  lane compression. Carryless multiplication uses XOR instead of carry
  propagation and can share product-selection ideas with MUL, but its
  arithmetic is polynomial, not integer multiplication.
* Ordinary bitwise operations do not raise numeric overflow or FP
  exceptions. C output is mainly useful for reporting facts for subsequent
  branches or conditions. Candidate baseline report is ZERO and NEGATIVE
  (selected result MSB, where meaningful), optionally relation-to-zero.
  No claim of carry/overflow for AND/OR/XOR/rotate; define shift-out
  carry only if an explicit extended multiword form needs it. Decide
  whether a report clears unused condition bits rather than retaining
  stale flags. C0 discards a report. Predicate tests produce P0 directly
  and zero unused P1–P3, preserving the other condition groups.
* Consider dedicated mask tests without materializing a wide bitwise
  result: P0 = any(A & M), all = ((A & M) == M), none = !any(A & M).
  Define zero-mask behavior (any=false, all=true, none=true).
* Guarded forms use skip-on-match, so C0 always executes. A skipped
  instruction must preserve the destination and not produce a report.
  Do not require compound arithmetic-style condition reporting on every
  bit-manipulation instruction.

Review one family at a time: operand count; compact width/condition
budget; extended guard or immediate; total edge semantics; test vectors;
density against R and other ISAs; implementation resources; W vs V
overlap. Nothing in this section is implemented yet.
