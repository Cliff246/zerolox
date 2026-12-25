"""Provisional W64/V128 overlay. No implementation or main ISA changes."""
from dataclasses import dataclass
from collections import Counter
from pathlib import Path
import csv, json, random
P=Path(__file__).resolve().parent
@dataclass
class Form:
    name: str
    family: str
    fields: tuple
    notes: str
    tier: str
    opcode: int = -1
    @property
    def bits(self):return sum(n for k,n in self.fields)
    @property
    def parcels(self):return (self.bits+11+15)//16
    @property
    def size(self):return 2*self.parcels
F=[]
def add(names,family,fields,notes='',tier='core'):
    fields=tuple((s.rsplit(':',1)[0],int(s.rsplit(':',1)[1])) for s in fields.split())
    for name in names.split():
        x=Form(name,family,fields,notes,tier)
        assert len(set(k for k,_ in fields))==len(fields),name
        assert x.parcels in (2,3,4),(name,x.bits)
        assert all(o.name!=name for o in F),name
        F.append(x)
B='A:5 B:5 D:5'; U='A:5 D:5'; T='A:5 B:5 E:5 D:5'
I='W:2 S:1 SAT:1'; FP='FMT:2 RM:3'; Q='QT:8 RM:3 SAT:1'
# Normal ALU, type is width (8/16/32/64); W=3 illegal in V128.
add('ADDV SUBV MULV MULHIV DIVV REMV MINV MAXV ABDIFFV','integer',B+' '+I,'SAT meaningful for range-producing operations; otherwise zero. Divide/REM exceptional-lane policy pending.')
add('NEGV ABSV','integer',U+' '+I,'SAT optional; minimum signed value requires defined behavior.')
add('AVGV','integer',B+' W:2 S:1 ROUND:1','Floor / rounded average; signed rounding policy pending.','candidate')
add('ADCV SBBV','integer',B+' M:5 W:2 S:1','M=R carry/borrow-in, one bit per lane; no interlane carry.','candidate')
add('MACV','multiply',T+' '+I,'Explicit accumulator E; SAT after accumulation.')
add('MULLV MULHV','multiply',B+' W:2 AS:1 BS:1','Low/high *source half*, input W=0/1 V128; destination 2W. AS/BS independent signedness.')
add('MACLV MACHV','multiply',T+' W:2 AS:1 BS:1 SAT:1','E widened accumulator; input lane half by major.')
add('DOTV','multiply',T+' W:2 AS:1 BS:1 GROUP:2 SAT:1','Group 2 or 4 source products into wider destination lane; 8->16/32 and 16->32 where legal; E full destination-width accumulator.')
# FP arithmetic
add('FADDV FSUBV FMULV FDIVV FMINV FMAXV FREMV FMODV','float',B+' '+FP,'Same-format lane arithmetic; RM=0..4 (U rounding at 4); zero if irrelevant.')
add('FSQRTV FNEGV FABSV FROUNDV FRECIPV FRSQRTV','float',U+' '+FP,'RM reserved zero for raw sign operations.')
add('FMAV','float',T+' '+FP+' SIGNS:2','Four fused sign variants; E explicit accumulator.')
add('FMALV FMAHV','float',T+' SF:2 DF:2 RM:3 SIGNS:2','Widening FP MAC, source half by major, E/D destination format.')
add('FDOTV','float',T+' SF:2 DF:2 GROUP:2 RM:3','Grouped product accumulation; rounding/evaluation order must be fixed.','candidate')
# Fixed point
add('QMULV QDIVV','fixed',B+' '+Q,'QT uses existing 8-bit W descriptor; 64-bit lane illegal V128; Q divide-zero policy pending.')
add('QMACV','fixed',T+' '+Q,'Exact product/add then round and saturate once; Q width+fraction uniform.')
add('QRESCALEV','fixed',U+' W:2 SF:6 DF:6 RM:3 SAT:1','Same storage width, explicit source/destination binary points.')
add('QMUL15V','fixed',B+' SAT:1','Q1.15 compact dedicated operation, nearest-even; SAT=1 clamp.')
add('QPACKV','fixed',B+' SW:2 SF:6 DF:6 RM:3 SAT:1','Narrow to half-width, concatenate; scales explicit.')
# Conversions
add('ITOFV','conversion',U+' SW:2 DF:2 S:1 HALF:1 RM:3','Wider dest takes selected source half; narrower dest has zero unused output lanes.')
add('FTOIV','conversion',U+' SF:2 DW:2 S:1 HALF:1 RM:3 SAT:1','Explicit signed/saturation; narrowing unused lanes zero.')
add('FCVTV','conversion',U+' SF:2 DF:2 HALF:1 RM:3','Same/larger/smaller format; wider source half, narrowed unused lanes zero.')
add('EXTLV EXTHV','conversion',U+' W:2 S:1','Widen chosen source half; no 64-bit V128 numeric lanes.')
add('PACKV','conversion',B+' W:2 AS:1 DS:1 SAT:1 ROUND:1','Two vectors to half-width lanes; ROUND reserved zero in this non-shifting form; use RSHRPACKV for rounded shift/narrow.')
add('RSHRPACKV','conversion',B+' W:2 AS:1 DS:1 SAT:1 COUNT:6 RM:3','Rounded shift and narrow, with explicit count and rounding.')
# Bitwise, shifts, bit counts
add('ANDV ORV XORV ANDNV ORNV XNORV','bitwise',B+' W:2','Full bitwise operation; W selects lane interpretation (value unaffected).')
add('NOTV','bitwise',U+' W:2','Bitwise complement.')
add('LOG3V','bitwise',T+' TRUTH:8','Arbitrary ternary logical function, per bit.')
add('SHLV SHRV SARV ROLV RORV','shift',B+' W:2 CM:2','B source bank: CM=0 per-lane V, 1 R scalar count, 2 W scalar count; 3 reserved.')
add('SHLIV SHRIV SARIV ROLIV RORIV','shift',U+' W:2 COUNT:6','Immediate count; overshift/rotate as W lane semantics.')
add('FSHV','shift',T+' W:2 DIR:1 CM:2','A/B data, E count source; W lane funnel not whole-vector funnel.')
add('RSHRV','shift',B+' W:2 S:1 CM:2 RM:3','Rounded right shift, common or per-lane counts.')
add('RSHRIV','shift',U+' W:2 S:1 COUNT:6 RM:3','Rounded right shift, immediate.')
add('POPCNTV CLZV CTZV CLSV REVBITV REVBYTEV','bitcount',U+' W:2','Within each lane; REVBYTEV is identity on 8-bit lanes.')
add('BSETV BCLRV BTOGV BGETV','bittest',B+' W:2 CM:2','Index source as shift count mode.')
add('BTESTV MASKTESTV','bittest',B+' W:2 TEST:2 BANK:1','D R or W, bit test or mask test; select contextual response.')
add('BFEXTV','bitfield',U+' W:2 START:6 LEN:7 S:1','Per-lane immediate field; LEN encoded 1..64; out-of-range rejected.','candidate')
add('BFINSV','bitfield',B+' W:2 START:6 LEN:7','A base, B insertion payload.','candidate')
add('CLMULV CLMULHIV BDEPOSITV BCOMPRESSV','bitfield',B+' W:2','Per-lane carry-less product low/high or bit deposit/compress; no whole V wide integer.','candidate')
# Moves and lanes
add('MOVV','move',U,'Raw complete vector copy.')
add('RV VR WV VW','move',U+' W:2 MODE:3 INDEX:5 SIGN:1','4-byte four-direction majors. RV scalar splat/zero-fill; VR extract + sign/zero extend. WV raw half or splat/single-lane; VW raw half or lane extract. Reserved option combinations reject.')
add('SPLATV','move',U+' W:2 INDEX:5','Broadcast selected V lane.')
add('INSERTV','move',B+' W:2 INDEX:5 BANK:1','A explicit V base, B scalar R/W source, D; index explicit.')
add('EXCHV','move',U+' W:2 I:5 J:5','Exchange two lanes of A, write whole D.')
add('ZIPLV ZIPHV UZPEV UZPOV TRNEV TRNOV JOINLV JOINHV','route',B+' W:2','Distinct low/high/even/odd majors; JOIN acts on raw halves, W reserved zero for JOIN.')
add('ALIGNV','route',B+' OFF:5','Select V-width contiguous byte window from A||B; OFF=0..16 V128.')
add('REVERSEV','route',U+' W:2','Reverse element ordering.')
add('ROTLANEV','route',U+' W:2 INDEX:5','Rotate lane positions by immediate count.')
add('SHUFFLEV','route',U+' W:2 IMM:8','Common immediate shuffle with per-128-block semantics; define narrow pattern.')
add('PERMV TBLV','route',B+' W:2 OOR:1','A data, B V indices; out-of-range zero vs fault mode; TBL byte width only.')
add('PERM2V','route',T+' W:2 OOR:1','A/B data, E V index; full-width two-input selection.')
add('COMPRESSV EXPANDV','route',B+' M:5 W:2 Z:1 K:1 SEL:4','A input, B explicit merge, M R/W; compact/expand lanes in ascending order.','candidate')
add('PREFIXV','route',U+' W:2 S:1 OP:2 EXCL:1','Prefix sum/min/max/bitwise selected; order fixed.','candidate')
# Comparisons, including explicit W-like 3-/4-input forms.
add('CMPV.R','compare',B+' W:2 S:1 REL:3','Direct R mask; 3-bit integer relation.')
add('CMPV.W','compare',B+' W:2 S:1','Direct W, all four relation flags.')
add('FCMPV.R','compare',B+' FMT:2 REL:4','Direct R predicate chosen from relation group.')
add('FCMPV.W','compare',B+' FMT:2','Direct W relation group.')
add('QCMPV.R','compare',B+' QT:8 REL:3','Signed Q, same scale (integer relation).')
add('QCMPV.W','compare',B+' QT:8','Rich W relation; equal scale, aliased to signed integer compare where compiler can.')
add('CMP3V.R CMP3V.W','compare','A:5 B:5 E:5 D:5 W:2 S:1 R1:3 R2:3 TRUTH:4 ADJ:1','Two lane comparisons on three sources; adj selects chain vs common-left. D bank by major; W result predicate in P0/remaining bits zero.')
add('FCMP3V.R FCMP3V.W','compare','A:5 B:5 E:5 D:5 FMT:2 R1:4 R2:4 TRUTH:4 ADJ:1','Same as integer 3-source with unordered relations.')
add('CMP4V.R CMP4V.W','compare','A:5 B:5 E:5 F:5 D:5 W:2 S:1 R1:3 R2:3 TRUTH:4','Two independent pair comparisons, Boolean truth.')
add('FCMP4V.R FCMP4V.W','compare','A:5 B:5 E:5 F:5 D:5 FMT:2 R1:4 R2:4 TRUTH:4','Two FP pair comparisons, Boolean truth; 39 payload bits.')
add('PCHAINV.R PCHAINV.W','compare','A:5 B:5 E:5 F:5 D:5 W:2 S:1 REL:3','Three adjacent comparisons, all true.')
add('FPCHAINV.R FPCHAINV.W','compare','A:5 B:5 E:5 F:5 D:5 FMT:2 REL:4','FP three comparison chain, all true.')
add('CMPCV.R CMPCV.W','compare','A:5 B:5 M:5 D:5 W:2 S:1 REL:3 K:1 SEL:4 TRUTH:4','Compare combined with old R/W mask; read bank K and output bank by major.')
add('FCMPCV.R FCMPCV.W','compare','A:5 B:5 M:5 D:5 FMT:2 REL:4 K:1 SEL:4 TRUTH:4','Same for FP.')
# Masks
add('SELECTV.R','mask','A:5 B:5 D:5 M:5 W:2 INV:1','R predicate per lane.')
add('SELECTV.W','mask','A:5 B:5 D:5 M:5 W:2 SEL:4 INV:1','Selected W nibble hit per lane.')
add('SELECTPATV','mask','A:5 B:5 D:5 M:5 W:2 CARE:4 EXPECT:4 INV:1','W pattern match per lane.')
add('MTEST','mask',U+' W:2 SEL:4 INV:1','W A -> R D: per-nibble any selected bit, optional invert.')
add('MEXPAND','mask',U+' W:2 PAT:4','R A -> W D: selected nibble pattern when predicate true.')
add('MASKFILLV','mask',U+' W:2 K:1 SEL:4 INV:1','A R/W, D V; predicate fills lane all ones/zero.')
add('MASKGETV','mask',U+' W:2 MODE:2 BIT:6','V A -> R D, sign/nonzero/selected bit; raw sign not numeric FP negative.')
add('ANYV ALLV NONEV','mask','A:5 C:3 W:2 K:1 SEL:4 INV:1','R/W A, writes scalar C predicate; compare only active lane count.')
add('COUNTMASKV FIRSTMASKV LASTMASKV','mask',U+' W:2 K:1 SEL:4 INV:1','R/W A -> R D; FIRST/LAST no-hit sentinel to define.')
# Status response forms distinct from ordinary arithmetic
for ops,fld,ty in [
 ('ADDV SUBV MULV MULHIV DIVV REMV',B,I),('NEGV ABSV',U,I),
 ('FADDV FSUBV FMULV FDIVV',B,FP),('FSQRTV FRECIPV FRSQRTV',U,FP),
 ('FMAV',T,FP+' SIGNS:2'),('QMULV QDIVV',B,Q),('QMACV',T,Q)]:
 for o in ops.split():
    add(o+'.RESP','response',fld+' '+ty+' WD:5 G:2','Write V D and W WD condition group G; complete results together at macro boundary.')
