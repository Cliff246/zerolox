# ZLX-3 W/C v2: assembly workload review

All 110 primary programs and the 29 matched decompositions, decoded from
the same instruction bytes as the executable suite. This is deliberately
temporary **review syntax**, destination first for numeric work, C outputs
as arrows, symbolic relation and truth masks. It is not yet accepted by
the assembler. Comments show byte offsets and raw 16-bit parcels in fetch
order (little endian inside each parcel). Labels are reconstructed from
branch targets. Constants and incoming operands are preloaded, as in the
benchmark. No return/ABI overhead. Cases below are illustrative inputs
actually executed by the emulator, with expected results cross-checked
against each problem's independent reference. W outputs are raw bits (FP
results are shown in hex), predicate outputs are Boolean.

Regenerate with:
`python -m experiments.tobe.wide.workload_listing_v2`

The complete semantic domains, oracle definitions and random generators
are in `workloads_v2.py`. The 1024-case measurements are in
[the corpus results](zerolox-w-v2-workloads.md).

## 1. closed interval membership

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (l), w1 (x), w2 (h).

```asm
; literals: none
    pcmp3w.u64 w0, w1, w2, lt|eq, lt|eq, and, adjacent -> c1          ; 0000: 5280 4883 186c
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, lt|eq -> c1                                     ; 0000: 51c0 3642
    pcmpw.u64 w1, w2, lt|eq -> c2                                     ; 0004: 51c2 3684
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `1` |
| `000000000000000b`, `000000000000000c`, `0000000000000006` | `0` |
| `0000000000000003`, `0000000000000005`, `0000000000000000` | `0` |

## 2. open interval membership

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (l), w1 (x), w2 (h).

```asm
; literals: none
    pcmp3w.u64 w0, w1, w2, lt, lt, and, adjacent -> c1                ; 0000: 5280 4883 1824
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, lt -> c1                                        ; 0000: 51c0 1642
    pcmpw.u64 w1, w2, lt -> c2                                        ; 0004: 51c2 1684
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000004`, `0000000000000005`, `0000000000000009` | `1` |
| `000000000000000c`, `000000000000000f`, `0000000000000009` | `0` |

## 3. half-open array slice

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (l), w1 (x), w2 (h).

```asm
; literals: none
    pcmp3w.u64 w0, w1, w2, lt|eq, lt, and, adjacent -> c1             ; 0000: 5280 4883 182c
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, lt|eq -> c1                                     ; 0000: 51c0 3642
    pcmpw.u64 w1, w2, lt -> c2                                        ; 0004: 51c2 1684
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000002`, `0000000000000009`, `000000000000000a` | `1` |
| `000000000000000b`, `0000000000000004`, `000000000000000c` | `0` |

## 4. outside closed interval

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (x), w1 (l), w2 (h).

```asm
; literals: none
    pcmp3w.u64 w0, w1, w2, lt, gt, or, shared-left -> c1              ; 0000: 5280 4883 0e84
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, lt -> c1                                        ; 0000: 51c0 1642
    pcmpw.u64 w0, w2, gt -> c2                                        ; 0004: 51c0 4684
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), or -> c3            ; 0008: 5452 c140 001c
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000004`, `000000000000000b`, `0000000000000002` | `1` |
| `000000000000000e`, `000000000000000b`, `0000000000000005` | `1` |

## 5. either sentinel matches

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (x), w1 (a), w2 (b).

```asm
; literals: none
    pcmp3w.u64 w0, w1, w2, eq, eq, or, shared-left -> c1              ; 0000: 5280 4883 0e48
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, eq -> c1                                        ; 0000: 51c0 2642
    pcmpw.u64 w0, w2, eq -> c2                                        ; 0004: 51c0 2684
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), or -> c3            ; 0008: 5452 c140 001c
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `1` |
| `000000000000000f`, `0000000000000003`, `000000000000000a` | `0` |
| `0000000000000009`, `0000000000000001`, `0000000000000000` | `0` |

## 6. different from both sentinels

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (x), w1 (a), w2 (b).

```asm
; literals: none
    pcmp3w.u64 w0, w1, w2, lt|gt, lt|gt, and, shared-left -> c1       ; 0000: 5280 4883 08b4
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, lt|gt -> c1                                     ; 0000: 51c0 5642
    pcmpw.u64 w0, w2, lt|gt -> c2                                     ; 0004: 51c0 5684
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000a`, `0000000000000000`, `0000000000000006` | `1` |
| `000000000000000a`, `0000000000000009`, `000000000000000f` | `1` |

## 7. local maximum

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c).

```asm
; literals: none
    pcmp3w.u64 w0, w1, w2, lt, gt, and, adjacent -> c1                ; 0000: 5280 4883 1884
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, lt -> c1                                        ; 0000: 51c0 1642
    pcmpw.u64 w1, w2, gt -> c2                                        ; 0004: 51c2 4684
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000002`, `0000000000000003`, `0000000000000001` | `1` |
| `000000000000000b`, `0000000000000005`, `0000000000000008` | `0` |

## 8. local minimum

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c).

```asm
; literals: none
    pcmp3w.u64 w0, w1, w2, gt, lt, and, adjacent -> c1                ; 0000: 5280 4883 1830
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, gt -> c1                                        ; 0000: 51c0 4642
    pcmpw.u64 w1, w2, lt -> c2                                        ; 0004: 51c2 1684
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000007`, `0000000000000003`, `000000000000000e` | `1` |
| `000000000000000d`, `000000000000000e`, `0000000000000007` | `0` |

## 9. three-way agreement

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c).

```asm
; literals: none
    pcmp3w.u64 w0, w1, w2, eq, eq, and, adjacent -> c1                ; 0000: 5280 4883 1848
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, eq -> c1                                        ; 0000: 51c0 2642
    pcmpw.u64 w1, w2, eq -> c2                                        ; 0004: 51c2 2684
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `1` |
| `0000000000000007`, `0000000000000006`, `0000000000000008` | `0` |
| `0000000000000001`, `0000000000000001`, `0000000000000008` | `0` |

## 10. adjacent values distinct

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c).

```asm
; literals: none
    pcmp3w.u64 w0, w1, w2, lt|gt, lt|gt, and, adjacent -> c1          ; 0000: 5280 4883 18b4
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, lt|gt -> c1                                     ; 0000: 51c0 5642
    pcmpw.u64 w1, w2, lt|gt -> c2                                     ; 0004: 51c2 5684
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000004`, `000000000000000d`, `0000000000000006` | `1` |
| `000000000000000b`, `0000000000000004`, `0000000000000001` | `1` |

## 11. signed temperature bounds

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c).

```asm
; literals: none
    pcmp3w.s64 w0, w1, w2, lt|eq, lt|eq, and, adjacent -> c1          ; 0000: 5280 4883 186e
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.s64 w0, w1, lt|eq -> c1                                     ; 0000: 51c0 3e42
    pcmpw.s64 w1, w2, lt|eq -> c2                                     ; 0004: 51c2 3e84
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `1` |
| `ffffffffffffffff`, `0000000000000001`, `ffffffffffffffff` | `0` |
| `cac0f7c7e00eff7b`, `62f623804493923d`, `e7896914e4d91537` | `0` |

## 12. interval intersection

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (l1), w1 (h1), w2 (l2), w3 (h2).

```asm
; literals: none
    pcmp4w.u64 w0, w3, w2, w1, lt|eq, lt|eq, and -> c1                ; 0000: 5300 0887 0da9
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w3, lt|eq -> c1                                     ; 0000: 51c0 3646
    pcmpw.u64 w2, w1, lt|eq -> c2                                     ; 0004: 51c4 3682
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `1` |
| `000000000000000d`, `0000000000000000`, `000000000000000c`, `000000000000000e` | `0` |
| `000000000000000c`, `0000000000000008`, `0000000000000003`, `0000000000000000` | `0` |

## 13. disjoint intervals

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (l1), w1 (h1), w2 (l2), w3 (h2).

```asm
; literals: none
    pcmp4w.u64 w1, w2, w3, w0, lt, lt, or -> c1                       ; 0000: 5302 00c5 c4a9
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w1, w2, lt -> c1                                        ; 0000: 51c2 1644
    pcmpw.u64 w3, w0, lt -> c2                                        ; 0004: 51c6 1680
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), or -> c3            ; 0008: 5452 c140 001c
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000008`, `0000000000000000`, `000000000000000a`, `0000000000000002` | `1` |
| `0000000000000008`, `0000000000000004`, `0000000000000002`, `000000000000000b` | `0` |

## 14. interval containment

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (l1), w1 (h1), w2 (l2), w3 (h2).

```asm
; literals: none
    pcmp4w.u64 w0, w2, w3, w1, lt|eq, lt|eq, and -> c1                ; 0000: 5300 08c5 0da9
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w2, lt|eq -> c1                                     ; 0000: 51c0 3644
    pcmpw.u64 w3, w1, lt|eq -> c2                                     ; 0004: 51c6 3682
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `1` |
| `000000000000000f`, `0000000000000008`, `000000000000000d`, `000000000000000f` | `0` |
| `0000000000000002`, `000000000000000e`, `000000000000000c`, `0000000000000004` | `1` |

