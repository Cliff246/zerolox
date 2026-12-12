# Provisional ZLX-3 W/C v2 implementation inventory

This is an experimental functional profile, not a permanent ISA allocation.
Select `zlx3-v2`
explicitly for flat binary images. Source uses `zlx3_w_exp_v2.py`; its
object version is distinct from v1. W is scalar, 32 x 64 bits; C is 8 x
16 bits (C0 reads zero and discards writes).

## Condition layout and behavior

C is a raw, untagged 16-bit operation-specific record. The producing
instruction defines the layout; consumers select physical bits without a
hardware context tag. C0 remains a zero/sink.

| Bit | Predicate / integer | Floating point | Fixed point (signed Q) |
|---:|---|---|---|
| 0 | P0 / POST decision | P0 / POST decision | P0 / POST decision |
| 1 | P1 | P1 | P1 |
| 2 | P2 | P2 | P2 |
| 3 | P3 | P3 | P3 |
| 4 | LT | LT | LT |
| 5 | EQ | EQ | EQ |
| 6 | GT | GT | GT |
| 7 | Unordered / no result | Unordered | No result (divide by zero) |
| 8 | Zero | Invalid operation | Zero |
| 9 | Negative | Divide by zero | Negative |
| 10 | Carry / borrow | Overflow | Carry / borrow (integer ADD/SUB/NEG/ABS; zero for QMUL/QDIV) |
| 11 | Signed overflow | Underflow | Signed range overflow (saturation if enabled) |
| 12 | Reserved | NaN | Reserved |
| 13 | Reserved | Infinity | Reserved |
| 14 | Reserved | Subnormal | Reserved |
| 15 | Reserved | Inexact | Inexact (discarded fractional bits) |

P0–P3 always designate predicates; no descriptive flag aliases these bits.
Predicate-producing comparisons and Boolean operations replace bits 0–3
and preserve bits 4–15. In-place Boolean operations (e.g. pbool3 with
source and destination C1) may derive predicates from that register's
descriptive flags and preserve those flags. Different source C registers
may have different numeric contexts; operand selectors address raw bits.
Descriptive producers replace all C bits (clearing P0–P3 unless explicitly
produced); software allocates another C if the old
record is live. FP POST uses P0 for the correction decision, with
operation-local exceptions from calculation and comparison. Predicate-only
FP comparisons retain their original predicate layout and accrue FP
exceptions in U. U remains sticky; C records only the current operation.
The FP layout omits independent ZERO and NEGATIVE classification bits to
fit the five exceptions and three classifications. For arithmetic results,
EQ and LT indicate zero and negative nonzero, respectively; signed zero
and operand-wise zero/sign classification require inspecting the W values.
Mixed FP operations without a C destination continue to report via U.
Masked `fcmpm` applies its raw mask to the FP layout.
`selw` selector 7 again selects FP overflow (bit 10).
`fcmpw` is an assembler alias of `fcmp` (mixed or uniform FP32/FP64);
`qcmpw a,b,c,type` compares a uniform signed Q type; `cmpw` remains integer.
Raw C masks must be interpreted according to their producing operation;
old binaries assuming the prior FP layout need migration.

## Allocation

34 retained major forms + 122 added major forms = 156; plus 3 retained
transfer minors = 159 W/C/U encoded instruction forms. The inherited 91 R
forms bring the [combined ZLX-3 inventory](zerolox-zlx3-inventory.md) to 250. Fourteen additional W128
FP majors are reserved, not counted as active. New allocations are
provisional and local to the experiment. Added forms have 53 two-parcel,
51 three-parcel and 18 four-parcel encodings. The existing R decode/ISA is not changed.

New headers are opcode10 / F5 / major-tag0. Payload starts in P1.F,
then proceeds through P2 and P3 F/S/T/X (bits 1–15, then bit 0), low
field bits first. Spare payload bits must be zero. The raw encoder and
assembler use the following exact order; field numbers are bit counts.
For source assembly, W, C and R base IDs use register tokens; all other fields
use integer expressions. Branch displacements are bytes in source,
signed parcel counts in the wire encoding. Memory displacements instead use signed bytes.

### Existing major forms