# W-like guard families; choose scalar C mode or vector lane mode.
# GP simple R predicate or scalar C predicate; GC rich W mask or scalar C group.
for ops,fld,ty in [
 ('ADDV SUBV MULV MULHIV DIVV REMV MINV MAXV',B,I),('NEGV ABSV',U,I),
 ('MACV',T,I),('FADDV FSUBV FMULV FDIVV FMINV FMAXV',B,FP),
 ('FSQRTV FRECIPV FRSQRTV',U,FP),('FMAV',T,FP+' SIGNS:2'),
 ('QMULV QDIVV',B,Q),('QMACV',T,Q)]:
 for o in ops.split():
    # GP has dense R lane mask; K=1 uses C with bit P. For R P=0.
    add(o+'.GP','guard-p',fld+' '+ty+' M:5 X:5 K:1 P:2 INV:1 Z:1','K=0 R dense lane mask (P=0); K=1 C scalar predicate P (M<8, X=Z=0). Lane Z=1 zero else explicit X merge. Whole scalar miss no-write.')
    # GC separate major, W nibble selector vs C group and optionally export new W group.
    gc=fld+' '+ty+' M:5 X:5 K:1 SEL:6 INV:1 Z:1'
    note='K=0 W nibble selector SEL low4 (top2=0); K=1 scalar C group selector SEL6 (M<8, X=Z=0).'
    nb=sum(int(k.rsplit(':',1)[1]) for k in gc.split())
    if nb+8<=53:
        add(o+'.GC','guard-c',gc+' WD:5 G:2 WE:1',note+' Optional W group output WD/G when WE=1, inactive status zero.')
    else:
        add(o+'.GC','guard-c',gc,note+' No optional response field; full combined response exceeds 64-bit budget.')
        if nb+7<=53:
            add(o+'.GCR','guard-c',gc+' WD:5 G:2',note+' Mandatory W response, no WE bit, inactive status zero. Distinct major.')
