"""Semantic audit by mnemonic AND encoding/index form.
All rows must receive explicit rules; no default 'covered' category.
Targets name provisional V forms, R/W synthesis or intentional out-of-scope.
"""
import csv,json,re,collections
from pathlib import Path
P=Path(__file__).parent
table=P/'v-formats.csv'
if not table.exists():table=P.parent/'v-formats.csv'
# Historical comparison used the original 298-form inventory.
V={r['operation'] for r in list(csv.DictReader(table.open()))[:298]}
sve=json.load((P/'sve-index.json').open())
avx=list(csv.DictReader((P/'avx-forms.csv').open()))
S={};X={}
def group(d,status,target,names,note=''):
    for n in names.split():
        assert n not in d,(n,d.get(n))
        d[n]=(status,target,note)
def s(status,target,names,note=''):group(S,status,target,names,note)
def x(status,target,names,note=''):
    if names.startswith('re:'):
        rx=names[3:]
        names=' '.join(sorted({r['mnemonic'] for r in avx if re.fullmatch(rx,r['mnemonic'])}))
        assert names,rx
    group(X,status,target,names,note)
# Status taxonomy: direct (existing value form); sequence (composition);
# gap (meaningful unallocated compound/operand or distinct primitive);
# pending (existing candidate or semantic/memory contract unresolved);
# future (unsupported element format or size, no V128 promise);
# other-bank (R/W/Arena or scalable control); specialist (optional niche).
s('direct','ABSV','ABS')
s('direct','ADDV','ADD','Immediate arithmetic is not directly encoded; form-specific override below.')
s('sequence','ADCV + EXTLV/EXTHV or UZPEV/UZPOV','ADCLB ADCLT SBCLB SBCLT','Widened carry chain; parity split differs from contiguous half.')
s('gap','ADD/SUB high-narrow','ADDHNB ADDHNT SUBHNB SUBHNT RADDHNB RADDHNT RSUBHNB RSUBHNT','Compute full sum/difference, select upper half with optional rounding; top/bottom destination placement.')
s('direct','PAIRADDV','ADDP')
s('other-bank','R byte arithmetic','ADDPL ADDVL RDVL','Scalable vector/predicate size arithmetic is compile-time constant in V.')
s('specialist','pointer checking / tagged addresses','ADDPT MADPT MLAPT SUBPT','Architectural pointer checking, not ordinary vector math.')
s('sequence','MULV + ADDV','ADR','Vector addresses; scalar address arithmetic in R.')
s('future','segment-wise ADD/AND/OR/XOR/min/max reduction','ADDQV ANDQV EORQV ORQV FADDQV FMAXNMQV FMAXQV FMINNMQV FMINQV SMAXQV SMINQV UMAXQV UMINQV','128-bit segments; V128 global reduction suffices, V256 may need per-half output.')
s('specialist','optional crypto extension','AESD AESDIMC AESE AESEMC AESIMC AESMC SM4E SM4EKEY','Whole-block crypto primitive; not existing lane ALU.')
s('direct','ANDV','AND','Predicate and immediate variants separately audited.')
s('other-bank','R/W bitwise and test','ANDS BICS EORS NANDS NORS NOTS ORRS','Predicate operations with scalar flags.')
s('direct','ANDREDV','ANDV')
s('direct','SARV/SARIV','ASR ASRR','Reversed forms swap operand order; wide-element count forms need special routing.')
s('sequence','SARIV + sign bias','ASRD','Signed shift division truncates toward zero, unlike arithmetic right shift alone.')
s('direct','LOG3V','BCAX BSL BSL1N BSL2N NBSL EOR3','Per-bit truth table covers bitwise select/inversion, not per-element mask select.')
s('pending','BDEPOSITV','BDEP','Existing candidate; lane packing semantics.')
s('pending','BCOMPRESSV','BEXT','Existing candidate; lane packing semantics.')
s('future','FP8/BF16 profile','BF1CVT BF2CVT BF1CVTLT BF2CVTLT F1CVT F2CVT F1CVTLT F2CVTLT BFADD BFCLAMP BFCVT BFCVTN BFCVTNT BFDOT BFMAX BFMAXNM BFMIN BFMINNM BFMLA BFMLALB BFMLALT BFMLS BFMLSLB BFMLSLT BFMUL BFSCALE BFSUB','BF16 distinct from IEEE FP16; existing 2-bit type cannot silently mean both; FP8 formats need specification.')
s('other-bank','Arena matrix / future BF16','BFMMLA FMMLA SMMLA UMMLA USMMLA','Tile-style grouped matrix multiply; small fixed vectors may justify an optional microkernel form later.')
s('sequence','BCOMPRESSV + BCOMPRESSV + POPCNTV + SHLV + ORV','BGRP','Two bit partitions; candidate primitives must be enabled.')
s('direct','ANDNV','BIC')
s('sequence','mask prefix/break on first true','BRKA BRKAS BRKB BRKBS BRKN BRKNS BRKPA BRKPAS BRKPB BRKPBS','R mask prefix using bit operations; SVE propagation and flags differ. Optional R mask range/break rather than dedicated V opcode.')
s('gap','complex add/dot/MAC','CADD CDOT CMLA FCADD FCMLA SQCADD SQRDCMLAH','Paired real/imaginary arithmetic, rotated/conjugated forms and saturating fixed point; sequences possible with shuffles.')
s('sequence','LASTMASKV + variable extract/select','CLASTA CLASTB LASTA LASTB','Fallback and next-active semantics need explicit convention; dynamic extract missing.')
s('direct','CLSV','CLS')
s('direct','CLZV','CLZ')
s('direct','CMPV.R/CMPV.W or CMPIV.R','CMP<cc> CMPLE CMPLO CMPLS CMPLT','Comparison relations and immediate forms; width/extension rules may differ.')
s('sequence','CMPIV.R + MASKFILLV','CNOT','Boolean NOT outputs 0/1 rather than all bits; materialize P0 and AND with ones.')
s('direct','POPCNTV','CNT')
s('other-bank','R constant / lane count arithmetic','CNTB CNTD CNTH CNTW INCB INCD INCH INCW DECB DECD DECH DECW SQDECB SQDECD SQDECH SQDECW SQINCB SQINCD SQINCH SQINCW UQDECB UQDECD UQDECH UQDECW UQINCB UQINCD UQINCH UQINCW','Fixed VL makes element count constant; saturation in R/W scalar.')
s('direct','COUNTMASKV','CNTP')
s('pending','COMPRESSV','COMPACT','Candidate mask compaction; direct fixed V semantics.')
s('sequence','RV/WV + SELECTV.R','CPY FCPY','Predicated broadcast/copy; immediate literal setup if needed.')
s('other-bank','R comparison + condition / branch','CTERMEQ CTERMNE','Scalar loop-termination operation.')
s('other-bank','COUNTMASKV + R arithmetic','DECP INCP SQDECP SQINCP UQDECP UQINCP','Count predicate then increment/decrement, saturating if needed.')
s('direct','RV/WV/SPLATV','DUP FDUP','Immediate and indexed patterns need form-level check.')
s('sequence','R/W constant + RV/WV','DUPM','Bitmask immediate broadcast.')
s('future','JOINLV/JOINHV or MOVV','DUPQ EXTQ TBLQ TBXQ ZIPQ1 ZIPQ2 UZPQ1 UZPQ2','Quadword segments are whole V128; 256-bit cross-segment routing is future.')
s('direct','XNORV','EON')
s('direct','XORV','EOR')
s('sequence','XORV + ZIPLV/ZIPHV or UZPEV/UZPOV','EORBT EORTB','Parity-interleaved top/bottom lane routing.')
s('direct','XORREDV','EORV')
s('pending','EXPANDV','EXPAND','Candidate mask expansion.')
s('direct','ALIGNV','EXT','Byte displacement and concatenation; explicit base.')
s('sequence','FSUBV + FABSV','FABD','FP absolute difference, rounding/special values must match.')
s('direct','FABSV','FABS')
s('sequence','FABSV + FCMPV.R','FAC<cc> FACLE FACLT','Absolute compare.')
s('direct','FADDV','FADD')
s('gap','ordered FP accumulation','FADDA','Sequentially accumulate into scalar W, distinct from tree reduction; exact association matters.')
s('direct','FPAIRADDV','FADDP')
s('direct','FSUMV','FADDV','Reduction evaluation order and rounding unresolved.')
s('sequence','FABSV + FMAXV/FMINV','FAMAX FAMIN','Abs-valued min/max, NaN policy.')
s('gap','clamp to two bounds, NaN rule','FCLAMP SCLAMP UCLAMP','MINV/MAXV or FP equivalents compose; direct ternary clamp useful for graphics.')
s('direct','FCMPV.R','FCM<cc> FCMLE FCMLT')
s('pending','FCVTV','FCVT FCVTLT FCVTN FCVTNB FCVTNT FCVTX FCVTXNT','Narrow top/bottom placement, round-to-odd and mixed widths need specification.')
s('direct','FTOIV','FCVTZS FCVTZU','Explicit rounding toward zero and signedness; profile widths gated.')
s('direct','FDIVV','FDIV FDIVR')
s('pending','FDOTV','FDOT','Grouped FP dot candidate; accumulation/rounding unresolved.')
s('specialist','approximate exponential / exp construction','FEXPA','Exponent lookup/approximation useful for math routines, not base arithmetic.')
s('gap','FGETEXPV / exponent extraction','FLOGB','Direct exponent extraction is missing.')
s('direct','FMAV','FMAD FMLA FMLS FMSB FNMAD FNMLA FNMLS FNMSB','SIGNS and explicit E cover fused sign combinations; indexed forms overridden.')
s('pending','FMALV/FMAHV','FMLALB FMLALT FMLSLB FMLSLT','Widening FMA source half layout vs parity; indexed and subtract modes.')
s('future','Arena / widening FMA','FMLALLBB FMLALLBT FMLALLTB FMLALLTT','FP8-to-FP32 long-long groups and paired formats; future profile.')
s('pending','FMAXV/FMINV FPAIRMAXV/FPAIRMINV FMAXREDV/FMINREDV','FMAX FMAXNM FMAXNMP FMAXNMV FMAXP FMAXV FMIN FMINNM FMINNMP FMINNMV FMINP FMINV','Need distinguish propagating NaN versus number preference, signed zero and reduction order.')
s('other-bank','W scalar FP / V MOVV or WV','FMOV','Bitwise/FP constant moves; immediate forms potential density gap.')
s('direct','FMULV','FMUL','Indexed operands separately audited.')
s('gap','FMULX specific Inf*0 result','FMULX','Extended multiply has distinct special-case rules.')
s('direct','FNEGV','FNEG')
s('pending','FRECIPV/FRSQRTV','FRECPE FRSQRTE','Estimate vs exact operation and guaranteed precision not defined.')
s('gap','reciprocal/rsqrt refinement step','FRECPS FRSQRTS','Newton iteration building blocks; ordinary multiply/FMA can simulate under defined special values.')
s('gap','FRECIP exponent-only / FSCALE','FRECPX FSCALE','Reciprocal exponent and exponent scaling without normal multiplication.')
s('gap','FP round + integer-width bound/exceptions','FRINT32X FRINT32Z FRINT64X FRINT64Z','Integer-range-checked rounding retaining FP representation.')
s('direct','FROUNDV','FRINT<r>')
s('direct','FSQRTV','FSQRT')
s('direct','FSUBV','FSUB FSUBR')
s('specialist','trigonometric approximation stages','FTMAD FTSMUL FTSSEL','Polynomial/table range-reduction aids; optional special math.')
s('gap','HISTV / prefix equal-count','HISTCNT HISTSEG','Per-lane equality histograms; cross-lane comparison, not normal popcount.')
s('gap','INDEXV','INDEX','Construct arithmetic progression in V from scalar and/or immediate start and stride.')
s('sequence','ALIGNV + RV/WV + INSERTV','INSR','Shift lanes and insert scalar at end/start; direct shift-in form useful.')
s('other-bank','FIRSTMASKV/LASTMASKV + R bit operations','FIRSTP LASTP PFIRST PNEXT','Predicate navigation; fixed mask indices, no special predicate state.')
s('pending','LDV/LDV.MR/LDV.MW/GATHERV','LD1B LD1H LD1W LD1D LD1Q','Memory size, predication, widening loads and vector address modes; form overrides.')
s('pending','LDSPLATV plus widening load','LD1RB LD1RH LD1RW LD1RD LD1RSB LD1RSH LD1RSW','Scalar broadcast load present; sign-extended/widening broadcast loads missing.')
s('future','LDV / JOINLV/JOINHV','LD1ROB LD1ROH LD1ROW LD1ROD LD1RQB LD1RQH LD1RQW LD1RQD','128/256 segment replicated load; V128 whole-register load suffices for 128.')
s('gap','widening vector loads','LD1SB LD1SH LD1SW','Signed extension on load; LDV + extension not equivalent in memory access width.')
s('gap','interleaved load/store structure','LD2B LD2H LD2W LD2D LD2Q LD3B LD3H LD3W LD3D LD3Q LD4B LD4H LD4W LD4D LD4Q ST2B ST2H ST2W ST2D ST2Q ST3B ST3H ST3W ST3D ST3Q ST4B ST4H ST4W ST4D ST4Q','Current ZIP/UZP/TRN with multiple memory ops; 3-way routing and grouped memory semantics not covered.')
s('other-bank','deliberately defer fault-first state','LDFF1B LDFF1H LDFF1W LDFF1D LDFF1SB LDFF1SH LDFF1SW RDFFR RDFFRS SETFFR WRFFR','SVE fault-first/FFR partial success differs from ZLX macro interrupt convention; decide fault contract separately.')
s('other-bank','defer nonfaulting memory policy','LDNF1B LDNF1H LDNF1W LDNF1D LDNF1SB LDNF1SH LDNF1SW','Suppressing synchronous faults is an architectural policy, not arithmetic.')
s('pending','LDV/STV/GATHERV/SCATTERV + memory hint','LDNT1B LDNT1H LDNT1W LDNT1D LDNT1SB LDNT1SH LDNT1SW STNT1B STNT1H STNT1W STNT1D','Non-temporal hint not currently specified.')
s('pending','LDV or R/W loads','LDR','Whole V or predicate spill; R/W memory handles mask state.')
s('direct','SHLV/SHLIV','LSL LSLR')
s('direct','SHRV/SHRIV','LSR LSRR')
s('gap','sub-byte LUT / TBLV variant','LUTI2 LUTI4','Packed 2/4-bit indices and lane expansion, not identical to normal TBLV.')
s('direct','MACV','MAD MLA')
s('sequence','MULV + SUBV','MLS MSB','No signed negate/fused subtract selector in integer MACV; modular case compose; saturation differs.')
s('gap','MATCHV / lane all-to-all compare','MATCH NMATCH','Lookup membership across data lanes, not pairwise comparison.')
s('direct','MOVV/RV/VR/WV/VW','MOV','Predicated move or aliases may need SELECT; predicates in R/W.')
s('other-bank','explicit sources and destination','MOVPRFX','SVE destructive destination prefix is not needed in ZLX.')
s('other-bank','R/W predicate moves and flags','MOVS PTEST PTRUES','Scalar mask test/condition.')
s('direct','MULV','MUL')
s('direct','LOG3V','NAND NOR')
s('direct','NEGV','NEG')
s('direct','NOTV','NOT')
s('direct','ORNV','ORN')
s('direct','ORV','ORR')
s('direct','ORREDV','ORV')
s('sequence','R/W predicate bit extraction','PEXT','Predicate-as-counter and segment forms need no new V register file.')
s('other-bank','R immediate zero/all-ones mask','PFALSE PTRUE','Fixed lane count; nontrivial pattern R literal or bit manipulation.')
s('other-bank','R/W bit moves / mask routing','PMOV PSEL PUNPKHI PUNPKLO','Dedicated mask-bank support already via dense/rich conversions and scalar bitwise.')
s('pending','CLMULV / CLMULHIV','PMUL PMULL PMULLB PMULLT PMLAL','Carryless product candidate; full widened parity & XOR accumulation require combination.')
s('pending','prefetch hint family','PRFB PRFH PRFW PRFD','Memory performance hint, not a data result.')
s('sequence','XORV + ROLIV','RAX1 XAR','Crypto rotate-XOR; optional fusion if measured.')
s('direct','REVBITV','RBIT')
s('direct','REVERSEV','REV')
s('direct','REVBYTEV','REVB','Reversal within typed elements.')
s('sequence','SHUFFLEV/PERMV','REVH REVW REVD','Reverse subelement groups; exact lane pattern needs defined shuffle.')
s('pending','RSHRPACKV','RSHRNB RSHRNT','Round and narrow existing form; half destination layout and tie rule differ.')
s('sequence','ABDIFFV + ADDV','SABA UABA')
s('sequence','EXTLV/EXTHV + ABDIFFV + ADDV','SABALB SABALT UABALB UABALT','Parity vs contiguous half and widened accumulation.')
s('direct','ABDIFFV','SABD UABD')
s('sequence','EXTLV/EXTHV + ABDIFFV','SABDLB SABDLT UABDLB UABDLT','Widen before difference.')
s('sequence','WPAIRADDV + ADDV','SADALP UADALP')
s('gap','widened add/sub family','SADDLB SADDLBT SADDLT SADDWB SADDWT SSUBLB SSUBLBT SSUBLT SSUBLTB SSUBWB SSUBWT UADDLB UADDLT UADDWB UADDWT USUBLB USUBLT USUBWB USUBWT','Widened lane selection and mixed narrow/wide arithmetic need extra unpack/extend; parity vs halves.')
s('direct','SUMV','SADDV UADDV')
s('direct','ITOFV','SCVTF UCVTF')
s('direct','DIVV','SDIV SDIVR UDIV UDIVR')
s('pending','DOTV','SDOT UDOT USDOT SUDOT','Grouped dot exists; independent source signedness and group width; indexed form missing.')
s('direct','SELECTV.R/SELECTV.W','SEL')
s('gap','halving add/sub with explicit rounding','SHADD SHSUB SHSUBR SRHADD UHADD UHSUB UHSUBR URHADD','AVGV candidate covers add only; signed and rounding policies not finalized, subtract requires widened intermediate.')
s('sequence','RSHRPACKV / PACKV with shift and zero input','SHRNB SHRNT','Nonrounding shift-narrow into selected half.')
s('sequence','FSHIV + mask/LOG3V','SLI SRI','Shift and insert retains selected A bits; funnel alone not exact; rule override to sequence.')
s('direct','MAXV','SMAX UMAX')
s('direct','PAIRMAXV','SMAXP UMAXP')
s('direct','MAXREDV','SMAXV UMAXV')
s('direct','MINV','SMIN UMIN')
s('direct','PAIRMINV','SMINP UMINP')
s('direct','MINREDV','SMINV UMINV')
s('sequence','MACLV/MACHV + shuffle; subtract via explicit wide negate','SMLALB SMLALT SMLSLB SMLSLT UMLALB UMLALT UMLSLB UMLSLT','Bottom/top parity differs from low/high contiguous source half.')
s('direct','MULHIV','SMULH UMULH')
s('sequence','MULLV/MULHV + shuffle','SMULLB SMULLT UMULLB UMULLT','Parity vs source halves.')
s('gap','masked splice / concatenate','SPLICE','Contiguous selected range and second vector concatenation; can combine COMPRESSV plus ALIGNV but count routing missing.')
s('direct','ABSV SAT=1','SQABS')
s('direct','ADDV SAT=1','SQADD UQADD')
s('pending','PACKV','SQCVTN SQCVTUN UQCVTN SQXTNB SQXTNT SQXTUNB SQXTUNT UQXTNB UQXTNT','Narrow saturating signed/unsigned types; select destination half or top/zero policy.')
s('gap','doubling multiply and widening saturating MAC','SQDMLALB SQDMLALBT SQDMLALT SQDMLSLB SQDMLSLBT SQDMLSLT SQDMULH SQDMULLB SQDMULLT','Exact doubling before saturation/accumulation; ordinary MAC or high multiply is not bit-equivalent.')
s('direct','NEGV SAT=1','SQNEG')
s('gap','rounded doubling multiply-accumulate','SQRDMLAH SQRDMLSH','QMACV does one final rounding but operation-specific doubling/round-before-add and tie policy need matching.')
s('pending','QMUL15V / QMULV','SQRDMULH','Q1.15 nearest even differs from SVE rounding; add explicit policy.')
s('gap','bidirectional signed-count rounded/saturating shifts','SQRSHL SQRSHLR SQRSHRN SQRSHRUN SQRSHRNB SQRSHRNT SQRSHRUNB SQRSHRUNT SQSHL SQSHLR SQSHLU SQSHRNB SQSHRNT SQSHRUNB SQSHRUNT SRSHL SRSHLR UQRSHL UQRSHLR UQRSHRN UQRSHRNB UQRSHRNT UQSHL UQSHLR UQSHRNB UQSHRNT URSHL URSHLR','SATSHLV is unsigned count left only; right/left signed counts plus optional rounding, saturating narrow forms partly covered.')
s('direct','SUBV SAT=1','SQSUB SQSUBR UQSUB UQSUBR')
s('direct','RSHRV/RSHRIV','SRSHR URSHR','Exact tie behavior needs specification.')
s('sequence','RSHRV/RSHRIV + ADDV','SRSRA URSRA','Fused round-shift-accumulate may be worthwhile.')
s('sequence','EXTLV/EXTHV + SHLIV','SSHLLB SSHLLT USHLLB USHLLT','Widen then shift; bottom/top parity differs.')
s('sequence','SARIV/SHRIV + ADDV','SSRA USRA')
s('pending','STV/STV.MR/STV.MW/SCATTERV','ST1B ST1H ST1W ST1D ST1Q','Narrow/truncating store and scatter variants examined at form level.')
s('pending','STV or R/W stores','STR')
s('direct','SUBV','SUB SUBR')
s('gap','mixed signed/unsigned saturating add','SUQADD USQADD','Single S cannot describe independent signs; clamp in destination domain.')
s('sequence','SHLIV + SARIV','SXTB SXTH SXTW','Sign extend low subelement within existing lane.')
s('sequence','ANDV + RV/WV constant','UXTB UXTH UXTW','Zero extend low subelement within existing lane.')
s('direct','TBLV/PERM2V','TBL','One/two source table; index OOR must finalize.')
s('gap','table extension / retain out-of-range','TBX','TBLV zero/fault OOR, not retain base; compose with compare + SELECT.')
s('direct','TRNEV/TRNOV','TRN1 TRN2')
s('sequence','EXTLV/EXTHV + source routing','SUNPKHI SUNPKLO UUNPKHI UUNPKLO')
s('specialist','integer reciprocal estimate','URECPE URSQRTE','Fixed-point approximation accuracy contract; not same as FP reciprocal.')
s('direct','UZPEV/UZPOV','UZP1 UZP2')
s('other-bank','R loop-tail mask generation','WHILEGE WHILEGT WHILEHI WHILEHS WHILELE WHILELO WHILELS WHILELT','Fixed VL tail mask from scalar bound; R mask shifts or optional MASKRANGE.')
s('gap','cross-lane pointer conflict predicate','WHILERW WHILEWR','Read/write dependence detection across addresses; related to CONFLICTV.')
s('direct','ZIPLV/ZIPHV','ZIP1 ZIP2')
s('other-bank','R/W predicate bitwise plus condition','ORNS')
# AVX-512 mnemonic audit. The syntax rows include scalar/packed/memory and
# vector-size variants; form-level modifiers applied below.
x('other-bank','R/W bit operations / scalar compare','re:K.*','Dense masks already R; rich masks W. Width-specific K regs not needed; KUNPCK may use scalar bitfield operations.')
x('specialist','FMAV sequence / Arena','re:V4F(N)?MADD(P|S)S','Knights Mill 4-way fused MAC with memory coefficients; no base V macro.')
x('direct','FADDV','re:VADD(P[DSH]|S[DSH])')
x('specialist','crypto extension','VAESDEC VAESDECLAST VAESENC VAESENCLAST','128-bit block AES rounds; not lane arithmetic.')
x('direct','ALIGNV','VALIGND VALIGNQ','Element count translates to byte offset.')
x('direct','ANDV/ANDNV','VANDPD VANDPS VANDNPD VANDNPS')
x('direct','SELECTV.R','VBLENDMPD VBLENDMPS')
x('sequence','WV/RV/SPLATV or JOINLV/JOINHV','re:VBROADCAST[FI](32X[248]|64X[24])','Broadcast short blocks, not just scalar; repeat half via join or shuffle. Wider V256 shape only as supported.')
x('direct','LDSPLATV/WV/SPLATV','VBROADCASTSD VBROADCASTSS')
x('direct','FCMPV.R/FCMPV.W','re:VCMP(P[DSH]|S[DSH])','FP comparison predicate/NaN signaling distinctions need precise rules.')
x('other-bank','W FCMP/FCMPM','re:VU?COMIS[DSH]','Scalar compare and flags.')
x('pending','COMPRESSV/COMPRESSSTOREV','VCOMPRESSPD VCOMPRESSPS','Reg/memory forms; candidate and fault contract.')
x('future','BF16 conversion profile','VCVTNE2PS2BF16 VCVTNEPS2BF16','BF16 not IEEE half; packed narrowing and rounding.')
x('pending','ITOFV/FTOIV/FCVTV','re:VCVT.*'.replace('.*','(?!NE).*'),'Numeric conversion forms, signedness/rounding, width and lane placement; scalar forms belong to W.')
x('gap','grouped sliding SAD','VDBPSADBW','Block sliding/multiple partial sums; SADREDV only single W result.')
x('direct','FDIVV','re:VDIV(P[DSH]|S[DSH])')
x('future','BF16 FDOTV / Arena','VDPBF16PS','BF16 format and 2-product accumulation.')
x('specialist','approximate exponentiation','VEXP2PD VEXP2PS','Special approximation, not standard FEXP or FEXPA.')
x('pending','EXPANDV/EXPANDLOADV','VEXPANDPD VEXPANDPS')
x('sequence','VW/VR or V half move','re:VEXTRACT[FI](32X[48]|64X[24])','Subvector extract of 128/256 blocks: V128 vs V256 profile; 512-bit beyond V scope.')
x('direct','VR/VW','VEXTRACTPS','Raw selected 32-bit element extraction; memory form via STLANEV.')
x('gap','complex multiply/MAC','VFCMADDCPH VFCMADDCSH VFCMULCPH VFCMULCSH VFMADDCPH VFMADDCSH VFMULCPH VFMULCSH','Complex multiply/conjugate and FMA, paired lanes; FP16 future.')
x('gap','FP special-case table fixup / classify','re:VFIXUPIMM(P[DS]|S[DS])','Per-lane FP category-driven substitution; POST alone lacks full class and table semantics.')
x('gap','alternating-sign FMA','re:VFM(ADDSUB|SUBADD)(132|213|231)P[DSH]','Lane parity chooses sign, unlike uniform SIGNS; compose with sign masks or add polarity option.')
x('direct','FMAV','re:VF(N)?M(ADD|SUB)(132|213|231)(P[DSH]|S[DSH])','Explicit source order and sign selector cover destructive x86 forms.')
x('gap','FCLASSV','re:VFPCLASS(P[DSH]|S[DSH])','Distinguish NaN kinds, infinity, signed zeros, normal/subnormal; W condition groups insufficient to guarantee all classes.')
x('pending','GATHERV','re:VGATHER(?!PF).*','Candidate indexed memory, exact exception policy and element width/index width.')
x('pending','prefetch hint','re:VGATHERPF.*|VSCATTERPF.*','Indexed prefetch, no normal V result.')
x('gap','FGETEXPV','re:VGETEXP.*','Extract unbiased binary exponent incl. special values.')
x('gap','FGETMANTV','re:VGETMANT.*','Normalize significand with interval/sign control.')
x('specialist','GF(2^8) multiply / affine transform','re:VGF2P8.*','Polynomial byte-field reduction and bit matrix transform; CLMULV candidate is only raw polynomial product.')
x('sequence','INSERTV/JOINLV/JOINHV','re:VINSERT[FI](32X[48]|64X[24])','Block insertion, explicit base; V256 half or 512 out-of-scope.')
x('direct','INSERTV/PERMV','VINSERTPS','Insert lane from vector, optional zero lanes; extra select or extract needed for full x86 semantics.')
x('pending','FMAXV/FMINV','re:V(MAX|MIN)(P[DSH]|S[DSH])','x86 second-operand NaN/zero rule not guaranteed by draft.')
x('pending','LDV/STV/MOVV + guards','VMOVAPD VMOVAPS VMOVDQA32 VMOVDQA64 VMOVDQU16 VMOVDQU32 VMOVDQU64 VMOVDQU8 VMOVUPD VMOVUPS','Register raw move direct; memory alignment, mask/fault semantics pending.')
x('direct','RV/VR/WV/VW','VMOVD VMOVQ VMOVW','Transfer low scalar/half, memory forms via lane load/store.')
x('sequence','SPLATV/SHUFFLEV/PERMV','VMOVDDUP VMOVSHDUP VMOVSLDUP','Duplicate alternate lanes; compact shuffle semantics not final.')
x('sequence','JOINLV/JOINHV/LDLANEV/STLANEV','VMOVHLPS VMOVHPD VMOVHPS VMOVLHPS VMOVLPD VMOVLPS','Half/lane transfers with explicit base; memory widths differ.')
x('pending','LDV/STV + non-temporal hint','VMOVNTDQ VMOVNTDQA VMOVNTPD VMOVNTPS')
x('other-bank','W scalar transfer or INSERTV/VR','VMOVSD VMOVSS VMOVSH','Scalar register architecture. Merged upper lanes use explicit V base.')
x('direct','FMULV','re:VMUL(P[DSH]|S[DSH])')
x('direct','ORV','VORPD VORPS')
x('gap','two-source all-to-all membership','VP2INTERSECTD VP2INTERSECTQ','Return two dense masks of lane intersections; not pairwise compare.')
x('specialist','DOTV / Arena multi-vector dot','VP4DPWSSD VP4DPWSSDS','Four vector/memory sources; sequence of DOTV, special saturation policy.')
x('direct','ABSV','re:VPABS[BWDQ]')
x('direct','PACKV','VPACKSSDW VPACKSSWB VPACKUSDW VPACKUSWB','Two-source narrowing, explicit AS/DS/SAT; lane grouping differs for wider x86 blocks.')
x('direct','ADDV','re:VPADD(B|W|D|Q|SB|SW|USB|USW)','S and SAT options.')
x('direct','ALIGNV','VPALIGNR','Byte alignment; x86 128-bit subblocks differ at wider vector sizes.')
x('direct','ANDV/ANDNV','VPANDD VPANDQ VPANDND VPANDNQ')
x('pending','AVGV','VPAVGB VPAVGW','Existing unsigned average candidate; tie-up rounding must match.')
x('direct','SELECTV.R','VPBLENDMB VPBLENDMW VPBLENDMD VPBLENDMQ')
x('direct','RV/WV/SPLATV/LDSPLATV','VPBROADCASTB VPBROADCASTW VPBROADCASTD VPBROADCASTQ')
x('sequence','R mask raw bits -> RV/WV','VPBROADCASTMB2Q VPBROADCASTMW2D','Mask bit-string broadcast not per-lane mask expansion.')
x('pending','CLMULV/CLMULHIV','VPCLMULQDQ','Select 64-bit halves, compute full 128-bit product. R32/W64 can do low/high partial products; numeric V128 64-bit lane disabled.')
x('direct','CMPV.R','re:VPCMP(B|W|D|Q|UB|UW|UD|UQ|EQ[BWDQ]|GT[BWDQ])')
x('pending','COMPRESSV/COMPRESSSTOREV','re:VPCOMPRESS[BWDQ]')
x('gap','CONFLICTV','VPCONFLICTD VPCONFLICTQ','Each lane returns bitmask of matching preceding lanes; no direct or simple pairwise compare.')
x('pending','DOTV','VPDPBUSD VPDPBUSDS VPDPWSSD VPDPWSSDS','Mixed signedness available; 4x8->32 and 2x16->32 group; exact saturation and accumulation defined before enabling.')
x('direct','PERMV/PERM2V','re:VPERM.*','Indexed two-input and one-input routing, immediate patterns via SHUFFLEV; exact OOR and wider block behavior pending.')
x('pending','EXPANDV/EXPANDLOADV','re:VPEXPAND[BWDQ]')
x('direct','VR/VW/STLANEV','re:VPEXTR[BWDQ]')
x('direct','GATHERV','re:VPGATHER.*','Memory contract pending; override below.')
x('direct','INSERTV/LDLANEV','re:VPINSR[BWDQ]')
x('direct','CLZV','VPLZCNTD VPLZCNTQ')
x('specialist','52-bit multiply-accumulate partial halves','VPMADD52HUQ VPMADD52LUQ','Big integer/cryptographic arithmetic; W or future 64-bit V lane specialized extension.')
x('pending','DOTV','VPMADDUBSW VPMADDWD','Grouped widening dot with mixed signs and optional saturation; accumulator zero and correct width policy.')
x('direct','MAXV','re:VPMAX[SU][BWDQ]')
x('direct','MINV','re:VPMIN[SU][BWDQ]')
x('direct','MASKGETV','re:VPMOV[BWDQ]2M')
x('direct','MASKFILLV','re:VPMOVM2[BWDQ]')
x('sequence','PACKV','re:VPMOV(S|US)?(DB|DW|QB|QD|QW|WB)','Single-source truncation/saturation to narrow vector; PACKV combines two inputs; use zero second source then lane store if appropriate.')
x('sequence','EXTLV/EXTHV','re:VPMOV(SX|ZX)(BD|BQ|BW|DQ|WD|WQ)','Mixed width extension; ratio 4/8 may need several stages and lane selection.')
x('sequence','MULLV/MULHV + UZPEV','VPMULDQ VPMULUDQ','Widen even dword products to qword; parity vs contiguous half; V256 numeric 64-bit.')
x('pending','QMUL15V','VPMULHRSW','Rounded high Q15 product; x86 tie-up and min*min wrap differ from nearest-even/saturation.')
x('direct','MULHIV','VPMULHUW VPMULHW')
x('direct','MULV','VPMULLD VPMULLQ VPMULLW')
x('gap','indexed byte windows within 64-bit groups','VPMULTISHIFTQB','Select arbitrary eight-bit windows from 64-bit groups by per-byte control; bitfield+permute sequence, W64 useful for small groups.')
x('direct','POPCNTV','re:VPOPCNT[BWDQ]')
x('direct','ORV','VPORD VPORQ')
x('direct','ROLV/ROLIV','VPROLD VPROLQ VPROLVD VPROLVQ')
x('direct','RORV/RORIV','VPRORD VPRORQ VPRORVD VPRORVQ')
x('gap','grouped SAD / partial sums','VPSADBW','Eight-byte partial reductions into separate lanes, SADREDV only single scalar W.')
x('pending','SCATTERV','re:VPSCATTER.*')
x('direct','FSHIV/FSHV','re:VPSH(LD|RD)(V)?[WDQ]')
x('pending','TBLV/PERMV','VPSHUFB','x86 high-bit-zero / low nibble index wrap; OOR policy different; mask inputs explicitly if needed.')
x('gap','indexed bit gather into R mask','VPSHUFBITQMB','Select bits per byte from 64-bit block; BGETV is per-lane bit index, not cross-lane group.')
x('pending','SHUFFLEV','VPSHUFD VPSHUFHW VPSHUFLW','Immediate shuffle control and high/low subset patterns unfinished.')
x('direct','SHLV/SHLIV','re:VPSLL(?!DQ).+')
x('sequence','ALIGNV + zero vector','VPSLLDQ VPSRLDQ','Whole byte shift of 128-bit segment; not lane shift; zero alignment implements.')
x('direct','SARV/SARIV','re:VPSRA.*')
x('direct','SHRV/SHRIV','re:VPSRL(?!DQ).+')
x('direct','SUBV','re:VPSUB(B|W|D|Q|SB|SW|USB|USW)')
x('direct','LOG3V','VPTERNLOGD VPTERNLOGQ')
x('pending','BTESTV/MASKTESTV or ANDV + CMPIV.R','re:VPTESTN?M[BWDQ]','Per-lane nonzero/zero AND result to dense mask; current test selectors not defined.')
x('direct','ZIPLV/ZIPHV','re:VPUNPCK[HL](BW|WD|DQ|QDQ)')
x('direct','XORV','VPXORD VPXORQ')
x('gap','FP range-select','re:VRANGE.*','Min/max magnitude and sign-selection options; exact NaN/zero behavior.')
x('pending','FRECIPV','re:VRCP.*','Approximate reciprocal accuracy and exceptional values unspecified.')
x('gap','FP range reduction','re:VREDUCE.*','x - round(x*2^k)*2^-k, not horizontal reduction; precision and RM contract.')
x('gap','scaled FP rounding','re:VRNDSCALE.*','Round to a binary fractional step; FROUNDV only integral rounding.')
x('pending','FRSQRTV','re:VRSQRT.*','Approximation tiers not defined.')
x('gap','FSCALEV','re:VSCALEF.*','Scale by 2^floor(exponent), including overflow/underflow; not ordinary FMUL.')
x('pending','SCATTERV','re:VSCATTER(?!PF).*')
x('sequence','JOINLV/JOINHV/PERM2V','VSHUFF32X4 VSHUFF64X2 VSHUFI32X4 VSHUFI64X2','128-bit block shuffles in wider registers, future V256 subset; 512 beyond V.')
x('pending','SHUFFLEV/PERM2V','VSHUFPD VSHUFPS','Two source immediate shuffle, SHUFFLEV one source; route using PERM2V with index constant.')
x('direct','FSQRTV','re:VSQRT(P[DSH]|S[DSH])')
x('direct','FSUBV','re:VSUB(P[DSH]|S[DSH])')
x('direct','ZIPLV/ZIPHV','re:VUNPCK[HL]P[DS]')
x('direct','XORV','VXORPD VXORPS')
# Apply form-specific deviations and keep independent shape/mask/memory dimensions.
def sve_row(row):
    form=row['form']
    base,_,variant=form.partition(' (');variant=variant.rstrip(')')
    names=base.split(', ')
    entries=[S[n] for n in names]
    # Arm sometimes groups related mnemonics on a single index line.
    status,target,note=entries[0]
    if len(set(entries))!=1:
        status='mixed';target='; '.join(n+': '+entry[1] for n,entry in zip(names,entries));note='; '.join(n+': '+entry[2] for n,entry in zip(names,entries))
    n=names[0];qual=[]
    if ('predicates' in variant or variant=='predicate' or n=='NOT' and variant=='predicate') and n in ('AND','BIC','EOR','ORN','ORR','NOT','REV','SEL','TRN1','UZP1','ZIP1','MOV'):
        status,target,note='other-bank','R/W mask bitwise and routing','Predicate-only operation uses R/W, fixed lane count.'
    if n=='CNTP' and 'counter' in variant:status,target,note='other-bank','R counter / mask count','Counter predicate model deliberately absent.'
    if ('counter' in variant or 'predicate pair' in variant) and n.startswith(('WHILE','PTRUE','PEXT')):
        qual.append('scalable predicate-counter/pair not required')
    if 'indexed' in variant and n not in ('DUP','AESD','AESE') and status not in ('future','specialist','other-bank'):
        status='gap';note+=' Selected-lane operand needs SPLATV before arithmetic; add lane-operand forms selectively.'
    if 'FP8' in variant:
        status='future';note+=' FP8 source/destination format selection unresolved.'
    if 'FP16' in variant:qual.append('FP16 gated until later profile')
    if 'wide elements' in variant:
        status='gap';note+=' Wide 64-bit element count/compare shared across narrower lanes; current V width and lane routing differ.'
    if 'immediate' in variant and n in ('ADD','SUB','SUBR','MUL','AND','BIC','ORR','ORN','EOR','SMAX','SMIN','UMAX','UMIN','SQADD','UQADD','SQSUB','UQSUB'):
        status,target,note='gap',target+' + RV/WV literal splat','No compact arithmetic/logical-immediate form yet; prioritize common add/sub/bitwise. SVE encoding patterns differ.'
    if 'immediate' in variant and n in ('FADD','FSUB','FSUBR','FMUL','FMAX','FMAXNM','FMIN','FMINNM','FMOV','FCPY','CPY','DUP','MOV'):
        status,target,note='gap',target+' + W/R literal & broadcast','Limited encoded FP/immediate constants or scalar splat absent; consider compact common constants, not all immediates.'
    if n in ('CMP<cc>','CMPLE','CMPLO','CMPLS','CMPLT') and 'immediate' in variant:
        status,target,note='direct','CMP8IV.R/CMPIV.R','Integer relation and representable immediate now present.'
    if n in ('SQSHL','UQSHL') and 'immediate' in variant:
        status,target,note='direct','SATSHLIV','Nonnegative immediate shift saturates; output lane width/signedness.'
    if n in ('LD1B','LD1H','LD1W','LD1D','LD1Q') and 'vector plus' in variant:
        qual.append('gather address/offset')
    if n in ('LD1RSB','LD1RSH','LD1RSW'):
        status,target,note='gap','LDSPLATV + widening','Sign-extended broadcast load needs extra width field; ordinary broadcast already in LDSPLATV.'
    if n.startswith(('LD','ST','PRF')) and 'consecutive registers' in variant:
        qual.append('multi-register memory; group/transaction semantics deferred')
    if n in ('LD1B','LD1H','LD1W','LD1D','LD1Q'):
        qual.append('extension/layout on load not yet defined')
    if n in ('ST1B','ST1H','ST1W','ST1D','ST1Q'):
        qual.append('narrow/truncate store and access size not yet defined')
    if row.get('predication')=='predicated':
        qual.append('predication: GP/GC if allocated; otherwise mask/merge sequence or inactive-lane fault policy')
    if row.get('alias'):qual.append('architectural alias')
    # Independent format profile; SVE index often does not give legal widths.
    qual.append('fixed V128 integer 8/16/32, FP32; other element widths not promised')
    return dict(source_line=row['line'],form=form,mnemonics=base,category=status,zerolox=target,details=note.strip(),qualifiers='; '.join(qual))