## 15. pairwise equality

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d).

```asm
; literals: none
    pcmp4w.u64 w0, w1, w2, w3, eq, eq, and -> c1                      ; 0000: 5300 1883 0929
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, eq -> c1                                        ; 0000: 51c0 2642
    pcmpw.u64 w2, w3, eq -> c2                                        ; 0004: 51c4 2686
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `1` |
| `0000000000000000`, `0000000000000003`, `000000000000000d`, `000000000000000f` | `0` |
| `0000000000000001`, `000000000000000b`, `000000000000000e`, `0000000000000007` | `0` |

## 16. exclusive comparison outcomes

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d).

```asm
; literals: none
    pcmp4w.u64 w0, w1, w2, w3, lt, gt, xor -> c1                      ; 0000: 5300 1883 d0a8
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, lt -> c1                                        ; 0000: 51c0 1642
    pcmpw.u64 w2, w3, gt -> c2                                        ; 0004: 51c4 4686
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), xor -> c3           ; 0008: 5452 c140 000c
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000005`, `0000000000000006`, `0000000000000007`, `0000000000000008` | `1` |
| `000000000000000d`, `000000000000000e`, `0000000000000008`, `0000000000000006` | `0` |

## 17. sorted four ascending

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d).

```asm
; literals: none
    pchainw.u64 w0, w1, w2, w3, lt|eq -> c1                           ; 0000: 55c0 1883 01a8
; result: c1.p0
```

Unfused — 4 instructions, 18 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, lt|eq -> c1                                     ; 0000: 51c0 3642
    pcmpw.u64 w1, w2, lt|eq -> c2                                     ; 0004: 51c2 3684
    pcmpw.u64 w2, w3, lt|eq -> c3                                     ; 0008: 51c4 36c6
    pbool3 c1.b0, c2.b0, c3.b0, and3 -> c4                            ; 000c: 5402 0c10 0808
; result: c4.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `1` |
| `0000000000000008`, `0000000000000000`, `0000000000000009`, `000000000000000f` | `0` |
| `0000000000000007`, `0000000000000009`, `0000000000000004`, `0000000000000003` | `0` |

## 18. strictly descending four

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d).

```asm
; literals: none
    pchainw.u64 w0, w1, w2, w3, gt -> c1                              ; 0000: 55c0 1883 0228
; result: c1.p0
```

Unfused — 4 instructions, 18 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, gt -> c1                                        ; 0000: 51c0 4642
    pcmpw.u64 w1, w2, gt -> c2                                        ; 0004: 51c2 4684
    pcmpw.u64 w2, w3, gt -> c3                                        ; 0008: 51c4 46c6
    pbool3 c1.b0, c2.b0, c3.b0, and3 -> c4                            ; 000c: 5402 0c10 0808
; result: c4.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000e`, `000000000000000d`, `0000000000000009`, `0000000000000008` | `1` |
| `000000000000000b`, `000000000000000c`, `0000000000000005`, `0000000000000006` | `0` |

## 19. four identical values

Integer predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d).

```asm
; literals: none
    pchainw.u64 w0, w1, w2, w3, eq -> c1                              ; 0000: 55c0 1883 0128
; result: c1.p0
```

Unfused — 4 instructions, 18 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, eq -> c1                                        ; 0000: 51c0 2642
    pcmpw.u64 w1, w2, eq -> c2                                        ; 0004: 51c2 2684
    pcmpw.u64 w2, w3, eq -> c3                                        ; 0008: 51c4 26c6
    pbool3 c1.b0, c2.b0, c3.b0, and3 -> c4                            ; 000c: 5402 0c10 0808
; result: c4.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `1` |
| `000000000000000c`, `000000000000000c`, `0000000000000009`, `0000000000000008` | `0` |
| `000000000000000e`, `000000000000000e`, `000000000000000b`, `0000000000000009` | `0` |

## 20. signed monotonic sequence

Integer predicates; 1 instruction, 6 bytes. Inputs: w0, w1, w2, w3.

```asm
; literals: none
    pchainw.s64 w0, w1, w2, w3, lt -> c1                              ; 0000: 55c0 1883 00e8
; result: c1.p0
```

Unfused — 4 instructions, 18 bytes:

```asm
; literals: none
    pcmpw.s64 w0, w1, lt -> c1                                        ; 0000: 51c0 1e42
    pcmpw.s64 w1, w2, lt -> c2                                        ; 0004: 51c2 1e84
    pcmpw.s64 w2, w3, lt -> c3                                        ; 0008: 51c4 1ec6
    pbool3 c1.b0, c2.b0, c3.b0, and3 -> c4                            ; 000c: 5402 0c10 0808
; result: c4.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `fffffffffffffffe`, `0000000000000000`, `0000000000000010`, `000000000000007f` | `1` |
| `04d78f42c807f4d0`, `1dc51c0e21beeb7c`, `9579b0d408e29a94`, `1559c15b0c3c78b2` | `0` |

## 21. unsigned minimum

Selection; 2 instructions, 8 bytes. Inputs: w0, w1.

```asm
; literals: none
    pcmpw.u64 w0, w1, lt -> c1                                        ; 0000: 51c0 1642
    selp w8, w0, w1, c1.p0                                            ; 0004: 5480 0a02
; result: w8
```

Candidate: min/max with optional C.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000080`, `0000000000000007` | `7` |
| `2a6d87acc497eaee`, `09febdd14ebec362` | `9febdd14ebec362` |

## 22. unsigned maximum

Selection; 2 instructions, 8 bytes. Inputs: w0, w1.

```asm
; literals: none
    pcmpw.u64 w0, w1, gt -> c1                                        ; 0000: 51c0 4642
    selp w8, w0, w1, c1.p0                                            ; 0004: 5480 0a02
; result: w8
```

Candidate: min/max with optional C.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000001`, `0000000000000040` | `40` |
| `1cca90c872297ed2`, `39b5660cec67dfcf` | `39b5660cec67dfcf` |

## 23. signed minimum

Selection; 2 instructions, 8 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    pcmpw.s64 w0, w1, lt -> c1                                        ; 0000: 51c0 1e42
    selp w8, w0, w1, c1.p0                                            ; 0004: 5480 0a02
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `00000000000000ff`, `0000000000000100` | `ff` |
| `a5d2ae11d4225c3f`, `5c21bbbdee2fbf63` | `a5d2ae11d4225c3f` |

## 24. signed maximum

Selection; 2 instructions, 8 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    pcmpw.s64 w0, w1, gt -> c1                                        ; 0000: 51c0 4e42
    selp w8, w0, w1, c1.p0                                            ; 0004: 5480 0a02
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000100`, `0000000000000007` | `100` |
| `0657ff5a1868ccbe`, `2d4951734df6356e` | `2d4951734df6356e` |

## 25. clamp to interval

Selection; 4 instructions, 16 bytes. Inputs: w0 (x), w1 (l), w2 (h).

```asm
; literals: none
    pcmpw.u64 w0, w1, gt -> c1                                        ; 0000: 51c0 4642
    selp w8, w0, w1, c1.p0                                            ; 0004: 5480 0a02
    pcmpw.u64 w8, w2, lt -> c2                                        ; 0008: 51d0 1684
    selp w9, w8, w2, c2.p0                                            ; 000c: 5490 1244
; result: w9
```

Candidate: three-input clamp.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000080`, `fffffffffffffffe`, `000000000000001f` | `1f` |
| `68993f8a1ab4a6b2`, `b1ab727801e6fcc1`, `9d4fcecabcfb8ade` | `9d4fcecabcfb8ade` |

## 26. median of three

Selection; 7 instructions, 28 bytes. Inputs: w0, w1, w2.

```asm
; literals: none
    pcmpw.u64 w0, w1, lt|eq -> c1                                     ; 0000: 51c0 3642
    selp w8, w0, w1, c1.p0                                            ; 0004: 5480 0a02
    selp w9, w1, w0, c1.p0                                            ; 0008: 5482 0a40
    pcmpw.u64 w8, w2, gt -> c2                                        ; 000c: 51d0 4684
    selp w10, w8, w2, c2.p0                                           ; 0010: 5490 1284
    pcmpw.u64 w9, w10, lt -> c3                                       ; 0014: 51d2 16d4
    selp w11, w9, w10, c3.p0                                          ; 0018: 5492 1ad4
