"""Provisional V immediate/shift value semantics, using encoded V packets.
No RTL, memory, flags or exception/interrupt behavior.
"""
import formats as fmt

WIDTHS=(8,16,32)
def sx(x,w):
    return x-(1<<w) if x>>(w-1)&1 else x

def execute(packet,a,b=None):
    form,v=fmt.decode(packet)
    op=form.name
    if op not in NEW:raise ValueError("unsupported operation")
    if v.get('W',0)>=len(WIDTHS):raise ValueError("width not enabled in V128")
    w=8 if op.startswith('CMP8') else WIDTHS[v['W']]
    mask=(1<<w)-1
    n=128//w
    lane=lambda x,i:(x>>(i*w))&mask
    s=v.get('S',0)
    if op.startswith('CMP'):
        imm=v['IMM']
        iw=8 if op.startswith('CMP8') else 16
        if s:imm=sx(imm,iw)
        lo,hi=(-(1<<(w-1)),(1<<(w-1))-1) if s else (0,mask)
        if not lo<=imm<=hi:raise ValueError("immediate does not fit lane")
        out=0
        for i in range(n):
            x=lane(a,i)
            if s:x=sx(x,w)
            r=1 if x<imm else 2 if x==imm else 4
            out|=(r if op.endswith('.W') else int(bool(r&v['REL'])))<<(i*(4 if op.endswith('.W') else 1))
        return out
    if op=='FSHIV':
        if b is None:raise ValueError("missing B")
        count=v['COUNT']%w
        result=0
        for i in range(n):
            x,y=lane(a,i),lane(b,i)
            z=x if count==0 else ((x>>count)|(y<<(w-count))) if v['DIR'] else ((x<<count)|(y>>(w-count)))
            result|=(z&mask)<<(i*w)
        return result
    if op=='SATSHLV':
        if v['CM']==3 or b is None:raise ValueError("illegal or missing count")
        b=b&((1<<(128 if v['CM']==0 else 32 if v['CM']==1 else 64))-1)
    lo,hi=(-(1<<(w-1)),(1<<(w-1))-1) if s else (0,mask)
    result=0
    for i in range(n):
        x=lane(a,i)
        if s:x=sx(x,w)
        count=v['COUNT'] if op=='SATSHLIV' else lane(b,i) if v['CM']==0 else b
        # Count >= width saturates any nonzero value; cap intermediate size.
        z=x<<min(count,w)
        result|=(max(lo,min(hi,z))&mask)<<(i*w)
    return result

NEW={'CMP8IV.R','CMP8IV.W','CMPIV.R','CMPIV.W','FSHIV','SATSHLV','SATSHLIV'}