# Grouped bitwise family matches W bitguard, distinct GP and GC majors.
add('BITV.GP','guard-p',B+' W:2 OP:5 M:5 X:5 K:1 P:2 INV:1 Z:1','Bitwise operation selector; B reserved zero for unary; GP mask rules.')
add('BITV.GC','guard-c',B+' W:2 OP:5 M:5 X:5 K:1 SEL:6 INV:1 Z:1 WD:5 G:2 WE:1','Bitwise op selector; GC mask rules.')
# Post variants: status vs bound, operation-specific opcode, no op selector.
for ops,fld,ty,rel in [
 ('ADDV SUBV MULV',B,I,3),('NEGV ABSV',U,I,3),
 ('FADDV FSUBV FMULV',B,FP,4),('FNEGV FABSV',U,FP,4),
 ('FMAV',T,FP+' SIGNS:2',4),('QMULV QDIVV',B,Q,3),
 ('QMACV',T,Q,3)]:
 for o in ops.split():
    add(o+'.POST','post',fld+' '+ty+' F:5 SEL:6 ACT:2','Fresh candidate condition group via SEL6; F replacement/base, ACT replace/negate/explicit keep/zero.')
    add(o+'.POSTCMP','post',fld+' '+ty+f' F:5 EBOUND:5 REL:{rel} ACT:2','Compare computed candidate with EBOUND, then correction; F explicit replacement/base.')