| Opcode | Operation | Parcels |
|---|---|---:|
| 0x120 | fadd | 2 |
| 0x121 | fadd | 2 |
| 0x122 | fadd | 2 |
| 0x123 | fsub | 2 |
| 0x124 | fsub | 2 |
| 0x125 | fsub | 2 |
| 0x126 | fmul | 2 |
| 0x127 | fmul | 2 |
| 0x128 | fmul | 2 |
| 0x129 | addw | 3 |
| 0x12a | subw | 3 |
| 0x12b | negw | 3 |
| 0x12c | absw | 3 |
| 0x12d | cmpw | 3 |
| 0x12e | adcw | 3 |
| 0x12f | sbbw | 3 |
| 0x130 | bc | 2 |
| 0x131 | selw | 2 |
| 0x132 | ldw | 2 |
| 0x133 | stw | 2 |
| 0x134 | bcm | 3 |
| 0x135 | cclr | 1 |
| 0x136 | cpush | 1 |
| 0x137 | cpop | 1 |
| 0x138 | cmov | 2 |
| 0x139 | rdexc | 1 |
| 0x13a | fadd | 2 |
| 0x13b | fsub | 2 |
| 0x13c | fmul | 2 |
| 0x13d | itof | 2 |
| 0x13e | ftoi | 2 |
| 0x13f | fcvt | 2 |
| 0x140 | fcmp | 2 |
| 0x141 | fcmpm | 3 |

### Existing transfer minors

| Minor | Operation | Parcels |
|---|---|---:|
| 0x16 | mvw (movew) | 1 |
| 0x17 | wmv (movez) | 1 |
| 0x18 | wmvw (movein) | 1 |

### New major forms

