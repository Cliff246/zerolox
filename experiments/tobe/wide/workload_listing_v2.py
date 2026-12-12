"""Render executable workload bytecode in disposable, human-oriented assembly.

The spelling here is for ISA review, not the current assembler grammar.
Every instruction is decoded from the bytes that the workload runs.
Run python -m experiments.tobe.wide.workload_listing_v2 > listing.md
"""
from .workloads_v2 import PROBLEMS, inputs
from .encoding_v2 import FUSED_NAMES, UNARY_FP, BINARY_FP, FORMS, V2_OPS, decode, WIDTHS_EXT, GUARD_OPS
from .encoding import WIDE_OPS, TRANSFERS, FP_FORMS, ROUNDED_MIX
from experiments.cpus.base import sx
import random
import inspect

def w(n):return f'w{n}'
def c(n):return f'c{n}'
def relation(mask):
    return '|'.join(n for i,n in enumerate(('lt','eq','gt','un')) if mask>>i&1) or 'never'
def truth(t,n=2):
    return ({8:'and',14:'or',6:'xor',1:'nor',7:'nand',9:'xnor'} if n==2 else {128:'and3',254:'or3',0xe8:'majority',0x16:'one-of-three'}).get(t,f'lut{n}[0x{t:02x}]')
def sel(x):
    group=x>>4; mask=x&15
    return ('pred','rel','int','fp')[group]+f'.mask(0x{mask:x})'
def desc(x):return ('s' if x&8 else 'u')+str(WIDTHS_EXT[x&7])
def chunk(x):
    return f'{(8,16,32,64)[x&7]}'+('hi' if x&8 else 'lo')
def flag(cn):return f' -> c{cn}' if cn else ''
def target(pc,disp):return f'L{pc+disp:04x}'
def iwidth(v,compact=False):
    return ('s' if v.get('signed') else 'u')+str(((8,16,32,64) if compact else WIDTHS_EXT)[v['width']])

def render_new(op,v,pc):
    if op in ('ffused', 'funary', 'fbinary'):
        if op == 'ffused':
            name = FUSED_NAMES[v['signs']]
            args = [f'w{v[k]}:f{32 << v[k+"f"]}' for k in ('d','a','b','e')]
            width = '.mix'
        else:
            names = UNARY_FP if op == 'funary' else BINARY_FP
            name = names[v['action']]
            width = f'.f{32 << v["fmt"]}'
            args = [w(v[k]) for k in ('d','a','b') if k in v]
        rm = v.get('rm', 4)
        suffix = '' if rm == 4 else '.' + ('rne','rtz','rdn','rup')[rm]
        return name + width + suffix + ' ' + ', '.join(args) + flag(v['c'])
    if op in ('ldsw','ldwx','stwx'):
        width = ((8,16,32,64) if op == 'ldsw' else WIDTHS_EXT)[v['width']]
        mode = '.s' if op == 'ldwx' and v['signed'] else ''
        offset = sx(v['disp'],9 if op == 'ldsw' else 16)
        reg = w(v['a' if op == 'stwx' else 'd'])
        return f'{op}.{width}{mode} {reg}, [r{v["base"]}, {offset}]'
    if op in FORMS and (FORMS[op].opcode >= 0x180 or 0x15a <= FORMS[op].opcode <= 0x15f):
        return op+' '+', '.join(w(x) if k in ('a','b','d','e','f') else
                                c(x) if k in ('c','cs') else str(x) for k,x in v.items())
    A=lambda key:w(v[key])
    if op in ('addwu','subwu','negwu','abswu','cmpwu'):
        name=op[:-2]  # addwu -> add
        suffix=iwidth(v,True)
        if op=='cmpwu':return f'cmp.{suffix} {A("a")}, {A("b")}{flag(v["c"])}'
        args=[A('d'),A('a')]
        if op not in ('negwu','abswu'):args.append(A('b'))
        return f'{name}.{suffix} '+', '.join(args)+flag(v['c'])
    if op.startswith('pcmp') or op.startswith('pchain'):
        args=[A(x) for x in ('a','b','e','f') if x in v]
        if 'ad' in v:
            args[:2]=[args[0]+':'+desc(v['ad']),args[1]+':'+desc(v['bd'])]
            suffix=''
        elif 'fmt' in v:suffix=f'.f{32 if not v["fmt"] else 64}'
        elif 'af' in v:
            suffix=''
            args=[arg+f':f{32 if not v[key] else 64}' for arg,key in zip(args,('af','bf','ef'))]
        else:suffix='.'+iwidth(v,op=='pcmpw')
        if 'cs' in v:args.append(c(v['cs'])+'.'+sel(v['sel']))
        if 'rel' in v:args.append(relation(v['rel']))
        else:args.extend((relation(v['r1']),relation(v['r2'])))
        if 'truth' in v:args.append(truth(v['truth']))
        if 'adjacent' in v:args.append('adjacent' if v['adjacent'] else 'shared-left')
        return f'{op}{suffix} '+', '.join(args)+f' -> c{v["c"]}'
    if op.startswith('pbool'):
        args=[c(v[k])+('.'+sel(v[k+'i']) if op=='pbool2m' else f'.b{v[k+"i"]}')
              for k in ('a','b','e') if k in v]
        return f'{op} '+', '.join(args+[truth(v['truth'],3 if op=='pbool3' else 2)])+f' -> c{v["c"]}'
    if op in ('selp','selpat','selm'):
        test=(f'p{v["bit"]}' if 'bit' in v else sel(v['sel']) if 'sel' in v else
              f'pred.match(care=0x{v["care"]:x}, expected=0x{v["expected"]:x})')
        return f'{op} {A("d")}, {A("a")}, {A("b")}, '+('!' if v['invert'] else '')+f'c{v["c"]}.{test}'
    if op in ('bcmg','bcpat'):
        test=sel(v['sel']) if 'sel' in v else f'pred.match(0x{v["care"]:x},0x{v["expected"]:x})'
        return f'{op} '+('!' if v['invert'] else '')+f'c{v["c"]}.{test}, {target(pc,2*sx(v["disp"],16))}'
    if op=='bitguardw':
        return f'{GUARD_OPS[v["op"]]}.{iwidth(v)} {A("d")}, {A("a")}, {A("b")} @skip(c{v["cs"]}.{sel(v["sel"])})'+flag(v['c'])
    args=[A(k) for k in ('d','a','b','e') if k in v]
    for key in ('start','length'):
        if key in v:args.append(str(v[key]))
    if 'signed' in v:args.append('sign-extend' if v['signed'] else 'zero-extend')
    if 'direction' in v:args.append('right' if v['direction'] else 'left')
    if 'truth' in v:args.append(f'0x{v["truth"]:02x}')
    if 'test' in v:args.append(('any','all','none')[v['test']])
    return f'{op}.{WIDTHS_EXT[v["width"]]} '+', '.join(args)+flag(v['c'])