for name,ty,rel in [('MOVV',I,3),('FMOVV','FMT:2',4),('QMOVV','QT:8',3)]:
 add(name+'.POST','post',U+' '+ty+' F:5 SEL:6 ACT:2','Fresh classification of A, not old arithmetic flags; use explicitly exported status for historical flags.')
 add(name+'.POSTCMP','post',U+' '+ty+f' F:5 EBOUND:5 REL:{rel} ACT:2','Move then conditional response to comparison.')
add('QMUL15V.POST','post',B+' SAT:1 ACT:2','Fixed Q1.15 short correction: ACT 0 identity, 1 saturating absolute value, 2 positive clamp, 3 zero on saturation; replaces old scalar KEEP with explicit zero (or use long POST with F explicit).')
# Horizontal arithmetic and reductions, W default, R mask reductions above.
add('PAIRADDV PAIRMINV PAIRMAXV','horizontal',B+' W:2 S:1 SAT:1','Adjacent pair results from A then B fill D; SAT meaningful for ADD.')
add('WPAIRADDV','horizontal',U+' W:2 S:1','Pairwise widened sum from A into full D.')
add('FPAIRADDV FPAIRMINV FPAIRMAXV','horizontal',B+' '+FP,'Pairwise FP; exact grouping and rounding policy.')
add('SUMV MINREDV MAXREDV ANDREDV ORREDV XORREDV POPCNTREDV','horizontal',U+' W:2 S:1 SAT:1','D=W; output width/extension per op; SUM full W, saturation if needed; bit reductions zero-extend.')
add('DOTREDV SADREDV','horizontal',B+' W:2 AS:1 BS:1 SAT:1','D=W, widened scalar reduction; overflow of W result explicit.')
add('FSUMV FMINREDV FMAXREDV','horizontal',U+' SF:2 DF:2 RM:3','D=W; evaluation order, signed zero NaN policy explicit.')
add('FDOTREDV','horizontal',B+' SF:2 DF:2 RM:3 FUSED:1','D=W; fused vs non-fused dot and exact evaluation order.')
# Memory. R base and V data field: inherited W LD/ST field convention.
add('LDV STV','memory','BASE:5 D:5 DISP:11','R base+signed byte displacement; D V destination/source; width implicit V128.')
add('LDSPLATV','memory','BASE:5 D:5 W:2 DISP:9','Load scalar and broadcast.')
add('LDLANEV','memory','BASE:5 A:5 D:5 W:2 INDEX:5 DISP:9','A explicit V base; load lane, write full D.')
add('STLANEV','memory','BASE:5 A:5 W:2 INDEX:5 DISP:9','Store selected V lane.')
for k in ('R','W'):
    sel=' SEL:4' if k=='W' else ''
    add('LDV.M'+k,'memory','BASE:5 D:5 M:5 X:5 W:2 DISP:9 INV:1 Z:1'+sel,'R base, R/W mask, explicit merge X or zero; inactive lanes make no access. Fault contract pending.')
    add('STV.M'+k,'memory','BASE:5 A:5 M:5 W:2 DISP:9 INV:1'+sel,'Inactive lane has no access. Store/fault/interrupt semantics pending.')