| Opcode | Operation | Parcels | Fields (source order) | Spare bits |
|---|---|---:|---|---:|
| 0x142 | addwu | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |
| 0x143 | subwu | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |
| 0x144 | negwu | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |
| 0x145 | abswu | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |
| 0x146 | cmpwu | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |
| 0x147 | pcmpw | 2 | a:5, b:5, c:3, width:2, signed:1, rel:3 | 2 |
| 0x148 | pcmpf | 2 | a:5, b:5, c:3, af:1, bf:1, rel:4 | 2 |
| 0x149 | pcmpwx | 3 | a:5, b:5, c:3, ad:4, bd:4, rel:3 | 13 |
| 0x14a | pcmp3w | 3 | a:5, b:5, e:5, c:3, width:3, signed:1, r1:3, r2:3, truth:4, adjacent:1 | 4 |
| 0x14b | pcmp3f | 3 | a:5, b:5, e:5, c:3, af:1, bf:1, ef:1, r1:4, r2:4, truth:4, adjacent:1 | 3 |
| 0x14c | pcmp4w | 3 | a:5, b:5, e:5, f:5, c:3, width:3, signed:1, r1:3, r2:3, truth:4 | 0 |
| 0x14d | pcmp4f | 3 | a:5, b:5, e:5, f:5, c:3, fmt:1, r1:4, r2:4, truth:4 | 1 |
| 0x14e | pcmpcw | 3 | a:5, b:5, cs:3, c:3, ad:4, bd:4, rel:3, sel:6, truth:4 | 0 |
| 0x14f | pcmpcf | 3 | a:5, b:5, cs:3, c:3, af:1, bf:1, rel:4, sel:6, truth:4 | 5 |
| 0x150 | pbool3 | 3 | a:3, ai:4, b:3, bi:4, e:3, ei:4, c:3, truth:8 | 5 |
| 0x151 | pbool2m | 3 | a:3, ai:6, b:3, bi:6, c:3, truth:4 | 12 |
| 0x152 | selp | 2 | a:5, b:5, d:5, c:3, bit:2, invert:1 | 0 |
| 0x153 | selm | 3 | a:5, b:5, d:5, c:3, sel:6, invert:1 | 12 |
| 0x154 | selpat | 3 | a:5, b:5, d:5, c:3, care:4, expected:4, invert:1 | 10 |
| 0x155 | bcmg | 3 | c:3, sel:6, invert:1, disp:16 | 11 |
| 0x156 | bcpat | 3 | c:3, care:4, expected:4, invert:1, disp:16 | 9 |
| 0x157 | pchainw | 3 | a:5, b:5, e:5, f:5, c:3, width:3, signed:1, rel:3 | 7 |
| 0x158 | pchainf | 3 | a:5, b:5, e:5, f:5, c:3, fmt:1, rel:4 | 9 |
| 0x159 | bitguardw | 3 | a:5, b:5, d:5, width:3, c:3, cs:3, sel:6, op:5 | 2 |
| 0x15a | addkeepw | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |
| 0x15b | subkeepw | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |
| 0x15c | addpostx | 3 | a:5, b:5, e:5, d:5, ad:4, bd:4, dd:4, c:3 | 2 |
| 0x15d | subpostx | 3 | a:5, b:5, e:5, d:5, ad:4, bd:4, dd:4, c:3 | 2 |
| 0x15e | fma | 2 | a:5, b:5, e:5, d:5, fmt:1 | 0 |
| 0x15f | fmamix | 4 | a:5, b:5, e:5, d:5, af:4, bf:4, ef:4, df:4, rounding:2, c:3 | 12 |
| 0x160 | andw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x161 | orw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x162 | xorw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x163 | notw | 2 | a:5, d:5, width:3, c:3 | 5 |
| 0x164 | andnw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x165 | ornw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x166 | xnorw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x167 | shlw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x168 | shrw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x169 | sarw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x16a | rolw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x16b | rorw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x16c | clzw | 2 | a:5, d:5, width:3, c:3 | 5 |
| 0x16d | ctzw | 2 | a:5, d:5, width:3, c:3 | 5 |
| 0x16e | popcntw | 2 | a:5, d:5, width:3, c:3 | 5 |
| 0x16f | clsw | 2 | a:5, d:5, width:3, c:3 | 5 |
| 0x170 | revbitw | 2 | a:5, d:5, width:3, c:3 | 5 |
| 0x171 | revbytew | 2 | a:5, d:5, width:3, c:3 | 5 |
| 0x172 | bsetw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x173 | bclrw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x174 | btogw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x175 | bgetw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x176 | btstw | 2 | a:5, b:5, width:3, c:3 | 5 |
| 0x177 | masktstw | 2 | a:5, b:5, width:3, c:3, test:2 | 3 |
| 0x178 | bfextw | 3 | a:5, d:5, width:3, c:3, start:7, length:8, signed:1 | 5 |
| 0x179 | bfinsw | 3 | a:5, b:5, d:5, width:3, c:3, start:7, length:8 | 1 |
| 0x17a | fshw | 3 | a:5, b:5, e:5, d:5, width:3, c:3, direction:1 | 10 |
| 0x17b | log3w | 3 | a:5, b:5, e:5, d:5, width:3, c:3, truth:8 | 3 |
| 0x17c | clmullow | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x17d | clmulhiw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x17e | bdepositw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x17f | bcompressw | 2 | a:5, b:5, d:5, width:3, c:3 | 0 |
| 0x180 | addgp | 3 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, bit:2, invert:1, c:3, sat:1 | 0 |
| 0x181 | subgp | 3 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, bit:2, invert:1, c:3, sat:1 | 0 |
| 0x182 | neggp | 3 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, bit:2, invert:1, c:3, sat:1 | 0 |
| 0x183 | absgp | 3 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, bit:2, invert:1, c:3, sat:1 | 0 |
| 0x184 | addgc | 4 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, sel:6, invert:1, c:3, outsel:6, sat:1 | 6 |
| 0x185 | subgc | 4 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, sel:6, invert:1, c:3, outsel:6, sat:1 | 6 |
| 0x186 | neggc | 4 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, sel:6, invert:1, c:3, outsel:6, sat:1 | 6 |
| 0x187 | absgc | 4 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, sel:6, invert:1, c:3, outsel:6, sat:1 | 6 |
| 0x188 | addpostcmp | 3 | a:5, b:5, e:5, f:5, d:5, width:2, signed:1, c:3, rel:4, action:2 | 0 |
| 0x189 | subpostcmp | 3 | a:5, b:5, e:5, f:5, d:5, width:2, signed:1, c:3, rel:4, action:2 | 0 |
| 0x18a | negpostcmp | 3 | a:5, b:5, e:5, f:5, d:5, width:2, signed:1, c:3, rel:4, action:2 | 0 |
| 0x18b | abspostcmp | 3 | a:5, b:5, e:5, f:5, d:5, width:2, signed:1, c:3, rel:4, action:2 | 0 |
| 0x18c | faddpos | 2 | a:5, b:5, d:5, fmt:1, rounding:2, c:3 | 0 |
| 0x18d | fmulpost | 3 | a:5, b:5, e:5, f:5, d:5, fmt:1, rounding:2, c:3, rel:4, action:2 | 0 |
| 0x18e | qmul15 | 2 | a:5, b:5, d:5, c:3 | 3 |
| 0x18f | fdiv | 2 | a:5, b:5, d:5, fmt:1, rounding:2, c:3 | 0 |
| 0x190 | fsqrt | 2 | a:5, d:5, fmt:1, rounding:2, c:3 | 5 |
| 0x1a0 | ffused | 3 | a:5, b:5, e:5, d:5, af:2, bf:2, ef:2, df:2, signs:2, c:3, rm:3 | 1 |
| 0x1a1 | funary | 2 | a:5, d:5, fmt:1, action:3, c:3, rm:3 | 1 |
| 0x1a2 | fbinary | 2 | a:5, b:5, d:5, fmt:1, action:2, c:3 | 0 |
| 0x1a5 | faddpost | 3 | a:5, b:5, e:5, f:5, d:5, fmt:1, rounding:2, c:3, rel:4, action:2 | 0 |
| 0x1a6 | qmul15post | 2 | a:5, b:5, d:5, c:3, action:2 | 1 |
| 0x1a7 | mullowu | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |
| 0x1a8 | mulhiwu | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |
| 0x1a9 | divwu | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |
| 0x1aa | remwu | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |
| 0x1ab | mullogp | 3 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, bit:2, invert:1, c:3, sat:1 | 0 |
| 0x1ac | mulhigp | 3 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, bit:2, invert:1, c:3, sat:1 | 0 |
| 0x1ad | divgp | 3 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, bit:2, invert:1, c:3, sat:1 | 0 |
| 0x1ae | remgp | 3 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, bit:2, invert:1, c:3, sat:1 | 0 |
| 0x1af | mullogc | 4 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, sel:6, invert:1, c:3, outsel:6, sat:1 | 6 |
| 0x1b0 | mulhigc | 4 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, sel:6, invert:1, c:3, outsel:6, sat:1 | 6 |
| 0x1b1 | divgc | 4 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, sel:6, invert:1, c:3, outsel:6, sat:1 | 6 |
| 0x1b2 | remgc | 4 | a:5, b:5, d:5, ad:4, bd:4, dd:4, cs:3, sel:6, invert:1, c:3, outsel:6, sat:1 | 6 |
| 0x1b3 | qcmpw | 2 | a:5, b:5, c:3, type:8 | 0 |
| 0x1b4 | faddgp | 3 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, bit:2, invert:1, c:3 | 4 |
| 0x1b5 | fsubgp | 3 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, bit:2, invert:1, c:3 | 4 |
| 0x1b6 | fmulgp | 3 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, bit:2, invert:1, c:3 | 4 |
| 0x1b7 | fdivgp | 3 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, bit:2, invert:1, c:3 | 4 |
| 0x1b8 | fsqrtgp | 3 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, bit:2, invert:1, c:3 | 4 |
| 0x1b9 | frecipgp | 3 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, bit:2, invert:1, c:3 | 4 |
| 0x1ba | frsqrtgp | 3 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, bit:2, invert:1, c:3 | 4 |
| 0x1bb | faddgc | 4 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, sel:6, invert:1, c:3, outsel:6 | 10 |
| 0x1bc | fsubgc | 4 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, sel:6, invert:1, c:3, outsel:6 | 10 |
| 0x1bd | fmulgc | 4 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, sel:6, invert:1, c:3, outsel:6 | 10 |
| 0x1be | fdivgc | 4 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, sel:6, invert:1, c:3, outsel:6 | 10 |
| 0x1bf | fsqrtgc | 4 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, sel:6, invert:1, c:3, outsel:6 | 10 |
| 0x1c0 | frecipgc | 4 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, sel:6, invert:1, c:3, outsel:6 | 10 |
| 0x1c1 | frsqrtgc | 4 | a:5, b:5, d:5, af:2, bf:2, df:2, rm:3, cs:3, sel:6, invert:1, c:3, outsel:6 | 10 |
| 0x1c2 | movpostw | 3 | a:5, e:5, f:5, d:5, type:4, c:3, mode:1, sel:6, action:2 | 1 |
| 0x1c3 | fmovpost | 3 | a:5, e:5, f:5, d:5, type:4, c:3, mode:1, sel:6, action:2 | 1 |
| 0x1c4 | qmovpost | 3 | a:5, e:5, f:5, d:5, type:8, c:3, mode:1, sel:3, action:2 | 0 |
| 0x1c5 | qmulgp | 3 | a:5, b:5, d:5, type:8, rm:3, cs:3, bit:2, invert:1, c:3, sat:1 | 1 |
| 0x1c6 | qdivgp | 3 | a:5, b:5, d:5, type:8, rm:3, cs:3, bit:2, invert:1, c:3, sat:1 | 1 |
| 0x1c7 | qmulgc | 4 | a:5, b:5, d:5, type:8, rm:3, cs:3, sel:6, invert:1, c:3, outsel:6, sat:1 | 7 |
| 0x1c8 | qdivgc | 4 | a:5, b:5, d:5, type:8, rm:3, cs:3, sel:6, invert:1, c:3, outsel:6, sat:1 | 7 |
| 0x1c9 | movwt | 2 | a:5, d:5, ad:4, dd:4, c:3 | 0 |
| 0x1ca | ldsw | 2 | base:5, d:5, width:2, disp:9 (inherited 5_529 layout) | 0 |
| 0x1cb | ldwx | 3 | base:5, d:5, width:3, signed:1, disp:16 | 7 |
| 0x1cc | stwx | 3 | base:5, a:5, width:3, disp:16 | 8 |

