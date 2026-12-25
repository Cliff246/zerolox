"""Extract encoded x86 instruction forms from iced-x86 1.22.0 metadata.
Record forms using an AVX512* CPUID feature; EVEX crypto/GFNI companions noted.
"""
import csv
from collections import Counter
import iced_x86 as ix
rev=lambda e:{getattr(e,k):k for k in dir(e) if k.isupper() and isinstance(getattr(e,k),int)}
features=rev(ix.CpuidFeature);codes=rev(ix.Code);mnemonics=rev(ix.Mnemonic);enc=rev(ix.EncodingKind)
records=[]
for code,name in sorted(codes.items()):
    o=ix.OpCodeInfo(code)
    if not o.is_instruction:continue
    fs=[features[x] for x in ix.Instruction.create(code).cpuid_features()]
    avx=any(f.startswith('AVX512') for f in fs)
    companion=o.encoding==ix.EncodingKind.EVEX and any(f in ('GFNI','VAES','VPCLMULQDQ') for f in fs)
    if not (avx or companion):continue
    records.append(dict(code=name,mnemonic=mnemonics[o.mnemonic],features=' '.join(fs),encoding=enc[o.encoding],instruction=o.instruction_string,scope='AVX512' if avx else 'EVEX-companion'))
with open('avx-forms.csv','w') as f:
    wr=csv.DictWriter(f,fieldnames=records[0]);wr.writeheader();wr.writerows(records)
print('Forms',len(records),'unique mnemonics',len(set(r['mnemonic'] for r in records)))
print(Counter(r['scope'] for r in records));print(Counter(r['encoding'] for r in records))
ns=sorted(set(r['mnemonic'] for r in records))
for i in range(0,len(ns),25):print(' '.join(ns[i:i+25]))
