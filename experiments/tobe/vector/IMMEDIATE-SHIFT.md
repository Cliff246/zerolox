# Immediate comparison and shift additions

No memory changes, no new scalar/lane FP operands, no opcode changes to the
existing W64/V128 inventory. Seven new majors. Existing SHLV/SHRV/SARV,
ROLV/RORV, SHLIV/SHRIV/SARIV/ROLIV/RORIV, FSHV, RSHRV and RSHRIV remain
in place. Do not use V for 128-bit integer shifts; all of these are per lane.

| Major | Form | Size | Bank/semantics |
|---|---|---:|---|
| 0x3c0 | CMP8IV.R | 4B | Unsigned byte, arbitrary REL3, dense R predicate |
| 0x3c1 | CMP8IV.W | 4B | Byte signed/unsigned, rich W comparison |
| 0x375 | CMPIV.R | 6B | Width/signedness, 16-bit literal, REL3 dense R |
| 0x376 | CMPIV.W | 6B | Width/signedness, 16-bit literal, rich W |
| 0x377 | FSHIV | 6B | Two vectors, immediate lane funnel shift |
| 0x3c2 | SATSHLV | 4B | Saturating left shift, per-lane or R/W scalar count |
| 0x3c3 | SATSHLIV | 4B | Saturating left shift, 6-bit immediate count |

## Semantics

V128 supports 8/16/32-bit lanes; V256 may enable 64-bit width code later.
All active result bits are written; unused R predicate bits or W nibbles zero.
REL3 selects LT/EQ/GT (bits 0/1/2); W nibbles contain the actual relation,
bit 3 zero. CMP8IV.R has implicit unsigned interpretation so fits exactly
in 21 payload bits; signed comparisons use CMPIV.R (equality doesn't care
about signedness for a raw byte). CMP8IV.W has an S bit.

CMPIV extends the 16-bit literal signed or unsigned according to S. For 8-bit
lanes the value must be representable in the chosen signed/unsigned lane;
otherwise illegal. No silent truncation. E.g. signed -1 uses IMM=0xffff,
unsigned 255 uses IMM=0x00ff. The compact byte compare interprets all 8 bits
directly. Same compare relation format; no V splat, temporary V register or
mask bank conversion required for a dense result.

FSHIV matches existing W funnel semantics: count modulo lane width,
DIR=0 (A<<n)|(B>>(w-n)), DIR=1 (A>>n)|(B<<(w-n)); truncate to lane;
count zero returns A. SATSHL* clamps the exact integer x*2^count to the
signed/unsigned lane bounds. Count >= lane width saturates any nonzero
input (zero remains zero). No inter-lane carry, no hidden merge. Variable
count CM=0 V unsigned lane, CM=1 full R unsigned, CM=2 full W unsigned;
CM=3 reserved. Count is not masked for saturating shift.

## Verification and benchmark

`python3 formats.py` validates all 298 formats and 65,536 header values.
Compared against the pre-extension CSV: every field, opcode and length of
all 291 existing rows is unchanged. New compact majors occupy family 30;
three 6B forms use spare majors in the existing length range.

`python3 test_immediate_ops.py`: 83,973 encoded-packet value/legality checks
(exhaustive byte input/immediate combinations for unsigned comparisons,
directed and randomized integer widths and shift count modes). This
separate reference model does not implement architectural faults,
interrupts or an execution pipeline.

`cd benchmarks && python3 workload_map.py --optimized --immediate`:
31 workload blocks / 7,936 reference checks. It recognizes constant splats
only when the comparison immediate can represent the exact constant.
Historical benchmark files remain unchanged. New output files use the
-opt-imm suffix.

| Workload | Prior macros | New macros | Prior bytes | New bytes |
|---|---:|---:|---:|---:|
| JSON structural characters | 25 | 13 | 100 | 52 |
| Newline count | 6 | 4 | 24 | 16 |

Counts are encoded V macros plus modeled scalar/setup macros, no return,
not uop or hardware performance. Variable-byte search has a runtime
target and does not change. No 5-byte instructions.