### Typed integer move and W memory

`movwt A,D,AD,DD,C` uses the existing four-bit integer descriptors:
low three bits select 8, 16, 24, 32, 48 or 64 bits; bit three is signed.
Extract the selected low source width, sign- or zero-extend according to AD,
and truncate/write only the selected destination width. DD selects the
interpretation for the descriptive result flags; upper destination bits
remain unchanged. C records LT/EQ/GT, ZERO/NEGATIVE and the same unsigned
and signed projection overflow tests as typed integer arithmetic. No
predicate bank and no conversion opcode for floating-point types.

`ldsw.8/16/32/64 Wd,[Rb,offset]` uses the exact LDW/STW compact memory
layout (5_529), with a signed nine-bit byte offset and sign extension into
the full W register. Existing LDW remains unsigned. `ldwx` and `stwx`
provide signed 16-bit byte displacements and the extended integer width
codes, including 24/48 bits. `ldw.24/48`, `ldsw.24/48` and
`stw.24/48` select the extended forms automatically. Explicit
`ldwx.24.s` selects a signed load, `ldwx.48` an unsigned load.
Unaligned accesses use the existing little-endian memory rules; check the
whole access before writing. No condition or U state changes on memory
operations. `fldw.f32/f64` and `fstw.f32/f64` are assembler aliases of
the existing raw 32/64-bit loads/stores (including preservation of NaN
payloads). Fixed-point values can use the same raw integer memory forms.


