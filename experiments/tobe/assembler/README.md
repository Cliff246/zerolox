# Zerolox assembler design experiment

Run `python3 experiments/tobe/assembler/assembler.py experiments/tobe/assembler/example.zlx --object /tmp/example.json -o /tmp/example.bin` from the repository root. The output lists selected instruction forms and byte indexes. JSON is the serialized structured object; `assemble()` and `link()` also accept and return Python structures directly. `-o` writes an experimental flat image for the current emulator.

A CMake build stages the R assembler at `build/pyasm`. From the build
directory, run `python3 pyasm csv.asm` (or `py pyasm csv.asm` on Windows)
to create `csv.bin`; `-o` can override the output path. The original
`assembler.py` entry point retains its listing-only behavior without `-o`.

The default target is `zerolox1-emu-v7` (family/index major encoding). See the [wire forms](../../../docs/wire-forms.md) for the parcel layouts. JSON objects record the ISA target and source syntax. Flat images carry no target tag. Reassemble source for the current emulator; older flat binaries are not compatible. Use `--target zerolox1-emu-v6` for the previous encoding, or use `--target zerolox1-emu-v5` or `--target zerolox1-emu-v4` to reproduce those layouts. The former two-operand `m.addi`, `m.slli`, `m.srli`, `m.srai` and `m.get5` spellings drop the `m.` prefix in v4. For an old compact shift by zero, use the three-operand shift with the same source and destination. Select `--target zerolox1-emu-v3` to reproduce v3 images. To reproduce v2 images, use the assembler at commit `f1da029`.

To reproduce images for the original emulator, select `--target zerolox1-legacy-emu-v1`. Existing objects tagged `zerolox1` or `zerolox1-legacy-emu-v1` use that encoding, including the grouped register and six-bit immediate majors. Reassemble source for the default target to run it on the updated emulator. See [docs/instructions.md](../../../docs/instructions.md) for the ISA inventory.

Current source examples:

| Source | Meaning |
| --- | --- |
| `ld t1, [t0, 5]` | Load one byte from the address in `t0` plus five bytes. |
| `lda.16 [t0, 6]` | Load a 16-bit value into the implied accumulator. |
| `ld+a.8 [t4+]` | Load one byte into the accumulator, then advance `t4` by one access unit. |
| `st+a.32 [s0-4]` | Store the accumulator, then move `s0` back four bytes. |
| `beq ix, cx, #target` | Select the compact iterator comparison when its displacement fits. |
| `bxeqc #target` | Explicit compact X iterator and counter comparison. |
| `bxneqc+ #target`, `byeqc- #target` | Compare the old iterator to its counter, then increment or decrement the iterator on either outcome. |
| `get t0, 44` | Select the smallest available immediate load that fits. |
| `ret` | Return with the accumulator as the implied result register. |

The X/Y and equality/inequality iterator aliases share the legacy `bieqc` opcode. Adding `+` or `-` to any of `bxeqc`, `bxneqc`, `byeqc`, or `byneqc` selects the updating opcode family; the older `bieqc+ x+, #target` and `bineqc+ x+, #target` forms remain accepted. Width defaults to 8 bits for memory operations. Address displacements and explicit post-increment amounts count bytes.
For example, `ld+a.32 [a0+8]` accesses the original address and advances
`a0` by eight bytes; `ld+a.32 [a0+]` advances by four bytes.
A bare minus retreats by the access size. The assembler scales an explicit
byte increment into the encoded access-unit selector. Unrepresentable amounts
are rejected. The old brace spelling (e.g. `ld+a.32 [a0{2}]`) and raw
`m.ldplus` operands retain their access-unit meaning for compatibility.

This is a deliberately incomplete syntax, layout and image experiment. It supports `NAME = expression`, labels, `!db`, `!dw`, `!rb`, `%align` and `@jumpto`, move, add, direct `m.geta` and `m.get8`, several load/store forms, and minor unconditional and accumulator-zero branches. `r0` through `r31` are experimental aliases alongside the names in the ISA. Expressions accept decimal, hexadecimal and binary integer literals, size suffixes, `$constant`, `&label`, `#label`, parentheses, `+`, `-`, and `*`. `#` measures from the start of the containing instruction, matching the current emulator's branch PC behavior. The prototype rejects register-offset addressing because no corresponding form has been implemented. The larger `program.zlx` is a syntax exercise, not a defined ABI.

Line comments start with `//`, `/:`, or the existing experimental `;` delimiter. Comment markers inside quoted strings and character literals remain literal text.

