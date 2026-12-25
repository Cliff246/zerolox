# W64 whole-destination writeback: architectural reference audit

Changes are restricted to the **copied** `reference/experiments/tobe/wide/zerolox_wide.py` and `zerolox_wide_v2.py`. Encodings, operation lengths, source descriptors, result calculation and status generation are unchanged. This is a semantic change for existing W binaries, not a wire encoding revision. It removes all implicit merging with the old destination. No old archive files were edited.

## Architectural write rules

- Every instruction that produces a W result replaces the full W register.
- Ordinary narrow integer/Q/logical/bit-operation results are zero-extended into the W destination, regardless of their signed interpretation for flags or arithmetic. This includes typed integer move, uniform and mixed widths, guards that execute, products, quotient/remainder operations with a numerical result, Q15/general Q results, integer/FP/Q POST corrections, and narrow BFEXT/BFINS forms.
- Legacy source-chunk descriptors retain their high/low extraction meaning. A legacy high-destination descriptor places the N-bit result in bit positions `[2N-1:N]`; **every other bit is zero**. A chunk spanning outside W remains reserved. No descriptor is removed; this behavior is intentionally different from the old implicit preservation.
- `BFINSW` remains a natural explicit merge: its W[A] source supplies the other bits **within the selected width**. To update one field in an otherwise preserved 64-bit value, choose the 64-bit width and explicitly name that old value as A, potentially aliasing D. It still writes a whole register.
- Architecturally explicit whole-register values remain whole: MOV(EW/IN) and select operations, explicitly signed loads, explicit Q15POST action 0 (whole-register signed widen), normal FP32/64 results, ordinary unsigned loads. FP32 writes zero unused bits as before. Signed loads and explicit widening are **not** narrow writebacks.
- A missed guard, explicit KEEP path, div/rem by zero (integer or Q no-numerical-result rule), branch/compare/predicate/condition operation, stores, and faults do not produce a W destination write. Existing C/U behavior is retained: a missed guard preserves affected state; executed KEEP and no-numerical-result cases still update their documented flags. KEEP leaves **all** of D unchanged via no write, not by re-writing D or merging. Compact add/subkeep, integer POST compare action 2 and Q15POST saturation action 3 needed explicit no-write handling; FP and generalized MOV-POST already had no-write paths. No old-D preservation remains.
- Typed fallback replacement on `addpostx/subpostx` uses the selected destination-width bits of E (as in the old specification), now zero-extending the result. General typed POST action 0 similarly writes the selected-width replacement F. Explicit selection instructions that select a whole W source continue to copy the whole source.

## Implementation audit

| Result path in archived implementation | Copied reference |
|---|---|
| Legacy packed integer writes | Direct full-register assignment of positioned result; no D read |
| Narrow typed arithmetic and conversions | Shared `write_result` with selected mask and full assignment |
| Bit operations and bitguard execution | Shared `write_result`; no old masking merge |
| Uniform MUL/DIV/REM, mixed guarded variants | Shared full write for numerical result; no write for zero divisors |
| Q15/QPOST/general Q | Full assignment, explicit signed widening preserved, saturation KEEP does not write |
| Fixed POST and compare POST | Full numerical or typed replacement write; true no-write KEEP |
| General MOV-POST and mixed FP guards | Existing no-write guards/KEEP; full numerical assignment |
| FP32/64 arithmetic, unary, binary, conversions, FMA and FP POST | Existing complete result; zero high FP32; removed pointless destination read for the FP POST KEEP path |
| W loads/transfers and selection | Existing complete signed/unsigned/raw result or full W source |
| R/C-only state and memory stores | Unchanged |

Static search of both W interpreter files confirms there is no `write_low` merge helper or inline old-D read-and-preserve write remaining. The destination is read only when it is explicitly a source (including operand aliases). This audit is not a proof of all encoding legality, a full CPU/R32 harness, an RTL equivalence result or an interrupt implementation.

## Directed validation

```sh
cd reference
python test_fullwrite.py
```

11 unittest groups pass. They exercise actual encoded V2 parcels (or the inherited direct wire forms), poison the D upper bits and instrument register accesses to ensure successful result instructions commit exactly one full register value and no-write actions issue zero W writes. Coverage includes all supported typed widths 8/16/24/32/48/64 and invalid width rejection; legacy high-position result semantics and high-source extraction; uniform and guarded integer/product/division results and zero-divisor handling; integer POST/KEEP and typed replacements; Q15 corrections, Q guard operations and zero divisor; explicit width-limited bitfield operations including 64-bit BFINS; FP32 FMA/guards/POST and generalized MOV-POST corrections; explicit full-W select and signed/unsigned W loads with store behavior.

The test log is `fullwrite-reference-test.log`. The older preserved partial-register differential oracle is no longer valid when it deliberately observes the overwritten neighboring chunks (e.g. packed invert); code relying on those semantics needs migration.
