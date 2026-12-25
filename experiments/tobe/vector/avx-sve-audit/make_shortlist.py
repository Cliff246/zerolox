"""Check provisional field-budget examples only; do not allocate any opcode."""
import csv
rows=[]
def add(name,fields,reason,priority):
    b=sum(int(x.split(':')[1]) for x in fields.split());length=2*((11+b+15)//16)
    assert length in (4,6,8)
    rows.append(dict(form=name,fields=fields,payload=b,bytes=length,priority=priority,reason=reason))
# Compact cross-bank/scalar operands avoid splat microinstructions.
add('INDEXV','A:5 B:5 D:5 W:2 AI:1 BI:1','R or signed imm5 start/step; arithmetic progression, wrap per lane','A')
add('BCASTIV','D:5 W:2 IMM:13 S:1','Broadcast compact literal; independent signed extension','A')
add('FMULV.S','A:5 B:5 D:5 FMT:2 RM:3','B is W scalar','A')
add('FMAV.S','A:5 B:5 E:5 D:5 FMT:2 RM:3 SIGNS:2','B is W scalar; E vector accumulator','A')
add('FMULV.L','A:5 B:5 D:5 FMT:2 RM:3 INDEX:5','B selected vector lane','A')
add('FMAV.L','A:5 B:5 E:5 D:5 FMT:2 RM:3 SIGNS:2 INDEX:5','B selected vector lane','A')
for op in ('ADDIV','SUBIV','ANDIV','ORIV','XORIV'):
    add(op,'A:5 D:5 W:2 IMM:8 S:1','Small arithmetic/bitwise immediate; S extends immediate (ordinary wrap)','B')
add('MATCHV.R','A:5 B:5 D:5 W:2 INV:1','Each A lane compared against any B lane; dense mask','A')
add('CONFLICTV','A:5 D:5 W:2','Each output bitmap marks matching preceding lanes; 16/32-bit initially, no truncated byte masks','B')
add('HISTV','A:5 B:5 D:5 W:2 MODE:2','Equality counts, full vs prefix; output V; predicate mode separate','B')
add('INTERSECTV.R','A:5 B:5 D:5 E:5 W:2','Two dense R masks; explicit distinct outputs; interrupt-safe dual commit required','B')
add('WADDV','A:5 B:5 D:5 W:2 AS:1 BS:1 PART:2','Widened addition, select contiguous half or even/odd lanes','A')
add('WSUBV','A:5 B:5 D:5 W:2 AS:1 BS:1 PART:2','Widened subtraction, select contiguous half or even/odd lanes','A')
add('ADDHNV','A:5 B:5 D:5 W:2 ROUND:1','High half of full-width addition, compact result; unused lanes zero; round option','A')
add('SUBHNV','A:5 B:5 D:5 W:2 ROUND:1','High half of full-width subtraction, compact result; unused lanes zero; round option','A')
add('NARROWV','A:5 D:5 W:2 AS:1 DS:1 SAT:1','Single-source narrowing, all other V bits zero; PACKV remains two-source','B')
add('HALFSUBV','A:5 B:5 D:5 W:2 S:1 ROUND:2','Overflow-safe halving difference; specify signed tie/round policy','B')
add('FCLASSV.R','A:5 D:5 FMT:2 SELECT:8','Full numeric class predicate masks; select signaling policy separately','A')
add('FCLASSV.W','A:5 D:5 FMT:2 G:2','Selected rich classification group only; cannot fit full class result in one nibble','B')
add('FGETEXPV','A:5 D:5 FMT:2 MODE:1','Unbiased exponent as integer or same FP format; specify special values','A')
add('FGETMANTV','A:5 D:5 FMT:2 INTERVAL:2 SIGN:2','Normalized significand, defined interval and sign rules','A')
add('FSCALEV','A:5 B:5 D:5 FMT:2 RM:3 EINT:1','Scale by power of two; exponent as integer or floor FP, define extremes','A')
add('CLAMPV','A:5 B:5 E:5 D:5 W:2 S:1','Clamp A between bounds B/E, typed INT','B')
add('FCLAMPV','A:5 B:5 E:5 D:5 FMT:2 NAN:1','FP clamp, explicit NaN policy','B')
add('SADGROUPV','A:5 B:5 D:5 W:2 AS:1 BS:1 GROUP:2 DW:2','Grouped SAD results remain in V; choose group/output width and zero unused lanes','B')
add('SUMGROUPV','A:5 D:5 W:2 S:1 GROUP:2 DW:2','Grouped widened sums into V; global SUMV still W','B')
add('VEXTX','A:5 I:5 D:5 W:2 BANK:1 SIGN:1','R dynamic lane index; R/W destination; explicit OOR rule','A')
add('VINSX','A:5 B:5 I:5 D:5 W:2 BANK:1','R dynamic lane index, B scalar R/W, A full base V','A')
add('SPLATVX','A:5 I:5 D:5 W:2','R dynamic lane index; preserve full V destination write','A')
with open('shortlist.csv','w') as f:
    wr=csv.DictWriter(f,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)
from collections import Counter
print('Provisional field budgets (not allocations):',len(rows),Counter(r['bytes'] for r in rows))