Mnemonic records share one pseudo-instruction structure: `operation`, `args`, optional `width`, and `form` (`null`, `m`, or `n`). A null form permits selection; an explicit form constrains it. Direct operations such as `m.adda` retain their own operation name and operand form. The object format is experimental version 2 and does not read version 1 objects. Subtract, shifts, and bitwise operations are also available; their selectable and direct spellings are experimental.

`!db` writes byte-sized values, `!dw` describes 32-bit values, and `{ ... }` groups data elements. `!rb count` reserves exactly `count` zero-filled bytes in the flat image (for example, `!rb 1518` or `!rb $FRAME_CAPACITY`). The count is a nonnegative integer expression resolved during layout; any labels it uses must already be defined. It does not imply alignment. Double-quoted byte strings add a zero byte; single-quoted character literals are one value without a terminator. Plain string source is ASCII with byte escapes. Literal parsing currently uses Python's string escapes, which are not a complete C escape specification; Unicode-prefixed strings, floating point and arbitrary-length bit strings are not implemented. Binary integer literals are supported. The experimental image uses little-endian data and zero-filled gaps and alignment, matching the current emulator's byte order; padding policy is not a finalized language rule. `%align` must precede a label when the label should name the aligned position.

Layout starts with large instruction sizes, reselects forms, and detects repeated states. It is not a complete relaxation algorithm. Forward references in fixed-width data are supported; forward references in layout operations are not, and a size-dependent reference can still fail if fitting a short form requires first assuming the short form itself. `@jumpto` only moves forward. No major unconditional branch is assumed. Direct forms use experimental spellings such as `m.add r1, r2`, `m.adda r1, r2`, and `m.lda.16 [r1, offset]`; `m.ald` and `m.ast` require an explicit `[ac, offset]`.

Zerolox one stores pointers and saved return pointers in four-byte slots. To assemble the retired three-byte forms for an older emulator, use an earlier checkout. The prototype has no cross-file linking, external symbols, or general target configuration. Run `ZEROLOX_EMULATOR=/path/to/ZLX_emu python3 -m unittest discover -s experiments/tobe/assembler -v` to run the emulator integration cases. The emulator runs a specified number of instructions; images have no automatic halt.

See `INSTRUCTIONS.md` for the current complete enum-form inventory, experimental operand spellings, and known emulator ambiguities. Form coverage does not mean every operation has been independently executed in the emulator.

## Experimental ZLX-3 W assembler

See the [v1 instruction reference](../../../documents/plans/zerolox-w-v1.md) for the full wire map.

Use `zlx3_w_exp_v1.py` to assemble R, W, and C instructions in the
same image for the [W instruction bench](../wide/README.md).

```sh
python experiments/tobe/assembler/zlx3_w_exp_v1.py \
  experiments/tobe/wide/programs/fp_nonfinite.zlx --run --trace
```

`--object` writes a JSON object tagged `zlx3-w-exp-v1` with source
syntax `zerolox-wide-source-v1`. Its R instructions use the
`zerolox1-emu-v6` encoding, not the new v7 family allocation. The W wire map remains independent pending its own decoder update. The original `assembler.py` entry point
accepts the existing R targets and their object format. Flat binaries
carry no version tag, so use the W bench's `zlx3` profile for mixed images.
Python tests can also call the raw parcel encoders in
`experiments.tobe.assembler.wide` directly.

| Form | Example |
|---|---|
| Uniform FP with optional status | `fmul.f64 w0, w1, w2, c1` |
| Mixed FP with destination format first | `fadd.mix w0:f32, w1:f64, w2:f64` |
| Sized integer wrap or saturation | `addw.u.sat w0:8hi, w1:8lo, w2:8lo, c1` |
| Compare and carry chains | `cmpw.s w1:16lo, w2:16lo, c1`, `adcw.u w0, w1, w2, c2, c1` |
| Condition branch | `bc c1, 14, #fallback`, `bcm.not c1, 0x0300, #finite` |
| Select by a named C test | `selw w0, w1, w2, c1, overflow` |
| W memory and transfers | `ldw.64 w0, [t0, 8]`, `stw.32 w0, [t0]`, `movein w0, a0`, `movez a0, w0`, `movew w1, w0` |
| C and U access | `cmov t0, c1`, `cmov c2, t0`, `cmov c3, c2`, `cpush c1`, `cpop c1`, `cclr c1`, `rdexc t1` |

Integer operands without a chunk suffix use `64lo`. Carry and borrow
forms name the C output before the C input. FP arithmetic without a
precision suffix defaults to FP32. `#label` is a PC-relative byte
displacement and `&label` is an absolute byte address. R and W
instructions share the same labels, layout, and data directives.



