#!/usr/bin/env python3
"""Assemble and optionally run the experimental R/W/C source dialect."""
import argparse
import json
from pathlib import Path
import re
import sys

# The existing assembler uses sibling imports and runs as a script.
if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import image
import linker
import syntax
from model import Error
from values import expr, reg

from experiments.tobe.assembler import wide
from experiments.tobe.wide.encoding import (
    C_STATE_OPS, FP_COMPARES, FP_CONVERSIONS, FP_OPS, INTEGER_OPS, ROUNDING,
    TRANSFERS, WIDE_OPS,
)
from experiments.tobe.wide.zerolox_bench import print_run
from experiments.tobe.wide.zerolox_reference import Fault, Machine, ZLX3_EXPERIMENTAL

FORMAT = 'zerolox-wide-experiment-object-v1'
TARGET = 'zlx3-w-exp-v1'
SYNTAX = 'zerolox-wide-source-v1'
R_TARGET = 'zerolox1-emu-v6'

SIZES = {**{op: parcels * 2 for op, parcels in WIDE_OPS.values()},
         **dict.fromkeys(TRANSFERS.values(), 2)}
SELECT_CODES = {
    'eq': 0, 'ne': 1, 'lt': 2, 'gt': 3, 'unordered': 4,
    'carry': 5, 'signed_overflow': 6, 'overflow': 7,
}
FP_FORMATS = {'f32': 32, 'f64': 64}


def accepts(op):
    return op.split('.')[0] in SIZES


def is_register(name):
    return re.fullmatch(r'(?:w(?:[0-9]|[12][0-9]|3[01])|c[0-7])', name.lower()) is not None


def instruction_size(record):
    return SIZES[record['operation'].split('.')[0]]


def register(text, bank):
    if bank == 'r':
        return reg(text)
    pattern = r'w([0-9]|[12][0-9]|3[01])' if bank == 'w' else r'c([0-7])'
    match = re.fullmatch(pattern, text.lower())
    if not match:
        raise Error(f'expected {bank.upper()} register, got {text}')
    return int(match[1])


def condition_or_r(text):
    bank = 'c' if re.fullmatch(r'c[0-7]', text.lower()) else 'r'
    return bank, register(text, bank)


def count_args(op, args, *counts):
    if len(args) not in counts:
        expected = ' or '.join(map(str, counts))
        raise Error(f'{op} requires {expected} operands')


def floating(op, modes, args):
    rounding = ROUNDING.index(modes.pop()) if modes and modes[-1] in ROUNDING else None
    if modes == ['mix']:
        count_args(op, args, 3)
        regs, formats = [], []
        for operand in args:
            name, _, suffix = operand.lower().partition(':')
            if suffix not in FP_FORMATS:
                raise Error('mixed FP operands require wN:f32 or wN:f64')
            regs.append(register(name, 'w'))
            formats.append(FP_FORMATS[suffix])
        dest_format, left_format, right_format = formats
        return wide.encode_fp(op, *regs, formats=(left_format, right_format, dest_format),
                              rounding=rounding or 0)
    if len(modes) > 1 or (modes and modes[0] not in FP_FORMATS):
        raise Error('FP form must be .f32, .f64 or .mix')
    count_args(op, args, 3, 4)
    width = FP_FORMATS[modes[0]] if modes else 32
    condition = register(args[3], 'c') if len(args) == 4 else None
    return wide.encode_fp(op, *(register(a, 'w') for a in args[:3]),
                          formats=(width,)*3, condition=condition, rounding=rounding)


