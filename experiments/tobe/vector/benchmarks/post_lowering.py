"""Conservative local fusion rules for the existing VTest SSA.
No format changes. Only absorb single-use candidate producers; no
speculation or duplication of arithmetic. Keep alternative inputs explicit.
"""
import collections,copy
import formats as fmt
import vtest as vt
RELS={'lt':1,'eq':2,'le':3,'gt':4,'ne':5,'ge':6,'unord':8}
BASE={'add':'ADDV','sub':'SUBV','mul':'MULV','neg':'NEGV','abs':'ABSV','fma':'FMAV'}
def flip(rel):return ((rel&1)<<2)|(rel&2)|((rel&4)>>2)|(rel&8)
def optimize_post(k,allow_post=True):
    k=copy.deepcopy(k);by={i.name:i for i in k.code}
    def literal(n):
        i=by.get(n)
        if not i or i.op!='splat':return None
        c=by.get(i.args[0])
        if not c or c.op!='const':return None
        return float(c.args[0]) if c.t.fp else vt.num(vt.norm(int(c.args[0],0),c.t),c.t)
    def tally():
        u=collections.Counter(x for i in k.code if i.name not in dead for x in i.args);u.update(k.outs);return u
    def producer(n,t,u,uses_required):
        i=by.get(n)
        if i and i.name not in dead and i.op in BASE and u[n]==uses_required and all(k.types[x]==t for x in i.args):
            base=BASE[i.op]
            if t.fp and base!='FMAV':base='F'+base
            if base+'.POST' in fmt.BY_NAME:return base,i.args,i.name
        return ('FMOVV' if t.fp else 'MOVV'),[n],None
    def add_post(i,base,args,used,mode,sel,act,repl=None,bound=None):
        name=base+'.'+mode
        assert name in fmt.BY_NAME,name
        # Literal strings have prefix @ to avoid confusing SSA names.
        i.op='post.fused';i.args=list(args)+([repl] if repl else [])+([bound] if bound else [])+['@'+name,'@'+str(sel),'@'+str(act)]
        if used:dead.add(used)
    dead=set()
    for i in k.code:
        if i.name in dead:continue
        u=tally();a=i.args;t=i.t
        if i.op=='abs' and not t.fp and t.sint:
            base,args,used=producer(a[0],t,u,1)
            # ABSV itself is already a compact 4B op; fuse only a producer.
            if used and allow_post:
                add_post(i,base,args,used,'POST',0x11,1)
        elif i.op=='select' and len(a)==3:
            cond=by.get(a[0])
            if not cond or cond.name in dead or not cond.op.startswith('cmp.') or u[a[0]]!=1:continue
            lt,rt=cond.args;rawrel=RELS.get(cond.op[4:])
            if rawrel is None:continue
            # Raw relation mask of the DSL: unordered counts as NE.
            if k.types[lt].fp and cond.op=='cmp.ne':rawrel|=8
            yes,no=a[1:];ones=(1<<t.w)-1
            # Boolean threshold as all-ones/zero mask fill; no two splats.
            if not t.fp and {literal(yes),literal(no)}=={0,ones if not t.sint else -1}:
                inv=int(literal(yes)==0);i.op='maskfill.fused';i.args=[a[0],str(inv)];continue
            # The producer's fresh borrow is not its wrapped sign. Only
            # recognize the equivalent original unsigned A<B test.
            sub=by.get(no)
            if not t.fp and not t.sint and sub and sub.op=='sub' and u[no]==1 and sub.args==[lt,rt] and rawrel==1 and all(k.types[x]==t for x in sub.args):
                if literal(yes)==0:
                    i.op='sat.sub';i.args=list(sub.args);dead.add(sub.name)
                elif allow_post:
                    add_post(i,'SUBV',sub.args,sub.name,'POST',0x24,0,yes)
                else:continue
                dead.add(cond.name);continue
            # False path must preserve the candidate for arbitrary correction.
            if no in (lt,rt):cand,repl,relation=no,yes,rawrel
            elif yes in (lt,rt):cand,repl,relation=yes,no,rawrel^(15 if t.fp else 7)
            else:continue
            bound=rt if cand==lt else lt
            if cand==rt:relation=flip(relation)
            base,args,used=producer(cand,t,u,2)
            is_zero=literal(repl)==0
            # Float +0 literal only; -0 would have different observable bits.
            if t.fp and is_zero:
                import math
                is_zero=math.copysign(1.,literal(repl))>0
            bound_zero=literal(bound)==0
            # With no producer, prefer a compact integer MINV/MAXV to MOV.POSTCMP
            # when the correction is exactly the bound (zero included).
            if (not used or not allow_post) and not t.fp and repl==bound and relation in (1,3,4,6):
                i.op='max' if relation in (1,3) else 'min';i.args=[cand,bound];dead.add(cond.name);continue
            if not allow_post:continue
            if bound_zero and (not t.fp or relation<8):
                add_post(i,base,args,used,'POST',0x10|relation,3 if is_zero else 0,None if is_zero else repl)
            else:
                add_post(i,base,args,used,'POSTCMP',relation,3 if is_zero else 0,None if is_zero else repl,bound)
            dead.add(cond.name)
    # Remove only now-unused literal splats and dead producers/comparisons.
    # Dead scalar constants are harmless; no encoded setup for them.
    while True:
        u=tally();old=len(dead)
        for i in k.code:
            if i.op=='splat' and u[i.name]==0:dead.add(i.name)
        if len(dead)==old:break
    k.code=[i for i in k.code if i.name not in dead]
    return k