; result: w11
```

Candidate: median3.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000080000000`, `00000000000000ff`, `000000000000007f` | `ff` |
| `db4323d0a45d1f8e`, `eba2054c13b02000`, `a4322d2abc06244f` | `db4323d0a45d1f8e` |

## 27. minimum of three

Selection; 4 instructions, 16 bytes. Inputs: w0, w1, w2.

```asm
; literals: none
    pcmpw.u64 w0, w1, lt -> c1                                        ; 0000: 51c0 1642
    selp w8, w0, w1, c1.p0                                            ; 0004: 5480 0a02
    pcmpw.u64 w8, w2, lt -> c2                                        ; 0008: 51d0 1684
    selp w9, w8, w2, c2.p0                                            ; 000c: 5490 1244
; result: w9
```

Candidate: min3/max3.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000040`, `00000000000000ff`, `0000000000000040` | `40` |
| `8c5060813955624a`, `ece4a0858a79967b`, `1d2541c1f00a32aa` | `1d2541c1f00a32aa` |

## 28. maximum of three

Selection; 4 instructions, 16 bytes. Inputs: w0, w1, w2.

```asm
; literals: none
    pcmpw.u64 w0, w1, gt -> c1                                        ; 0000: 51c0 4642
    selp w8, w0, w1, c1.p0                                            ; 0004: 5480 0a02
    pcmpw.u64 w8, w2, gt -> c2                                        ; 0008: 51d0 4684
    selp w9, w8, w2, c2.p0                                            ; 000c: 5490 1244
; result: w9
```

Candidate: min3/max3.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000002`, `0000000000000002`, `0000000000000007` | `7` |
| `27203a203f324184`, `46b3a8ccfc284d51`, `fe238a136ee803be` | `fe238a136ee803be` |

## 29. absolute unsigned difference

Selection; 4 instructions, 16 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    pcmpw.u64 w0, w1, eq|gt -> c1                                     ; 0000: 51c0 6642
    sub.u64 w8, w0, w1                                                ; 0004: 50c0 1a02
    sub.u64 w9, w1, w0                                                ; 0008: 50c2 1a40
    selp w10, w8, w9, c1.p0                                           ; 000c: 5490 0a92
; result: w10
```

Candidate: absdiff.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000007`, `0000000000000040` | `39` |
| `5595823ed8ec621c`, `25c35bfb46d851de` | `2fd226439214103e` |

## 30. compare-swap ascending

Selection; 3 instructions, 12 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    pcmpw.u64 w0, w1, lt|eq -> c1                                     ; 0000: 51c0 3642
    selp w8, w0, w1, c1.p0                                            ; 0004: 5480 0a02
    selp w9, w1, w0, c1.p0                                            ; 0008: 5482 0a40
; result: w8, w9
```

Candidate: compare + multi-result select.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0`, `0` |
| `000000000000001f`, `0000000000000000` | `0`, `1f` |
| `f53c3646e06f2cc2`, `a80eb31a17a4fc88` | `a80eb31a17a4fc88`, `f53c3646e06f2cc2` |

## 31. first nonzero fallback

Selection; 2 instructions, 8 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: w31=0x0000000000000000
    pcmpw.u64 w0, w31, lt|gt -> c1                                    ; 0000: 51c0 567e
    selp w8, w0, w1, c1.p0                                            ; 0004: 5480 0a02
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000a`, `0000000000000001` | `a` |
| `0000000000000009`, `0000000000000005` | `9` |

## 32. select range-member or default

Selection; 2 instructions, 10 bytes. Inputs: w0 (x), w1 (l), w2 (h), w3 (d).

```asm
; literals: none
    pcmp3w.u64 w1, w0, w2, lt|eq, lt|eq, and, adjacent -> c1          ; 0000: 5282 4881 186c
    selp w8, w0, w3, c1.p0                                            ; 0006: 5480 0a06
; result: w8
```

Candidate: range-check + select.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000008`, `0000000000000008`, `0000000000000008`, `0000000000000002` | `8` |
| `000000000000000a`, `0000000000000007`, `000000000000000b`, `000000000000000b` | `a` |

## 33. lexicographic key winner

Selection; 6 instructions, 28 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d).

```asm
; literals: none
    pcmpw.u64 w0, w2, lt -> c1                                        ; 0000: 51c0 1644
    pcmpw.u64 w0, w2, eq -> c2                                        ; 0004: 51c0 2684
    pcmpw.u64 w1, w3, lt|eq -> c3                                     ; 0008: 51c2 36c6
    pbool2m c2.pred.mask(0x1), c3.pred.mask(0x1), and -> c4           ; 000c: 5454 0161 0010
    pbool2m c1.pred.mask(0x1), c4.pred.mask(0x1), or -> c5            ; 0012: 5452 4181 001c
    selp w8, w0, w2, c5.p0                                            ; 0018: 5480 2a04
; result: w8
```

Candidate: lexicographic compare.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000e`, `0000000000000001`, `000000000000000c`, `000000000000000b` | `c` |
| `000000000000000c`, `000000000000000d`, `0000000000000005`, `0000000000000009` | `5` |

## 34. zero on underflowing subtraction

Selection; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    subw.u.sat w8:64lo, w0:64lo, w1:64lo                              ; 0000: 4a80 0202 2333
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `00000000000000ff`, `0000000000000080` | `7f` |
| `62c1c080b92f1ac4`, `94e385a306dc5c31` | `0` |

## 35. signed sign selection

Selection; 2 instructions, 8 bytes. Inputs: w0 (x), w1 (a), w2 (b).

```asm
; literals: w31=0x0000000000000000
    pcmpw.s64 w0, w31, lt -> c1                                       ; 0000: 51c0 1e7e
    selp w8, w1, w2, c1.p0                                            ; 0004: 5482 0a04
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `000000000000007f`, `ffffffffffffffff`, `0000000000000080` | `80` |
| `53cb379e1cbb57df`, `1c05f4bc78a88d18`, `52a207be4304ff7f` | `52a207be4304ff7f` |

## 36. 128-bit addition

Integer arithmetic; 2 instructions, 10 bytes. Inputs: w0 (al), w1 (ah), w2 (bl), w3 (bh).

```asm
; literals: none
    add.u64 w8, w0, w2 -> c1                                          ; 0000: 5080 5a04
    adcw.u w9:64lo, w1:64lo, w3:64lo, c1.carry                        ; 0004: 4b82 0246 4333
; result: w8, w9
```

Candidate: multiword add/carry.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0`, `0` |
| `0000000000000002`, `0000000000000010`, `000000000000007f`, `00000000000000ff` | `81`, `10f` |
| `d9e9ffc542d268cf`, `748c0633fe255c9b`, `dc63733df2811f98`, `233210823f738864` | `b64d730335538867`, `97be16b63d98e500` |

## 37. 128-bit subtraction

Integer arithmetic; 2 instructions, 10 bytes. Inputs: w0 (al), w1 (ah), w2 (bl), w3 (bh).

```asm
; literals: none
    sub.u64 w8, w0, w2 -> c1                                          ; 0000: 50c0 5a04
    sbbw.u w9:64lo, w1:64lo, w3:64lo, c1.carry                        ; 0004: 4bc2 0246 4333
; result: w8, w9
```

Candidate: multiword subtract/borrow.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0`, `0` |
| `0000000000000001`, `0000000000000040`, `000000000000007f`, `0000000000000000` | `ffffffffffffff82`, `3f` |
| `1d50cac9921f867d`, `49125eec274e9243`, `b72ea0ea24e1a76a`, `e0c3edeed019e31a` | `662229df6d3ddf13`, `684e70fd5734af28` |

## 38. unsigned 8-bit saturating brightness

Integer arithmetic; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    addw.u.sat w8:8lo, w0:8lo, w1:8lo                                 ; 0000: 4a40 0202 2000
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000f`, `0000000000000001` | `10` |
| `2dd7e400c6dc05bc`, `74f0e4d83c8b11dd` | `ff` |

## 39. signed 16-bit audio saturation

Integer arithmetic; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    addw.s.sat w8:16lo, w0:16lo, w1:16lo                              ; 0000: 4a40 0202 3111
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000f`, `0000000000000001` | `10` |
| `1574f8637952c4d3`, `47f807904ec34d35` | `1208` |

## 40. signed saturating absolute magnitude

Integer arithmetic; 1 instruction, 6 bytes. Inputs: w0 (a).

```asm
; literals: none
    absw.s.sat w8:64lo, w0:64lo                                       ; 0000: 4b00 0200 3303
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `0000000000000040` | `40` |
| `c4d3a272475f67e4` | `3b2c5d8db8a0981c` |

## 41. signed wrapping negation

Integer arithmetic; 1 instruction, 4 bytes. Inputs: w0 (a).

```asm
; literals: none
    neg.s64 w8, w0                                                    ; 0000: 5100 3a00
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `000000000000001f` | `ffffffffffffffe1` |
| `164d316471aea0d9` | `e9b2ce9b8e515f27` |

