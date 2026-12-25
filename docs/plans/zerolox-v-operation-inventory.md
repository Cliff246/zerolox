# Zerolox V128 / V256 operation inventory
December 24, 2026 — proposed first operation freeze, no permanent opcode assignments.
This supersedes the earlier notepad's FP format-selector assumption and its assumption of no Q SIMD family. The main ISA and old notepad are otherwise unchanged.

## Format and register contract

32 V registers, V128 attached to R32/W64; V256 attached to R64/W128. The arena is a distinct bulk/tile numerical engine; V retains lane manipulation, per-lane conditions and low-latency inline computation. W remains the wide scalar and bit-manipulation engine. No 128-bit numerical V lane, whole-V integer shift or global vector length/type state.

| 2-bit code | Integer/bit width | FP format slot | V128 lanes | V256 lanes |
|---|---:|---|---:|---:|
| 00 | 8 | FP8 | 16 | 32 |
| 01 | 16 | FP16 | 8 | 16 |
| 10 | 32 | FP32 | 4 | 8 |
| 11 | 64 | FP64 | illegal | 4 |

These are encoding slots and structural lane counts. Generation-specific availability remains gated; the earlier generation timeline only enabled FP32 in V128 and FP16 in the 2008 V256 revision. No specific FP8 encoding or exception/rounding contract is yet chosen. FP8 variants cannot be silently interchanged. FP128 remains scalar W128. Integer signedness is separate from width where relevant. For Q use W's 8-bit width+fraction descriptor (two width bits and six fraction bits); existing Q reference only implements signed widths 8/16/32, so Q64 requires an implementation extension.

With 1024 possible major opcodes the goal is a strong operation set, not minimum opcode count. Named entries below are semantic operations, not a one-to-one allocation of majors (e.g. min/max, saturation, signedness, low/high and rounding can be encoded as variant controls). The names and encoding directions are proposals, not assembler syntax.

## 1. Working V operation list
**Core** = put on the first V implementation list; **Candidate** = design/measure before assigning the major. Expensive core operations may be multicycle routines.

| Class | Core operations | Candidate or implementation note |
|---|---|---|
| Integer lane arithmetic | ADDV, SUBV, NEGV, ABSV, MULV (low), MULHIV, DIVV, REMV, CMPV, MINV, MAXV, ABDIFFV | ADCV/SBBV if lane carry use warrants; independently signed mixed products as needed |
| Integer range | Saturating ADDV/SUBV/NEGV/ABSV; signed-to-unsigned and unsigned saturation | Saturating MAC, multiplication overflow correction; average (rounded or floor) for pixels |
| Multiply and accumulation | MACV, widening MULLV/MULHV, widening MACLV/MACHV, grouped DOTV | Mixed signedness; grouped multiply-add and widening grouped dot |
| FP arithmetic | FADDV, FSUBV, FMULV, FDIVV, FMAV, FSQRTV, FMINV, FMAXV, FNEGV, FABSV, FCMPV, FROUNDV | FRECIPV, FRSQRTV, FREMV, FMODV as defined multicycle ops; fused sign variants; widened FMA, DOTV |
| Fixed point | QMULV, QDIVV, QMACV, QRESCALEV (round/shift), Q15 multiply/POST variants | Q64 extension; rounded high multiply and Q narrowing; QADD/SUB/NEG/ABS/CMP/MIN/MAX are signed integer aliases when scale matches |
| Conversion | ITOFV, FTOIV, FCVTV, EXTLV, EXTHV, PACKV (truncate, round, sat), signed-to-unsigned PACKV | mixed-precision formats and saturation/NaN behavior explicit |
| Boolean | ANDV, ORV, XORV, NOTV, ANDNV, ORNV, XNORV, LOG3V | LOG3 truth table uses same basic W mechanism |
| Shift/rotate | SHLV, SHRV, SARV, ROLV, RORV; FSHV; rounded shifts | scalar/immediate, broadcast or per-lane shift count; overshift policy from W |
| Bit counts | POPCNTV, CLZV, CTZV, CLSV, REVBITV, REVBYTEV | lane bit reversals; horizontal popcount separately |
| Bit tests | BSETV, BCLRV, BTOGV, BGETV, BTESTV, MASKTESTV | BFEXTV/BFINSV, carryless multiplication and bit deposit/extract candidates, not whole-V wide bitfields |
| Move and insert | MOVV, RV (R→V), VR (V→R), WV (W→V), VW (V→W), SPLATV, INSERTV, EXCHV | four directional majors with 11 option bits, explicit base for inserts; raw W halves legal independent of numerical lanes |
| Structured lane routing | ZIPV.lo/hi, UZPV.even/odd, TRNV.even/odd, JOINV.lo/hi, ALIGNV, REVERSEV, ROTLANEV | common immediate lane shuffles; single-dest exchange vs two-dest swap distinct |
| Arbitrary lane routing | PERMV, PERM2V, TBLV byte lookup | full-width indexed path, not restricted to 128-bit blocks; define out-of-range index |
| Predicate/mask | CMPV/FCMPV to R dense mask or W rich mask, SELECTV, mask compress/expand, ANY/ALL/NONE/COUNT/FIRST/LAST | local POST, guard, multi-comparison predicate sequences; pattern test; R/W do mask Boolean work |
| Conditional execution | MOVPOSTV, ADDPOSTV, SUBPOSTV, MULPOSTV, FP/Q counterparts worth implementing; guarded DIV/REM/SQRT/RECIP and typical masked arithmetic | Nonzero/zero/overflow/saturation/compare-bound responses; avoid Cartesian product of all ops/conditions; independent explicit merge/zero forms |
| Horizontal | PAIRADDV, PAIRMINV, PAIRMAXV, widening pairwise ADD, SUMV, MINREDV, MAXREDV, ANDREDV, ORREDV, XORREDV, POPCNTREDV, DOTREDV, SADREDV | numerical scalar result goes to W principally; counts/mask first/last to R; prefix scan and compress/expand lanes worth investigating |
| Memory | LDV, STV, LDSPLATV, LDLANEV, STLANEV; masked contiguous loads/stores | gather/scatter, compress store/expand load candidates; not commit fault semantics yet |

