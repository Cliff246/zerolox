# Zerolox-1 wire forms

## Current encoding (v7)

The major first parcel has the fixed layout `[family5][index5][F5][0]`.
The family determines parcel count; the index selects a decoded operation.
The family/index address is not the decoded operation enum value. The C
decoder and reverse encoder are generated from a single allocation in
`ISA_zerolox.c`. The minor encoding and additional-parcel payloads below
are unchanged.

| Family (decimal) | Parcels | Index assignments (in order starting at zero) |
| --- | ---: | --- |
| 0–6 | 1 | inc, dec, shl, shr, sha, get5p, get5n respectively; index 0–31 means magnitude 1–32 |
| 7 | 1 | push8, push16, push32, pop8, pop16, pop32, jlink, jcall, jret, anda, xora, ora, aand, axor, aor, j, addpc |
| 8 | 1 | Reserved |
| 9 | 2 | ld, st, get16, addi, bneq, beq, blt, bge, bltu, bgeu, add, sub, shll, shrl, shra, xor, or, and, shlli, shrli, shrai, xori, andi, ori, sext, clt, cge, cltu, cgeu, ceq, cneq, andn |
| 10 | 2 | extb, bcall21, blink21, b21, push3, pop3 |
| 11 | 1 | Reserved |
| 12 | 2 | Reserved |
| 13 | 3 | get32 |
| 14–31 | — | Unassigned |

Unallocated indices fault. The all-zero parcel encodes `inc z0, 1`
(a no-op); compact shift-by-32 produces zero for logical shifts or sign
fill for arithmetic shifts. Earlier binaries must be reassembled for v7.

