"""Master provisional *major-slot* review list (not every R minor variant)."""
import csv,json
from pathlib import Path
import formats as f
P=Path(__file__).resolve().parent
wmap={int(r['family_map'],16):r['form'] for r in csv.DictReader((P/'inherited-w-map.csv').open())}
new={x.name for x in f.F[f.AUDIT_START:]}
immediate={x.name for x in f.F[f.BASE_FORMS:f.AUDIT_START]}
rows=[]
for op in range(1024):
    if op in f.R:
        bank='R';name='';tier='inherited';fields='';stage='R semantic/name/variant review pending';test='inherited header occupancy'
    elif op in f.W:
        bank='W';name=wmap.get(op,'');tier='inherited';fields='';stage='W semantic/format review pending';test='inherited remapped occupancy and width'
    elif op in f.BY_OP:
        x=f.BY_OP[op];bank='V';name=x.name;tier=x.tier;fields=' '.join(k+':'+str(w) for k,w in x.fields);stage='provisional - semantic/assembler/RTL review pending'
        test='encoded packet field/framing'
        if name in new:test+='; value/legality subset'
        if name in immediate:test+='; immediate value/legality subset'
    else:
        bank='unassigned';name='';tier='V family hole' if 0x280<=op<f.END else 'inherited hole/reserved'
        fields='';stage='allocation review pending';test=''
    rows.append(dict(major=f'0x{op:03x}',bytes=2*f.LENGTH[op>>5],bank=bank,operation=name,tier=tier,fields=fields,review=stage,validation=test))
with (P/'opcode-review.csv').open('w') as out:
    w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
assert len(rows)==1024
assert sum(r['bank']!='unassigned' for r in rows)==len(f.R|f.W)+len(f.F)
print('Major-slot review rows:',len(rows))