### Semantics not to lose as V grows
- Full V destinations; for a masked merge or single-lane insert, an actual input base, not implicit partial writes (whole-instruction scalar guard is a genuine no-write).
- R dense one-bit masks; W rich nibble masks from the existing ALU's selected group (relation, producer-specific numeric/exception, classification, predicate). With 8-bit lanes, the dense mask occupies half of R and the rich mask fills W. V compare can directly produce R/W. Numeric results need not force mask materialization.
- POST consumes computed candidate flags locally or compares against a bound, then corrects before commit. Preserve original candidate flags unless specifically redefined. SELECT chooses already-computed values; true lane guard suppresses execution and inactive-lane floating-point status. Separate integer division/fault/memory policy.
- FP sticky exceptions OR across executed lanes. Numeric reduction to W; FP reduction ordering, NaN/zero and rounding explicitly defined. Widened sum fits W; full dot can exceed W, so specify overflow or saturation.
- Widening selects lower/upper half of source elements (not high/low product bits); V128 8→16 and 16→32, V256 adds 32→64; 64→128 illegal in V. Mixed FP widened accumulation and source-half selection similarly explicit.
- Fix uniform signed Q policy, scaling and rounding, before implementing QMAC. Rounding once after an exact accumulation differs from rounded products summed separately. W Q has configurable rounding and saturation, not old T4 sentinel behavior; Q comparisons/additions with unequal scales need explicit conversion.
- Whole vector bitwise operations are fine, but all numerical shifts/funnels/rotates stop at lane boundaries. Whole-vector lane rearrangement is distinct.
- V128/V256 fixed width, 32 registers. No promise of one physical lane per element or single-cycle operations. Interrupt boundary completes macro or never occurred; faults and external atomicity separate. Don't reproduce the implicit partial writes from old W.
- FP8 slot is not an FP8 spec. Need exponent, significand, encoding of nonfinite/zero/subnormal values and when the generation enables it. W FP16/FP128 companions are reserved, not evidence of functional implementation.

## 2. Field reuse and the two-bit FP change

Normal two-parcel payload is 21 bits (3 parcels = 37, 4 = 53). Shared W field extraction where possible; a V major can select the bank and operation. No permanent opcode assignment.

| Example form | Payload bits | Notes |
|---|---:|---|
| Integer binary, A5 B5 D5 width2 signed1 C3 | 21 | Same as W addwu family; V may reinterpret C3 for a scalar summary or reserve it; W response form separate |
| FP binary, A5 B5 D5 fmt2 C3 | 20 | One other bit; if adding explicit rounding2 too, 22 bits requires a different form/longer instruction |
| FP FMA, A5 B5 E5 D5 fmt2 | 22 | Three parcels, or explicit accumulator D form (three registers); previous one-bit W FP FMA template cannot fit as four-register 32-bit with fmt2 |
| FP compare mask, A5 B5 D5 fmt2 rel4 | 21 | D bank chosen by major or another format; compact direct mask production |
| Cross-bank V move, A5 D5 options11 | 21 | Separate RV/VR/WV/VW majors, directional controls |
| Packed mask SELECT, A5 B5 D5 M5 width2 test4 invert1 | 27 | Three parcels; R dense form may also use mask type controls |
| Q type | width2 fraction6 | 56 valid widths/fractions in current W Q reference; Q64 adds 64 further choices if implemented |