### Mixed floating-point guards

FADD, FSUB, FMUL, FDIV, FSQRT, FRECIP and FRSQRT have the same
three-parcel GP and four-parcel GC field layout. Format fields 0/1
select FP32/64; 2/3 are reserved on W64 for future W128 formats.
Unary forms reserve B and BF as zero. Rounding 0–3 is explicit;
4 selects U.rm; 5–7 are reserved. Validate all reserved fields
before evaluating the guard. GP tests a single P bit; GC tests a
six-bit group selector. Both use inversion and explicit Cs/Cd.
Inverted C0 allows unconditional mixed execution. On a miss preserve
D, Cd and U. On a hit, compute at exact source precisions and round
once to destination precision; write D and contextual FP status
and accumulate exceptions in U. GC additionally sets P0 by testing
its output selector on the newly generated descriptive status;
P1–P3 clear. Cs==Cd reads the old Cs before the write.

For example (raw provisional operand order):

```asm
# FP32 A, FP64 B, FP32 D; use U.rm; guarded by C1.P0:
fdivgp w0,w1,w2,0,1,0,4,c1,0,0,c2
# Same division, guard on C1.P0, P0 output if any FP exception in
# group 2 (invalid/divzero/overflow/underflow):
fdivgc w0,w1,w2,0,1,0,4,c1,1,0,c2,47
```

FMA guards remain unallocated. The mixed implementation supports
normal, subnormal, zero, infinity, NaN, overflow and underflow
destinations without intermediate conversion/rounding.

### General MOV-POST

Three majors share a six-byte operand/control structure: `movpostw` (integer), `fmovpost`
(FP), `qmovpost` (fixed point). A, E, F and D are the primary source,
comparison bound, replacement and destination. Integer type is a
three-bit extended width plus bit 3 signedness; 96/128 fault on W64.
FP type 0/1 selects FP32/64; other codes reserved. Q uses the
eight-bit uniform descriptor described below. Operands have the same
type; no conversion happens.

#### Uniform Q descriptor

