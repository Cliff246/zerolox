# ZLX-3 provisional combined ISA inventory

Zerolox is one evolving ISA. ZLX-3 inherits ZLX-1 R32 instructions
and adds W64/C/U forms; it does not replace R. ZLX-2 is the intended
intermediate baseline, but its additional instructions are not yet
merged or counted here. All W opcode assignments remain provisional.

R encodings follow [master wire forms](../wire-forms.md); see the
[W/C field layouts](zerolox-w-v2.md) for the added forms.

| Family | Active wire forms |
|---|---:|
| R ordinary majors | 56 |
| R one-parcel major classes | 7 |
| R minors | 28 |
| R subtotal | 91 |
| W/C/U majors | 156 |
| W transfer minors | 3 |
| W/C/U subtotal | 159 |
| **Combined** | **250** |

Each major/class/minor counts once; type selectors, FP aliases, and
operand-dependent mnemonic aliases do not add encoded forms.
Reserved/retired slots and the fourteen future FP majors are excluded.

## Encoding-space occupancy

Major headers use ten opcode bits plus the family tag. Compact major
classes each consume one entire 32-value block in the ten-bit space.
Minor headers use five opcode bits plus the family tag.

| Space | Slots |
|---|---:|
| Ordinary major assignments | 212 / 1024 |
| Major slots occupied by compact classes | 224 / 1024 |
| Active major slots (including classes) | 436 / 1024 (42.58%) |
| Retired/reserved ordinary majors | 17 |
| Unallocated major slots | 571 |
| Active minor slots | 31 / 32 |
| Unallocated minor slots | 1 |

Major slots in active class blocks include operand-dependent reserved
patterns; the block is not available for unrelated major opcodes.

## Inherited R ordinary majors

| 10-bit opcode | Operation |
|---|---|
| 0x00 | ld |
| 0x01 | st |
| 0x02 | push8 |
| 0x03 | push16 |
| 0x04 | push32 |
| 0x06 | pop8 |
| 0x07 | pop16 |
| 0x08 | pop32 |
| 0x0a | get16 |
| 0x0b | get32 |
| 0x0c | addi |
| 0x0d | bneq |
| 0x0e | beq |
| 0x0f | blt |
| 0x10 | bge |
| 0x11 | bltu |
| 0x12 | bgeu |
| 0x13 | jlink |
| 0x15 | jcall |
| 0x16 | jret |
| 0x17 | add |
| 0x18 | sub |
| 0x19 | sll |
| 0x1a | srl |
| 0x1b | sra |
| 0x1c | xor |
| 0x1d | or |
| 0x1e | and |
| 0x1f | slli |
| 0x20 | srli |
| 0x21 | srai |
| 0x22 | xori |
| 0x23 | andi |
| 0x24 | ori |
| 0x25 | sext |
| 0x26 | anda |
| 0x27 | xora |
| 0x28 | ora |
| 0x29 | aand |
| 0x2a | axor |
| 0x2b | aor |
| 0x2c | clt |
| 0x2d | cge |
| 0x2e | cltu |
| 0x2f | cgeu |
| 0x30 | ceq |
| 0x31 | cneq |
| 0x32 | j |
| 0x33 | andn |
| 0x34 | extb |
| 0x35 | bcall21 |
| 0x36 | blink21 |
| 0x37 | b21 |
| 0x38 | addpc |
| 0x39 | push3 |
| 0x3a | pop3 |

## Inherited R major classes

| 5-bit opcode | Operation |
|---|---|
| 0x02 | inc |
| 0x03 | dec |
| 0x04 | shift_left |
| 0x05 | shift_right |
| 0x06 | shift_arith |
| 0x07 | get_pos |
| 0x08 | get_neg |

## Inherited R minors

| 5-bit opcode | Operation |
|---|---|
| 0x00 | move |
| 0x01 | add |
| 0x02 | adda |
| 0x03 | sub |
| 0x04 | geta |
| 0x05 | get8 |
| 0x06 | b |
| 0x07 | baeqz |
| 0x08 | baneqz |
| 0x09 | lda |
| 0x0a | ald |
| 0x0b | sta |
| 0x0c | ast |
| 0x0d | stsa |
| 0x0e | ldsa |
| 0x0f | ld_plus |
| 0x10 | st_plus |
| 0x11 | bieqc |
| 0x12 | bteqa |
| 0x13 | btneqa |
| 0x14 | bieqc_update |
| 0x15 | bineqc_update |
| 0x19 | blink10 |
| 0x1a | bcall10 |
| 0x1b | mv01 |
| 0x1c | mv01r |
| 0x1d | icx |
| 0x1e | icy |

## W transfer minors (master name and bench alias)

| 5-bit opcode | Operation |
|---|---|
| 0x16 | mvw (movew) |
| 0x17 | wmv (movez) |
| 0x18 | wmvw (movein) |

## W/C/U ordinary majors

