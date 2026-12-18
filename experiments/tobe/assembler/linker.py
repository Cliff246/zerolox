"""Experimental instruction selection and iterative layout."""
import re
import extra
from model import Error, CURRENT_ISA, V6_ISA, V5_ISA, V4_ISA, V3_ISA, LEGACY_ISA, legacy_encoding, mnemonic
from opcodes import LEGACY_REG_SELECTOR
from dialect import lower
from syntax import split_args
from values import expr, reg, data_size

def select(rec,symbols,pc,target=CURRENT_ISA):
    op,args=mnemonic(rec),rec['args']
    name = op.removeprefix('n.')
    if legacy_encoding(target) and name in extra.REG_ALU and name not in LEGACY_REG_SELECTOR:
        raise Error(f'{op} is unavailable for the legacy target')
    if 'move' in rec:
        if legacy_encoding(target): raise Error('legacy target has no ultra move')
        if name not in extra.REG_ALU:
            raise Error('this opcode does not permit an ultra move')
        if len(args) != 3: raise Error(f'{op} requires three registers')
        dest, _, _ = map(reg, args)
        direction, move_reg = rec['move']
        if direction not in ('mva', 'amv'): raise Error('invalid ultra direction')
        register = reg(move_reg)
        move_dest = 1 if direction == 'mva' else register
        if dest and dest == move_dest: raise Error('overlapping ultra destinations')
        return 'n.' + name, 4
    if name in extra.REG_ALU and name not in ('add', 'sub'):
        if len(args) != 3: raise Error(f'{op} requires destination, left and right registers')
        list(map(reg, args))
        return 'n.' + name, 4
    source_op = op
    op,args = lower(op,args,symbols,pc,target)
    if op in extra.names(target):
        form, fields=extra.parse(op,args,symbols,pc,target)
        if source_op.startswith(('ld+a', 'st+a', 'm.ld+a', 'm.st+a')):
            op = op.replace('ldplus', 'ld+a').replace('stplus', 'st+a')
        return op,extra.size(form,fields)
    if op in ('sub','m.sub','n.sub'):
        if op=='m.sub':
            if len(args)!=2: raise Error('m.sub requires two registers')
            list(map(reg,args)); return op,2
        if len(args)!=3: raise Error(f'{op} requires three registers')
        d,a,b=map(reg,args)
        if op=='sub' and d==1: return 'm.sub',2
        return 'n.'+op.removeprefix('n.'),4
    if op=='m.geta':
        if len(args)!=1: raise Error('m.geta requires one immediate')
        value=expr(args[0],symbols,pc)
        if not -512<=value<=511: raise Error('m.geta immediate outside -512..511')
        return op,2
    if op=='m.get8':
        if len(args)!=2 or reg(args[0]) not in range(8,12): raise Error('m.get8 requires t0..t3 and an immediate')
        value=expr(args[1],symbols,pc)
        if not 0<=value<=255: raise Error('m.get8 immediate outside 0..255')
        return op,2
    if op in ('mv', 'm.mv'):
        if len(args)!=2: raise Error(f'{op} requires two registers')
        list(map(reg,args)); return 'm.mv',2
    if op in ('add','m.add','m.adda','n.add'):
        if op in ('m.add','m.adda'):
            if len(args)!=2: raise Error(f'{op} requires two registers')
            list(map(reg,args)); return op,2
        if len(args)!=3: raise Error(f'{op} requires three registers')
        d,a,b=map(reg,args)
        if op=='n.add': return op,4
        if d==1: return 'm.add',2
        if a==1: return 'm.adda',2
        return 'n.add',4
    if op in ('b','m.b','beqz','bnez','m.baeqz','m.baneqz'):
        if len(args)!=1: raise Error(f'{op} requires one offset')
        off=expr(args[0],symbols,pc)
        if off%2: raise Error(f'branch offset {off} is not parcel aligned')
        if not -1024<=off<=1022: raise Error(f'm.b offset {off} outside -1024..1022 bytes')
        chosen={'b':'m.b','beqz':'m.baeqz','bnez':'m.baneqz'}.get(op,op)
        return chosen,2
    match=re.fullmatch(r'(m\.(?:lda|ald|sta|ast)|n\.(?:ld|st)|ld|st)\.(8|16|32)',op)
    if not match: raise Error('unsupported instruction')
    form,width=match.groups(); size={'8':1,'16':2,'32':4}[width]
    if len(args)!=(1 if form in ('m.lda','m.sta') else 2): raise Error(f'{op} has wrong number of arguments')
    value_reg=1 if form in ('m.lda','m.sta') else reg(args[0]); mem=args[-1]
    if not (mem.startswith('[') and mem.endswith(']')): raise Error('expected [base, offset] memory operand')
    fields=split_args(mem[1:-1]);
    if len(fields) not in (1,2): raise Error('memory operand needs a base and optional offset')
    base=reg(fields[0]); offset=expr(fields[1],symbols,pc) if len(fields)==2 else 0
    fits_minor=offset>=0 and offset%size==0 and offset//size<=7
    if form.startswith('m.'):
        if not fits_minor: raise Error(f'{form} displacement {offset} bytes must be a multiple of {size} in 0..{7*size}')
        if form in ('m.ald','m.ast') and base != 1: raise Error(f'{form} requires ac as base')
        return op,2
    if form in ('ld','st') and fits_minor:
        if value_reg==1: return f"m.{'lda' if form=='ld' else 'sta'}.{width}",2
        if base==1: return f"m.{'ald' if form=='ld' else 'ast'}.{width}",2
    if not -256<=offset<=255: raise Error(f'non-minor displacement {offset} outside -256..255 bytes')
    return f"n.{'ld' if form in ('ld','n.ld') else 'st'}.{width}",4