Bits 7–6 select storage width (00=8, 01=16, 10=32, 11=64 reserved
on ZLX-3); bits 5–0 are the number of fractional bits, strictly less
than storage width. Signed raw integer x represents x * 2^(-fraction).
All 56 width/fraction combinations on W64's supported Q8/Q16/Q32 types
are legal; no independent per-operand types. Type 79 (0x4f) is signed
Q15/Q0.15 in TI notation, conventionally also called Q1.15.
`qcmpw a,b,c,type` fits two parcels; omitted type defaults to 79 in
source syntax. Equal binary points reduce compare to signed raw compare.

For QMOV-POST the descriptor expands to eight bits. The physical
selector field contracts to three bits. In comparison mode E is a W
register and sel is the LT/EQ/GT mask. In status mode E[2:0] carries
sel[5:3], the selector field carries sel[2:0], and E[4:3] must be zero.
The assembler retains the logical six-bit selector and w0 placeholder
for E in status mode. This overlay occupies exactly 37 payload bits;
QCOMPARE and QMOV-POST keep their two- and three-parcel lengths.
The old experimental QMOV-POST wire encoding and QCMP binaries
are incompatible; reassemble and migrate former Q15 type 0 to 79. Existing specialized QMUL15 forms
are retained.

Mode 0 tests the relation of the moved value to E against the low
four bits of `sel` (three for Q; upper bits reserved zero). Mode 1 logically reserves E=0 (the assembler overlays the Q wire field)
and tests the freshly generated descriptive C using the usual six-bit
group selector. Action 0 replaces with F, 1 negates, 2 preserves
old D, 3 faults. Read all sources before any write. Integer negate
wraps at its width; Q negate saturates at the selected signed width.
Integer/Q write only the low selected width; FP writes the entire W
with unused upper bits cleared, except preserve leaves all of D
unchanged. FP MOV/negate are bit copies/sign flips and do not raise
exceptions by themselves. An actual comparison reports signaling-NaN
invalid to C and U. C records the original value's descriptive flags
and P0=match, with P1–P3 clear; the correction itself does not replace
those descriptive flags. C0 discards status.

```asm
# Signed 32-bit minimum of W0 and W1:
movpostw w0,w1,w1,w2,11,c1,0,4,0
# FP64 fallback on NaN (status group 3, NaN bit):
fmovpost w0,w0,w1,w2,1,c1,1,49,0
# Signed Q1.15 maximum:
qmovpost w0,w1,w1,w2,79,c1,0,1,0
```

The original T4 affine clip is now expressible with MUL, ADD-POST,
and MOV-POST. General status POST for arithmetic remains separate.

### Uniform fixed-point multiplication and division

QMUL and QDIV use the same eight-bit uniform Q descriptor for A, B
and D. Each has a three-parcel GP and four-parcel GC encoding.
The exact raw result is A*B/2^n for QMUL and A*2^n/B for QDIV.
Round once in integer units of the same Q type: rm=0 nearest-even,
1 toward zero, 2 down, 3 up, 4 U.rm; 5–7 reserved. Sat=1 clamps
to the signed width, sat=0 wraps. Preserve destination upper bits.
After rounding, bit 11 reports signed range overflow regardless of
sat; bit 15 reports discarded fractional information. LT/EQ/GT,
ZERO and NEG describe the stored value. QDIV by zero preserves D
entirely and reports NO RESULT (bit 7), with no numeric result flags.
No fixed-point operation changes sticky FP U. GC sets P0 from the
fresh status via outsel. Guards sample old Cs, and a skipped guard
preserves D, Cd and U; malformed format or rounding faults even
when skipped.

Signed integer ADD/SUB/NEG/ABS with uniform widths already perform
same-scale Q arithmetic. Their relation, zero, negative and signed
overflow bits use identical positions; optional saturation obeys
the same signed range rule, and bit 15 is zero (exact arithmetic).
Integer forms may additionally report unsigned carry/borrow in bit
10. Signed-only scaled QMUL/QDIV clear that bit. Hence consumers
can share the common flags without allocating redundant Q add/sub/
neg/abs majors. The existing Q15 multiply uses mandatory saturation
and nearest-even, and remains equivalent to generalized QMUL with
type 79, rm=0, sat=1.

```asm
# Q15 multiply, unconditional with inverted C0, nearest-even, saturate
qmulgp w0,w1,w2,79,0,c0,0,1,c1,1
# Q15 division, guard on C2.P0; report P0 on no-result (bit 7)
qdivgc w0,w1,w2,79,4,c2,1,0,c1,24,1
```