## 42. overflow-safe floor average

Integer arithmetic; 4 instructions, 16 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: w31=0x0000000000000001
    andw.64 w8, w0, w1                                                ; 0000: 5800 2a02
    xorw.64 w9, w0, w1                                                ; 0004: 5880 2a42
    shrw.64 w10, w9, w31                                              ; 0008: 5a12 2abe
    add.u64 w11, w8, w10                                              ; 000c: 5090 1ad4
; result: w11
```

Candidate: average with rounding.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `7fffffffffffffff`, `7fffffffffffffff` | `7fffffffffffffff` |
| `b072fd65cf06d777`, `d30c0d4830791148` | `c1bf8556ffbff45f` |

## 43. round up to 64-byte alignment

Integer arithmetic; 2 instructions, 8 bytes. Inputs: w0 (a).

```asm
; literals: w30=0xffffffffffffffc0, w31=0x000000000000003f
    add.u64 w8, w0, w31                                               ; 0000: 5080 1a3e
    andw.64 w9, w8, w30                                               ; 0004: 5810 2a7c
; result: w9
```

Candidate: align up with carry.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `000000000000003f` | `40` |
| `eb60487f18667d91` | `eb60487f18667dc0` |

## 44. round down to page boundary

Integer arithmetic; 1 instruction, 4 bytes. Inputs: w0 (a).

```asm
; literals: w31=0xfffffffffffff000
    andw.64 w8, w0, w31                                               ; 0000: 5800 2a3e
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `000000000000001f` | `0` |
| `db19360d97c8192c` | `db19360d97c81000` |

## 45. modulo power-of-two ring advance

Integer arithmetic; 2 instructions, 8 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: w31=0x00000000000003ff
    add.u64 w8, w0, w1                                                ; 0000: 5080 1a02
    andw.64 w9, w8, w31                                               ; 0004: 5810 2a7e
; result: w9
```

Candidate: add-and-mask.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000010`, `8000000000000000` | `10` |
| `bbd7b7b50f91d196`, `e34bae15773edbcd` | `163` |

## 46. unsigned rounded divide by 16

Integer arithmetic; 3 instructions, 12 bytes. Inputs: w0 (a).

```asm
; literals: w30=0x0000000000000003, w31=0x0000000000000004
    shrw.64 w8, w0, w31                                               ; 0000: 5a00 2a3e
    bgetw.64 w9, w0, w30                                              ; 0004: 5d40 2a7c
    add.u64 w10, w8, w9                                               ; 0008: 5090 1a92
; result: w10
```

Candidate: rounded shift.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `000000000000001f` | `2` |
| `d52b74d5f853680f` | `d52b74d5f853681` |

## 47. signed 12-bit field extension

Integer arithmetic; 1 instruction, 6 bytes. Inputs: w0 (a).

```asm
; literals: none
    bfextw.64 w8, w0, 7, 12, sign-extend                              ; 0000: 5e00 7150 0860
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `0000000000000100` | `2` |
| `2417102f88e2f10d` | `5e2` |

## 48. subtract with zero-crossing absolute

Integer arithmetic; 2 instructions, 8 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    sub.s64 w8, w0, w1                                                ; 0000: 50c0 3a02
    abs.s64 w9, w8                                                    ; 0004: 5150 3a40
; result: w9
```

Candidate: subtract-absolute.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `0000000080000000`, `0000000000000100` | `7fffff00` |
| `da61fea7fae475d1`, `b5e61eb57b1ac885` | `247bdff27fc9ad4c` |

## 49. high-byte update of packed scalar

Integer arithmetic; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    addw.u w0:8hi, w0:8hi, w1:8lo                                     ; 0000: 4a40 0002 0808
; result: w0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000001`, `0000000000000000` | `1` |
| `7f1d8261f9678347`, `b9777669f5311132` | `7f1d8261f967b547` |

## 50. fixed-point signed rescale toward negative infinity

Integer arithmetic; 1 instruction, 4 bytes. Inputs: w0 (a).

```asm
; literals: w31=0x000000000000000f
    sarw.64 w8, w0, w31                                               ; 0000: 5a40 2a3e
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `0000000000000001` | `0` |
| `dae71ba73bfb8295` | `ffffb5ce374e77f7` |

## 51. SHA choose

Bit strings / crypto; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c).

```asm
; literals: none
    log3w.64 w8, w0, w1, w2, 0xd8                                     ; 0000: 5ec0 4083 3604
; result: w8
```

Unfused — 3 instructions, 12 bytes:

```asm
; literals: none
    andw.64 w8, w0, w1                                                ; 0000: 5800 2a02
    andnw.64 w9, w2, w0                                               ; 0004: 5904 2a40
    orw.64 w10, w8, w9                                                ; 0008: 5850 2a92
; result: w10
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `000000000000001f`, `7fffffffffffffff`, `8000000000000000` | `800000000000001f` |
| `6008948bd05785c4`, `d2f76cadfbc6159d`, `6c642c768ba4c27b` | `4c642cfddbe647bf` |

## 52. SHA majority

Bit strings / crypto; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c).

```asm
; literals: none
    log3w.64 w8, w0, w1, w2, 0xe8                                     ; 0000: 5ec0 4083 3a04
; result: w8
```

Unfused — 4 instructions, 16 bytes:

```asm
; literals: none
    andw.64 w8, w0, w1                                                ; 0000: 5800 2a02
    orw.64 w9, w0, w1                                                 ; 0004: 5840 2a42
    andw.64 w10, w9, w2                                               ; 0008: 5812 2a84
    orw.64 w11, w8, w10                                               ; 000c: 5850 2ad4
; result: w11
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `8000000000000000`, `000000000000007f`, `000000007fffffff` | `7f` |
| `4cfc2d66f69308fb`, `95bb0b255d288334`, `674ed0e483bfcc93` | `45fe0964d7bb88b3` |

## 53. SHA-512 big sigma zero

Bit strings / crypto; 5 instructions, 20 bytes. Inputs: w0 (a).

```asm
; literals: w29=0x0000000000000027, w30=0x0000000000000022, w31=0x000000000000001c
    rorw.64 w8, w0, w31                                               ; 0000: 5ac0 2a3e
    rorw.64 w9, w0, w30                                               ; 0004: 5ac0 2a7c
    xorw.64 w10, w8, w9                                               ; 0008: 5890 2a92
    rorw.64 w11, w0, w29                                              ; 000c: 5ac0 2afa
    xorw.64 w12, w10, w11                                             ; 0010: 5894 2b16
; result: w12
```

Candidate: rotate-XOR fusion.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `000000007fffffff` | `e0fffff03e000007` |
| `ca9068744f12a060` | `a708b545a37bd89` |

## 54. SHA-512 schedule sigma one

Bit strings / crypto; 5 instructions, 20 bytes. Inputs: w0 (a).

```asm
; literals: w29=0x0000000000000006, w30=0x000000000000003d, w31=0x0000000000000013
    rorw.64 w8, w0, w31                                               ; 0000: 5ac0 2a3e
    rorw.64 w9, w0, w30                                               ; 0004: 5ac0 2a7c
    xorw.64 w10, w8, w9                                               ; 0008: 5890 2a92
    shrw.64 w11, w0, w29                                              ; 000c: 5a00 2afa
    xorw.64 w12, w10, w11                                             ; 0010: 5894 2b16
; result: w12
```

Candidate: rotate/shift-XOR fusion.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `0000000000000010` | `2000000000080` |
| `fad500b098699217` | `e701aedca13b25fa` |

## 55. popcount parity

Bit strings / crypto; 2 instructions, 8 bytes. Inputs: w0 (a).

```asm
; literals: w31=0x0000000000000001
    popcntw.64 w8, w0                                                 ; 0000: 5b80 0150
    andw.64 w9, w8, w31                                               ; 0004: 5810 2a7e
; result: w9
```

Candidate: parity predicate.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `000000007fffffff` | `1` |
| `1cf8a16a308bed01` | `0` |

## 56. isolate lowest set bit

Bit strings / crypto; 2 instructions, 8 bytes. Inputs: w0 (a).

```asm
; literals: none
    neg.u64 w8, w0                                                    ; 0000: 5100 1a00
    andw.64 w9, w0, w8                                                ; 0004: 5800 2a50
; result: w9
```

Candidate: bit-isolate.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `7fffffffffffffff` | `1` |
| `7b684bf5de1c9afb` | `1` |

## 57. clear lowest set bit

Bit strings / crypto; 2 instructions, 8 bytes. Inputs: w0 (a).

