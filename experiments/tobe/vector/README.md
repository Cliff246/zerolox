# W64 + V128 provisional experiment

Base: `experiments/w-post-fma` at 6d02db36f01909f5babb6eb48e7b1aa37c84a54a. Retain its W instruction inventory and existing W arithmetic/reference. This branch also reapplies the already-tested December 24 whole-register W writeback revision from the W64 full-write experiment: narrow results zero all other bits; explicit widening and true no-write KEEP/guard behavior remain. The old W documentation describing partial writes is superseded by FULLWRITE-AUDIT.md.

V128 is a **format/encoding prototype** and not a complete executable V backend or a merged ISA. No change to master. Numeric width codes 00/01/10/11 = 8/16/32/64. V128 accepts 8/16/32 integer lanes, code 11 reserved; V256 future uses all four. FP fmt2 uses FP8/16/32/64 slots, with generations independently gating support (V128 initially FP32; FP8 format not specified, FP16 future enablement). 32 V registers. R/W/V remain separate banks; R dense one-bit predicate, W packed four bits/lane, C scalar condition. Arena excluded.

## The actual count
All forms are distinct provisional majors. No multiply-by-format or operand-signedness counting. GUARD and POST explicitly use their own majors; the larger comparison forms have dedicated opcodes too. Some operations overlap semantically (e.g. Q compare versus integer same-scale), and 30 candidate rows are marked for investigation. This is a deliberately generous initial reservation, not a decision to implement all 334 operations or claim equivalent frequency. Seven immediate/shift forms and 36 audit/selected-lane/scalar forms extend the original draft without changing its preexisting assignments.

| Size | All forms | Core draft | Candidate |
|---|---:|---:|---:|
| 4 bytes | 158 | 143 | 15 |
| 6 bytes | 130 | 115 | 15 |
| 8 bytes | 46 | 46 | 0 |
| Total | 334 | 304 | 30 |

Conditional/control distinctions: 25 GP, 28 GC/GCR, 35 POST/POSTCMP, 19 numerical W response, 33 comparison, 13 mask, plus masked memory forms counted in memory. FP/Q POST and guards are explicit opcode families rather than ordinary major + opcode prefix.

## Opcode allocation and length

Wire format: 10-bit major at first parcel [15:6], 5 payload bits at [5:1], tag bit [0]=0. Continuations use [15:1] for low 15 bits and [0] for high bit. A 2/3/4-parcel instruction contains 21/37/53 payload bits. Pad reserved bits zero. Each major fixes packet length from first parcel, not fetched operands.

The existing experimental family-remapped W64 frontend has the following space by parcel count (actual R32 v7 header validity plus all remapped W majors; not an official allocation of all reserved holes):
| Parcels | Old unoccupied majors |
|---:|---:|
| 1 | 11 |
| 2 | 16 |
| 3 | 67 |
| 4 | 494 |

The old coarse three-bit length prefix is thus the real constraint, even though there are enough total majors. To preserve the old remapped R and W assignments, V gets new 32-major length families in previously unoccupied blocks:

| Reserved V block range | Length | Active forms | Remaining within blocks |
|---|---:|---:|---:|
| 0x280–0x2ff | 2 parcels | 128 | 0 |
| 0x300–0x37f | 3 parcels | 128 | 0 |
| 0x380–0x3bf | 4 parcels | 46 | 18 |
| 0x3c0–0x3df | 2 parcels | 30 | 2 |
| 0x3e0–0x3ff | 3 parcels | 2 | 30 |

Families 20–23 and 30 are two parcels; 24–27 and 31 three; 28–29 four. All other families retain old length. A 5-bit family lookup decides length (32 entries, 2-bit encoded length). The 10-bit major still selects exact operation. Every known inherited R/W remapped header retains its length. The new V blocks are all unoccupied even under the original canonical W opcode listing; W canonical vs remapped are alternative wire schemes, not two simultaneous decoders. Inherited remapped R/W occupy 436 major slots, V adds 334 = 770 active under this model; 254 are not active (not all are necessarily allocatable; 50 unassigned inside V blocks, 0x220–0x27f reserved for W/scalar growth and other inherited holes). Family 30 has two free compact slots; all eight prior six-byte holes are filled, and family 31 is now a six-byte family with 30 remaining slots. There are also 18 eight-byte V holes. No completely unallocated V family remains; END=0x400 in results.json is the end sentinel, not a legal major. Do not infer unallocated R class patterns are free.

No 5-byte physical instructions currently: every instruction is whole 16-bit parcels. There are 67 of the 130 six-byte formats with 22–29 payload bits that *would* fit 40 bits (11-bit header plus up to 29 payload bits), if the architecture moved to compatible byte-level framing. That's a maximum raw saving of one byte per such instruction; no workload weighting and no claim that 40-bit starts work with the current fetch/parcel system. Do not enable 5-byte ops on this branch without explicitly solving byte alignment, branch targets, cancellation, and predecode. The 32-entry length lookup is proposed and functionally checked, not synthesized or timing-tested.

## Field vocabulary