### Uniform integer multiplication (later experimental allocation)

| Opcode | Operation | Parcels | Payload fields | Spare bits |
|---|---|---:|---|---:|
| 0x1a7 | mullowu | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |
| 0x1a8 | mulhiwu | 2 | a:5, b:5, d:5, width:2, signed:1, c:3 | 0 |

Both have the exact uniform arithmetic layout. N is 8/16/32/64, and
inputs are interpreted as N-bit signed or unsigned integers. Compute the
exact 2N-bit product, select its low or high N bits, and write only the
low N bits of D; preserve the remainder of D. The low bit pattern is
independent of signedness, but its descriptive flags are not. The high
half depends on signedness. Relation, ZERO and NEG describe the selected
half in the selected interpretation. CARRY and SIGNED_OVERFLOW report
whether the full unsigned and signed products respectively fit into N
bits, independently of which half is returned. C0 discards the report;
no U exceptions are generated. Inputs are sampled before writeback.
The two opcodes are provisional; no new operand layout is introduced.

### Uniform division/remainder and mixed guards (later allocation)

| Opcode | Operation | Parcels | Layout |
|---|---|---:|---|
| 0x1a9 | divwu | 2 | uniform arithmetic |
| 0x1aa | remwu | 2 | uniform arithmetic |
| 0x1ab–0x1ae | mullogp, mulhigp, divgp, remgp | 3 | identical to addgp |
| 0x1af–0x1b2 | mullogc, mulhigc, divgc, remgc | 4 | identical to addgc |

DIV truncates toward zero; REM equals A minus quotient times B. Signed
minimum divided by -1 wraps and reports signed overflow; remainder is
zero. Divide/remainder by zero preserve D and report UNORDERED in C
(provisional policy); no U exception is generated. A skipped guard
preserves D, C and U even for zero divisors. Executed group guards can
select the UNORDERED result to produce P0. Mixed multiplication partitions
its product at the destination width: low bits [0,N), high bits [N,2N).
Operand descriptors independently select sizes and signed interpretations;
flags retain the existing independent unsigned/signed projections against
the destination width. No new decoder layout is added.

### Saturating mixed guards

All integer GP/GC forms append a one-bit `sat` modifier. The GP payload
is now 37/37 bits; GC is 47/53. Old binary and assembly encodings default
to `sat=0` (wrap). At `sat=1`, clamp the exact typed numerical result to
the independently signed destination range before writing its low chunk.
For MULHI, the result before clamping is the exact product arithmetically
shifted by the destination width. Carry and signed overflow retain their
pre-clamp unsigned/signed projections; relation, zero and negative describe
the actual stored result. With mixed types the projections need not equal
the typed range-failure test. GC evaluates its output selector on these
fresh flags. A false guard preserves all state; zero divisor retains its
UNORDERED/no-write behavior even with saturation enabled. No new majors.

## Semantics of new forms

- `addwu/subwu/negwu/abswu/cmpwu`: the trailing u denotes uniform,
  not unsigned. Width codes 0–3 mean 8/16/32/64; signed=1 is signed.
  Unary b=0, compare d=0. Partial writes preserve upper bits. Compact
  saturation and carry-in are not added; the existing sized forms cover them.
- Extended widths used by bit operations and fused compares: codes
  0–7 represent 8/16/24/32/48/64/96/128. Codes larger than the physical
  64-bit W fault. Independent integer descriptors use width3 + signed1
  (bit 3). Operands are low chunks. FP formats 0/1 denote binary32/64.
- Predicate relation masks: LT=1, EQ=2, GT=4, UNORDERED=8 (FP only).
  One comparison produces P0; two comparisons produce P1/P2 and their
  4-bit truth-table reduction P0; pchain produces three adjacent
  comparisons using a shared relation mask, P1/P2/P3, AND in P0.
  For pcmp3, adjacent=0 compares a:b and a:e; adjacent=1 compares a:b
  and b:e. pcmp4 compares a:b and e:f. Mixed numeric/C ops combine the
  comparison with a six-bit group selector from cs.
- Truth-table bit index is x + 2*y (+ 4*z). pbool3 selects one bit
  per input; pbool2m selects groups. Group selector = group*16 + mask;
  group hit means any selected bit set. Pattern test uses
  (C & care) == (expected & care) with low-nibble care. Invert toggles
  the Boolean. Select aliases and C input/output aliasing are allowed.