```asm
; literals: w31=0x0000000000000001
    sub.u64 w8, w0, w31                                               ; 0000: 50c0 1a3e
    andw.64 w9, w0, w8                                                ; 0004: 5800 2a50
; result: w9
```

Candidate: clear-lowest.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `000000000000003f` | `3e` |
| `d0cf774b53e2242c` | `d0cf774b53e22428` |

## 58. fill below lowest set bit

Bit strings / crypto; 2 instructions, 8 bytes. Inputs: w0 (a).

```asm
; literals: w31=0x0000000000000001
    sub.u64 w8, w0, w31                                               ; 0000: 50c0 1a3e
    orw.64 w9, w0, w8                                                 ; 0004: 5840 2a50
; result: w9
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `ffffffffffffffff` |
| `fffffffffffffffe` | `ffffffffffffffff` |
| `ea144cde218a2725` | `ea144cde218a2725` |

## 59. Hamming distance

Bit strings / crypto; 2 instructions, 8 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    xorw.64 w8, w0, w1                                                ; 0000: 5880 2a02
    popcntw.64 w9, w8                                                 ; 0004: 5b90 0152
; result: w9
```

Candidate: xor-popcount.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `fffffffffffffffe`, `0000000000000000` | `3f` |
| `4feea5d646376750`, `b0502c0a1f76e0a6` | `26` |

## 60. network byte order conversion

Bit strings / crypto; 1 instruction, 4 bytes. Inputs: w0 (a).

```asm
; literals: none
    revbytew.64 w8, w0                                                ; 0000: 5c40 0150
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `000000000000000f` | `f00000000000000` |
| `d1f34729e8f33c90` | `903cf3e82947f3d1` |

## 61. reverse a binary codeword

Bit strings / crypto; 1 instruction, 4 bytes. Inputs: w0 (a).

```asm
; literals: none
    revbitw.64 w8, w0                                                 ; 0000: 5c00 0150
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `00000000000000ff` | `ff00000000000000` |
| `c6fdbb3b2296ede5` | `a7b76944dcddbf63` |

## 62. extract IPv4 header version

Bit strings / crypto; 1 instruction, 6 bytes. Inputs: w0 (a).

```asm
; literals: none
    bfextw.64 w8, w0, 4, 4, zero-extend                               ; 0000: 5e00 4150 0020
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `0000000000000001` | `0` |
| `94fcb7b17749dda3` | `a` |

## 63. replace color alpha field

Bit strings / crypto; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    bfinsw.64 w8, w0, w1, 24, 8                                       ; 0000: 5e40 2a02 0830
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `ffffffffffffffff`, `0000000000000100` | `ffffffff00ffffff` |
| `b78724aa5e806030`, `c15192b0bc91362d` | `b78724aa2d806030` |

## 64. indexed allocation mark

Bit strings / crypto; 1 instruction, 4 bytes. Inputs: w0 (a), w1 (i).

```asm
; literals: none
    bsetw.64 w8, w0, w1                                               ; 0000: 5c80 2a02
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `1` |
| `75f74c7c5f65ab26`, `000000000000001f` | `75f74c7cdf65ab26` |
| `0b2e04cc73d5c2b1`, `0000000000000034` | `b3e04cc73d5c2b1` |

## 65. indexed allocation release

Bit strings / crypto; 1 instruction, 4 bytes. Inputs: w0 (a), w1 (i).

```asm
; literals: none
    bclrw.64 w8, w0, w1                                               ; 0000: 5cc0 2a02
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `7895aa892ee4dce7`, `0000000000000001` | `7895aa892ee4dce5` |
| `9ddf7e90514cac76`, `0000000000000041` | `9ddf7e90514cac76` |

## 66. toggle indexed feature flag

Bit strings / crypto; 1 instruction, 4 bytes. Inputs: w0 (a), w1 (i).

```asm
; literals: none
    btogw.64 w8, w0, w1                                               ; 0000: 5d00 2a02
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `1` |
| `ea79a468cfc6a978`, `0000000000000040` | `ea79a468cfc6a978` |
| `1fc25bcf8a9c9464`, `0000000000000023` | `1fc25bc78a9c9464` |

## 67. rotate fixed-width 24-bit word

Bit strings / crypto; 1 instruction, 4 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    rolw.24 w8, w0, w1                                                ; 0000: 5a80 1202
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000f`, `00000000000000ff` | `78000` |
| `2a6c917102452694`, `e0406abdff58161b` | `2934a2` |

## 68. extract crossing 64-bit boundary

Bit strings / crypto; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (n).

```asm
; literals: none
    fshw.64 w8, w0, w1, w2, right                                     ; 0000: 5e80 4083 0044
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000001`, `fffffffffffffffe`, `0000000000000010` | `fffe000000000000` |
| `3f53261df8a292a0`, `855100ceb78794b3`, `2653aa4a45f3f640` | `3f53261df8a292a0` |

## 69. polynomial product halves

Bit strings / crypto; 2 instructions, 8 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    clmullow.64 w8, w0, w1                                            ; 0000: 5f00 2a02
    clmulhiw.64 w9, w0, w1                                            ; 0004: 5f40 2a42
; result: w8, w9
```

Candidate: dual-result carryless multiply.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0`, `0` |
| `7fffffffffffffff`, `000000000000001f` | `7ffffffffffffff5`, `5` |
| `8a8179d9528785ad`, `4e708bd0e0d24fdd` | `b2d983da816a3261`, `25f04a2e93b2af04` |

## 70. Morton encode two 32-bit coordinates

Bit strings / crypto; 3 instructions, 12 bytes. Inputs: w0 (x), w1 (y).

```asm
; literals: w30=0xaaaaaaaaaaaaaaaa, w31=0x5555555555555555
    bdepositw.64 w8, w0, w31                                          ; 0000: 5f80 2a3e
    bdepositw.64 w9, w1, w30                                          ; 0004: 5f82 2a7c
    orw.64 w10, w8, w9                                                ; 0008: 5850 2a92
; result: w10
```

Candidate: interleave two sources.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `8000000000000000`, `000000007fffffff` | `2aaaaaaaaaaaaaaa` |
| `cf9d97cdc04c260e`, `3d5933e5c41d1cd5` | `f02012f206b4a276` |

## 71. Morton decode coordinates

Bit strings / crypto; 2 instructions, 8 bytes. Inputs: w0 (a).

```asm
; literals: w30=0xaaaaaaaaaaaaaaaa, w31=0x5555555555555555
    bcompressw.64 w8, w0, w31                                         ; 0000: 5fc0 2a3e
    bcompressw.64 w9, w0, w30                                         ; 0004: 5fc0 2a7c
; result: w8, w9
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0`, `0` |
| `0000000000000001` | `1`, `0` |
| `dc629416f5471f4c` | `e866fb7a`, `a581c132` |

## 72. bit width for allocation sizing

Bit strings / crypto; 2 instructions, 8 bytes. Inputs: w0 (a).

```asm
; literals: w31=0x0000000000000040
    clzw.64 w8, w0                                                    ; 0000: 5b00 0150
    sub.u64 w9, w31, w8                                               ; 0004: 50fe 1a50
; result: w9
```

Candidate: bit width.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `000000000000001f` | `5` |
| `d7775b4a1260a0fb` | `40` |

## 73. integer bit floor including zero

Bit strings / crypto; 5 instructions, 20 bytes. Inputs: w0 (a).

```asm
; literals: w29=0x000000000000003f, w30=0x0000000000000001, w31=0x0000000000000000
    pcmpw.u64 w0, w31, eq -> c1                                       ; 0000: 51c0 267e
    clzw.64 w8, w0                                                    ; 0004: 5b00 0150
    sub.u64 w9, w29, w8                                               ; 0008: 50fa 1a50
    shlw.64 w10, w30, w9                                              ; 000c: 59fc 2a92
    selp w11, w31, w10, c1.p0                                         ; 0010: 54be 0ad4
; result: w11
```

Candidate: bit floor with zero semantics.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `fffffffffffffffe` | `8000000000000000` |
| `88b4b53a56410c75` | `8000000000000000` |

## 74. all required permissions

Bit strings / crypto; 1 instruction, 4 bytes. Inputs: w0 (a), w1 (m).

```asm
; literals: none
    masktstw.64 w0, w1, all -> c1                                     ; 0000: 5dc0 1342
; result: c1.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `1` |
| `0000000000000010`, `0000000080000000` | `0` |
| `974a796c12980ae3`, `0b605e173638f2ed` | `0` |

## 75. no forbidden permission

Bit strings / crypto; 1 instruction, 4 bytes. Inputs: w0 (a), w1 (m).

