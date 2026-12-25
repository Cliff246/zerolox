"""Value-only V POST/POSTCMP subset, based on existing W C groups.
No changes to format allocation. Conditions local to each lane; all outputs
constructed before returning. No interrupt, exception, U, or RTL model.
"""
import math
from formats import decode,BY_NAME
from audit_ops import mask,sx,lanes,packed,numeric,finite,rawfp,fmaf
INT={'ADDV','SUBV','MULV','NEGV','ABSV','MOVV'}
FP={'FADDV','FSUBV','FMULV','FNEGV','FABSV','FMAV','FMOVV'}
NEW={name+'.'+suffix for name in INT|FP for suffix in ('POST','POSTCMP')}
def group_hit(flags,selector):
    return bool((flags>>(4*(selector>>4)))&(selector&15))
def rel(x,y):return 1 if x<y else 4 if x>y else 2
def calc(op,x,y,z=0):
    if op in ('ADDV','FADDV'):return x+y
    if op in ('SUBV','FSUBV'):return x-y
    if op in ('MULV','FMULV'):return x*y
    if op in ('NEGV','FNEGV'):return -x
    if op in ('ABSV','FABSV'):return abs(x)
    if op in ('MOVV','FMOVV'):return x
    if op=='FMAV':return fmaf(x,y,z)
    raise ValueError(op)
def execute(packet,a,b=0,e=0,replace=0,bound=0):
    form,v=decode(packet);op,mode=form.name.split('.')
    if form.name not in NEW:raise ValueError('POST form not modeled')
    act=v['ACT']
    if act in (1,3) and v['F']:raise ValueError('unused F must be zero')
    fp=op in FP
    if fp:
        if v['FMT']!=2 or v.get('RM',0):raise ValueError('FP32 nearest-even only')
        if mode=='POST' and v['SEL']>>4!=1:raise ValueError('only FP relation-to-zero group modeled')
        w=32
    else:
        if v['W']>2:raise ValueError('V128 lane width')
        w=(8,16,32)[v['W']]
        if op=='MOVV' and v['SAT']:raise ValueError('SAT on raw move reserved in this subset')
        if mode=='POST' and v['SEL']>>4 not in (1,2):raise ValueError('only integer G1/G2 modeled')
    vals=[lanes(x,w) for x in (a,b,e,replace,bound)]
    out=[]
    for x,y,z,r,limit in zip(*vals):
        if fp:
            xx=finite(x);yy=finite(y) if 'B' in v else 0.;zz=finite(z) if 'E' in v else 0.
            signs=v.get('SIGNS',0)
            if signs&2:xx=-xx
            if signs&1:zz=-zz
            raw=rawfp(calc(op,xx,yy,zz));value=finite(raw)
            flags=rel(value,0.)<<4
            hit=group_hit(flags,v['SEL']) if mode=='POST' else bool(rel(value,finite(limit))&v['REL'])
            if hit:raw=r if act in (0,2) else raw^0x80000000 if act==1 else 0
        else:
            m=mask(w);s=v['S'];xx=numeric(x,w,s);yy=numeric(y,w,s)
            exact=calc(op,xx,yy);lo,hi=(-(1<<(w-1)),(1<<(w-1))-1) if s else (0,m)
            raw=(min(hi,max(lo,exact)) if v['SAT'] else exact)&m
            value=numeric(raw,w,s)
            unsigned=calc(op,x,y);signed=calc(op,sx(x,w),sx(y,w))
            # Match W's typed_result convention: CARRY includes borrow, and
            # ZERO/NEGATIVE/rel describe the actual candidate after wrap/SAT.
            flags=(rel(value,0)<<4)|(int(value==0)<<8)|(int(value<0)<<9)
            if op!='MOVV':
                flags|=(int(not 0<=unsigned<=m)<<10)|(int(not -(1<<(w-1))<=signed<(1<<(w-1)) )<<11)
            hit=group_hit(flags,v['SEL']) if mode=='POST' else bool(rel(value,numeric(limit,w,s))&v['REL'])
            if hit:raw=r if act in (0,2) else (-raw)&m if act==1 else 0
        out.append(raw)
    return packed(out,w)