This is an extraction map, not measured density/performance, nor resolved C/summary encoding. V bitwise uniform lanes use width2 rather than W's full width3. W extended-payload forms can still be reused for legal mixed-lane widths; the four-register two-bit FMA constraint is a concrete exception to exact compact reuse.

## 3. Exhaustive current W form review
Source: existing w-v-format-audit/w-form-inventory.csv (it includes canonical W and legacy opcode aliases plus reserved W128 FP companions). Each spelling mapped exactly once; alias entries counted separately when reporting rows.

Audit: 173 opcode rows, 164 distinct spellings; 159 reference-form rows and 14 reserved W128 rows. Counts by proposal: INHERIT 49, ADAPT 105, W/R ONLY 11, DEFER 8. These are inventory rows, not actual allocated V majors.

| W family | Actual W names | Decision | V translation | Notes |
|---|---|---|---|---|
| Integer lane arithmetic | addwu, subwu, negwu, abswu, cmpwu, mullowu, mulhiwu, divwu, remwu | INHERIT | ADDV SUBV NEGV ABSV CMPV MULV MULHIV DIVV REMV | Uniform two-bit width, signed control; exceptional-lane policy must be specified. |
| Mixed scalar integer | addw, subw, negw, absw, cmpw | ADAPT | Uniform V forms; explicit widen/narrow forms | W independent sized operands become explicit widening/narrowing or conversion; no arbitrary 24/48/96/128-bit numeric lanes. |
| Carry chains | adcw, sbbw | DEFER | Candidate ADCV/SBBV with explicit lane carry-in/out | W remains the scalar multiword path. Do not implicitly carry between lanes. |
| Integer guarded | addgp, subgp, neggp, absgp, addgc, subgc, neggc, absgc, mullogp, mulhigp, divgp, remgp, mullogc, mulhigc, divgc, remgc | ADAPT | Guarded lane arithmetic; W/R predicates; mixed widening forms | C scalar guard may remain whole-vector; lane predicates distinct. Do not duplicate every GP/GC major. |
| Integer correction | addkeepw, subkeepw, addpostx, subpostx, addpostcmp, subpostcmp, negpostcmp, abspostcmp | ADAPT | SAT; POSTV; explicit merge | Per-lane correction on fresh result or compare bound, never implicit partial V write. |
| Floating arithmetic | fadd, fsub, fmul, fdiv, fsqrt, fma, fmamix, ffused, faddpos, funary, fbinary | INHERIT | FADDV FSUBV FMULV FDIVV FSQRTV FMAV FFUSEDV FRECIPV FRSQRTV FROUNDV FNEGV FABSV FREMV FMODV FMINV FMAXV | FP fmt2; faddpos-like clamp belongs in POST/relu; signed fused variants share control; widening FMA requires defined lane-half selection. |
| Floating comparison and conversion | fcmp, fcmpm, itof, ftoi, fcvt | ADAPT | FCMPV ITOFV FTOIV FCVTV | Compare exports R/W; conversion reshapes lanes explicitly; FP8/FP16 semantics and generation gates open. |
| Floating guarded | faddgp, fsubgp, fmulgp, fdivgp, fsqrtgp, frecipgp, frsqrtgp, faddgc, fsubgc, fmulgc, fdivgc, fsqrtgc, frecipgc, frsqrtgc | ADAPT | Masked forms, zero or explicit merge | Inactive lanes do not execute numerical operation or contribute status. |
| Floating correction | fmulpost, faddpost | ADAPT | POST variants of FMULV FADDV | Test fresh result or compare bound, preserve original candidate status except as specified. |
| Fixed point | qmul15, qmul15post, qcmpw, qmulgp, qdivgp, qmulgc, qdivgc, qmovpost | ADAPT | QMULV QDIVV QCMPV QPOSTV | Reuse W rounding, explicit saturation and Q descriptor; V Q64 extension not implemented; Q1.15 common short form or alias. |
| Boolean | andw, orw, xorw, notw, andnw, ornw, xnorw, log3w | INHERIT | ANDV ORV XORV NOTV ANDNV ORNV XNORV LOG3V | Full register bitwise or lane-local flags as mode; LOG3 arbitrary truth table. |
| Shift and rotate | shlw, shrw, sarw, rolw, rorw, fshw | INHERIT | SHLV SHRV SARV ROLV RORV FSHV | Lane shifts independent; funnel from corresponding lanes, not whole vector; common and per-lane counts. |
| Bit counts and reversal | clzw, ctzw, popcntw, clsw, revbitw, revbytew | INHERIT | CLZV CTZV POPCNTV CLSV REVBITV REVBYTEV | Within each lane, not whole-V reversal; separate REVERSEV for lane order. |
| Lane bit operations | bsetw, bclrw, btogw, bgetw, btstw, masktstw | ADAPT | BSETV BCLRV BTOGV BGETV BTESTV MASKTESTV | Bit extraction/test may generate a dense R predicate or rich W group; bit index semantics per lane. |
| Complex bitfields | bfextw, bfinsw, clmullow, clmulhiw, bdepositw, bcompressw | DEFER | Candidate BFEXTV BFINSV CLMULV CLMULHIV BDEPOSITV BCOMPRESSV | W remains extensive scalar bit manipulation path; promote lane forms if workload justifies; BCOMPRESS is not lane compaction. |
| Predicate generation | pcmpw, pcmpf, pcmpwx, pcmp3w, pcmp3f, pcmp4w, pcmp4f, pcmpcw, pcmpcf, pchainw, pchainf | ADAPT | CMPV FCMPV; candidate chained comparison/compare-and-mask | R dense/W rich mask; multi-comparison variants should start in decompositions or proven fused use. |
| Predicate consumption | selp, selm, selpat, selw | ADAPT | SELECTV; pattern-test variant | R dense mask or W nibble group, not implicit scalar C predicate per lane. |
| Bitwise guard | bitguardw | ADAPT | Shared masked bitwise forms | Reuse guard policy as warranted rather than separate per-operation matrix. |
| MOV-POST | movpostw, fmovpost | ADAPT | MOVPOSTV/typed POST | A separate move/result correction form may be useful; no old destination read implicitly. |
| Condition scalar control | pbool3, pbool2m, bc, bcm, bcmg, bcpat, cclr, cpush, cpop, cmov, rdexc | W/R ONLY | R/W mask ALU, scalar C branches, exception readback | V produces lane data/response; no duplicate architectural C file or vector branches. |
| Memory and moves | ldw, stw, movew, movez, movein, movwt, ldsw, ldwx, stwx | ADAPT | LDV STV MOVV and four R/W directional transfers | V full writes; explicit insert merge; vector memory fault policy requires separate design. |
| Reserved W128 companions | fadd.f16/f128, fsub.f16/f128, fmul.f16/f128, fma.f16/f128, fdiv.f16/f128, fsqrt.f16/f128, faddpos.f16/f128, fmulpost.f16/f128, pcmp4f.f16/f128, pchainf.f16/f128, itof.f16/f128, ftoi.f16/f128, funary.f16/f128, fbinary.f16/f128 | ADAPT | Unified V fmt2 where legal | FP128 remains W; FP16 slot only when enabled. |