A/B/E/F/X/D/EBOUND/M/etc are 5-bit register indices unless otherwise specified. Normally A/B/E inputs, D output V, F explicit alternate result, EBOUND comparison operand, X explicit merge base. The operation selects the bank; named R/W transfer and reduction forms have fixed banks. WD is optional/mandatory W condition response output. BASE R pointer; DISP signed byte displacement. W is 2-bit lane width (not register index W); S=integer signed, AS/BS/DS separate source/destination signedness where useful; SAT=clamp rather than wrap. FMT/SF/DF are FP formats; QT is old W Q descriptor (2 width + six fraction bits); only signed Q8/16/32 currently legal. RM 0 nearest-even, 1 toward zero, 2 down, 3 up, 4 U.rm; others reserved. FCVTV/ITOFV/FTOIV: equal width is lane for lane; widening takes source low/high half via HALF for adjacent widths, multi-width ratio must define selected subblock before enabling; narrowing puts resulting lanes low/zero upper (PACK separately combines two). Q shifts/scaling rounded per executed lane with shared descriptor.

GP is simple R-per-lane predicate (K=0; P=0) or old scalar C predicate (K=1, M<8, P chooses P0..P3). GC is W rich per-lane mask (K=0, SEL[3:0] tests any selected bits; SEL[5:4]=0) or old scalar C group selector (K=1, M<8, SEL6). INV applies to test. Lane guard executes true lanes only; Z=1 means zero inactive lanes (X reserved zero), otherwise merge from explicit X. Whole-vector C guard false genuinely no write; X=Z=0 for this case. No inactive numerical status or memory access. When WE=1 output W selected condition group G, inactive W fields zero; WE=0 WD/G zero. GCR always exports WD/G to save a bit. FMAV/Q guarded response forms exceeded 53 payload bits when every feature was included: ordinary GC omits optional response for those where needed, GCR fits for FMAV/QMULV/QDIVV with mandatory response, QMACV combined guarded response remains unallocated. Never silently drop a source or claim a 64-bit form fits if it doesn't.

POST (fresh condition) and POSTCMP (fresh computed value compared with EBOUND) are distinct opcodes. ACT=0 replace with F, 1 negate candidate (typed), 2 explicit keep/merge from F, 3 zero; F reserved zero if not read (2 requires actual base; no destination dependency hidden). Original candidate condition has producer-specific context; POST does not reread/rederive old exceptions. W optional response form is separate from status-local POST. Q15 compact POST uses distinct baked-in correction policy in v-formats.csv. Saturation/native min/relu special operations can be implemented directly without extra architectural mask. Scalar C stays for global predicates; R/W arithmetic already combines masks.

Integer REL3 uses W compare relation choices; FP REL4 selects a relation mask including unordered; rich compare to W emits nibble relation group, composite compare W emits P0 (not relation). Multi-comparison truth tables combine per-lane Boolean results; R/W input selector K chooses bank, unused selector bits zero for dense R. Mask index i maps to R bit i or W nibble i; high unused bits zero on generated values. Mask consumers ignore unused bits; ANY/ALL/count/first/last only count existing lanes. No hidden V predicate register.

Explicit destructive-looking insert is full output with A base. Directional RV/VR/WV/VW use shared A5/D5/width2/mode3/index5/sign1, bank fixed by major. Example directions: mode0 raw scalar extract/insert-at-zero (RV/VR), raw W-half transfer (WV/VW; index0/1); mode1 broadcast RV/WV, typed scalar extract VR/VW; mode2 zero-other-lanes insert RV/WV, index selected; remaining modes reserved until detailed instruction semantics; sign bit used only where sign-extension required. MASKFILLV emits all ones or zero per lane, not arithmetic. OOR modes for table selection and exact exceptional-lane behavior pending. Alignment/byte order/interrupt/fault semantics and exceptions are not implemented here.

## Reproduce & review

`python3 formats.py` generates v-formats.csv (each op, major, fields, bytes, padding, tier, notes), v-formats.md (readable table), family-lengths.csv and results.json. Original R/W occupied header sets retained in inherited-occupancy.json; inherited-w-map.csv supplies canonical→experimental W remapping for integration. V format table deliberately separate from main dispatch. Format packing is field-width only: it does not enforce generation/semantic operand restrictions, reserved individual selector values or operation results.

Executed: 42,752 raw format encode/decode round-trips over every form, 307 reserved-padding rejection checks, 334 length truncation rejection checks, 65,536 first-parcel framing classifications, unchanged length for every recorded inherited major, no collisions. This is format verification only; illegal combinations also appear deliberately in bit-pattern tests. No complete simulator, FPGA, RTL or execution-performance claim. New immediate/shift subset and audit extension also have packet reference models and directed/random value tests; see IMMEDIATE-SHIFT.md and AUDIT-EXTENSION.md. The latter covers all 36 new forms in a finite/default-rounding FP32 subset and integer/bitmask subset (68,279 checks). This is not a final opcode semantics review. The master opcode-review.csv is regenerated by review-map.py. W whole-write directed Python reference suite: 11 tests pass.

Future: implement generation-aware field legality/assembler, compare/v-lane execution, V memory and interrupt transaction model, group lookup in frontend/framer, compare timing against old length prefix, formal/RTL tests; settle atomic operations and exceptional cases separately. No main-branch or existing native decode modification was made by this V proposal.