def conversion(op, modes, args):
    default = 1 if op == 'ftoi' else 0
    rounding = ROUNDING.index(modes.pop()) if modes and modes[-1] in ROUNDING else default
    if op == 'fcvt':
        if len(modes) != 2 or any(fmt not in FP_FORMATS for fmt in modes):
            raise Error('fcvt requires .destination_format.source_format')
        count_args(op, args, 1, 2)
        dest = register(args[0], 'w')
        source = register(args[-1], 'w')
        dest_format, source_format = (FP_FORMATS[fmt] for fmt in modes)
        return wide.encode_conversion(op, dest, source, width=source_format,
                                      option=int(dest_format == 64), rounding=rounding)
    if len(modes) != 2 or modes[0] not in FP_FORMATS or modes[1] not in ('s', 'u'):
        raise Error(f'{op} requires .f32 or .f64 followed by .s or .u')
    count_args(op, args, 2)
    dest_bank, source_bank = ('w', 'r') if op == 'itof' else ('r', 'w')
    return wide.encode_conversion(op, register(args[0], dest_bank),
                                  register(args[1], source_bank),
                                  width=FP_FORMATS[modes[0]], option=int(modes[1] == 's'),
                                  rounding=rounding)


def floating_compare(op, modes, args, symbols, pc):
    count_args(op, args, *((4,) if op == 'fcmpm' else (3, 4)))
    if modes and (len(modes) != 1 or modes[0] not in FP_FORMATS):
        raise Error('FP compare takes an optional .f32 or .f64 default format')
    default = modes[0] if modes else 'f32'
    operands = [operand.lower().split(':', 1) for operand in args[:2]]
    formats = [operand[1] if len(operand) == 2 else default for operand in operands]
    if any(fmt not in FP_FORMATS for fmt in formats):
        raise Error('FP compare operand format must be :f32 or :f64')
    left, right = (register(operand[0], 'w') for operand in operands)
    option = expr(args[3], symbols, pc) if len(args) == 4 else 0xf
    return wide.encode_fp_compare(op, left, right, register(args[2], 'c'),
                                  formats=tuple(FP_FORMATS[fmt] for fmt in formats), option=option)


def sized_register(operand):
    name, _, suffix = operand.lower().partition(':')
    index = register(name, 'w')
    if not suffix:
        return index, wide.chunk(64)
    match = re.fullmatch(r'(8|16|32|64)(lo|hi)', suffix)
    if not match or suffix == '64hi':
        raise Error(f'chunk {suffix!r} is unavailable on W64')
    return index, wide.chunk(int(match[1]), high=match[2]=='hi')


def integer(op, modes, args):
    if modes not in ([], ['s'], ['u'], ['sat'], ['s', 'sat'], ['u', 'sat']):
        raise Error('integer form takes optional .s or .u followed by optional .sat')
    signed = 's' in modes
    saturating = 'sat' in modes
    if op == 'cmpw':
        count_args(op, args, 3)
        if saturating:
            raise Error('cmpw has no saturation mode')
        left, left_size = sized_register(args[0])
        right, right_size = sized_register(args[1])
        return wide.encode_integer(op, 0, left, right, sizes=(left_size, right_size, 0),
                                   signed=signed, condition=register(args[2], 'c'))
    unary = op in ('negw', 'absw')
    carry = op in ('adcw', 'sbbw')
    operands = 2 if unary else 3
    if carry:
        count_args(op, args, operands + 2)
    else:
        count_args(op, args, operands, operands + 1)
    dest, dest_size = sized_register(args[0])
    left, left_size = sized_register(args[1])
    right, right_size = (0, 0) if unary else sized_register(args[2])
    condition = register(args[operands], 'c') if len(args) > operands else 0
    carry_in = register(args[-1], 'c') if carry else 0
    return wide.encode_integer(op, dest, left, right, sizes=(left_size, right_size, dest_size),
                               signed=signed, saturating=saturating, condition=condition,
                               carry_in=carry_in)


def memory(op, modes, args, symbols, pc):
    widths = {'8': 8, '16': 16, '32': 32, '64': 64}
    if len(modes) > 1 or (modes and modes[0] not in widths):
        raise Error('W memory width must be 8, 16, 32 or 64')
    count_args(op, args, 2)
    address = args[1]
    if not (address.startswith('[') and address.endswith(']')):
        raise Error('expected [R base, byte offset]')
    fields = syntax.split_args(address[1:-1])
    if not 1 <= len(fields) <= 2:
        raise Error('expected [R base, byte offset]')
    offset = expr(fields[1], symbols, pc) if len(fields) == 2 else 0
    return wide.encode_memory(op, register(args[0], 'w'), register(fields[0], 'r'),
                              offset, width=widths[modes[0]] if modes else 64)