## 4. Workload-directed priorities
Previous V workload lab sampled 30 distinct application blocks: 82 arithmetic/FMA semantic operations; 32 routing/move; 33 compare/mask/select; 19 widen/pack; 8 reductions; 7 bitwise/shift/bitcounts. Counts are static semantic decompositions, not execution frequencies. Production-library sample independently found routing, broadcast, comparison and FMA in many bodies; no performance claim.

- Text/character: byte compare, range classify, mask count/first/last, table lookup and byte permute.
- Graphics/image/codec: zip/unzip, widening MAC, rounded shifts, saturating packs, average, absolute difference/SAD, lane broadcast and swizzle.
- DSP: Q15 multiplication, rounded saturating narrowing, widening MAC, pairwise and dot reduction.
- FP numerical/graphics: FMA, broadcast, widening accumulation, reciprocal/sqrt/div, min/max, conversion.
- T4 rich conditions: result correction, guard, local exception-derived predicates. Previous lane test passed 196,608 result comparisons; eager select produced extra lane flags in 3,405/4,608 guarded-workload cases (2,196 differed even in aggregate flags). This proves the semantic distinction, not measured performance.
- Future candidate evaluations: compress/expand, prefix scan, gather/scatter, specialized CLMUL and bit deposit/compress. Arena handles large-scale bulk math.

## 5. Mask and condition working proposal

Keep R dense masks and W packed ALU condition groups as two representations, rather than introduce a new mask-register file. The scalar C file remains 16-bit condition records with whole-instruction control and optional scalar summaries; not a per-lane predicate file.

