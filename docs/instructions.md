currently_in:

See [Zerolox-1 wire forms](wire-forms.md) for parcel layouts and opcode assignments
and the [provisional calling convention](calling-convention.md) for register and stack roles.

## Opcode names and assembly spellings

Zerolox uses short names chosen per operation. A name in the opcode
inventory can describe a family, while a source spelling can name an
operand or option encoded within that family. Source syntax can read
like a short phrase, with parts of an operation before or after the
mnemonic.

The [C assembler syntax parser](../src/zerolox/commons/syntax/SYTX_syntax.c)
is the reference for currently implemented source syntax. Source
spellings and the rules the assembler uses to select instruction forms
are provisional. The Python assembler uses its own working syntax for
testing opcode definitions and encodings.

- `bieqc+` is the updating iterator-equals-counter opcode family.
  `bxeqc+` and `bxeqc-` illustrate source spellings that name the X
  iterator and its update direction. Both compare the old iterator with
  the counter before updating it. The C parser currently takes the pair
  and direction as an operand, for example `bieqc+ x-, #target`.
- `lda` loads into `ac`. `ald` uses `ac` as the address base and
  loads into an explicit register.
- `mvw` (move wide), `wmv` (wide move), and `wmvw` (wide move wide)
  are the W-transfer names in the ISA enum. The Python W bench has
  its own current spellings and slot assignments, listed in the
  [W v1 plan](../documents/plans/zerolox-w-v1.md#wide-transfer-names).

w = watched and may be redone
p = pending
f = future(may be redone)

## ZLX-1 R instructions

majors:

	2 | ld		|			|
	2 | st		|			|
	1 | push8	|			|
	1 | push16	|			|
	1 | push32	|			|
	1 | retired pushp slot | Faults on ZLX-1.
	1 | pop8	|			|
    1 | pop16	|			|
	1 | pop32	|			|
	1 | retired popp slot  | Faults on ZLX-1.
	2 | get16	|			|
	3 | get32	|			|
    2 | push3, pop3 | 5_556 | Three registers with independent widths.
    2 | ori, andi, xori     | 5_5b | signed 11-bit immediate
    2 | slli, srli, srai    | 5_5b | low 5 bits of the 11-bit shift count
    2 | extb                | 5_5b | rd = (rs >> index) & 1, bit 0 is least significant, ZLX-1 accepts 0..31
    2 | sext                | 5_5b | sign-extend the low 1..32 bits of the source
    1 | anda, xora, ora     | 5    | accumulator receives the result
    1 | aand, axor, aor     | 5    | named register receives the result
	2 | addi	|			|
	2 | bneq	|			|
	2 | beq		|			|
	2 | blt		|			|
	2 | bge		|			|
	2 | bltu	|			|
	2 | bgeu	|			|
    1 | j       | 5         | jump to the even byte address in the register and preserve all registers
    1 | jlink | register | link through rp and jump to the absolute register address
	1 | jcall	|			|
	1 | jret	|			|
    2 | add, sub, sll, srl, sra, xor, or, and | 5_5551 | optional accumulator move
    2 | andn | 5_5551 | rd = lhs & ~rhs, optional accumulator move
    2 | clt, cge, cltu, cgeu, ceq, cneq | 5_5551 | register comparison with optional accumulator move
    2 | b21 | 5_g | Branch without linking by a signed 21-bit parcel displacement.
    2 | bcall21, blink21 | 5_g | Signed 21-bit parcel displacement. Both link. bcall21 also pushes the old rp.
    1 | addpc rd | 5 | rd = address of this instruction + ac with 32-bit wrap.

Comparisons take `rd, lhs, rhs` and write 1 for true or 0 for false to `rd`.
`clt` and `cge` compare signed 32-bit integers. The `u` forms compare unsigned
values. `ceq` and `cneq` compare all 32 bits for equality and inequality.

Each register major above has its own provisional opcode. The first parcel
contains the left operand. The second parcel is
`[destination5][move-register5][right-source5][direction1]` from most to least
significant. Direction zero copies ac to the move register. Direction one
copies the move register to ac. A zero move field with direction zero
discards the copy into z0.

The move latches its source first. The ALU then reads its operands, including the
moved value if it reads the move destination. Both writes commit together. Two
writes to the same nonzero register fault before either write commits.

The one-parcel major `55` format uses `[class5][magnitude5][register5][0]`.

| Class | Instruction | Magnitude |
| --- | --- | --- |
| 2, 3 | inc, dec | 1…32. Field zero encodes 32. |
| 4, 5, 6 | slli, srli, srai in place | Counts 1…31 in both views. Field zero is reserved. The active view sets the operand width. See [compact shift wire forms](wire-forms.md#compact-immediate-shifts). |
| 7, 8 | getpos, getneg | 1…32. Write the positive or negative magnitude. |

For a second parcel written as `[T5][S5][F5][X1]`, register operands use F
before S and T. In `5_5b`, T and S hold the upper ten immediate bits and X
holds the low bit. In `5_529`, S instead holds the two-bit access width
followed by three offset bits. The `5_g` long branch and call forms take the
low 16 displacement bits from parcel two and the high five from parcel one.
`get32` uses `5_g_g` and takes the high 16 bits from parcel two and the low 16
from parcel three. Bytes within each parcel are little-endian.

Memory width codes 0, 1, and 2 select 8, 16, and 32 bits. Code 3 faults on ZLX-1 and is reserved for 64-bit transfers. The retired push and pop slots are reserved for 64-bit stack operations.

`bcall10`, `bcall21`, and `jcall` save the full 32-bit old rp in a four-byte stack slot. `jret` restores it and advances sp by four bytes. Rebuild code that assumes the old three-byte stack layout.

`push3` and `pop3` take three sized registers, for example
`push3 t0.8, t1.16, t2.32`. In `5_556`, r1 is in P1.F. P2 contains
`[widths[5:1]][r3][r2][widths[0]]`. The width pairs occupy bits 1:0 for r1,
3:2 for r2, and 5:4 for r3.

Push predecrements sp separately for each operand in source order. Pop reads
in reverse order and zero-extends each value into its associated destination,
so paired instructions can list the same registers and widths in the same order.
The net stack movement is the sum of the three widths in bytes.
Pop destinations must be distinct except that `z0` can be repeated to discard
values. A pop destination of `sp` conflicts with the implicit stack update.

The assembler accepts signed two-operand `addi` and `get5`. Each selects the
corresponding positive or negative family. Ordinary `get` also accepts zero.

PC-relative targets and sequential advances saturate at zero or the
highest parcel-aligned address. On ZLX-1 the upper limit is
`0xfffffffe`. Calls and link instructions save the saturated next PC.

Fetch checks the minor tag first. For a major, the upper five bits select a
class. Classes 2…8 declare one parcel independently of the immediate. Classes
0 and 1 defer to the assigned suboperation's format to determine length.
Unassigned classes have no declared length. A known fetch length does not
authorize execution of reserved encodings.

minors
    1 | bcall10 disp | Push old rp, link and branch by signed imm10 parcels.
    1 | blink10 disp | Link and branch by signed imm10 parcels without pushing rp.
    Slots 22, 23 and 24 are reserved for W hardware. ZLX-1 faults on all three. See the experimental W minor assignments below.
    27 slots allocated including the three W reservations. Five slots remain free.
	1 |	mv		|			| 
	1 | add		|			|
	1 | adda	|			|
	1 | sub		|			|
	1 | geta	|			|
	1 | get8	|			|
	1 | b		|			|
	1 | baeqz	|			|
	1 | baneqz	|			|
	1 | lda		|			|
	1 | ald		|			|
	1 | sta		|			|
	1 | ast		|			|
	1 | stsa	|			|
	1 | ldsa	|			|
	1 | ld+a	|			|
	1 | st+a	|			|
	1 | bieqc	|			| ix == cx, iy == cy, ix != cx, iy != cy  
    1 | bieqc+, bineqc+ | 28 | compare the old iterator and counter, then update the iterator
	1 | bteqa	|			|
	1 | btneqa	|			|






## Experimental W64, C and U instructions

These assignments are for the Python `zlx3-w-exp-v1` bench under
`experiments/tobe`. The confirmed ZLX-1 R instructions are listed
above. Parcel layouts, reserved bits, numerical semantics, and
source examples are in the [W v1 plan](../documents/plans/zerolox-w-v1.md).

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

Instruction options:

- Full mixed FP and FP compare use format codes 0/1/2/3 for FP32/FP64/FP16/FP128. W64 faults on 2 and 3. Compact mixed uses one bit per format.
- The two-bit FP rounding field selects nearest-even, toward zero, toward −∞, or toward +∞ in code order. The suffixes are `.rne`, `.rtz`, `.rdn`, and `.rup`. Uniform arithmetic takes an explicit C destination. Arithmetic and numeric conversions accrue sticky exceptions in U. The assembler defaults FP precision to FP32. `fcvt` defaults to nearest-even and uses its destination as the source when the source is omitted.
- Sized integer chunks use width codes 0–3 for 8/16/32/64 bits and a high-chunk bit. High chunks start one chunk-width above bit 0. W64 faults on `64hi`. Unsized operands default to `64lo`. Signedness selects `.s` or `.u` and `.sat` clamps where supported. Carry/borrow and signed overflow are checked independently before saturation.
- The four `fcmp` option bits retain less, equal, greater, and unordered respectively. The default is 15. Classification and exception bits pass through. `fcmpm` uses the full mask over all 16 C bits. A signaling NaN sets U invalid even if C masks it off.
- `selw` test codes 0–7 select `eq`, `ne`, `lt`, `gt`, `unordered`, `carry`, `signed_overflow`, and `overflow`. Both C branches use even byte displacements from P1 in source. Their `.not` variants branch when the test is clear.
- W memory transfers default to 64 bits. Width codes 0–3 select 8/16/32/64 bits. The byte offset ranges from −256 through +255. Addresses wrap at 32 bits and accesses may be unaligned.
- C has eight 16-bit registers. C0 reads as zero and discards writes. U accrues inexact and the four FP exception bits at C positions 11–15.

| C slot | Bits | Flags from low to high |
|---:|---|---|
| 0 | 3:0 | Less, equal, greater, unordered |
| 1 | 7:4 | Zero, negative, carry/borrow, signed overflow |
| 2 | 11:8 | NaN, infinity, subnormal, inexact |
| 3 | 15:12 | Invalid, FP divide by zero, FP overflow, FP underflow |

Update raw C masks and bit indices from earlier W bench revisions before reassembling.

## Possible R additions

majors: 
	2 | mul		|			| r1 = r2 * r3
	2 | mulh	|			| r1(high) = r2 * r3
	2 | div		|			| r1 = r2 / r3
	2 | rem		|			| r1 = r2 % r3
	
	1 | andia	|			| ac = ac & imm5
	1 | oria	|			| ac = ac | imm5
	1 | xoria	|			| ac = ac | imm5

	1 | swpa    |			| swap ac r1
	1 | rev		|			| reverse r1	
//maybe not
	2 | cigetc  |			| clear itterator and get 16 bit counter 

//for now, cause i don't
	1 | rota	|			| rotate 
	1 | rotoa	|			| rotate other way 

	2 | ld2		|			| r1 = mem_size[r2, r3]
	2 | st2		|			| mem[r2, r3] = r1

	1 | auipc	|			|