def encode(record, symbols, pc):
    op, *modes = record['operation'].split('.')
    args = record['args']
    try:
        if op in FP_OPS:
            return floating(op, modes, args)
        if op in FP_CONVERSIONS:
            return conversion(op, modes, args)
        if op in FP_COMPARES:
            return floating_compare(op, modes, args, symbols, pc)
        if op in INTEGER_OPS:
            return integer(op, modes, args)
        if op in ('ldw', 'stw'):
            return memory(op, modes, args, symbols, pc)
        if op in ('bc', 'bcm'):
            count_args(op, args, 3)
            if modes not in ([], ['not']):
                raise Error(f'{op} only supports the .not suffix')
            branch = wide.encode_branch if op == 'bc' else wide.encode_mask_branch
            return branch(register(args[0], 'c'), expr(args[1], symbols, pc),
                          expr(args[2], symbols, pc), invert=bool(modes))
        if modes:
            raise Error(f'{op} takes no suffix')
        if op == 'selw':
            count_args(op, args, 5)
            test = SELECT_CODES.get(args[4].lower())
            if test is None:
                test = expr(args[4], symbols, pc)
            return wide.encode_select(*(register(a, 'w') for a in args[:3]),
                                      register(args[3], 'c'), test)
        if op in C_STATE_OPS:
            count_args(op, args, 1)
            return wide.encode_c_state(op, register(args[0], 'c'))
        if op == 'rdexc':
            count_args(op, args, 1)
            return wide.encode_exception_read(register(args[0], 'r'))
        if op == 'cmov':
            count_args(op, args, 2)
            dest_bank, dest = condition_or_r(args[0])
            source_bank, source = condition_or_r(args[1])
            if dest_bank == source_bank == 'r':
                raise Error('cmov requires at least one C register')
            return wide.encode_c_move(dest, source, dest_bank=dest_bank, source_bank=source_bank)
        if op in TRANSFERS.values():
            count_args(op, args, 2)
            dest_bank = 'r' if op == 'movez' else 'w'
            source_bank = 'r' if op == 'movein' else 'w'
            return wide.encode_transfer(op, register(args[0], dest_bank),
                                        register(args[1], source_bank))
        raise Error(f'unknown W operation {op}')
    except ValueError as error:
        raise Error(str(error)) from None


def assemble(source, filename='<input>'):
    return syntax.assemble(source, filename, target=R_TARGET, extension=sys.modules[__name__])


def link(obj):
    return linker.link(obj, extension=sys.modules[__name__])


def build_image(obj):
    return image.build_image(obj, extension=sys.modules[__name__])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', action='version', version=f'{SYNTAX} / {TARGET}')
    parser.add_argument('source', type=Path)
    parser.add_argument('--object', type=Path, help='write a versioned JSON object')
    parser.add_argument('-o', '--output', type=Path, help='write a flat image')
    parser.add_argument('--run', action='store_true', help='run on the experimental ZLX-3 bench')
    parser.add_argument('--trace', action='store_true', help='show retired parcels while running')
    parser.add_argument('--steps', type=int, default=100_000)
    args = parser.parse_args()
    if args.trace and not args.run:
        parser.error('--trace requires --run')
    try:
        obj = assemble(args.source.read_text(), str(args.source))
        listing, _ = link(obj)
        code = build_image(obj)
        if args.object:
            args.object.write_text(json.dumps(obj, indent=2)+'\n')
        if args.output:
            args.output.write_bytes(code)
        print(f'{SYNTAX} / {TARGET}')
        for pc, size, op, line in listing:
            print(f'{pc:06x}  {size} B  {op:<12} line {line}')
        if args.run:
            machine = Machine(code, ZLX3_EXPERIMENTAL, trace=args.trace).run(max_steps=args.steps)
            print_run(machine, len(code))
    except (Error, Fault, OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f'{error}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
