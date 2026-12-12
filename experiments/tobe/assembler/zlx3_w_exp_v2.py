#!/usr/bin/env python3
"""Assemble the provisional ZLX-3 W/C v2 profile."""
import argparse
import json
from pathlib import Path
import sys
if __name__ == '__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import wide_operands
import syntax
import linker
import image
from model import Error
from values import expr
from experiments.tobe.wide.encoding_v2 import FUSED_NAMES, UNARY_FP, BINARY_FP, FORMS, Q15_TYPE, WIDTHS_EXT, encode as encode_form
from experiments.tobe.wide.zerolox_reference import Machine, Fault, ZLX3_V2
from experiments.tobe.wide.zerolox_bench import print_run

FORMAT='zerolox-wide-experiment-object-v2'
TARGET='zlx3-w-exp-v2'
SYNTAX='zerolox-wide-source-v2'
R_TARGET=wide_operands.R_TARGET
is_register=wide_operands.is_register

def scalar_fp_alias(op):
    base, dot, suffix = op.partition('.')
    return base if dot and base in ('fsqrt', 'fdiv') else None

def extended_fp_name(op):
    base, dot, _ = op.partition('.')
    return base if dot and base in FUSED_NAMES + UNARY_FP + BINARY_FP else None


def extended_fp(record):
    name, *modes = record['operation'].split('.')
    rounding = 4
    if modes and modes[-1] in wide_operands.ROUNDING:
        rounding = wide_operands.ROUNDING.index(modes.pop())
    fused = name in FUSED_NAMES
    if modes == ['mix'] and fused:
        mixed = True
    elif modes in (['f32'], ['f64']):
        mixed = False
    else:
        raise Error('expected uniform FP width or fused .mix with typed registers')
    if name == 'fround' and rounding == 4:
        raise Error('fround requires an explicit rounding mode')
    if rounding != 4 and name in BINARY_FP + ('fabs', 'fneg'):
        raise Error('this operation has no rounding choice')
    keys = ('d', 'a', 'b', 'e') if fused else (
        ('d', 'a') if name in UNARY_FP else ('d', 'a', 'b'))
    args = record['args']
    n = len(keys)
    wide_operands.count_args(name, args, n, n + 1)
    values = {}
    formats = {}
    for key, arg in zip(keys, args):
        reg, _, width = arg.lower().partition(':')
        values[key] = wide_operands.register(reg, 'w')
        if mixed and width not in ('f32', 'f64') or not mixed and width:
            raise Error('only mixed forms take individually typed registers')
        formats[key + 'f'] = int((width if mixed else modes[0]) == 'f64')
    c = wide_operands.register(args[n], 'c') if len(args) > n else 0
    fmt = formats['df']
    if fused:
        if name == 'fmadd' and not mixed and not c and rounding == 4:
            return 'fma', dict(values, fmt=fmt)
        return 'ffused', dict(values, **formats, signs=FUSED_NAMES.index(name), c=c, rm=rounding)
    if name in UNARY_FP:
        return 'funary', dict(values, fmt=fmt, action=UNARY_FP.index(name), c=c, rm=rounding)
    return 'fbinary', dict(values, fmt=fmt, action=BINARY_FP.index(name), c=c)


def fp_compare_alias(op):
    return 'fcmp' + op[5:] if op.split('.')[0] == 'fcmpw' else op

def memory_alias(op):
    base, dot, mode = op.partition('.')
    if dot and base in ('ldw','stw','ldsw','ldwx','stwx','fldw','fstw'):
        if base in ('fldw','fstw') or mode in ('f32','f64'):
            if base in ('ldsw','ldwx','stwx') or mode not in ('f32','f64'):
                raise Error('FP memory requires raw .f32 or .f64')
            return ('ldw' if base in ('ldw','fldw') else 'stw') + '.' + mode[1:]
        if mode in ('24','48') or base in ('ldwx','stwx'):
            return 'stwx' if base in ('stw','stwx') else 'ldwx'
        if base == 'ldsw':
            return 'ldsw'
    return None

def memory_form(record, symbols, pc):
    op, _, mode = record['operation'].partition('.')
    name = memory_alias(record['operation'])
    if name not in ('ldsw','ldwx','stwx'):
        return wide_operands.encode(dict(record, operation=name), symbols, pc)
    signed = op == 'ldsw' or mode.endswith('.s')
    mode = mode.removesuffix('.s').removesuffix('.u')
    if mode not in tuple(str(n) for n in WIDTHS_EXT[:6]):
        raise Error('invalid W64 memory width')
    args = record['args']
    wide_operands.count_args(op,args,2)
    address = args[1]
    if not (address.startswith('[') and address.endswith(']')):
        raise Error('expected [R base, byte offset]')
    fields = syntax.split_args(address[1:-1])
    if not 1 <= len(fields) <= 2:
        raise Error('expected [R base, byte offset]')
    disp = expr(fields[1],symbols,pc) if len(fields)==2 else 0
    n = 9 if name == 'ldsw' else 16
    if not -(1 << (n-1)) <= disp < (1 << (n-1)):
        raise Error(f'byte displacement must fit in signed {n} bits')
    width = int(mode)
    codes = (8,16,32,64) if name == 'ldsw' else WIDTHS_EXT[:6]
    if width not in codes:
        raise Error('invalid memory width for form')
    vals = dict(base=wide_operands.register(fields[0],'r'),width=codes.index(width),disp=disp & ((1<<n)-1))
    vals['a' if name == 'stwx' else 'd'] = wide_operands.register(args[0],'w')
    if name == 'ldwx':
        vals['signed'] = int(signed)
    if name == 'stwx' and signed:
        raise Error('store has no signedness mode')
    return encode_form(name, **vals)

