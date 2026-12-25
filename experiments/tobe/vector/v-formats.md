# W64 / V128 provisional opcode forms

Each row is a distinct proposed major (including GP, GC, POST and POSTCMP). Fields are in packed-payload order, low to high. Width codes 0/1/2/3 = 8/16/32/64; 3 invalid V128 numeric lanes. All values/semantics provisional; reserved and profile legality in documentation.

| Opcode | Operation | Bytes | Payload | Fields | Tier |
|---|---|---:|---:|---|---|
| 0x280 | ADDV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 SAT:1 | core |
| 0x281 | SUBV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 SAT:1 | core |
| 0x282 | MULV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 SAT:1 | core |
| 0x283 | MULHIV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 SAT:1 | core |
| 0x284 | DIVV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 SAT:1 | core |
| 0x285 | REMV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 SAT:1 | core |
| 0x286 | MINV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 SAT:1 | core |
| 0x287 | MAXV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 SAT:1 | core |
| 0x288 | ABDIFFV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 SAT:1 | core |
| 0x289 | NEGV | 4 | 14 | A:5 D:5 W:2 S:1 SAT:1 | core |
| 0x28a | ABSV | 4 | 14 | A:5 D:5 W:2 S:1 SAT:1 | core |
| 0x28b | AVGV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 ROUND:1 | candidate |
| 0x28c | MULLV | 4 | 19 | A:5 B:5 D:5 W:2 AS:1 BS:1 | core |
| 0x28d | MULHV | 4 | 19 | A:5 B:5 D:5 W:2 AS:1 BS:1 | core |
| 0x28e | FADDV | 4 | 20 | A:5 B:5 D:5 FMT:2 RM:3 | core |
| 0x28f | FSUBV | 4 | 20 | A:5 B:5 D:5 FMT:2 RM:3 | core |
| 0x290 | FMULV | 4 | 20 | A:5 B:5 D:5 FMT:2 RM:3 | core |
| 0x291 | FDIVV | 4 | 20 | A:5 B:5 D:5 FMT:2 RM:3 | core |
| 0x292 | FMINV | 4 | 20 | A:5 B:5 D:5 FMT:2 RM:3 | core |
| 0x293 | FMAXV | 4 | 20 | A:5 B:5 D:5 FMT:2 RM:3 | core |
| 0x294 | FREMV | 4 | 20 | A:5 B:5 D:5 FMT:2 RM:3 | core |
| 0x295 | FMODV | 4 | 20 | A:5 B:5 D:5 FMT:2 RM:3 | core |
| 0x296 | FSQRTV | 4 | 15 | A:5 D:5 FMT:2 RM:3 | core |
| 0x297 | FNEGV | 4 | 15 | A:5 D:5 FMT:2 RM:3 | core |
| 0x298 | FABSV | 4 | 15 | A:5 D:5 FMT:2 RM:3 | core |
| 0x299 | FROUNDV | 4 | 15 | A:5 D:5 FMT:2 RM:3 | core |
| 0x29a | FRECIPV | 4 | 15 | A:5 D:5 FMT:2 RM:3 | core |
| 0x29b | FRSQRTV | 4 | 15 | A:5 D:5 FMT:2 RM:3 | core |
| 0x29c | QMUL15V | 4 | 16 | A:5 B:5 D:5 SAT:1 | core |
| 0x29d | ITOFV | 4 | 19 | A:5 D:5 SW:2 DF:2 S:1 HALF:1 RM:3 | core |
| 0x29e | FTOIV | 4 | 20 | A:5 D:5 SF:2 DW:2 S:1 HALF:1 RM:3 SAT:1 | core |
| 0x29f | FCVTV | 4 | 18 | A:5 D:5 SF:2 DF:2 HALF:1 RM:3 | core |
| 0x2a0 | EXTLV | 4 | 13 | A:5 D:5 W:2 S:1 | core |
| 0x2a1 | EXTHV | 4 | 13 | A:5 D:5 W:2 S:1 | core |
| 0x2a2 | PACKV | 4 | 21 | A:5 B:5 D:5 W:2 AS:1 DS:1 SAT:1 ROUND:1 | core |
| 0x2a3 | ANDV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2a4 | ORV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2a5 | XORV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2a6 | ANDNV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2a7 | ORNV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2a8 | XNORV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2a9 | NOTV | 4 | 12 | A:5 D:5 W:2 | core |
| 0x2aa | SHLV | 4 | 19 | A:5 B:5 D:5 W:2 CM:2 | core |
| 0x2ab | SHRV | 4 | 19 | A:5 B:5 D:5 W:2 CM:2 | core |
| 0x2ac | SARV | 4 | 19 | A:5 B:5 D:5 W:2 CM:2 | core |
| 0x2ad | ROLV | 4 | 19 | A:5 B:5 D:5 W:2 CM:2 | core |
| 0x2ae | RORV | 4 | 19 | A:5 B:5 D:5 W:2 CM:2 | core |
| 0x2af | SHLIV | 4 | 18 | A:5 D:5 W:2 COUNT:6 | core |
| 0x2b0 | SHRIV | 4 | 18 | A:5 D:5 W:2 COUNT:6 | core |
| 0x2b1 | SARIV | 4 | 18 | A:5 D:5 W:2 COUNT:6 | core |
| 0x2b2 | ROLIV | 4 | 18 | A:5 D:5 W:2 COUNT:6 | core |
| 0x2b3 | RORIV | 4 | 18 | A:5 D:5 W:2 COUNT:6 | core |
| 0x2b4 | POPCNTV | 4 | 12 | A:5 D:5 W:2 | core |
| 0x2b5 | CLZV | 4 | 12 | A:5 D:5 W:2 | core |
| 0x2b6 | CTZV | 4 | 12 | A:5 D:5 W:2 | core |
| 0x2b7 | CLSV | 4 | 12 | A:5 D:5 W:2 | core |
| 0x2b8 | REVBITV | 4 | 12 | A:5 D:5 W:2 | core |
| 0x2b9 | REVBYTEV | 4 | 12 | A:5 D:5 W:2 | core |
| 0x2ba | BSETV | 4 | 19 | A:5 B:5 D:5 W:2 CM:2 | core |
| 0x2bb | BCLRV | 4 | 19 | A:5 B:5 D:5 W:2 CM:2 | core |
| 0x2bc | BTOGV | 4 | 19 | A:5 B:5 D:5 W:2 CM:2 | core |
| 0x2bd | BGETV | 4 | 19 | A:5 B:5 D:5 W:2 CM:2 | core |
| 0x2be | BTESTV | 4 | 20 | A:5 B:5 D:5 W:2 TEST:2 BANK:1 | core |
| 0x2bf | MASKTESTV | 4 | 20 | A:5 B:5 D:5 W:2 TEST:2 BANK:1 | core |
| 0x2c0 | CLMULV | 4 | 17 | A:5 B:5 D:5 W:2 | candidate |
| 0x2c1 | CLMULHIV | 4 | 17 | A:5 B:5 D:5 W:2 | candidate |
| 0x2c2 | BDEPOSITV | 4 | 17 | A:5 B:5 D:5 W:2 | candidate |
| 0x2c3 | BCOMPRESSV | 4 | 17 | A:5 B:5 D:5 W:2 | candidate |
| 0x2c4 | MOVV | 4 | 10 | A:5 D:5 | core |
| 0x2c5 | RV | 4 | 21 | A:5 D:5 W:2 MODE:3 INDEX:5 SIGN:1 | core |
| 0x2c6 | VR | 4 | 21 | A:5 D:5 W:2 MODE:3 INDEX:5 SIGN:1 | core |
| 0x2c7 | WV | 4 | 21 | A:5 D:5 W:2 MODE:3 INDEX:5 SIGN:1 | core |
| 0x2c8 | VW | 4 | 21 | A:5 D:5 W:2 MODE:3 INDEX:5 SIGN:1 | core |
| 0x2c9 | SPLATV | 4 | 17 | A:5 D:5 W:2 INDEX:5 | core |
| 0x2ca | ZIPLV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2cb | ZIPHV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2cc | UZPEV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2cd | UZPOV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2ce | TRNEV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2cf | TRNOV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2d0 | JOINLV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2d1 | JOINHV | 4 | 17 | A:5 B:5 D:5 W:2 | core |
| 0x2d2 | ALIGNV | 4 | 20 | A:5 B:5 D:5 OFF:5 | core |
| 0x2d3 | REVERSEV | 4 | 12 | A:5 D:5 W:2 | core |
| 0x2d4 | ROTLANEV | 4 | 17 | A:5 D:5 W:2 INDEX:5 | core |
| 0x2d5 | SHUFFLEV | 4 | 20 | A:5 D:5 W:2 IMM:8 | core |
| 0x2d6 | PERMV | 4 | 18 | A:5 B:5 D:5 W:2 OOR:1 | core |
| 0x2d7 | TBLV | 4 | 18 | A:5 B:5 D:5 W:2 OOR:1 | core |
| 0x2d8 | PREFIXV | 4 | 16 | A:5 D:5 W:2 S:1 OP:2 EXCL:1 | candidate |
| 0x2d9 | CMPV.R | 4 | 21 | A:5 B:5 D:5 W:2 S:1 REL:3 | core |
| 0x2da | CMPV.W | 4 | 18 | A:5 B:5 D:5 W:2 S:1 | core |
| 0x2db | FCMPV.R | 4 | 21 | A:5 B:5 D:5 FMT:2 REL:4 | core |
| 0x2dc | FCMPV.W | 4 | 17 | A:5 B:5 D:5 FMT:2 | core |
| 0x2dd | MTEST | 4 | 17 | A:5 D:5 W:2 SEL:4 INV:1 | core |
| 0x2de | MEXPAND | 4 | 16 | A:5 D:5 W:2 PAT:4 | core |
| 0x2df | MASKFILLV | 4 | 18 | A:5 D:5 W:2 K:1 SEL:4 INV:1 | core |
| 0x2e0 | MASKGETV | 4 | 20 | A:5 D:5 W:2 MODE:2 BIT:6 | core |
| 0x2e1 | ANYV | 4 | 16 | A:5 C:3 W:2 K:1 SEL:4 INV:1 | core |
| 0x2e2 | ALLV | 4 | 16 | A:5 C:3 W:2 K:1 SEL:4 INV:1 | core |
| 0x2e3 | NONEV | 4 | 16 | A:5 C:3 W:2 K:1 SEL:4 INV:1 | core |
| 0x2e4 | COUNTMASKV | 4 | 18 | A:5 D:5 W:2 K:1 SEL:4 INV:1 | core |
| 0x2e5 | FIRSTMASKV | 4 | 18 | A:5 D:5 W:2 K:1 SEL:4 INV:1 | core |
| 0x2e6 | LASTMASKV | 4 | 18 | A:5 D:5 W:2 K:1 SEL:4 INV:1 | core |
| 0x2e7 | NEGV.RESP | 4 | 21 | A:5 D:5 W:2 S:1 SAT:1 WD:5 G:2 | core |
| 0x2e8 | ABSV.RESP | 4 | 21 | A:5 D:5 W:2 S:1 SAT:1 WD:5 G:2 | core |
| 0x2e9 | QMUL15V.POST | 4 | 18 | A:5 B:5 D:5 SAT:1 ACT:2 | core |
| 0x2ea | PAIRADDV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 SAT:1 | core |
| 0x2eb | PAIRMINV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 SAT:1 | core |
| 0x2ec | PAIRMAXV | 4 | 19 | A:5 B:5 D:5 W:2 S:1 SAT:1 | core |
| 0x2ed | WPAIRADDV | 4 | 13 | A:5 D:5 W:2 S:1 | core |
| 0x2ee | FPAIRADDV | 4 | 20 | A:5 B:5 D:5 FMT:2 RM:3 | core |
| 0x2ef | FPAIRMINV | 4 | 20 | A:5 B:5 D:5 FMT:2 RM:3 | core |
| 0x2f0 | FPAIRMAXV | 4 | 20 | A:5 B:5 D:5 FMT:2 RM:3 | core |
| 0x2f1 | SUMV | 4 | 14 | A:5 D:5 W:2 S:1 SAT:1 | core |
| 0x2f2 | MINREDV | 4 | 14 | A:5 D:5 W:2 S:1 SAT:1 | core |
| 0x2f3 | MAXREDV | 4 | 14 | A:5 D:5 W:2 S:1 SAT:1 | core |
| 0x2f4 | ANDREDV | 4 | 14 | A:5 D:5 W:2 S:1 SAT:1 | core |
| 0x2f5 | ORREDV | 4 | 14 | A:5 D:5 W:2 S:1 SAT:1 | core |
| 0x2f6 | XORREDV | 4 | 14 | A:5 D:5 W:2 S:1 SAT:1 | core |
| 0x2f7 | POPCNTREDV | 4 | 14 | A:5 D:5 W:2 S:1 SAT:1 | core |
| 0x2f8 | DOTREDV | 4 | 20 | A:5 B:5 D:5 W:2 AS:1 BS:1 SAT:1 | core |
| 0x2f9 | SADREDV | 4 | 20 | A:5 B:5 D:5 W:2 AS:1 BS:1 SAT:1 | core |
| 0x2fa | FSUMV | 4 | 17 | A:5 D:5 SF:2 DF:2 RM:3 | core |
| 0x2fb | FMINREDV | 4 | 17 | A:5 D:5 SF:2 DF:2 RM:3 | core |
| 0x2fc | FMAXREDV | 4 | 17 | A:5 D:5 SF:2 DF:2 RM:3 | core |
| 0x2fd | LDV | 4 | 21 | BASE:5 D:5 DISP:11 | core |
| 0x2fe | STV | 4 | 21 | BASE:5 D:5 DISP:11 | core |
| 0x2ff | LDSPLATV | 4 | 21 | BASE:5 D:5 W:2 DISP:9 | core |
| 0x300 | ADCV | 6 | 23 | A:5 B:5 D:5 M:5 W:2 S:1 | candidate |
| 0x301 | SBBV | 6 | 23 | A:5 B:5 D:5 M:5 W:2 S:1 | candidate |
| 0x302 | MACV | 6 | 24 | A:5 B:5 E:5 D:5 W:2 S:1 SAT:1 | core |
| 0x303 | MACLV | 6 | 25 | A:5 B:5 E:5 D:5 W:2 AS:1 BS:1 SAT:1 | core |
| 0x304 | MACHV | 6 | 25 | A:5 B:5 E:5 D:5 W:2 AS:1 BS:1 SAT:1 | core |
| 0x305 | DOTV | 6 | 27 | A:5 B:5 E:5 D:5 W:2 AS:1 BS:1 GROUP:2 SAT:1 | core |
| 0x306 | FMAV | 6 | 27 | A:5 B:5 E:5 D:5 FMT:2 RM:3 SIGNS:2 | core |
| 0x307 | FMALV | 6 | 29 | A:5 B:5 E:5 D:5 SF:2 DF:2 RM:3 SIGNS:2 | core |
| 0x308 | FMAHV | 6 | 29 | A:5 B:5 E:5 D:5 SF:2 DF:2 RM:3 SIGNS:2 | core |
| 0x309 | FDOTV | 6 | 29 | A:5 B:5 E:5 D:5 SF:2 DF:2 GROUP:2 RM:3 | candidate |
| 0x30a | QMULV | 6 | 27 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 | core |
| 0x30b | QDIVV | 6 | 27 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 | core |
| 0x30c | QMACV | 6 | 32 | A:5 B:5 E:5 D:5 QT:8 RM:3 SAT:1 | core |
| 0x30d | QRESCALEV | 6 | 28 | A:5 D:5 W:2 SF:6 DF:6 RM:3 SAT:1 | core |
| 0x30e | QPACKV | 6 | 33 | A:5 B:5 D:5 SW:2 SF:6 DF:6 RM:3 SAT:1 | core |
| 0x30f | RSHRPACKV | 6 | 29 | A:5 B:5 D:5 W:2 AS:1 DS:1 SAT:1 COUNT:6 RM:3 | core |
| 0x310 | LOG3V | 6 | 28 | A:5 B:5 E:5 D:5 TRUTH:8 | core |
| 0x311 | FSHV | 6 | 25 | A:5 B:5 E:5 D:5 W:2 DIR:1 CM:2 | core |
| 0x312 | RSHRV | 6 | 23 | A:5 B:5 D:5 W:2 S:1 CM:2 RM:3 | core |
| 0x313 | RSHRIV | 6 | 22 | A:5 D:5 W:2 S:1 COUNT:6 RM:3 | core |
| 0x314 | BFEXTV | 6 | 26 | A:5 D:5 W:2 START:6 LEN:7 S:1 | candidate |
| 0x315 | BFINSV | 6 | 30 | A:5 B:5 D:5 W:2 START:6 LEN:7 | candidate |
| 0x316 | INSERTV | 6 | 23 | A:5 B:5 D:5 W:2 INDEX:5 BANK:1 | core |
| 0x317 | EXCHV | 6 | 22 | A:5 D:5 W:2 I:5 J:5 | core |
| 0x318 | PERM2V | 6 | 23 | A:5 B:5 E:5 D:5 W:2 OOR:1 | core |
| 0x319 | COMPRESSV | 6 | 28 | A:5 B:5 D:5 M:5 W:2 Z:1 K:1 SEL:4 | candidate |
| 0x31a | EXPANDV | 6 | 28 | A:5 B:5 D:5 M:5 W:2 Z:1 K:1 SEL:4 | candidate |
| 0x31b | QCMPV.R | 6 | 26 | A:5 B:5 D:5 QT:8 REL:3 | core |
| 0x31c | QCMPV.W | 6 | 23 | A:5 B:5 D:5 QT:8 | core |
| 0x31d | CMP3V.R | 6 | 34 | A:5 B:5 E:5 D:5 W:2 S:1 R1:3 R2:3 TRUTH:4 ADJ:1 | core |
| 0x31e | CMP3V.W | 6 | 34 | A:5 B:5 E:5 D:5 W:2 S:1 R1:3 R2:3 TRUTH:4 ADJ:1 | core |
| 0x31f | FCMP3V.R | 6 | 35 | A:5 B:5 E:5 D:5 FMT:2 R1:4 R2:4 TRUTH:4 ADJ:1 | core |
| 0x320 | FCMP3V.W | 6 | 35 | A:5 B:5 E:5 D:5 FMT:2 R1:4 R2:4 TRUTH:4 ADJ:1 | core |
| 0x321 | PCHAINV.R | 6 | 31 | A:5 B:5 E:5 F:5 D:5 W:2 S:1 REL:3 | core |
| 0x322 | PCHAINV.W | 6 | 31 | A:5 B:5 E:5 F:5 D:5 W:2 S:1 REL:3 | core |
| 0x323 | FPCHAINV.R | 6 | 31 | A:5 B:5 E:5 F:5 D:5 FMT:2 REL:4 | core |
| 0x324 | FPCHAINV.W | 6 | 31 | A:5 B:5 E:5 F:5 D:5 FMT:2 REL:4 | core |
| 0x325 | CMPCV.R | 6 | 35 | A:5 B:5 M:5 D:5 W:2 S:1 REL:3 K:1 SEL:4 TRUTH:4 | core |
| 0x326 | CMPCV.W | 6 | 35 | A:5 B:5 M:5 D:5 W:2 S:1 REL:3 K:1 SEL:4 TRUTH:4 | core |
| 0x327 | FCMPCV.R | 6 | 35 | A:5 B:5 M:5 D:5 FMT:2 REL:4 K:1 SEL:4 TRUTH:4 | core |
| 0x328 | FCMPCV.W | 6 | 35 | A:5 B:5 M:5 D:5 FMT:2 REL:4 K:1 SEL:4 TRUTH:4 | core |
| 0x329 | SELECTV.R | 6 | 23 | A:5 B:5 D:5 M:5 W:2 INV:1 | core |
| 0x32a | SELECTV.W | 6 | 27 | A:5 B:5 D:5 M:5 W:2 SEL:4 INV:1 | core |
| 0x32b | SELECTPATV | 6 | 31 | A:5 B:5 D:5 M:5 W:2 CARE:4 EXPECT:4 INV:1 | core |
| 0x32c | ADDV.RESP | 6 | 26 | A:5 B:5 D:5 W:2 S:1 SAT:1 WD:5 G:2 | core |
| 0x32d | SUBV.RESP | 6 | 26 | A:5 B:5 D:5 W:2 S:1 SAT:1 WD:5 G:2 | core |
| 0x32e | MULV.RESP | 6 | 26 | A:5 B:5 D:5 W:2 S:1 SAT:1 WD:5 G:2 | core |
| 0x32f | MULHIV.RESP | 6 | 26 | A:5 B:5 D:5 W:2 S:1 SAT:1 WD:5 G:2 | core |
| 0x330 | DIVV.RESP | 6 | 26 | A:5 B:5 D:5 W:2 S:1 SAT:1 WD:5 G:2 | core |
| 0x331 | REMV.RESP | 6 | 26 | A:5 B:5 D:5 W:2 S:1 SAT:1 WD:5 G:2 | core |
| 0x332 | FADDV.RESP | 6 | 27 | A:5 B:5 D:5 FMT:2 RM:3 WD:5 G:2 | core |
| 0x333 | FSUBV.RESP | 6 | 27 | A:5 B:5 D:5 FMT:2 RM:3 WD:5 G:2 | core |
| 0x334 | FMULV.RESP | 6 | 27 | A:5 B:5 D:5 FMT:2 RM:3 WD:5 G:2 | core |
| 0x335 | FDIVV.RESP | 6 | 27 | A:5 B:5 D:5 FMT:2 RM:3 WD:5 G:2 | core |
| 0x336 | FSQRTV.RESP | 6 | 22 | A:5 D:5 FMT:2 RM:3 WD:5 G:2 | core |
| 0x337 | FRECIPV.RESP | 6 | 22 | A:5 D:5 FMT:2 RM:3 WD:5 G:2 | core |
| 0x338 | FRSQRTV.RESP | 6 | 22 | A:5 D:5 FMT:2 RM:3 WD:5 G:2 | core |
| 0x339 | FMAV.RESP | 6 | 34 | A:5 B:5 E:5 D:5 FMT:2 RM:3 SIGNS:2 WD:5 G:2 | core |
| 0x33a | QMULV.RESP | 6 | 34 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 WD:5 G:2 | core |
| 0x33b | QDIVV.RESP | 6 | 34 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 WD:5 G:2 | core |
| 0x33c | ADDV.GP | 6 | 34 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x33d | SUBV.GP | 6 | 34 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x33e | MULV.GP | 6 | 34 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x33f | MULHIV.GP | 6 | 34 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x340 | DIVV.GP | 6 | 34 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x341 | REMV.GP | 6 | 34 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x342 | MINV.GP | 6 | 34 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x343 | MAXV.GP | 6 | 34 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x344 | NEGV.GP | 6 | 29 | A:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x345 | ABSV.GP | 6 | 29 | A:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x346 | FADDV.GP | 6 | 35 | A:5 B:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x347 | FSUBV.GP | 6 | 35 | A:5 B:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x348 | FMULV.GP | 6 | 35 | A:5 B:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x349 | FDIVV.GP | 6 | 35 | A:5 B:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x34a | FMINV.GP | 6 | 35 | A:5 B:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x34b | FMAXV.GP | 6 | 35 | A:5 B:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x34c | FSQRTV.GP | 6 | 30 | A:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x34d | FRECIPV.GP | 6 | 30 | A:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x34e | FRSQRTV.GP | 6 | 30 | A:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x34f | BITV.GP | 6 | 37 | A:5 B:5 D:5 W:2 OP:5 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x350 | ADDV.POST | 6 | 32 | A:5 B:5 D:5 W:2 S:1 SAT:1 F:5 SEL:6 ACT:2 | core |
| 0x351 | ADDV.POSTCMP | 6 | 34 | A:5 B:5 D:5 W:2 S:1 SAT:1 F:5 EBOUND:5 REL:3 ACT:2 | core |
| 0x352 | SUBV.POST | 6 | 32 | A:5 B:5 D:5 W:2 S:1 SAT:1 F:5 SEL:6 ACT:2 | core |
| 0x353 | SUBV.POSTCMP | 6 | 34 | A:5 B:5 D:5 W:2 S:1 SAT:1 F:5 EBOUND:5 REL:3 ACT:2 | core |
| 0x354 | MULV.POST | 6 | 32 | A:5 B:5 D:5 W:2 S:1 SAT:1 F:5 SEL:6 ACT:2 | core |
| 0x355 | MULV.POSTCMP | 6 | 34 | A:5 B:5 D:5 W:2 S:1 SAT:1 F:5 EBOUND:5 REL:3 ACT:2 | core |
| 0x356 | NEGV.POST | 6 | 27 | A:5 D:5 W:2 S:1 SAT:1 F:5 SEL:6 ACT:2 | core |
| 0x357 | NEGV.POSTCMP | 6 | 29 | A:5 D:5 W:2 S:1 SAT:1 F:5 EBOUND:5 REL:3 ACT:2 | core |
| 0x358 | ABSV.POST | 6 | 27 | A:5 D:5 W:2 S:1 SAT:1 F:5 SEL:6 ACT:2 | core |
| 0x359 | ABSV.POSTCMP | 6 | 29 | A:5 D:5 W:2 S:1 SAT:1 F:5 EBOUND:5 REL:3 ACT:2 | core |
| 0x35a | FADDV.POST | 6 | 33 | A:5 B:5 D:5 FMT:2 RM:3 F:5 SEL:6 ACT:2 | core |
| 0x35b | FADDV.POSTCMP | 6 | 36 | A:5 B:5 D:5 FMT:2 RM:3 F:5 EBOUND:5 REL:4 ACT:2 | core |
| 0x35c | FSUBV.POST | 6 | 33 | A:5 B:5 D:5 FMT:2 RM:3 F:5 SEL:6 ACT:2 | core |
| 0x35d | FSUBV.POSTCMP | 6 | 36 | A:5 B:5 D:5 FMT:2 RM:3 F:5 EBOUND:5 REL:4 ACT:2 | core |
| 0x35e | FMULV.POST | 6 | 33 | A:5 B:5 D:5 FMT:2 RM:3 F:5 SEL:6 ACT:2 | core |
| 0x35f | FMULV.POSTCMP | 6 | 36 | A:5 B:5 D:5 FMT:2 RM:3 F:5 EBOUND:5 REL:4 ACT:2 | core |
| 0x360 | FNEGV.POST | 6 | 28 | A:5 D:5 FMT:2 RM:3 F:5 SEL:6 ACT:2 | core |
| 0x361 | FNEGV.POSTCMP | 6 | 31 | A:5 D:5 FMT:2 RM:3 F:5 EBOUND:5 REL:4 ACT:2 | core |
| 0x362 | FABSV.POST | 6 | 28 | A:5 D:5 FMT:2 RM:3 F:5 SEL:6 ACT:2 | core |
| 0x363 | FABSV.POSTCMP | 6 | 31 | A:5 D:5 FMT:2 RM:3 F:5 EBOUND:5 REL:4 ACT:2 | core |
| 0x364 | MOVV.POST | 6 | 27 | A:5 D:5 W:2 S:1 SAT:1 F:5 SEL:6 ACT:2 | core |
| 0x365 | MOVV.POSTCMP | 6 | 29 | A:5 D:5 W:2 S:1 SAT:1 F:5 EBOUND:5 REL:3 ACT:2 | core |
| 0x366 | FMOVV.POST | 6 | 25 | A:5 D:5 FMT:2 F:5 SEL:6 ACT:2 | core |
| 0x367 | FMOVV.POSTCMP | 6 | 28 | A:5 D:5 FMT:2 F:5 EBOUND:5 REL:4 ACT:2 | core |
| 0x368 | QMOVV.POST | 6 | 31 | A:5 D:5 QT:8 F:5 SEL:6 ACT:2 | core |
| 0x369 | QMOVV.POSTCMP | 6 | 33 | A:5 D:5 QT:8 F:5 EBOUND:5 REL:3 ACT:2 | core |
| 0x36a | FDOTREDV | 6 | 23 | A:5 B:5 D:5 SF:2 DF:2 RM:3 FUSED:1 | core |
| 0x36b | LDLANEV | 6 | 31 | BASE:5 A:5 D:5 W:2 INDEX:5 DISP:9 | core |
| 0x36c | STLANEV | 6 | 26 | BASE:5 A:5 W:2 INDEX:5 DISP:9 | core |
| 0x36d | LDV.MR | 6 | 33 | BASE:5 D:5 M:5 X:5 W:2 DISP:9 INV:1 Z:1 | core |
| 0x36e | STV.MR | 6 | 27 | BASE:5 A:5 M:5 W:2 DISP:9 INV:1 | core |
| 0x36f | LDV.MW | 6 | 37 | BASE:5 D:5 M:5 X:5 W:2 DISP:9 INV:1 Z:1 SEL:4 | core |
| 0x370 | STV.MW | 6 | 31 | BASE:5 A:5 M:5 W:2 DISP:9 INV:1 SEL:4 | core |
| 0x371 | GATHERV | 6 | 30 | BASE:5 I:5 D:5 M:5 W:2 SCALE:2 K:1 SEL:4 INV:1 | candidate |
| 0x372 | SCATTERV | 6 | 30 | BASE:5 I:5 D:5 M:5 W:2 SCALE:2 K:1 SEL:4 INV:1 | candidate |
| 0x373 | COMPRESSSTOREV | 6 | 32 | BASE:5 D:5 M:5 W:2 DISP:9 K:1 SEL:4 INV:1 | candidate |
| 0x374 | EXPANDLOADV | 6 | 32 | BASE:5 D:5 M:5 W:2 DISP:9 K:1 SEL:4 INV:1 | candidate |
| 0x375 | CMPIV.R | 6 | 32 | A:5 D:5 W:2 S:1 REL:3 IMM:16 | core |
| 0x376 | CMPIV.W | 6 | 29 | A:5 D:5 W:2 S:1 IMM:16 | core |
| 0x377 | FSHIV | 6 | 24 | A:5 B:5 D:5 W:2 DIR:1 COUNT:6 | core |
| 0x378 | FMAV.S | 6 | 27 | A:5 B:5 E:5 D:5 FMT:2 RM:3 SIGNS:2 | core |
| 0x379 | FMULV.L | 6 | 25 | A:5 B:5 D:5 FMT:2 RM:3 INDEX:5 | core |
| 0x37a | FMAV.L | 6 | 32 | A:5 B:5 E:5 D:5 FMT:2 RM:3 SIGNS:2 INDEX:5 | core |
| 0x37b | INTERSECTV.R | 6 | 22 | A:5 B:5 E:5 D:5 W:2 | candidate |
| 0x37c | CLAMPV | 6 | 23 | A:5 B:5 E:5 D:5 W:2 S:1 | candidate |
| 0x37d | FCLAMPV | 6 | 23 | A:5 B:5 E:5 D:5 FMT:2 NAN:1 | candidate |
| 0x37e | SADGROUPV | 6 | 23 | A:5 B:5 D:5 W:2 AS:1 BS:1 GROUP:2 DW:2 | candidate |
| 0x37f | VINSX | 6 | 23 | A:5 B:5 I:5 D:5 W:2 BANK:1 | core |
| 0x380 | CMP4V.R | 8 | 38 | A:5 B:5 E:5 F:5 D:5 W:2 S:1 R1:3 R2:3 TRUTH:4 | core |
| 0x381 | CMP4V.W | 8 | 38 | A:5 B:5 E:5 F:5 D:5 W:2 S:1 R1:3 R2:3 TRUTH:4 | core |
| 0x382 | FCMP4V.R | 8 | 39 | A:5 B:5 E:5 F:5 D:5 FMT:2 R1:4 R2:4 TRUTH:4 | core |
| 0x383 | FCMP4V.W | 8 | 39 | A:5 B:5 E:5 F:5 D:5 FMT:2 R1:4 R2:4 TRUTH:4 | core |
| 0x384 | QMACV.RESP | 8 | 39 | A:5 B:5 E:5 D:5 QT:8 RM:3 SAT:1 WD:5 G:2 | core |
| 0x385 | ADDV.GC | 8 | 46 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x386 | SUBV.GC | 8 | 46 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x387 | MULV.GC | 8 | 46 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x388 | MULHIV.GC | 8 | 46 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x389 | DIVV.GC | 8 | 46 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x38a | REMV.GC | 8 | 46 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x38b | MINV.GC | 8 | 46 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x38c | MAXV.GC | 8 | 46 | A:5 B:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x38d | NEGV.GC | 8 | 41 | A:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x38e | ABSV.GC | 8 | 41 | A:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x38f | MACV.GP | 8 | 39 | A:5 B:5 E:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x390 | MACV.GC | 8 | 51 | A:5 B:5 E:5 D:5 W:2 S:1 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x391 | FADDV.GC | 8 | 47 | A:5 B:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x392 | FSUBV.GC | 8 | 47 | A:5 B:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x393 | FMULV.GC | 8 | 47 | A:5 B:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x394 | FDIVV.GC | 8 | 47 | A:5 B:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x395 | FMINV.GC | 8 | 47 | A:5 B:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x396 | FMAXV.GC | 8 | 47 | A:5 B:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x397 | FSQRTV.GC | 8 | 42 | A:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x398 | FRECIPV.GC | 8 | 42 | A:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x399 | FRSQRTV.GC | 8 | 42 | A:5 D:5 FMT:2 RM:3 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x39a | FMAV.GP | 8 | 42 | A:5 B:5 E:5 D:5 FMT:2 RM:3 SIGNS:2 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x39b | FMAV.GC | 8 | 46 | A:5 B:5 E:5 D:5 FMT:2 RM:3 SIGNS:2 M:5 X:5 K:1 SEL:6 INV:1 Z:1 | core |
| 0x39c | FMAV.GCR | 8 | 53 | A:5 B:5 E:5 D:5 FMT:2 RM:3 SIGNS:2 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 | core |
| 0x39d | QMULV.GP | 8 | 42 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x39e | QMULV.GC | 8 | 46 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 | core |
| 0x39f | QMULV.GCR | 8 | 53 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 | core |
| 0x3a0 | QDIVV.GP | 8 | 42 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x3a1 | QDIVV.GC | 8 | 46 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 | core |
| 0x3a2 | QDIVV.GCR | 8 | 53 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 | core |
| 0x3a3 | QMACV.GP | 8 | 47 | A:5 B:5 E:5 D:5 QT:8 RM:3 SAT:1 M:5 X:5 K:1 P:2 INV:1 Z:1 | core |
| 0x3a4 | QMACV.GC | 8 | 51 | A:5 B:5 E:5 D:5 QT:8 RM:3 SAT:1 M:5 X:5 K:1 SEL:6 INV:1 Z:1 | core |
| 0x3a5 | BITV.GC | 8 | 49 | A:5 B:5 D:5 W:2 OP:5 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1 | core |
| 0x3a6 | FMAV.POST | 8 | 40 | A:5 B:5 E:5 D:5 FMT:2 RM:3 SIGNS:2 F:5 SEL:6 ACT:2 | core |
| 0x3a7 | FMAV.POSTCMP | 8 | 43 | A:5 B:5 E:5 D:5 FMT:2 RM:3 SIGNS:2 F:5 EBOUND:5 REL:4 ACT:2 | core |
| 0x3a8 | QMULV.POST | 8 | 40 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 F:5 SEL:6 ACT:2 | core |
| 0x3a9 | QMULV.POSTCMP | 8 | 42 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 F:5 EBOUND:5 REL:3 ACT:2 | core |
| 0x3aa | QDIVV.POST | 8 | 40 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 F:5 SEL:6 ACT:2 | core |
| 0x3ab | QDIVV.POSTCMP | 8 | 42 | A:5 B:5 D:5 QT:8 RM:3 SAT:1 F:5 EBOUND:5 REL:3 ACT:2 | core |
| 0x3ac | QMACV.POST | 8 | 45 | A:5 B:5 E:5 D:5 QT:8 RM:3 SAT:1 F:5 SEL:6 ACT:2 | core |
| 0x3ad | QMACV.POSTCMP | 8 | 47 | A:5 B:5 E:5 D:5 QT:8 RM:3 SAT:1 F:5 EBOUND:5 REL:3 ACT:2 | core |
| 0x3c0 | CMP8IV.R | 4 | 21 | A:5 D:5 IMM:8 REL:3 | core |
| 0x3c1 | CMP8IV.W | 4 | 19 | A:5 D:5 IMM:8 S:1 | core |
| 0x3c2 | SATSHLV | 4 | 20 | A:5 B:5 D:5 W:2 S:1 CM:2 | core |
| 0x3c3 | SATSHLIV | 4 | 19 | A:5 D:5 W:2 S:1 COUNT:6 | core |
| 0x3c4 | INDEXV | 4 | 19 | A:5 B:5 D:5 W:2 AI:1 BI:1 | candidate |
| 0x3c5 | BCASTIV | 4 | 21 | D:5 W:2 IMM:13 S:1 | core |
| 0x3c6 | FMULV.S | 4 | 20 | A:5 B:5 D:5 FMT:2 RM:3 | core |
| 0x3c7 | ADDIV | 4 | 21 | A:5 D:5 W:2 IMM:8 S:1 | core |
| 0x3c8 | SUBIV | 4 | 21 | A:5 D:5 W:2 IMM:8 S:1 | core |
| 0x3c9 | ANDIV | 4 | 21 | A:5 D:5 W:2 IMM:8 S:1 | core |
| 0x3ca | ORIV | 4 | 21 | A:5 D:5 W:2 IMM:8 S:1 | core |
| 0x3cb | XORIV | 4 | 21 | A:5 D:5 W:2 IMM:8 S:1 | core |
| 0x3cc | MATCHV.R | 4 | 18 | A:5 B:5 D:5 W:2 INV:1 | core |
| 0x3cd | CONFLICTV | 4 | 12 | A:5 D:5 W:2 | candidate |
| 0x3ce | HISTV | 4 | 19 | A:5 B:5 D:5 W:2 MODE:2 | candidate |
| 0x3cf | WADDV | 4 | 21 | A:5 B:5 D:5 W:2 AS:1 BS:1 PART:2 | core |
| 0x3d0 | WSUBV | 4 | 21 | A:5 B:5 D:5 W:2 AS:1 BS:1 PART:2 | core |
| 0x3d1 | ADDHNV | 4 | 18 | A:5 B:5 D:5 W:2 ROUND:1 | core |
| 0x3d2 | SUBHNV | 4 | 18 | A:5 B:5 D:5 W:2 ROUND:1 | core |
| 0x3d3 | NARROWV | 4 | 15 | A:5 D:5 W:2 AS:1 DS:1 SAT:1 | core |
| 0x3d4 | HALFSUBV | 4 | 20 | A:5 B:5 D:5 W:2 S:1 ROUND:2 | candidate |
| 0x3d5 | FCLASSV.R | 4 | 20 | A:5 D:5 FMT:2 SELECT:8 | core |
| 0x3d6 | FCLASSV.W | 4 | 14 | A:5 D:5 FMT:2 G:2 | candidate |
| 0x3d7 | FGETEXPV | 4 | 13 | A:5 D:5 FMT:2 MODE:1 | candidate |
| 0x3d8 | FGETMANTV | 4 | 16 | A:5 D:5 FMT:2 INTERVAL:2 SIGN:2 | candidate |
| 0x3d9 | FSCALEV | 4 | 21 | A:5 B:5 D:5 FMT:2 RM:3 EINT:1 | candidate |
| 0x3da | SUMGROUPV | 4 | 17 | A:5 D:5 W:2 S:1 GROUP:2 DW:2 | candidate |
| 0x3db | VEXTX | 4 | 19 | A:5 I:5 D:5 W:2 BANK:1 SIGN:1 | core |
| 0x3dc | SPLATVX | 4 | 17 | A:5 I:5 D:5 W:2 | core |
| 0x3dd | MULV.S | 4 | 20 | A:5 B:5 D:5 W:2 S:1 SAT:1 BANK:1 | core |
| 0x3e0 | CMPVL | 6 | 27 | A:5 B:5 I:5 J:5 C:3 W:2 S:1 T:1 | core |
| 0x3e1 | MACV.S | 6 | 25 | A:5 B:5 E:5 D:5 W:2 S:1 SAT:1 BANK:1 | core |