| Numeric lanes at width 8/16/32/64 | V128 | V256 |
|---|---|---|
| Lane count | 16/8/4/illegal | 32/16/8/4 |
| Dense predicate bits in R | 16/8/4/illegal | 32/16/8/4 |
| Rich condition bits in W | 64/32/16/illegal | 128/64/32/16 |

Lane i maps to R bit i or W nibble i. Generated masks clear all unused high bits. Consumers consider only lane-count bits/nibbles for their width; ALL tests all actual lanes, not all bits in the scalar register. Mask bit order stays the same across operation families.

Four existing groups from each lane's ALU condition records:
- P0..P3 (predicate group; meaningful only for a producing operation defining it)
- relation: LESS, EQUAL, GREATER, UNORDERED
- integer ZERO, NEGATIVE, CARRY, SIGNED_OVERFLOW / FP INVALID, DIVZERO, OVERFLOW, UNDERFLOW / Q contextual status
- FP NAN, INF, SUBNORMAL, INEXACT (Q INEXACT contextual alias)

One W export selects one group, not all 16 bits of every lane. This matches existing ALU production and avoids an architectural C record for each lane. No architectural context tag: instruction and programmer/compiler track group meaning.

| Capability | Proposed operation family | Effect |
|---|---|---|
| Compare to dense | CMPV.R / FCMPV.R | evaluate chosen relation, emit one bit per lane |
| Compare to rich | CMPV.W / FCMPV.W | emit all four comparison relation flags per lane |
| Numerical status response | ADDV.RESP, MULV.RESP, etc. with a W output | optional V result plus selected W condition group; exact multi-destination format TBD, not compulsory on every op |
| Packed W condition to R | MTEST or MASKCOMP | per-nibble hit = (nibble AND selected 4-bit mask) != 0, with optional inversion; optional separate pattern CARE/EXPECTED match |
| Dense R to W group | MASKEXP | expand bit i into selected nibble pattern or zero (pattern explicit) |
| Dense R or W condition to V | MASKFILLV | fill true lanes with all ones, false zero; no implication of numeric arithmetic |
| V to dense R | MASKGETV | lane sign/selected-bit/nonzero extraction; avoid conflating raw bit sign with FP negative relation |
| Select | SELECTV.R / SELECTV.W | choose A or B at each lane; W uses specified nibble hit; cannot suppress already executed arithmetic/status |
| Guard | masked arithmetic/memory variants | inactive lane has no numerical execution/status or memory access (memory fault semantics still need a contract); zero or explicit merge operand |
| POST | local producer correction | use fresh candidate's flags or compare-bound before committing; do not force mask export |
| Scalar reductions | ANY/ALL/NONE/COUNT/FIRST/LAST | R and W existing ALU+condition or selected compact reduction; dense mask/count naturally goes R, rich mask logic remains W |

R and W already provide ordinary Boolean AND/OR/XOR/NOT, popcount and bit tests, so no need to clone those into a vector mask file. On a rich mask, bitwise NOT in W may set unused fields but later consumers ignore them; generated masks themselves zero upper bits. MASKCOMP is not lane-compaction: it extracts predicate decisions, whereas COMPRESSV packs selected vector elements. Compress/expand data vectors are separate useful workloads.

Start with direct dense compare and W relation export, SELECT consuming either, packed test/compress and expand, and optional numeric status export/POST. Preserve whole-vector scalar C guard and define lane-guard forms where needed; e.g. FP divide requires real inactive-lane suppression, not eager selection. Encoding option: compact compare A5 B5 D5 width2 rel3 signed1 fits 21 payload bits; when FP, A5 B5 D5 fmt2 rel4 fits the same budget, with major selecting R or W and rich forms using the unused relation field differently. R/W masked SELECT may share field extraction but a bank selector or distinct major needs assigning. No commitment to encoding, new physical RF ports or timing. Explicit V+W response and multi-destination retire require backend verification.

## 6. W follow-up
W still benefits from richer R↔W transfer/extract/broadcast/concat forms; scalar min/max/absolute difference, full-width integer MAC and fixed-point MAC/rescale, 64-bit Q descriptor implementation, clearer saturation/rounding, and completion of W128 FP formats. These are candidate gaps in the audited snapshot, not new work done here. W128 does not imply all W128 arithmetic/FP formats already have a backend.

This is an operation inventory and semantic recommendation. No V RTL, opcode allocation or new functional implementation was produced here. Existing W and earlier test artifacts are unchanged.