```asm
; literals: none
    masktstw.64 w0, w1, none -> c1                                    ; 0000: 5dc0 2342
; result: c1.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `1` |
| `0000000000000001`, `0000000000000001` | `0` |
| `971b926e9f5ec9b7`, `34491da69994c5db` | `0` |

## 76. FP closed range

FP predicates; 1 instruction, 6 bytes. Inputs: w0 (l), w1 (x), w2 (h).

```asm
; literals: none
    pcmp3f w0:f64, w1:f64, w2:f64, lt|eq, lt|eq, and, adjacent -> c1  ; 0000: 52c0 c883 3066
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpf w0:f64, w1:f64, lt|eq -> c1                                 ; 0000: 5200 1e42
    pcmpf w1:f64, w2:f64, lt|eq -> c2                                 ; 0004: 5202 1e84
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `c000000000000000`, `c030000000000000` | `0` |
| `bff0000000000000`, `bfe0000000000000`, `4020000000000000` | `1` |
| `c016000000000000`, `3ff6000000000000`, `3fc0000000000000` | `0` |

## 77. FP local maximum

FP predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c).

```asm
; literals: none
    pcmp3f w0:f64, w1:f64, w2:f64, lt, gt, and, adjacent -> c1        ; 0000: 52c0 c883 3082
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpf w0:f64, w1:f64, lt -> c1                                    ; 0000: 5200 0e42
    pcmpf w1:f64, w2:f64, gt -> c2                                    ; 0004: 5202 2684
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `4030000000000000`, `c030000000000000`, `bff0000000000000` | `0` |
| `3fe0000000000000`, `3ff0000000000000`, `3fe0000000000000` | `1` |
| `3ff8000000000000`, `4009000000000000`, `4008000000000000` | `1` |

## 78. FP unordered-or-out-of-range

FP predicates; 1 instruction, 6 bytes. Inputs: w0 (x), w1 (l), w2 (h).

```asm
; literals: none
    pcmp3f w0:f64, w1:f64, w2:f64, lt|un, gt|un, or, shared-left -> c1 ; 0000: 52c0 c883 1d92
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpf w0:f64, w1:f64, lt|un -> c1                                 ; 0000: 5200 4e42
    pcmpf w0:f64, w2:f64, gt|un -> c2                                 ; 0004: 5200 6684
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), or -> c3            ; 0008: 5452 c140 001c
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `c020000000000000`, `c000000000000000`, `3ff0000000000000` | `1` |
| `3ff0000000000000`, `c020000000000000`, `4030000000000000` | `0` |
| `4030000000000000`, `7ff0000000000000`, `bff0000000000000` | `1` |

## 79. FP interval intersection

FP predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d).

```asm
; literals: none
    pcmp4f.f64 w0, w3, w2, w1, lt|eq, lt|eq, and -> c1                ; 0000: 5340 0887 8338
; result: c1.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    pcmpf w0:f64, w3:f64, lt|eq -> c1                                 ; 0000: 5200 1e46
    pcmpf w2:f64, w1:f64, lt|eq -> c2                                 ; 0004: 5204 1e82
    pbool2m c1.pred.mask(0x1), c2.pred.mask(0x1), and -> c3           ; 0008: 5452 c140 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `4000000000000000`, `3ff0000000000000`, `c030000000000000`, `c000000000000000` | `0` |
| `4020000000000000`, `3fe0000000000000`, `0000000000000000`, `4020000000000000` | `1` |
| `401e000000000000`, `4006000000000000`, `bff2000000000000`, `4017000000000000` | `0` |

## 80. FP ordered four

FP predicates; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d).

```asm
; literals: none
    pchainf.f64 w0, w1, w2, w3, lt|eq -> c1                           ; 0000: 5600 1883 0038
; result: c1.p0
```

Unfused — 4 instructions, 18 bytes:

```asm
; literals: none
    pcmpf w0:f64, w1:f64, lt|eq -> c1                                 ; 0000: 5200 1e42
    pcmpf w1:f64, w2:f64, lt|eq -> c2                                 ; 0004: 5202 1e84
    pcmpf w2:f64, w3:f64, lt|eq -> c3                                 ; 0008: 5204 1ec6
    pbool3 c1.b0, c2.b0, c3.b0, and3 -> c4                            ; 000c: 5402 0c10 0808
; result: c4.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `3ff0000000000000`, `4000000000000000`, `bfe0000000000000`, `c020000000000000` | `0` |
| `c020000000000000`, `c020000000000000`, `3ff0000000000000`, `3ff0000000000000` | `1` |
| `bfe0000000000000`, `bffa000000000000`, `bffe000000000000`, `4001000000000000` | `0` |

## 81. FP maximum

FP arithmetic; 2 instructions, 8 bytes. Inputs: w0, w1.

```asm
; literals: none
    pcmpf w0:f64, w1:f64, gt -> c1                                    ; 0000: 5200 2642
    selp w8, w0, w1, c1.p0                                            ; 0004: 5480 0a02
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `3ff0000000000000`, `bfe0000000000000` | `3ff0000000000000` |
| `bff0000000000000`, `c000000000000000` | `bff0000000000000` |
| `c00b000000000000`, `c01d800000000000` | `c00b000000000000` |

## 82. FP minimum

FP arithmetic; 2 instructions, 8 bytes. Inputs: w0, w1.

```asm
; literals: none
    pcmpf w0:f64, w1:f64, lt -> c1                                    ; 0000: 5200 0e42
    selp w8, w0, w1, c1.p0                                            ; 0004: 5480 0a02
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `bff0000000000000`, `4000000000000000` | `bff0000000000000` |
| `c000000000000000`, `c030000000000000` | `c030000000000000` |
| `4016800000000000`, `bffe000000000000` | `bffe000000000000` |

## 83. FP multiply then add

FP arithmetic; 2 instructions, 8 bytes. Inputs: w0, w1, w2.

```asm
; literals: none
    fmul.rne w8:f64, w0:f64, w1:f64                                   ; 0000: 4980 5203
    fadd.rne w9:f64, w8:f64, w2:f64                                   ; 0004: 4810 5245
; result: w9
```

Candidate: FMA (distinct single-rounding semantics).

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `bff0000000000000`, `bfe0000000000000`, `3ff0000000000000` | `3ff8000000000000` |
| `3fe0000000000000`, `3ff0000000000000`, `4030000000000000` | `4030800000000000` |
| `3ff6000000000000`, `bffe000000000000`, `c011000000000000` | `c01b500000000000` |

## 84. FP dot product of two lanes

FP arithmetic; 3 instructions, 12 bytes. Inputs: w0, w1, w2, w3.

```asm
; literals: none
    fmul.rne w8:f64, w0:f64, w1:f64                                   ; 0000: 4980 5203
    fmul.rne w9:f64, w2:f64, w3:f64                                   ; 0004: 4984 5247
    fadd.rne w10:f64, w8:f64, w9:f64                                  ; 0008: 4810 5293
; result: w10
```

Candidate: dot2 / dual multiply-add.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `4030000000000000`, `c030000000000000`, `3fe0000000000000`, `3fe0000000000000` | `c06ff80000000000` |
| `4020000000000000`, `3ff0000000000000`, `0000000000000000`, `3ff0000000000000` | `4020000000000000` |
| `401d000000000000`, `4013800000000000`, `c018000000000000`, `c01e000000000000` | `4054160000000000` |

## 85. 2x2 determinant

FP arithmetic; 3 instructions, 12 bytes. Inputs: w0, w1, w2, w3.

```asm
; literals: none
    fmul.rne w8:f64, w0:f64, w3:f64                                   ; 0000: 4980 5207
    fmul.rne w9:f64, w1:f64, w2:f64                                   ; 0004: 4982 5245
    fsub.rne w10:f64, w8:f64, w9:f64                                  ; 0008: 48d0 5293
; result: w10
```

Candidate: multiply-subtract.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `4030000000000000`, `4030000000000000`, `4030000000000000`, `4030000000000000` | `0` |
| `3ff0000000000000`, `4030000000000000`, `bff0000000000000`, `c000000000000000` | `402c000000000000` |
| `4010000000000000`, `401b000000000000`, `401d000000000000`, `c012800000000000` | `c050dc0000000000` |

## 86. linear interpolation

FP arithmetic; 3 instructions, 12 bytes. Inputs: w0, w1, w2.

```asm
; literals: none
    fsub.rne w8:f64, w1:f64, w0:f64                                   ; 0000: 48c2 5201
    fmul.rne w9:f64, w8:f64, w2:f64                                   ; 0004: 4990 5245
    fadd.rne w10:f64, w0:f64, w9:f64                                  ; 0008: 4800 5293
; result: w10
```

Candidate: FMA after subtract.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `4020000000000000`, `4030000000000000`, `3fe0000000000000` | `4028000000000000` |
| `0000000000000000`, `c020000000000000`, `c030000000000000` | `4060000000000000` |
| `bfc0000000000000`, `bfe4000000000000`, `401d800000000000` | `c00e800000000000` |