For `zerolox1-emu-v6` and the experimental W v1 map (which still uses v6 R encodings), see the [archived v6 wire table](https://github.com/Cliff246/zerolox/blob/c0ba3f09dd7e9752a169bfd492b001dc860cdbd1/docs/wire-forms.md#historical-encoding-v6). All opcode assignments and byte examples below are v7.

## Parcel order and field order

- A parcel is 16 bits. Instructions begin at even byte addresses. Fetch reads
  an aligned parcel at a time. Unaligned data loads and stores are allowed.
- Write bit fields from bit 15 to bit 0. Write parcels in increasing address
  order as P1, P2, P3. Bytes are little-endian **within each parcel**.
- Written from MSB to LSB, a parcel has slots **T, S, F, X**. The labels
  F, S, and T mean First, Second, and Third in operand order. X is bit 0.
- Process parcels in fetch order. Visit **First → Second → Third**
  (**F → S → T**) in parcel one, then repeat that order in parcel two and
  each following parcel. Assign sources in operand order first,
  then destinations in order to the remaining slots. Skip any slot occupied
  by the opcode or an immediate field. A named form fixes each role, including
  the existing minor layouts carried forward in this draft. Decode does not
  move a field based on its register value or direction bit.

| Position | Parcel bits | Use |
| --- | --- | --- |
| T | 15:11 | High field or last-priority register slot |
| S | 10:6 | Middle field or a register. Splits into `[10:9][8:6]` when the form calls for 2 + 3 bits. |
| F | 5:1 | Highest-priority register slot when available |
| X | 0 | P1 family tag. In P2, a low immediate bit, extension bit, or direction bit, as specified by the form. |

A P1 tag of `1` selects a minor with one parcel and a five-bit opcode
in `[15:11]`. A P1 tag of `0` selects a major. The family is `[15:11]`
and the index is `[10:6]`. For an ordinary major, `op10 = family * 32 + index`;
P1 is `(op10 << 6) | (F << 1)`. Compact families use the index for magnitude
minus one. A known parcel count does not make a reserved encoding executable.

Register numbers: `z0=0`, `ac=1`, `sp=2`, `rp=3`, `ix=4`, `iy=5`,
`cx=6`, `cy=7`, `t0–t5=8–13`, `s0–s9=14–23`, `a0–a7=24–31`.

## Hex form names

A form name lists logical field widths in hexadecimal, parcel by parcel.
Underscores separate parcels. Within a parcel, count F, then S, then T. If
S contains two independent fields, name the field closer to F first.
Count a split field once, in the slot that owns it. For example, the
`5_529` offset belongs to T and takes extension bits from S and X. S's
two-bit width remains a separate field. Count X as a trailing `1` when it
is a standalone operand, as in `5_5551`. When X extends a field, include it
in that field's width. Opcode and family tag bits are implicit in the form
name. The width alphabet extends hexadecimal by one digit. `g` means 16 bits,
so a full parcel is written as `g`.

## Major forms

| Form | Parcels | P1 · bits 15:0 | P2 · bits 15:0 | P3 · bits 15:0 |
| --- | ---: | --- | --- | --- |
| `5` | 1 | `[op10][reg5][0]` | — | — |
| `55` | 1 | `[family5][index5][reg5][0]` | — | — |
| `5_5551` | 2 | `[op10][rs1_5][0]` | `[rd5][move-reg5][rs2_5][direction1]` | — |
| `5_5b` | 2 | `[op10][rs1_5][0]` | `[imm[10:6]][imm[5:1]][reg5][imm[0]]` | — |
| `5_529` | 2 | `[op10][base5][0]` | `[off[8:4]][width2][off[3:1]][value-reg5][off[0]]` | — |
| `5_556` | 2 | `[op10][r1_5][0]` | `[widths[5:1]][r3_5][r2_5][widths[0]]` | — |
| `5_g` · literal | 2 | `[op10][rd5][0]` | `[literal[15:0]]` | — |
| `5_g` · relative control transfer | 2 | `[op10][disp[20:16]][0]` | `[disp[15:0]]` | — |
| `5_g_g` · literal | 3 | `[op10][rd5][0]` | `[literal[31:16]]` | `[literal[15:0]]` |

### Major opcode assignments (v7)

Ordinary codes below are hexadecimal ten-bit wire values (`family * 32 +
index`), not decoded enum IDs or v6 codes. For the one-parcel stack forms,
`push.16 ac` is `3842` (bytes `42 38`), `pop.16 ac` is `3902` (bytes `02 39`).

| Form | Opcode assignments | Operand role or interpretation |
| --- | --- | --- |
| `5` | `0E0` push8, `0E1` push16, `0E2` push32 | P1 register is the store source. |
| `5` | `0E3` pop8, `0E4` pop16, `0E5` pop32 | P1 register is the load destination. |
| `5` | `0E6` jlink, `0E7` jcall, `0EF` j | P1 register supplies the target byte address. |
| `5` | `0E8` jret | P1 register receives the old accumulator. The old return pointer supplies the target. |
| `5` | `0E9` anda, `0EA` xora, `0EB` ora | P1 register is the explicit source. The accumulator is the other source and the destination. |
| `5` | `0EC` aand, `0ED` axor, `0EE` aor | P1 register is both an input and the destination. The accumulator is the other source. |
| `5` | `0F0` addpc | P1 register receives the instruction PC plus the accumulator. |
| `55` | families `00` inc, `01` dec, `02` shl, `03` shr, `04` sha, `05` get5p, `06` get5n | Index 0–31 encodes magnitude 1–32. Logical shift-by-32 produces zero; arithmetic shift-by-32 produces sign fill. |
| `5_5551` | `12A` add, `12B` sub, `12C` shll, `12D` shrl, `12E` shra, `12F` xor, `130` or, `131` and, `139` clt, `13A` cge, `13B` cltu, `13C` cgeu, `13D` ceq, `13E` cneq, `13F` andn | P1 F is the left source. P2 F is the right source. P2 S is the move register. P2 T is the destination. X=0 copies ac to the move register. X=1 copies the move register to ac. X=0 with move=z0 discards that write. The move feeds any matching ALU input. Duplicate nonzero destinations fault before either write. |
| `5_5b` | `123` addi, `135` xori, `136` andi, `137` ori | P2 F is the destination. Sign-extend the 11-bit immediate. |
| `5_5b` | `132` shlli, `133` shrli, `134` shrai | P2 F is the destination. The shift count is the low five bits of the 11-bit field. |
| `5_5b` | `138` sext, `140` extb | P2 F is the destination. Treat the field as unsigned and validate the whole field. Sext accepts 1–32. Extb accepts 0–31. |
| `5_5b` | `124` bneq, `125` beq, `126` blt, `127` bge, `128` bltu, `129` bgeu | P2 F is the right comparison source. Sign-extend an 11-bit **parcel** displacement and multiply by two. |
| `5_529` | `120` ld, `121` st | P1 F is the base. P2 F is the load destination or store source. Sign-extend a nine-bit **byte** offset. |
| `5_556` | `144` push3, `145` pop3 | Width pairs `[1:0]`, `[3:2]`, `[5:4]` belong to r1, r2, r3. Push writes in operand order with predecrement. Pop loads in reverse order. The stack update occurs once. Precheck the whole span. Nonzero pop destinations must be distinct and exclude sp. |
| `5_g` · literal | `122` get16 | Zero-extend P2. |
| `5_g` · relative control transfer | `141` bcall21, `142` blink21, `143` b21 | Concatenate P1 F as `disp[20:16]` and P2 as `disp[15:0]`. Sign-extend, then multiply by two to get bytes. |
| `5_g_g` · literal | `1A0` get32 | Concatenate P2 as high half and P3 as low half. |

## Minor forms

Provisional paired register transfers, all using the `55` format:

| Opcode (hex) | Mnemonic | Parallel operation |
|---|---|---|
| 1B | `mv01 S,F` | `a0 = S; a1 = F` |
| 1C | `mv01r S,F` | `S = a0; F = a1` |
| 1D | `icx S,F` | `ix = S; cx = F` |
| 1E | `icy S,F` | `iy = S; cy = F` |

Both reads use the old register state. The common writeback rules fault on
duplicate nonzero destinations; zero destinations discard writes. Source
`z0` initializes either implicit destination to zero.


| Form | P1 · bits 15:0 | Opcode assignments and field roles |
| --- | --- | --- |
| `55` | `[op5][S5][F5][1]` | `00` mv has S=destination, F=source. `01` add and `03` sub have S=left, F=right and write ac. `02` adda has S=destination, F=explicit source and uses ac as the other source. This preserves existing minor source roles, including subtraction order. |
| `532` | `[op5][width2][S-low3][F5][1]` | `09` lda, `0A` ald, `0B` sta, `0C` ast use an unsigned 3-bit displacement scaled by access width. F is the base for lda/sta and the destination/source for ald/ast. `0F` ld+a and `10` st+a use F as the base and S-low3 as the post-update selector. |
| `82` · get | `[op5][selector2][imm8][1]` | `05` get8 zero-extends imm8 to t0–t3 selected by `selector2`. |
| `82` · stack offset | `[op5][width2][off8][1]` | `0D` stsa and `0E` ldsa access `sp + unsigned(off8)` with an implicit accumulator value. |
| `82` · branch | `[op5][selector2][disp8][1]` | `11` bieqc uses selector bit 1 for x/y and bit 0 for equal/not-equal. `12` bteqa and `13` btneqa use it to select t0–t3. `14` bieqc+ and `15` bineqc+ use bit 1 for x/y and bit 0 for increment/decrement. Iterator update forms compare the old values and update the iterator on either outcome. Sign-extend the parcel displacement and multiply by two. |
| `a` | `[op5][payload10][1]` | `04` geta sign-extends the payload into ac. `06` b, `07` baeqz, `08` baneqz, `19` blink10, and `1A` bcall10 sign-extend the payload as a parcel displacement and multiply by two. |

## Shared execution rules

- Width codes `0, 1, 2` mean 1, 2, and 4 bytes. Code `3` is reserved.
- For ld+a and st+a, the eight selector values `0..7` map to
  `4, 1, 2, 3, −4, 8, −2, −1` access units. Access the old address, then
  add the scaled delta to the base. ld+a cannot target ac twice.
- Relative branch and call displacements are based on the instruction's start
  PC. Relative targets, sequential PC updates, and return addresses from
  link forms saturate at zero or the highest aligned address
  (`0xfffffffe` on R32 and `0xfffffffffffffffe` on R64). A multi-parcel
  instruction that extends past this limit faults during fetch.
  Link forms save the saturated next PC. Call forms save the old
  return pointer in a four-byte stack slot. jret restores that slot and
  advances sp by four bytes. An odd indirect target faults before the
  instruction changes the stack or registers.
- ast uses ac plus the scaled displacement. ldsa and stsa use sp plus the unsigned byte offset.

## Reserved forms and slots

| Space | Decision |
| --- | --- |
| Major family `07` indices 17–31, family `0A` indices 6–31, family `0D` indices 1–31 | Unassigned. Fault. |
| Major families `08`, `0B`, `0C`, `0E–1F` | Reserved or unassigned. Fault. |
| `pushp`, `popp`, `reserved_ret` | No v7 wire allocation. Legacy numeric codes must not be reused. |
| Minor `16–18` | Reserved W-transfer slots. Fault on ZLX-1. |
| Minor `1F` | Unassigned. Fault. |
| Major form `23` and `5_52351` | Reserved extraction forms. No ZLX-1 opcode selects them. |

## Byte examples

Numeric instruction parcels are shown in fetch order. The byte column shows
increasing memory addresses.

| Source | Parcels in hex | Bytes in hex |
| --- | --- | --- |
| `n.add t1, t2, t3 ; mva t0` | `4A94 4A17` | `94 4A 17 4A` |
| `n.addi t0, t1, 0x12D` | `48D2 2591` | `D2 48 91 25` |
| `n.ld.32 t0, [t1, -91]` | `4812 D491` | `12 48 91 D4` |
| `bcall21 0x22468` | `5042 1234` | `42 50 34 12` |
| `get32 t0, 0x11223344` | `6810 1122 3344` | `10 68 22 11 44 33` |
| `push3 t0.8, t1.16, t2.32` | `5110 9292` | `10 51 92 92` |

## Decoder and flat images

P1 selects the operation, parcel count, and form. The structured P2 fields
have these fixed payload gathers.

```verilog
imm11 = {p2[15:11], p2[10:6], p2[0]};
off9  = {p2[15:11], p2[8:6],  p2[0]};
widths = {p2[15:11], p2[0]};
disp21 = {p1[5:1], p2};
literal32 = {p2, p3};
```

Reassemble flat images from v6 or earlier before running them on v7. The
[Python assembler](../experiments/tobe/assembler/README.md) can still emit
the older layouts for those targets.