def old(op,opcode,parcels,pc):
    a=(parcels[0]>>1)&31
    second=parcels[1];b=(second>>1)&31;d=(second>>6)&31
    mode=((second>>11)<<1)|(second&1)
    if op in ('fadd','fsub','fmul'):
        form='rounded' if opcode==ROUNDED_MIX[op] else FP_FORMS[opcode-0x120][1]
        if form=='mixed':
            formats=(mode&3,(mode>>2)&3,(mode>>4)&3);cnd=0;rounding=None
        elif form=='rounded':
            formats=(mode&1,(mode>>1)&1,(mode>>2)&1);cnd=0;rounding=(mode>>3)&3
        else:formats=(form,)*3;cnd=mode&7;rounding=(mode>>3)&3
        fa,fb,fd=(32,64)[formats[0]],(32,64)[formats[1]],(32,64)[formats[2]]
        suffix = ".mix" if rounding is None else "." + "rne rtz rdn rup".split()[rounding]
        return f'{op}{suffix} w{d}:f{fd}, w{a}:f{fa}, w{b}:f{fb}'+flag(cnd)
    if op in ('addw','subw','absw','adcw','sbbw','negw','cmpw'):
        mode=parcels[2]|((second&1)<<16)
        aw,bw,dw=map(chunk,(mode&15,(mode>>4)&15,(mode>>8)&15))
        args=[f'w{d}:{dw}',f'w{a}:{aw}']
        if op not in ('negw','absw'):args.append(f'w{b}:{bw}')
        if op=='cmpw':args=args[1:]
        if op in ('adcw','sbbw'):args.append(f'c{mode>>14}.carry')
        suffix=('.s' if mode&0x1000 else '.u')+('.sat' if mode&0x2000 else '')
        return op+suffix+' '+', '.join(args)+flag((second>>11)&7)
    if op=='bc':
        bit=second>>12;name=f'p{bit}' if bit<4 else f'b{bit}'
        return f'bc '+('!' if second&0x800 else '')+f'c{a}.{name}, {target(pc,2*sx(second,11))}'
    if op in ('fcvt','ftoi','itof'):
        af=(32,64)[mode&1];option=(mode>>1)&1;rm='rne rtz rdn rup'.split()[(mode>>2)&3]
        if op=='fcvt':return f'fcvt.{rm} w{d}:f{(32,64)[option]}, w{a}:f{af}'
        if op=='ftoi':return f'ftoi.{rm} r{d}:{"s" if option else "u"}32, w{a}:f{af}'
        return f'itof.{rm} w{d}:f{af}, r{a}:{"s" if option else "u"}32'
    if op=='fcmp':
        return f'fcmp w{a}:f{(32,64)[second&3]}, w{(second>>4)&31}:f{(32,64)[(second>>2)&3]}, {relation(second>>12)}'+flag((second>>9)&7)
    raise ValueError(f'listing missing {op}')

