#!/usr/bin/env python3
"""Assemble the provisional ZLX-3 W/C v2 profile."""
import argparse
import json
from pathlib import Path
import sys
if __name__ == '__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import zlx3_w_exp_v1 as v1
import syntax
import linker
import image
from model import Error
from values import expr
from experiments.tobe.wide.encoding_v2 import FORMS, encode as encode_form
from experiments.tobe.wide.zerolox_reference import Machine, Fault, ZLX3_V2
from experiments.tobe.wide.zerolox_bench import print_run

FORMAT='zerolox-wide-experiment-object-v2'
TARGET='zlx3-w-exp-v2'
SYNTAX='zerolox-wide-source-v2'
R_TARGET=v1.R_TARGET
is_register=v1.is_register

def accepts(op):
    return op in FORMS or v1.accepts(op)

def instruction_size(record):
    name=record['operation']
    return FORMS[name].parcels*2 if name in FORMS else v1.instruction_size(record)

def encode(record,symbols,pc):
    name=record['operation']
    args=record['args']
    if name not in FORMS:
        if name=='selw' and len(args)==5 and args[-1].lower() in ('overflow','7'):
            raise Error('FP overflow lives in U in v2')
        return v1.encode(record,symbols,pc)
    form=FORMS[name]
    v1.count_args(name,args,len(form.fields))
    vals={}
    for (key,n),raw in zip(form.fields,args):
        if key in ('c','cs') or name.startswith('pbool') and key in ('a','b','e'):
            vals[key]=v1.register(raw,'c')
        elif key in ('a','b','d','e','f'):
            vals[key]=v1.register(raw,'w')
        else:
            value=expr(raw,symbols,pc)
            if key=='disp':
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