| 10-bit opcode | Operation | Parcels |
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
| 0x142 | addwu | 2 |
| 0x143 | subwu | 2 |
| 0x144 | negwu | 2 |
| 0x145 | abswu | 2 |
| 0x146 | cmpwu | 2 |
| 0x147 | pcmpw | 2 |
| 0x148 | pcmpf | 2 |
| 0x149 | pcmpwx | 3 |
| 0x14a | pcmp3w | 3 |
| 0x14b | pcmp3f | 3 |
| 0x14c | pcmp4w | 3 |
| 0x14d | pcmp4f | 3 |
| 0x14e | pcmpcw | 3 |
| 0x14f | pcmpcf | 3 |
| 0x150 | pbool3 | 3 |
| 0x151 | pbool2m | 3 |
| 0x152 | selp | 2 |
| 0x153 | selm | 3 |
| 0x154 | selpat | 3 |
| 0x155 | bcmg | 3 |
| 0x156 | bcpat | 3 |
| 0x157 | pchainw | 3 |
| 0x158 | pchainf | 3 |
| 0x159 | bitguardw | 3 |
| 0x15a | addkeepw | 2 |
| 0x15b | subkeepw | 2 |
| 0x15c | addpostx | 3 |
| 0x15d | subpostx | 3 |
| 0x15e | fma | 2 |
| 0x15f | fmamix | 4 |
| 0x160 | andw | 2 |
| 0x161 | orw | 2 |
| 0x162 | xorw | 2 |
| 0x163 | notw | 2 |
| 0x164 | andnw | 2 |
| 0x165 | ornw | 2 |
| 0x166 | xnorw | 2 |
| 0x167 | shlw | 2 |
| 0x168 | shrw | 2 |
| 0x169 | sarw | 2 |
| 0x16a | rolw | 2 |
| 0x16b | rorw | 2 |
| 0x16c | clzw | 2 |
| 0x16d | ctzw | 2 |
| 0x16e | popcntw | 2 |
| 0x16f | clsw | 2 |
| 0x170 | revbitw | 2 |
| 0x171 | revbytew | 2 |
| 0x172 | bsetw | 2 |
| 0x173 | bclrw | 2 |
| 0x174 | btogw | 2 |
| 0x175 | bgetw | 2 |
| 0x176 | btstw | 2 |
| 0x177 | masktstw | 2 |
| 0x178 | bfextw | 3 |
| 0x179 | bfinsw | 3 |
| 0x17a | fshw | 3 |
| 0x17b | log3w | 3 |
| 0x17c | clmullow | 2 |
| 0x17d | clmulhiw | 2 |
| 0x17e | bdepositw | 2 |
| 0x17f | bcompressw | 2 |
| 0x180 | addgp | 3 |
| 0x181 | subgp | 3 |
| 0x182 | neggp | 3 |
| 0x183 | absgp | 3 |
| 0x184 | addgc | 4 |
| 0x185 | subgc | 4 |
| 0x186 | neggc | 4 |
| 0x187 | absgc | 4 |
| 0x188 | addpostcmp | 3 |
| 0x189 | subpostcmp | 3 |
| 0x18a | negpostcmp | 3 |
| 0x18b | abspostcmp | 3 |
| 0x18c | faddpos | 2 |
| 0x18d | fmulpost | 3 |
| 0x18e | qmul15 | 2 |
| 0x18f | fdiv | 2 |
| 0x190 | fsqrt | 2 |
| 0x1a0 | ffused | 3 |
| 0x1a1 | funary | 2 |
| 0x1a2 | fbinary | 2 |
| 0x1a5 | faddpost | 3 |
| 0x1a6 | qmul15post | 2 |
| 0x1a7 | mullowu | 2 |
| 0x1a8 | mulhiwu | 2 |
| 0x1a9 | divwu | 2 |
| 0x1aa | remwu | 2 |
| 0x1ab | mullogp | 3 |
| 0x1ac | mulhigp | 3 |
| 0x1ad | divgp | 3 |
| 0x1ae | remgp | 3 |
| 0x1af | mullogc | 4 |
| 0x1b0 | mulhigc | 4 |
| 0x1b1 | divgc | 4 |
| 0x1b2 | remgc | 4 |
| 0x1b3 | qcmpw | 2 |
| 0x1b4 | faddgp | 3 |
| 0x1b5 | fsubgp | 3 |
| 0x1b6 | fmulgp | 3 |
| 0x1b7 | fdivgp | 3 |
| 0x1b8 | fsqrtgp | 3 |
| 0x1b9 | frecipgp | 3 |
| 0x1ba | frsqrtgp | 3 |
| 0x1bb | faddgc | 4 |
| 0x1bc | fsubgc | 4 |
| 0x1bd | fmulgc | 4 |
| 0x1be | fdivgc | 4 |
| 0x1bf | fsqrtgc | 4 |
| 0x1c0 | frecipgc | 4 |
| 0x1c1 | frsqrtgc | 4 |
| 0x1c2 | movpostw | 3 |
| 0x1c3 | fmovpost | 3 |
| 0x1c4 | qmovpost | 3 |
| 0x1c5 | qmulgp | 3 |
| 0x1c6 | qdivgp | 3 |
| 0x1c7 | qmulgc | 4 |
| 0x1c8 | qdivgc | 4 |
| 0x1c9 | movwt | 2 |
| 0x1ca | ldsw | 2 |
| 0x1cb | ldwx | 3 |
| 0x1cc | stwx | 3 |