## 87. 2D squared distance

FP arithmetic; 5 instructions, 20 bytes. Inputs: w0, w1, w2, w3.

```asm
; literals: none
    fsub.rne w8:f64, w0:f64, w2:f64                                   ; 0000: 48c0 5205
    fmul.rne w9:f64, w8:f64, w8:f64                                   ; 0004: 4990 5251
    fsub.rne w10:f64, w1:f64, w3:f64                                  ; 0008: 48c2 5287
    fmul.rne w11:f64, w10:f64, w10:f64                                ; 000c: 4994 52d5
    fadd.rne w12:f64, w9:f64, w11:f64                                 ; 0010: 4812 5317
; result: w12
```

Candidate: squared-difference accumulation.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `bff0000000000000`, `c030000000000000`, `bfe0000000000000`, `3fe0000000000000` | `4071080000000000` |
| `3ff0000000000000`, `bfe0000000000000`, `bff0000000000000`, `bff0000000000000` | `4011000000000000` |
| `bffc000000000000`, `4008000000000000`, `400e000000000000`, `c016800000000000` | `405a290000000000` |

## 88. FP midpoint

FP arithmetic; 2 instructions, 8 bytes. Inputs: w0, w1.

```asm
; literals: w31=0x3fe0000000000000
    fadd.rne w8:f64, w0:f64, w1:f64                                   ; 0000: 4800 5203
    fmul.rne w9:f64, w8:f64, w31:f64                                  ; 0004: 4990 527f
; result: w9
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `4000000000000000`, `4030000000000000` | `4022000000000000` |
| `0000000000000000`, `0000000000000000` | `0` |
| `c017800000000000`, `4000000000000000` | `bfff000000000000` |

## 89. FP absolute value

FP arithmetic; 1 instruction, 4 bytes. Inputs: w0.

```asm
; literals: w31=0x7fffffffffffffff
    andw.64 w8, w0, w31                                               ; 0000: 5800 2a3e
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000` | `0` |
| `3ff0000000000000` | `3ff0000000000000` |
| `c015000000000000` | `4015000000000000` |

## 90. mixed FP32/FP64 threshold

FP predicates; 1 instruction, 4 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    pcmpf w0:f32, w1:f64, lt -> c1                                    ; 0000: 5200 0c42
; result: c1.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `000000003f800000`, `c000000000000000` | `0` |
| `00000000c1000000`, `4020000000000000` | `1` |
| `00000000bfe00000`, `4016800000000000` | `1` |

## 91. unsigned addition overflow

Control / mixed; 1 instruction, 4 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    add.u64 w8, w0, w1 -> c1                                          ; 0000: 5080 5a02
; result: c1&0x400 != 0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `ffffffffffffffff`, `ffffffffffffffff` | `1` |
| `f25c392d08f1a27f`, `19cd93dea07d129e` | `1` |

## 92. signed addition overflow

Control / mixed; 1 instruction, 4 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    add.s64 w8, w0, w1 -> c1                                          ; 0000: 5080 7a02
; result: c1&0x800 != 0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `8000000000000000`, `8000000000000000` | `1` |
| `3e6ce2da92ce8f04`, `e2de7bcca7f54af9` | `0` |

## 93. unsigned subtraction borrow

Control / mixed; 1 instruction, 4 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    sub.u64 w8, w0, w1 -> c1                                          ; 0000: 50c0 5a02
; result: c1&0x400 != 0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000f`, `ffffffffffffffff` | `1` |
| `5b19aefd8f14231a`, `9d421b735e1e915c` | `1` |

## 94. carry and independent bound check

Control / mixed; 2 instructions, 10 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d).

```asm
; literals: none
    add.u64 w8, w0, w1 -> c1                                          ; 0000: 5080 5a02
    pcmpcw w2:u64, w3:u64, c1.int.mask(0x4), lt, and -> c2            ; 0004: 5384 5447 1215
; result: c2.p0
```

Unfused — 3 instructions, 14 bytes:

```asm
; literals: none
    add.u64 w8, w0, w1 -> c1                                          ; 0000: 5080 5a02
    pcmpw.u64 w2, w3, lt -> c2                                        ; 0004: 51c4 1686
    pbool2m c2.pred.mask(0x1), c1.int.mask(0x4), and -> c3            ; 0008: 5454 e420 0010
; result: c3.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000007`, `fffffffffffffffe`, `0000000000000007`, `fffffffffffffffe` | `1` |
| `b70237ea3bd101d5`, `7b6f4dffc2768ee6`, `846bae387bfd7e72`, `2ef51b42d9e7c128` | `0` |

## 95. conditional XOR update

Control / mixed; 3 instructions, 12 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d).

```asm
; literals: none
    pcmpw.u64 w0, w1, eq -> c1                                        ; 0000: 51c0 2642
    movew w8, w2                                                      ; 0004: b205
    xorw.u64 w8, w2, w3 @skip(c1.pred.mask(0x1))                      ; 0006: 5644 2a06 0812
; result: w8
```

Unfused — 4 instructions, 14 bytes:

```asm
; literals: none
    pcmpw.u64 w0, w1, eq -> c1                                        ; 0000: 51c0 2642
    movew w8, w2                                                      ; 0004: b205
    bc c1.p0, L000e                                                   ; 0006: 4c02 0004
    xorw.64 w8, w2, w3                                                ; 000a: 5884 2a06
L000e:
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000f`, `000000000000000f`, `000000000000000b`, `000000000000000a` | `b` |
| `000000000000000e`, `0000000000000002`, `000000000000000d`, `0000000000000007` | `a` |

## 96. choose when exactly first comparison matches

Control / mixed; 2 instructions, 12 bytes. Inputs: w0 (x), w1 (a), w2 (b), w3 (y), w4 (z).

```asm
; literals: none
    pcmp3w.u64 w0, w1, w2, lt, lt, or, shared-left -> c1              ; 0000: 5280 4883 0e24
    selpat w8, w3, w4, c1.pred.match(care=0x6, expected=0x2)          ; 0006: 5506 8a09 0008
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000a`, `0000000000000003`, `000000000000000f`, `0000000000000007`, `000000000000000f` | `f` |
| `0000000000000001`, `000000000000000b`, `000000000000000a`, `000000000000000d`, `000000000000000a` | `a` |

## 97. exactly one of three independent tests

Control / mixed; 4 instructions, 18 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d), w4 (e), w5 (f).

```asm
; literals: none
    pcmpw.u64 w0, w1, lt -> c1                                        ; 0000: 51c0 1642
    pcmpw.u64 w2, w3, eq -> c2                                        ; 0004: 51c4 2686
    pcmpw.u64 w4, w5, gt -> c3                                        ; 0008: 51c8 46ca
    pbool3 c1.b0, c2.b0, c3.b0, one-of-three -> c4                    ; 000c: 5402 0c10 0168
; result: c4.p0
```

Candidate: mixed-relations six-source compare reduction.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `1` |
| `0000000000000004`, `0000000000000003`, `000000000000000a`, `0000000000000003`, `0000000000000001`, `000000000000000c` | `0` |
| `0000000000000000`, `000000000000000d`, `0000000000000006`, `000000000000000b`, `0000000000000008`, `0000000000000004` | `0` |

## 98. two-of-three comparator quorum

Control / mixed; 4 instructions, 18 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d), w4 (e), w5 (f).

```asm
; literals: none
    pcmpw.u64 w0, w1, lt -> c1                                        ; 0000: 51c0 1642
    pcmpw.u64 w2, w3, lt -> c2                                        ; 0004: 51c4 1686
    pcmpw.u64 w4, w5, lt -> c3                                        ; 0008: 51c8 16ca
    pbool3 c1.b0, c2.b0, c3.b0, majority -> c4                        ; 000c: 5402 0c10 0e88
; result: c4.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000d`, `0000000000000003`, `0000000000000001`, `0000000000000007`, `0000000000000006`, `0000000000000009` | `1` |
| `0000000000000004`, `0000000000000001`, `000000000000000f`, `000000000000000d`, `000000000000000c`, `0000000000000004` | `0` |

## 99. signed byte compared with unsigned word

Control / mixed; 1 instruction, 6 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: none
    pcmpwx w0:s8, w1:u32, lt -> c1                                    ; 0000: 5240 7042 0002
; result: c1.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `ffffffffffffffff`, `ffffffffffffffff` | `1` |
| `5035fae3953f4810`, `0398015101672daf` | `1` |

## 100. floating overflow-or-independent-threshold

Control / mixed; 2 instructions, 10 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d).