- Bit ops use low-width scalar bit strings; results merge into the
  destination low chunk. Count operands use the full unsigned W value.
  Logical overshifts zero, arithmetic overshifts sign-fill; rotates
  reduce count modulo width. Funnel shifts use count modulo width,
  direction=0 left / 1 right. Out-of-range indexed bits read zero
  or leave the value unchanged. Bit fields clip at width, length zero
  extracts zero or leaves insert base unchanged. Signed extraction
  sign-extends to selected width. Mask test 0/1/2 = any/all/none.
  Normal bit-result reports signed relation-to-zero, ZERO, NEGATIVE;
  bit tests report P0 only. No FP exceptions or arithmetic carry.
- bitguardw uses a binary operation ID (table below), group selector,
  skip-on-match; a skipped operation preserves all W/C state. C0 never
  matches. Malformed operation/width fields fault even when skipped.

| Guard ID | Operation |
|---:|---|
| 0 | andw |
| 1 | orw |
| 2 | xorw |
| 3 | andnw |
| 4 | ornw |
| 5 | xnorw |
| 6 | shlw |
| 7 | shrw |
| 8 | sarw |
| 9 | rolw |
| 10 | rorw |
| 11 | bsetw |
| 12 | bclrw |
| 13 | btogw |
| 14 | bgetw |
| 15 | clmullow |
| 16 | clmulhiw |
| 17 | bdepositw |
| 18 | bcompressw |

## Reproducible tests

Run from repository root:

```sh
python -m unittest discover -s experiments/tobe/wide/tests -t . -v
PYTHONPATH=. python -m unittest discover -s experiments/tobe/assembler -p 'test_wide_v*.py' -v
python experiments/tobe/assembler/zlx3_w_exp_v2.py --version
```

The new suite covers every form's encoder/decoder and assembler, 250
random wire field combinations per form, rejection on both older profiles,
compact vs sized integer result parity, full three-input Boolean truth
tables, every four-bit care/expected/input combination, FP mixed formats
and signaling NaN, raw C moves, sticky U, carry chains, aliases, guarded
writes, all bit operations, oversized shifts, and fault atomicity.

Two actual encoded same-profile comparisons (excluding setup and return):

| Kernel | Unfused | Fused |
|---|---:|---:|
| sorted-four predicate, three comparisons and AND | 4 instructions / 18 B | 1 / 6 B |
| ternary choose, (A & B) OR (~A & C) | 3 instructions / 12 B | 1 / 6 B |

Both differential kernel tests check the computed result. This measures
architectural instruction count and code bytes, not latency or throughput.
The W uop timing scheduler is not updated here. W128, additional FP
arithmetic, independent-width bit-op guards, V, and Arena remain separate
design work; no hardware implementation is claimed. Candidate operations
should still be pruned by measured workloads and costs.


### Provisional fixed POST and FMA

For the four integer POST forms compute the exact typed sum/difference; the
match is failure to fit the destination range. On match, keep the destination
(compact) or substitute the low destination-width bits of W[e] (mixed).
Otherwise write the low arithmetic result. Always preserve destination upper
bits. Read all operands before writing, including aliases. P0 reports match,
P1–P3 clear. Relation, ZERO and NEG describe the wrapped, pre-correction
result. Carry/borrow and signed overflow independently test the unsigned and
signed interpretations of both raw inputs against the corresponding output
range, as in sized W arithmetic. With mixed signedness these projections may
differ from the typed range check in P0. C0 discards the report.

Uniform integer width codes 0–3 select 8/16/32/64 with one shared sign bit.
Mixed integer descriptors use the existing extended width in bits 0–2 and
signedness in bit 3. W64 accepts 8/16/24/32/48/64 and faults on 96/128.
The fallback is a replacement bit pattern. Example assembly:

```
addkeepw w0, w1, w2, 3, 1, c1
addpostx w0, w1, w2, w3, 13, 0, 13, c1
fma w0, w1, w2, w3, 1
fmamix w0, w1, w2, w3, 0, 0, 1, 1, 0, c1
```

FMA computes a*b+e exactly and rounds once to d. Compact FMA uses one FP32/64
format bit, rounding from U.rm and C0. Mixed FMA has independent four-bit
FP descriptors (0 FP32, 1 FP64, others reserved), existing rounding modes
and an explicit descriptive C destination. Both accrue exceptions in U,
canonicalize NaNs and clear unused high destination bits. Zero times infinity
signals invalid even with a quiet NaN addend. See the
[comparison kernels and density results](zerolox-post-fma-comparison.md).