def accepts(op):
    op = fp_compare_alias(op)
    return memory_alias(op) is not None or op in FORMS or extended_fp_name(op) is not None or scalar_fp_alias(op) is not None or wide_operands.accepts(op)

def instruction_size(record):
    name=fp_compare_alias(record['operation'])
    if name != record['operation']:
        record = dict(record, operation=name)
    alias = memory_alias(name)
    if alias:
        return FORMS[alias].parcels*2 if alias in FORMS else wide_operands.instruction_size(dict(record,operation=alias))
    if extended_fp_name(name):
        form, _ = extended_fp(record)
        return FORMS[form].parcels * 2
    name=scalar_fp_alias(name) or name
    return FORMS[name].parcels*2 if name in FORMS else wide_operands.instruction_size(record)

def encode(record,symbols,pc):
    name=fp_compare_alias(record['operation'])
    if name != record['operation']:
        record = dict(record, operation=name)
    args=record['args']
    if memory_alias(name):
        return memory_form(record,symbols,pc)
    if extended_fp_name(name):
        form, values = extended_fp(record)
        return encode_form(form, **values)
    base=scalar_fp_alias(name)
    if base:
        modes=name.split('.')[1:]
        rounding=wide_operands.ROUNDING.index(modes.pop()) if modes[-1] in wide_operands.ROUNDING else 0
        if modes not in (['f32'], ['f64']):
            raise Error('expected .f32 or .f64 and optional rounding mode')
        regs=3 if base=='fdiv' else 2
        wide_operands.count_args(name,args,regs,regs+1)
        vals=dict(d=wide_operands.register(args[0],'w'),a=wide_operands.register(args[1],'w'),
                  fmt=int(modes[0]=='f64'),rounding=rounding,
                  c=wide_operands.register(args[regs],'c') if len(args)>regs else 0)
        if base=='fdiv':
            vals['b']=wide_operands.register(args[2],'w')
        return encode_form(base,**vals)
    if name not in FORMS:
        return wide_operands.encode(record,symbols,pc)
    form=FORMS[name]
    if name == "qcmpw" and len(args) == 3:
        args = [*args, str(Q15_TYPE)]
    if (name == "fmulpost" or "sat" in dict(form.fields)) and len(args) == len(form.fields)-1:
        args = [*args, "0"]
    wide_operands.count_args(name,args,len(form.fields))
    vals={}
    for (key,n),raw in zip(form.fields,args):
        if key in ('c','cs') or name.startswith('pbool') and key in ('a','b','e'):
            vals[key]=wide_operands.register(raw,'c')
        elif key == 'base':
            vals[key]=wide_operands.register(raw,'r')
        elif key in ('a','b','d','e','f'):
            vals[key]=wide_operands.register(raw,'w')
        else:
            value=expr(raw,symbols,pc)
            if key=='disp' and name in ('ldsw','ldwx','stwx'):
                if not -(1 << (n-1)) <= value < (1 << (n-1)):
                    raise Error(f'byte displacement must fit in signed {n} bits')
                value &= (1 << n)-1
            elif key=='disp':
                if value%2 or not -65536<=value<=65534:
                    raise Error('expected aligned signed 16-bit parcel displacement')
                value=(value//2)&0xffff
            vals[key]=value
    try:
        return encode_form(name,**vals)
    except ValueError as e:
        raise Error(str(e)) from None

def assemble(source,filename='<input>'):
    return syntax.assemble(source,filename,target=R_TARGET,extension=sys.modules[__name__])

def link(obj):
    return linker.link(obj,extension=sys.modules[__name__])

def build_image(obj):
    return image.build_image(obj,extension=sys.modules[__name__])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',action='version',version=f'{SYNTAX} / {TARGET}')
    parser.add_argument('source',type=Path)
    parser.add_argument('-o','--output',type=Path)
    parser.add_argument('--object',type=Path)
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--trace',action='store_true')
    args=parser.parse_args()
    try:
        obj=assemble(args.source.read_text(),str(args.source))
        code=build_image(obj)
        if args.output:args.output.write_bytes(code)
        if args.object:args.object.write_text(json.dumps(obj,indent=2)+'\n')
        for pc,size,op,line in link(obj)[0]:
            print(f'{pc:06x}  {size} B  {op:<12} line {line}')
        if args.run:print_run(Machine(code,ZLX3_V2,trace=args.trace).run(),len(code))
    except (Error,Fault,OSError,RuntimeError,ValueError) as e:
        parser.exit(1,f'{e}\n')

if __name__=='__main__':main()