def instruction(code,pc):
    parcels=tuple(int.from_bytes(code[i:i+2],'little') for i in range(0,len(code),2))
    first=parcels[0]
    if first&1:
        op=TRANSFERS[first>>11]
        assert op=='movew'
        return f'movew w{(first>>6)&31}, w{(first>>1)&31}'
    opcode=first>>6
    if opcode in V2_OPS:
        op,length=V2_OPS[opcode];assert len(parcels)==length
        return render_new(op,decode(op,parcels),pc)
    op,length=WIDE_OPS[opcode];assert len(parcels)==length
    return old(op,opcode,parcels,pc)

def format_output(plan):
    out=[]
    for bank,index,mask in plan.result:
        if bank=='c':out.append(f'c{index}.p0')
        elif bank=='flag':out.append(f'c{index}&0x{mask:x} != 0')
        else:out.append(f'{bank}{index}')
    return ', '.join(out)

def listing(plan):
    if hasattr(plan, "source"):
        return plan.source.rstrip()
    pc=0;body=[];targets=set()
    import re
    for code in plan.parts:
        asm=instruction(code,pc)
        targets.update(re.findall(r'\bL[0-9a-f]{4}\b',asm))
        raw=' '.join(f'{int.from_bytes(code[i:i+2],"little"):04x}' for i in range(0,len(code),2))
        body.append((pc,asm,raw));pc+=len(code)
    lines=[f'; literals: '+(', '.join(f'w{r}=0x{x:016x}' for r,x in sorted(plan.constants.items())) or 'none')]
    for offset,asm,raw in body:
        if f'L{offset:04x}' in targets:lines.append(f'L{offset:04x}:')
        lines.append(f'    {asm:<65} ; {offset:04x}: {raw}')
    if f'L{pc:04x}' in targets:lines.append(f'L{pc:04x}:')
    lines.append(f'; result: {format_output(plan)}')
    return '\n'.join(lines)

def main():
    print('''# ZLX-3 W/C v2: assembly workload review

The primary programs and their matched decompositions use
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
''')
    for i,p in enumerate(PROBLEMS,1):
        plan=p.build();base=p.baseline() if p.baseline else None
        try:
            params=list(inspect.signature(p.oracle).parameters.values())
            names=[param.name for param in params] if len(params)==p.n and all(param.kind==param.POSITIONAL_OR_KEYWORD for param in params) else []
        except (ValueError,TypeError):
            names=[]
        incoming=', '.join(f'w{x} ({names[x]})' if names else f'w{x}' for x in range(p.n))
        print(f'## {i}. {p.name}\n\n{p.category}; {len(plan.parts)} instruction'+('' if len(plan.parts)==1 else 's')+f', {plan.bytes} bytes. Inputs: {incoming}.\n')
        print(' ```asm'.lstrip()+'\n'+listing(plan)+'\n```\n')
        if base:
            print(f'Unfused — {len(base.parts)} instructions, {base.bytes} bytes:\n\n```asm\n'+listing(base)+'\n```\n')
        if p.opportunity:print(f'Candidate: {p.opportunity}.\n')
        print('| Raw W inputs (hex) | Oracle outputs (hex) |\n|---|---|')
        cases=list(inputs(p,random.Random(1000+i),128))
        # Aim to show both predicate outcomes, not three identical results.
        is_pred=all(bank in ('c','flag') for bank,_,_ in plan.result)
        if is_pred:
            first=cases[0]
            other=next((x for x in cases[1:] if p.oracle(*x[1])!=p.oracle(*first[1])),None)
            chosen=[first]
            if other:chosen.append(other)
            chosen.append(cases[-1] if cases[-1] not in chosen else cases[5])
            if len(chosen)<3:chosen.append(cases[5])
        else:
            chosen=(cases[0],cases[5],cases[-1])
        for raw,values in chosen:
            result,n=plan.execute(raw);expected=p.oracle(*values)
            expected=tuple(int(v) for v in (expected if isinstance(expected,tuple) else (expected,)))
            assert result==expected,p.name
            if base:assert base.execute(raw)[0]==expected,p.name
            print('| '+', '.join(f'`{x:016x}`' for x in raw)+' | '+', '.join(f'`{x:x}`' for x in expected)+' |')
        print()
if __name__=='__main__':main()