add('GATHERV SCATTERV','memory','BASE:5 I:5 D:5 M:5 W:2 SCALE:2 K:1 SEL:4 INV:1','Indexed R base, V indices, direct predication; all-or-nothing interrupt and faults separate; no implicit merging; gather zero inactive.','candidate')
add('COMPRESSSTOREV EXPANDLOADV','memory','BASE:5 D:5 M:5 W:2 DISP:9 K:1 SEL:4 INV:1','Packed memory by selected lanes; fault/interrupt semantics pending.','candidate')
# Append-only immediate/shift extension: preserve the first 291 majors and
# benchmark packet encodings. All shifts are per lane, not whole-register W shifts.
BASE_FORMS=len(F)
add('CMP8IV.R','compare',U+' IMM:8 REL:3','Compact unsigned byte compare; IMM literal, R dense output; REL bitmask LT/EQ/GT.')
add('CMP8IV.W','compare',U+' IMM:8 S:1','Compact byte compare; S signed interpretation; W rich LT/EQ/GT nibble, P3 zero.')
add('CMPIV.R','compare',U+' W:2 S:1 REL:3 IMM:16','General signed/unsigned immediate compare; extend IMM16 per S; literal must fit selected lane; R dense result.')
add('CMPIV.W','compare',U+' W:2 S:1 IMM:16','General immediate compare; extend IMM16 per S; literal must fit selected lane; W rich LT/EQ/GT nibble.')
add('FSHIV','shift',B+' W:2 DIR:1 COUNT:6','Per-lane immediate funnel; DIR=0 left, DIR=1 right; count modulo lane width; count zero copies A.')
add('SATSHLV','shift',B+' W:2 S:1 CM:2','Saturating per-lane left shift; CM=0 V count, 1 R scalar, 2 W scalar, 3 reserved; unsigned count; clamp exact integer product.')
add('SATSHLIV','shift',U+' W:2 S:1 COUNT:6','Saturating per-lane immediate left shift; unsigned count, clamp exact integer product.')
# Append-only audit shortlist, 33 proposals plus user-selected CMPVL
# and integer scalar multiply/MAC. Existing 298 forms remain unchanged.
AUDIT_START=len(F)
add('INDEXV','route','A:5 B:5 D:5 W:2 AI:1 BI:1','Optional fixed-V arithmetic progression. A/B R registers or signed imm5 if AI/BI; modular lane result.','candidate')
add('BCASTIV','move','D:5 W:2 IMM:13 S:1','Compact signed/unsigned literal broadcast; extend to lane then take low bits.')
add('FMULV.S','float',B+' '+FP,'B W scalar same-format low bits, A vector, D full vector.')
add('FMAV.S','float',T+' '+FP+' SIGNS:2','B W scalar, E vector accumulator, fused; signs as FMAV.')
add('FMULV.L','float',B+' '+FP+' INDEX:5','B selected V lane; index out of range illegal; A vector, whole D.')
add('FMAV.L','float',T+' '+FP+' SIGNS:2 INDEX:5','B selected V lane; E vector accumulator; fused; index checked.')
add('ADDIV SUBIV','integer',U+' W:2 IMM:8 S:1','Immediate add/sub, sign/zero extend literal then wrap to lane; no saturation.')
add('ANDIV ORIV XORIV','bitwise',U+' W:2 IMM:8 S:1','Immediate logic; S sign extends literal, otherwise zero extend.')
add('MATCHV.R','compare',B+' W:2 INV:1','For each A lane, any equal B lane; dense R predicate, optional invert, unused bits zero.')
add('CONFLICTV','compare',U+' W:2','Each V output lane is bitmap of equal earlier A lanes. Reject if bitmap cannot fit lane (8-bit V128 illegal).','candidate')
add('HISTV','compare',B+' W:2 MODE:2','For each A lane count equal B lanes: 0 all, 1 through lane inclusive, 2 earlier only, 3 reserved.','candidate')
add('INTERSECTV.R','compare',T+' W:2','Both D/E are distinct R outputs: A-in-B and B-in-A dense masks. Both become visible at macro boundary.','candidate')
add('WADDV WSUBV','integer',B+' W:2 AS:1 BS:1 PART:2','Widen selected A/B lanes to 2W then add/sub; PART=0 lower,1 upper,2 even,3 odd; modular destination.')
add('ADDHNV SUBHNV','conversion',B+' W:2 ROUND:1','Add/sub at source width; ROUND adds half a target LSB before high-half narrow. Compact low result, other lanes zero.')
add('NARROWV','conversion',U+' W:2 AS:1 DS:1 SAT:1','Narrow to half input width; optional saturation to DS domain; remaining destination bits zero.')
add('HALFSUBV','integer',B+' W:2 S:1 ROUND:2','Exact widened difference divided by two; ROUND floor,zero,up,nearest-even; lane result wraps.','candidate')
add('FCLASSV.R','compare',U+' FMT:2 SELECT:8','Raw FP classification selection; SELECT bits NAN,INF,SUBNORMAL,NORMAL,ZERO,NEGATIVE,SNAN,QNAN. R dense any-hit.')
add('FCLASSV.W','compare',U+' FMT:2 G:2','Per-lane W nibble from existing C group: G0=0,G1 relation to zero,G2=0,G3 NAN/INF/SUBNORMAL/inexact=0.','candidate')
add('FGETEXPV','float',U+' FMT:2 MODE:1','Unbiased exponent; MODE=0 signed integer bits,1 same FP format; nonfinite policy pending.','candidate')
add('FGETMANTV','float',U+' FMT:2 INTERVAL:2 SIGN:2','Normalize significand; interval/sign selector meanings provisional; special-value policy pending.','candidate')
add('FSCALEV','float',B+' FMT:2 RM:3 EINT:1','Scale A by 2**e; e=floor(B FP) if EINT=0, signed lane integer if 1; extremes/FP flags pending.','candidate')
add('CLAMPV','integer',T+' W:2 S:1','Clamp A between B (lower) and E (upper); ordered bounds required.','candidate')
add('FCLAMPV','float',T+' FMT:2 NAN:1','Clamp A between B/E, NAN selects FP policy still provisional.','candidate')
add('SADGROUPV','horizontal',B+' W:2 AS:1 BS:1 GROUP:2 DW:2','Adjacent grouped absolute differences summed into DW V lanes; GROUP 2/4/8/16; unused bits zero, reject overflow-prone group widths.','candidate')
add('SUMGROUPV','horizontal',U+' W:2 S:1 GROUP:2 DW:2','Adjacent grouped widened sums; GROUP 2/4/8/16; DW V result lanes, unused bits zero; reject overflow-prone group widths.','candidate')
add('VEXTX','move','A:5 I:5 D:5 W:2 BANK:1 SIGN:1','I R unsigned lane index, A V; BANK=0 R with optional sign extension,1 W raw lane zero-filled (SIGN=0).')
add('VINSX','move','A:5 B:5 I:5 D:5 W:2 BANK:1','I R unsigned lane index, A explicit V base, B scalar R/W by BANK; write entire V D.')
add('SPLATVX','move','A:5 I:5 D:5 W:2','I R unsigned lane index into A V; broadcast to whole D.')
# Selected lane vs selected lane -> scalar condition. User chose R index sources.
add('CMPVL','compare','A:5 B:5 I:5 J:5 C:3 W:2 S:1 T:1','A/B V, I/J R unsigned lane indexes; C descriptive compare group; T=0 integer (S sign),1 FP (S=0, width code as FMT).')
# Scalar integer forms also permit R source, avoiding a needless R->W move.
add('MULV.S','integer',B+' '+I+' BANK:1','B scalar R if BANK=0 or W if 1; typed low lane, saturate or wrap, all D bits written.')
add('MACV.S','multiply',T+' '+I+' BANK:1','B scalar R/W, E V accumulator; exact product+add then SAT or wrap.')
# Deterministic provisional family-length map. All inherited W/R and reserved region below 0x280 unchanged.
def old_length(op):return 1 if op<0x100 else 2 if op<0x180 else 3 if op<0x200 else 4
def allocate():
    inherited=json.loads((P/'inherited-occupancy.json').read_text())
    R=set(inherited['r']); W=set(inherited['w'])
    assert len(R)==280 and len(W)==156
    assert R.isdisjoint(W)
    occupied=R|W
    assert all(x<0x280 for x in occupied)
    # Prefix-level length lookup uses complete 32-major blocks; preserve old rule for all unallocated blocks.
    table=[old_length(i*32) for i in range(32)]
    start=0x280
    for n in (2,3,4):
        fs=[x for x in F[:BASE_FORMS] if x.parcels==n]
        for i,x in enumerate(fs):x.opcode=start+i
        slots=(len(fs)+31)//32
        for b in range(start//32,start//32+slots):table[b]=n
        start+=slots*32
    # Reuse holes in allocated V length families. Allocate one new family
    # only if needed. Inherited R/W holes are never used here.
    occupied_v={x.opcode for x in F[:BASE_FORMS]}
    for f in F[BASE_FORMS:]:
        candidates=[op for op in range(0x280,start)
                    if op not in occupied_v and table[op>>5]==f.parcels]
        if not candidates:
            assert start+32<=1024
            table[start>>5]=f.parcels
            candidates=[start]
            start+=32
        f.opcode=candidates[0]
        occupied_v.add(f.opcode)
    assert start<=1024,(start,Counter(x.parcels for x in F))
    assert len({x.opcode for x in F})==len(F) and not {x.opcode for x in F}&occupied
    assert all(table[x.opcode>>5]==x.parcels for x in F)
    assert all(table[x>>5]==old_length(x) for x in occupied)
    return R,W,table,start
R,W,LENGTH,END=allocate()
BY_OP={x.opcode:x for x in F}
BY_NAME={x.name:x for x in F}
def encode(f,values):
    if set(values)!=set(k for k,n in f.fields):raise ValueError('fields')
    offset=payload=0
    for k,n in f.fields:
        v=values[k]
        if not 0<=v<1<<n:raise ValueError('field range '+k)
        payload|=v<<offset;offset+=n
    words=[(f.opcode<<6)|((payload&31)<<1)]
    payload>>=5
    for _ in range(f.parcels-1):
        r=payload&65535
        words.append(((r&32767)<<1)|(r>>15));payload>>=16
    assert payload==0
    return b''.join(w.to_bytes(2,'little') for w in words)
def decode(packet):
    if len(packet)<2 or len(packet)%2:raise ValueError('parcel length')
    p=[int.from_bytes(packet[i:i+2],'little') for i in range(0,len(packet),2)]
    if p[0]&1:raise ValueError('minor')
    f=BY_OP.get(p[0]>>6)
    if f is None:raise ValueError('unallocated major')
    if len(p)!=LENGTH[f.opcode>>5]:raise ValueError('wrong length')
    raw=((p[0]>>1)&31)|sum(((w>>1)|((w&1)<<15))<<(5+16*i) for i,w in enumerate(p[1:]))
    out={}
    for k,n in f.fields:out[k]=raw&((1<<n)-1);raw>>=n
    if raw:raise ValueError('reserved payload bits')
    return f,out
def verify():
    rng=random.Random(20261224);tests=pad=trunc=0
    for f in F:
        for j in range(128):
            v={k:0 if j==0 else ((1<<n)-1 if j==1 else rng.randrange(1<<n)) for k,n in f.fields}
            b=encode(f,v)
            assert len(b)==f.size and decode(b)==(f,v)
            # Independent contiguous payload extraction before lane decode.
            w=[int.from_bytes(b[i:i+2],'little') for i in range(0,len(b),2)]
            q=(w[0]>>1)&31
            for i,p in enumerate(w[1:]):q|=((p>>1)|((p&1)<<15))<<(5+16*i)
            pos=0
            for k,n in f.fields:assert ((q>>pos)&((1<<n)-1))==v[k];pos+=n
            tests+=1
        if f.bits<16*f.parcels-11:
            b=bytearray(encode(f,{k:0 for k,n in f.fields}));p=f.bits
            if p<5:off=0;bit=p+1
            else:
                off=2*(1+(p-5)//16);r=(p-5)%16;bit=0 if r==15 else r+1
            word=int.from_bytes(b[off:off+2],'little')|(1<<bit)
            b[off:off+2]=word.to_bytes(2,'little')
            try:decode(b);raise AssertionError('reserved accepted')
            except ValueError:pad+=1
        try:decode(encode(f,{k:0 for k,n in f.fields})[:-2]);raise AssertionError('truncated accepted')
        except ValueError:trunc+=1
    # Verify framing for every possible first parcel and old actual R/W allocations.
    for h in range(65536):
        expected=1 if h&1 else LENGTH[(h>>6)>>5]
        assert 1<=expected<=4
        if not h&1 and (h>>6) in R|W:assert expected==old_length(h>>6)
    return {'round_trips':tests,'reserved_payload_rejections':pad,'truncation_rejections':trunc,'headers_checked':65536}
def generate():
    with (P/'v-formats.csv').open('w') as out:
        wr=csv.writer(out);wr.writerow(['operation','tier','family','major','bytes','parcels','payload_bits','padding_bits','fields_low_to_high','hypothetical_5B_eligible','notes'])
        for x in F:wr.writerow([x.name,x.tier,x.family,f'0x{x.opcode:03x}',x.size,x.parcels,x.bits,x.parcels*16-11-x.bits,' '.join(f'{k}:{n}' for k,n in x.fields),22<=x.bits<=29,x.notes])
    with (P/'family-lengths.csv').open('w') as out:
        wr=csv.writer(out);wr.writerow(['family','first_major','last_major','old_parcels','proposed_parcels','v_operations'])
        for i,n in enumerate(LENGTH):wr.writerow([i,f'0x{i*32:03x}',f'0x{i*32+31:03x}',old_length(i*32),n,sum(x.opcode>>5==i for x in F)])
    sums=Counter(x.size for x in F)
    result=dict(operations=len(F),core=sum(x.tier=='core' for x in F),candidate=sum(x.tier!='core' for x in F),bytes=dict(sorted(sums.items())),core_bytes=dict(sorted(Counter(x.size for x in F if x.tier=='core').items())),families=dict(sorted(Counter(x.family for x in F).items())),hypothetical_5B=sum(22<=x.bits<=29 for x in F),padding_bits=sum(x.parcels*16-11-x.bits for x in F),inherited_R=len(R),inherited_W=len(W),v_block_slots=END-0x280,first_unallocated_V_block=f'0x{END:03x}',active_R_W_V=len(R|W)+len(F),old_length_free={n:sum(old_length(x)==n and x not in R|W for x in range(1024)) for n in range(1,5)},**verify())
    (P/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    with (P/'v-formats.md').open('w') as out:
        out.write('# W64 / V128 provisional opcode forms\n\nEach row is a distinct proposed major (including GP, GC, POST and POSTCMP). Fields are in packed-payload order, low to high. Width codes 0/1/2/3 = 8/16/32/64; 3 invalid V128 numeric lanes. All values/semantics provisional; reserved and profile legality in documentation.\n\n')
        out.write('| Opcode | Operation | Bytes | Payload | Fields | Tier |\n|---|---|---:|---:|---|---|\n')
        for x in sorted(F,key=lambda x:x.opcode):out.write(f'| 0x{x.opcode:03x} | {x.name} | {x.size} | {x.bits} | '+ ' '.join(f'{k}:{n}' for k,n in x.fields)+f' | {x.tier} |\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':generate()