def r_target(obj, extension):
    if extension:
        if (obj.get('format'), obj.get('target'), obj.get('syntax')) != (
                extension.FORMAT, extension.TARGET, extension.SYNTAX):
            raise Error(f'expected a {extension.TARGET} object')
        return extension.R_TARGET
    if obj.get('format') != 'zerolox-experiment-2':
        raise Error('unsupported experimental object format')
    if obj.get('target') not in (CURRENT_ISA, V6_ISA, V5_ISA, V4_ISA, V3_ISA, LEGACY_ISA, 'zerolox1'):
        raise Error(f"unsupported ISA target {obj.get('target')!r}")
    return obj['target']


def link(obj, *, extension=None):
    target = r_target(obj, extension)
    records = obj['records']
    sizes = []
    for record in records:
        if record['kind'] != 'instruction':
            sizes.append(0)
        elif record.get('bank') == 'wide':
            if extension is None: raise Error('wide instructions require an explicit W target')
            sizes.append(extension.instruction_size(record))
        elif (target in (CURRENT_ISA, V6_ISA, V5_ISA, V4_ISA) and record['operation'] in extra.COMPACT_IMMEDIATE
              and len(record['args']) == 2):
            sizes.append(2)
        elif mnemonic(record) in ('calli', 'm.calli', 'bcall10', 'm.bcall10', 'blink10', 'm.blink10', 'get5', 'm.get5'):
            sizes.append(2)
        elif mnemonic(record) in ('n.get32', 'get32', 'get'):
            sizes.append(6)
        else:
            sizes.append(4)
    seen = set()
    for iteration in range(100):
        key=tuple(sizes)
        if key in seen: raise Error('layout did not converge (repeated instruction sizes)')
        seen.add(key); symbols={}; pc=0; positions=[]
        for r in records:
            if r['kind']=='constant': symbols[r['name']]={'kind':'constant','value':r['value']}
        for i,r in enumerate(records):
            positions.append(pc); kind=r['kind']
            try:
                if kind=='label': symbols[r['name']]={'kind':'label','value':pc}
                elif kind=='instruction': pc+=sizes[i]
                elif kind=='data': pc+=data_size(r['args'],r['width'],symbols,pc,validate=False)
                elif kind=='reserve':
                    n=expr(r['value'],symbols,pc)
                    if n<0: raise Error('!rb byte count cannot be negative')
                    pc+=n
                elif kind=='align':
                    n=expr(r['value'],symbols,pc)
                    if n<=0: raise Error('alignment must be positive')
                    pc+=(-pc)%n
                elif kind=='jumpto':
                    destination=expr(r['value'],symbols,pc)
                    if destination<pc: raise Error('@jumpto cannot move backwards in this prototype')
                    pc=destination
            except Error as e: raise Error(f"{r['file']}:{r['line']}: {e}") from None
        new=sizes.copy(); listing=[]; errors=[]
        for i,r in enumerate(records):
            if r['kind']=='data':
                try: data_size(r['args'],r['width'],symbols,positions[i])
                except Error as e: errors.append(f"{r['file']}:{r['line']}: {e}")
            if r['kind']!='instruction': continue
            try:
                if positions[i]%2: raise Error(f'instruction at odd byte index {positions[i]}')
                if r.get('bank') == 'wide':
                    chosen = r['operation']
                    new[i] = len(extension.encode(r, symbols, positions[i]))
                else:
                    chosen,new[i]=select(r,symbols,positions[i],target)
                listing.append((positions[i],new[i],chosen,r['line']))
            except Error as e: errors.append(f"{r['file']}:{r['line']}: {e}")
        if new==sizes:
            if errors: raise Error('\n'.join(errors))
            constant_errors=[]
            for r in records:
                if r['kind']=='constant':
                    try: expr('$'+r['name'],symbols,0)
                    except Error as e: constant_errors.append(f"{r['file']}:{r['line']}: {e}")
            if constant_errors: raise Error('\n'.join(constant_errors))
            return listing,symbols
        sizes=new
    raise Error('layout exceeded iteration limit')