def avx_row(row):
    n=row['mnemonic'];st,target,note=X[n];syntax=row['instruction'].lower();code=row['code'];flags=[]
    if 'zmm' in syntax or 'vm32z' in syntax or 'vm64z' in syntax:shape='512-bit: outside V (split or Arena)'
    elif 'ymm' in syntax or 'vm32y' in syntax or 'vm64y' in syntax:shape='256-bit: V256 future'
    elif 'xmm' in syntax or 'vm32x' in syntax or 'vm64x' in syntax:shape='128-bit / scalar SIMD operand'
    else:shape='scalar mask / control'
    # Scalar arithmetic mnemonics belong to W; classify exact scalar-only
    # FP extras separately. Do not mark PS/PD or integer 'SS' saturating forms scalar.
    scalar_fp=bool(re.fullmatch(r'V(?:ADD|SUB|MUL|DIV|SQRT|MAX|MIN|CMP|F(?:N)?M(?:ADD|SUB)(?:132|213|231)|RCP(?:14|28)?|RSQRT(?:14|28)?|GETEXP|GETMANT|FPCLASS|FIXUPIMM|RANGE|REDUCE|RNDSCALE|SCALEF)S[DSH]',n))
    scalar_cvt=n.startswith('VCVT') and ('2SI' in n or '2USI' in n or 'SI2' in n or bool(re.fullmatch(r'VCVTS[DSH]2S[DSH]',n)))
    if scalar_fp:
        if st in ('direct','pending'):
            st='other-bank';target='W scalar FP / C condition'
            note+=' Scalar operation belongs to W; x86 preserved upper lanes not copied.'
        else:note+=' Scalar utility belongs to W first, packed counterpart to V.'
    if scalar_cvt:st,target,note='other-bank','W ITOF/FTOI/FCVT','Scalar conversion; type/rounding profile applies.'
    if n.startswith('VPGATHER'):st='pending'
    if n=='VINSERTPS':st='sequence';note+=' Selected V source extraction and zero lanes require extra routing.'
    if n.startswith('VPERM') and 'imm' in syntax:
        st='pending';target='SHUFFLEV / PERM2V';note+=' Immediate shuffle control not frozen.'
    if n.startswith('VPERM') and n.endswith(('PD','Q')) and 'imm' not in syntax:flags.append('64-bit lane routing future or raw half moves')
    if 'imm8' in syntax:flags.append('immediate control (not necessarily arithmetic literal)')
    if '{k1}' in syntax or re.search(r'\bk[1-7]\b',syntax):
        flags.append('AVX mask merge/zero or predicate result; R dense/W rich banks; GP/GC where available')
    if '{er}' in syntax:flags.append('embedded rounding; check RM and exception suppression independently')
    if '{sae}' in syntax:flags.append('suppress-all-exceptions semantic not frozen')
    if 'bcst' in syntax:
        flags.append('memory scalar broadcast; LDSPLATV then compute; fused memory+ALU not required')
    if re.search(r'[/ ,]m(?:\d|em)|\bvm(?:32|64)',syntax):
        flags.append('memory operand: load/store or gather sequence; memory/fault audit separate')
    if 'AVX512_FP16' in row['features']:flags.append('FP16 generation-gated')
    if 'AVX512_BF16' in row['features']:flags.append('BF16 distinct future format')
    if n.endswith(('PD','SD','QQ','UQQ')) or re.fullmatch(r'VP(?:ADD|SUB|ABS|AND|ANDN|OR|XOR|MUL[LH]?|MAX[SU]|MIN[SU]|CMP[U]?|POPCNT|LZCNT|ROLV?|RORV?|SLLV?|SRAV?|SRLV?)Q',n):
        flags.append('64-bit numeric lanes are V256 generation-gated (raw bitwise may already work)')
    return dict(row,category=st,zerolox=target,details=note.strip(),shape=shape,qualifiers='; '.join(flags))
