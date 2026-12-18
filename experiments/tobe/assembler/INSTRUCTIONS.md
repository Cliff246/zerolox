# ZLX-1 emulator encoding forms

This table describes the forms available to the `zerolox1-emu-v7` backend. See [README.md](README.md) for current source examples and [docs/instructions.md](../../../docs/instructions.md) for the evolving ISA inventory. Each listed form emits one instruction. `m.` and `n.` constrain the form; unprefixed spellings below are experimental selectable aliases. A register is `r`, a value expression is `v`, and branch displacement `d` is in bytes from the instruction start and must be even. Memory syntax is `[base, byte_offset]`.

| Forms | Arguments |
| --- | --- |
| `mv`, `m.mv` | `destination, source` |
| `add`, `sub`, `sll`, `srl`, `sra`, `xor`, `or`, `and` and `n.` versions | `destination, left, right` |
| `andn`, `n.andn` | `destination, left, right` clears the bits of left selected by right. Supports the bundled accumulator move. |
| `clt`, `cge`, `cltu`, `cgeu`, `ceq`, `cneq` and `n.` versions | `destination, left, right`. The destination receives 1 for true or 0 for false. |
| `m.add`, `m.adda`, `m.sub` | `register, register`; implicit accumulator as defined by the ISA |
| `m.geta` | signed 10-bit immediate |
| `m.get8` | `t0..t3, unsigned byte` |
| `get16`, `n.get16`; `get32`, `n.get32` | `destination, unsigned value` |
| `addi`, `n.addi` | `destination, source, signed immediate` |
| `slli`, `srli`, `srai`, `xori`, `andi`, `ori` and `n.` versions | `destination, source, imm11`. Logical immediates are signed. Shifts use the low five bits. |
| `ld.W`, `st.W`, `n.ld.W`, `n.st.W` | `value register, [base, offset]` |
| `m.lda.W`, `m.sta.W` | `[base, offset]`, accumulator implicit |
| `m.ald.W`, `m.ast.W` | `value register, [ac, offset]` |
| `m.ldsa.W`, `m.stsa.W` | unsigned byte offset; stack pointer and accumulator implicit |
| `m.ldplus.W`, `m.stplus.W` | `base register, increment in access-size units` |
| `b`, `beqz`, `bnez`; `m.b`, `m.baeqz`, `m.baneqz` | `d`; zero branches test accumulator |
| `beq`, `bneq`, `blt`, `bge`, `bltu`, `bgeu` and `n.` versions | `left register, right register, d` |
| `m.bieqc` | `selector 0..3, d`: selector bit 0 selects equal/not equal, bit 1 selects x/y pair |
| `bxeqc+`, `bxneqc+`, `byeqc+`, `byneqc+` and their `-` variants | `d`; compare the old iterator to its counter, then update it by +1 or -1 regardless of branch outcome |
| `bieqc+`, `bineqc+` and `m.` versions | `x± or y±, d`. The high selector bit picks x/y. The low bit picks increment/decrement. Both outcomes update the iterator after comparing its old value. |
| `m.bteqa`, `m.btneqa` | `t0..t3, d` |
| `push.W`, `pop.W`, `n.push.W`, `n.pop.W` | register |
| `push3`, `pop3` and `n.` versions | register.W, register.W, register.W |
| `extb`, `n.extb` | `destination, source, index` returns bit `index` as 0 or 1. The unsigned 11-bit field holds the index. ZLX-1 faults on values above 31. |
| `sext` | `destination, source, width` with width in bits from 1 through 32 |
| `bcall10`, `blink10` | Even byte displacement from the call, −1024…+1022. Both link to rp. bcall10 also pushes the old rp. |
| `b21`, `bcall21`, `blink21` | Even byte displacement from the call, −2097152…+2097150. High five displacement bits are in the first parcel, followed by the low sixteen. bcall21 pushes old rp, and b21 branches without linking. |
| `get5` | `register, value` from −32…−1 or +1…+32. Selects `getneg` or `getpos`. Plain `get` can also produce zero in one parcel. |
| `inc`, `dec` | `register, magnitude` from 1…32. Two-operand `addi` selects the family by the sign of its delta. |
| `slli`, `srli`, `srai` | Two operands shift the register in place by 1…32 on v7 (1…31 on older targets). The v7 family index is the count minus one. |
| `anda`, `xora`, `ora`, `aand`, `axor`, `aor` | register. A trailing `a` writes ac. A leading `a` writes the register. |
| `j`, `n.j` | One register holding an absolute byte address. An odd target faults. All registers, including `rp`, retain their values. |
| `jlink`, `jcall`, `jret` and `n.` versions | register |

`W` is `8`, `16`, or `32`. `m.ldplus` and `m.stplus` accept only -4, -2, -1, 1, 2, 3, 4, 8 as their increment, matching the current emulator's encoded selector; the operation accesses the old address, then updates the base. The source spelling `ld+a.W [base+bytes]` or `st+a.W [base-bytes]` uses a byte increment, which must be representable by the encoded selector and access width. A bare `+` or `-` means one access unit in that direction. The older brace syntax remains an access-unit compatibility form. `m.ldplus` rejects `ac` as base because it conflicts with its implicit accumulator destination. `jret` copies `ac` to its register operand while jumping through the current rp and restoring the saved 32-bit rp from a four-byte stack slot. These spellings do not imply an ABI.

The C code's comments say stack-relative accumulator operations subtract their offsets, but the implementation adds them; this prototype encodes the raw nonnegative field and does not assume the comment is correct. There may be other implementation discrepancies. Direct form coverage is based on the current enum, decoding and execution switches, not a claim that every operation has been independently emulator-tested. See README for layout, string and image limitations.

## Bundled accumulator moves

Append ` ; amv r` (r receives ac) or ` ; mva r` (ac receives r) to a three-register
ALU operation (including any of the six register comparisons). This selects the
four-byte major. Its second parcel holds destination, move register, right
source, then move direction, in that order from the most significant bit.
A bare major encodes `amv z0`. The move executes first and
forwards its value to either ALU input. Both destinations commit together.
The assembler and emulator reject overlapping nonzero destinations.

For example, with ac = 7 and t1 = 3, `add ac, t0, t1 ; amv t0` leaves
t0 = 7 and ac = 10. Replacing t0 with ac as the move destination would fault.

`addpc rd` writes the address of the addpc instruction plus ac to rd, wrapping at 32 bits.



### Provisional paired transfers (v6)

All four encode as one minor parcel: opcode5, first register5, second
register5, tag1. Source values are captured before any destination is written.

| Syntax | Operation |
|---|---|
| `mv01 rS, rF` | Set a0 and a1 from rS and rF |
| `mv01r rD, rE` | Set rD and rE from a0 and a1 |
| `icx rS, rF` | Set ix and cx from rS and rF |
| `icy rS, rF` | Set iy and cy from rS and rF |

`icx z0, a1` clears ix and copies a1 to cx. Reverse argument moves require
distinct nonzero destinations; z0 may be used to discard either value.