```asm
; literals: none
    fmul.rne w8:f64, w0:f64, w1:f64 -> c1                             ; 0000: 4a00 0203
    pcmpcf w2:f64, w3:f64, c1.fp.mask(0x2), lt, or -> c2              ; 0004: 53c4 7446 0ec8
; result: c2.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `c030000000000000`, `ffe1ccf385ebc8a0`, `bff0000000000000`, `7fe1ccf385ebc8a0` | `1` |
| `bff0000000000000`, `bff0000000000000`, `4020000000000000`, `c030000000000000` | `0` |
| `4000000000000000`, `0000000000000000`, `4020000000000000`, `4000000000000000` | `0` |

## 101. software W64 multiplication

Gap probes; 10 instructions, 34 bytes. Inputs: w0 (a), w1 (b).

```asm
; literals: w30=0x0000000000000001, w31=0x0000000000000000
    movew w8, w31                                                     ; 0000: b23f
    movew w9, w0                                                      ; 0002: b241
    movew w10, w1                                                     ; 0004: b283
L0006:
    btstw.64 w10, w31 -> c1                                           ; 0006: 5d94 037e
    bc !c1.p0, L0012                                                  ; 000a: 4c02 0804
    add.u64 w8, w8, w9                                                ; 000e: 5090 1a12
L0012:
    shlw.64 w9, w9, w30                                               ; 0012: 59d2 2a7c
    shrw.64 w10, w10, w30                                             ; 0016: 5a14 2abc
    pcmpw.u64 w10, w31, lt|gt -> c1                                   ; 001a: 51d4 567e
    bc c1.p0, L0006                                                   ; 001e: 4c02 07f4
; result: w8
```

Candidate: integer multiply; low/high product forms.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000f`, `000000000000003f` | `3b1` |
| `dfe85f7d2aaa96a9`, `f36458bbd9cf684b` | `62a91218e0d5cb83` |

## 102. software W64 quotient and remainder

Gap probes; 18 instructions, 66 bytes. Inputs: w0, w1.

```asm
; literals: w28=0x000000000000003f, w29=0x0000000000000040, w30=0x0000000000000001, w31=0x0000000000000000
    movew w8, w31                                                     ; 0000: b23f
    movew w9, w31                                                     ; 0002: b27f
    movew w10, w0                                                     ; 0004: b281
    movew w11, w29                                                    ; 0006: b2fb
L0008:
    btstw.64 w9, w28 -> c2                                            ; 0008: 5d92 0578
    shrw.64 w12, w10, w28                                             ; 000c: 5a14 2b38
    shlw.64 w9, w9, w30                                               ; 0010: 59d2 2a7c
    orw.64 w9, w9, w12                                                ; 0014: 5852 2a58
    shlw.64 w10, w10, w30                                             ; 0018: 59d4 2abc
    shlw.64 w8, w8, w30                                               ; 001c: 59d0 2a3c
    pcmpw.u64 w9, w1, eq|gt -> c3                                     ; 0020: 51d2 66c2
    pbool2m c2.pred.mask(0x1), c3.pred.mask(0x1), or -> c4            ; 0024: 5454 0161 001c
    bc !c4.p0, L0036                                                  ; 002a: 4c08 0806
    sub.u64 w9, w9, w1                                                ; 002e: 50d2 1a42
    orw.64 w8, w8, w30                                                ; 0032: 5850 2a3c
L0036:
    sub.u64 w11, w11, w30                                             ; 0036: 50d6 1afc
    pcmpw.u64 w11, w31, lt|gt -> c1                                   ; 003a: 51d6 567e
    bc c1.p0, L0008                                                   ; 003e: 4c02 07e5
; result: w8, w9
```

Candidate: integer DIV/REM or dual-result DIVREM.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000001` | `0`, `0` |
| `fffffffffffffffe`, `0000000080000000` | `1ffffffff`, `7ffffffe` |
| `9bc0c97d53dcd756`, `c64189b1d5c6b6bc` | `0`, `9bc0c97d53dcd756` |

## 103. dynamic bit-field extraction

Integer arithmetic; 4 instructions, 16 bytes. Inputs: w0 (a), w1 (start), w2 (n).

```asm
; literals: w31=0x0000000000000001
    shlw.64 w8, w31, w2                                               ; 0000: 59fe 2a04
    sub.u64 w9, w8, w31                                               ; 0004: 50d0 1a7e
    shrw.64 w10, w0, w1                                               ; 0008: 5a00 2a82
    andw.64 w11, w10, w9                                              ; 000c: 5814 2ad2
; result: w11
```

Candidate: register-controlled bit-field extraction.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000007`, `0000000000000030`, `000000000000000f` | `0` |
| `4d96a38906bb666e`, `0000000000000025`, `000000000000001b` | `26cb51c` |

## 104. dynamic bit-field insertion

Integer arithmetic; 7 instructions, 28 bytes. Inputs: w0 (a), w1 (b), w2 (start), w3 (n).

```asm
; literals: w31=0x0000000000000001
    shlw.64 w8, w31, w3                                               ; 0000: 59fe 2a06
    sub.u64 w9, w8, w31                                               ; 0004: 50d0 1a7e
    shlw.64 w10, w9, w2                                               ; 0008: 59d2 2a84
    andnw.64 w11, w0, w10                                             ; 000c: 5900 2ad4
    andw.64 w12, w1, w9                                               ; 0010: 5802 2b12
    shlw.64 w13, w12, w2                                              ; 0014: 59d8 2b44
    orw.64 w14, w11, w13                                              ; 0018: 5856 2b9a
; result: w14
```

Candidate: register-controlled bit-field insertion.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `0000000000000002`, `00000000000000ff`, `0000000000000001`, `0000000000000040` | `1fe` |
| `f31bbcc00702a009`, `f3271a19bbd942d4`, `0000000000000016`, `000000000000003f` | `866ef650b502a009` |

## 105. mixed FP64 plus FP32 to FP32

FP arithmetic; 1 instruction, 4 bytes. Inputs: w0, w1.

```asm
; literals: none
    fadd.rne w8:f32, w0:f64, w1:f32                                   ; 0000: 4800 0203
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `c030000000000000`, `00000000c1000000` | `c1c00000` |
| `4030000000000000`, `0000000040000000` | `41900000` |
| `c000000000000000`, `00000000c0900000` | `c0d00000` |

## 106. FP64 narrow to FP32

Gap probes; 1 instruction, 4 bytes. Inputs: w0 (a).

```asm
; literals: none
    fcvt.rne w8:f32, w0:f64                                           ; 0000: 4fc0 0201
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `3ff0000000000000` | `3f800000` |
| `bff0000000000000` | `bf800000` |
| `c3fb4f62b975fbbe` | `dfda7b16` |

## 107. FP32 widen to FP64

Gap probes; 1 instruction, 4 bytes. Inputs: w0 (a).

```asm
; literals: none
    fcvt.rne w8:f64, w0:f32                                           ; 0000: 4fc0 0a00
; result: w8
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000041800000` | `4030000000000000` |
| `0000000041800000` | `4030000000000000` |
| `00000000409c0000` | `4013800000000000` |

## 108. checked FP64 to signed R32

Gap probes; 1 instruction, 4 bytes. Inputs: w0 (a).

```asm
; literals: none
    ftoi.rtz r24:s32, w0:f64                                          ; 0000: 4f80 1e01
; result: r24
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `3ff0000000000000` | `1` |
| `c6293e5939a08cea` | `80000000` |
| `4020000000000000` | `8` |

## 109. finite FP classification

Gap probes; 2 instructions, 10 bytes. Inputs: w0.

```asm
; literals: none
    fcmp w0:f64, w0:f64, lt|eq|gt|un -> c1                            ; 0000: 5000 f205
    pbool2m c1.fp.mask(0x3), c0.pred.mask(0x0), nor -> c2             ; 0004: 5472 8018 0002
; result: c2.p0
```

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `3fe0000000000000` | `1` |
| `fff0000000000000` | `0` |
| `c030000000000000` | `1` |

## 110. conditional accumulator update

Gap probes; 4 instructions, 14 bytes. Inputs: w0 (a), w1 (b), w2 (c), w3 (d).

```asm
; literals: none
    pcmpw.u64 w0, w1, lt -> c1                                        ; 0000: 51c0 1642
    movew w8, w2                                                      ; 0004: b205
    bc !c1.p0, L000e                                                  ; 0006: 4c02 0804
    add.u64 w8, w2, w3                                                ; 000a: 5084 1a06
L000e:
; result: w8
```

Candidate: guarded integer arithmetic, conditional read/modify/write.

| Raw W inputs (hex) | Oracle outputs (hex) |
|---|---|
| `0000000000000000`, `0000000000000000`, `0000000000000000`, `0000000000000000` | `0` |
| `000000000000000f`, `0000000000000000`, `0000000000000001`, `000000000000000a` | `1` |
| `000000000000000d`, `0000000000000003`, `0000000000000007`, `0000000000000004` | `7` |