def write(name,rows):
    with (P/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    s_names={n for r in sve for n in r['form'].split(' (')[0].split(', ')}
    x_names={r['mnemonic'] for r in avx}
    assert s_names==S.keys(),(s_names-S.keys(),S.keys()-s_names)
    assert x_names==X.keys(),(x_names-X.keys(),X.keys()-x_names)
    a=[avx_row(r) for r in avx];b=[sve_row(r) for r in sve]
    assert len(a)==1796 and len(b)==938
    assert len({r['code'] for r in a})==len(a) and len({r['source_line'] for r in b})==len(b)
    write('avx-audit.csv',a);write('sve-audit.csv',b)
    # A smaller index is useful with the full variant-level tables.
    write('avx-mnemonic-audit.csv',[dict(mnemonic=n,category=X[n][0],zerolox=X[n][1],details=X[n][2]) for n in sorted(X)])
    write('sve-mnemonic-audit.csv',[dict(mnemonic=n,category=S[n][0],zerolox=S[n][1],details=S[n][2]) for n in sorted(S)])
    # Normalized index: exact encoding/form, rule ID, qualifier ID. The
    # dictionary preserves all per-form targets/notes compactly, while the
    # verbose CSVs above are the human-readable expanded tables.
    rules={};qualifiers={}
    def rule(row):
        key=(row['category'],row['zerolox'],row['details'])
        if key not in rules:rules[key]=f'R{len(rules):03d}'
        return rules[key]
    def qual(row):
        key=row['qualifiers']
        if key not in qualifiers:qualifiers[key]=f'Q{len(qualifiers):03d}'
        return qualifiers[key]
    avx_compact=[dict(code=r['code'],mnemonic=r['mnemonic'],features=r['features'],
        shape=r['shape'].split(':')[0],rule=rule(r),qualifier=qual(r)) for r in a]
    sve_compact=[dict(source_line=r['source_line'],form=r['form'],
        rule=rule(r),qualifier=qual(r)) for r in b]
    write('avx-form-audit.csv',avx_compact);write('sve-form-audit.csv',sve_compact)
    (P/'audit-dictionary.json').write_text(json.dumps({
        'rules':{v:dict(category=k[0],zerolox=k[1],details=k[2]) for k,v in rules.items()},
        'qualifiers':{v:k for k,v in qualifiers.items()}},indent=2)+'\n')
    # Assert lossless resolution of each compact entry back to its category,
    # target and detail text, not merely inventory count.
    for orig,compact in zip(a+b,avx_compact+sve_compact):
        assert (orig['category'],orig['zerolox'],orig['details']) in rules
        assert rules[(orig['category'],orig['zerolox'],orig['details'])]==compact['rule']
        assert qualifiers[orig['qualifiers']]==compact['qualifier']
    res={'v128_inventory':len(V),'avx_forms':len(a),'avx_mnemonics':len(x_names),'sve_index_rows':len(b),'sve_name_labels':len(s_names),
    'avx_categories':dict(collections.Counter(r['category'] for r in a)),'sve_categories':dict(collections.Counter(r['category'] for r in b)),
    'avx_gap_mnemonics':len({r['mnemonic'] for r in a if r['category']=='gap'}),
    'sve_gap_index_labels':len({r['mnemonics'] for r in b if r['category']=='gap'}),
    'avx_shapes':dict(collections.Counter(r['shape'] for r in a))}
    (P/'results.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
if __name__=='__main__':main()
