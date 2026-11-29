"""Run a raw image or the bundled W smoke programs on a Zerolox profile."""
import argparse
from pathlib import Path

from experiments.cpus.frontends.zerolox import family, raw
from .zerolox_reference import Fault, Machine, PROFILES, ZLX3_EXPERIMENTAL
from experiments.tobe.assembler.wide import (
    chunk, encode_branch, encode_fp, encode_integer, encode_select,
)


def demos():
    yield ('FP32 overflow branch',
           encode_fp('fmul', 3, 1, 2, condition=1) +
           encode_branch(1, 11, 6) +
           raw(family(7, 1, 8)),
           {1: 0x7f7fffff, 2: 0x40000000})
    yield ('Signed compare and select',
           encode_integer('cmpw', 0, 1, 2, condition=1, signed=True) +
           encode_select(3, 1, 2, 1, 2),
           {1: 0x80, 2: 0x7f})
    yield ('Unsigned saturation into 8hi',
           encode_integer('addw', 3, 1, 2, sizes=(0, 0, chunk(8, True)),
                          condition=1, saturating=True),
           {1: 250, 2: 10, 3: 0x1234})


def print_run(cpu, static_bytes):
    print(f'{cpu.profile.name}  PC={cpu.pc:#x}  static={static_bytes} B  '
          f'retired={cpu.retired}  parcels={cpu.parcels}')
    for pc, parcels, op, target in cpu.trace or ():
        words = ' '.join(f'{word:04x}' for word in parcels)
        print(f'  {pc:08x}  {words:<14}  {op:<8} -> {target:#x}')
    print('  R', ' '.join(f'r{i}={value:#x}' for i, value in enumerate(cpu.registers)
                           if i and value))
    if cpu.wide is not None:
        print('  W', ' '.join(f'w{i}={value:#x}' for i, value in
                              enumerate(cpu.wide.registers) if value))
        print('  C', ' '.join(f'c{i}={value.name}({value:#06x})' for i, value in
                              enumerate(cpu.wide.conditions) if i and value))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, nargs='?', help='flat little-endian image')
    parser.add_argument('--generation', choices=PROFILES,
                        help='defaults to zlx1 for images, zlx3 for demos')
    parser.add_argument('--trace', action='store_true')
    parser.add_argument('--base', type=lambda value: int(value, 0), default=0)
    parser.add_argument('--sp', type=lambda value: int(value, 0), default=0)
    parser.add_argument('--steps', type=int, default=100_000)
    if (args := parser.parse_args()).image is None and args.base:
        parser.error('--base applies to flat images')
    profile = PROFILES[args.generation] if args.generation else (
        PROFILES['zlx1'] if args.image else ZLX3_EXPERIMENTAL
    )
    try:
        programs = [(args.image.name, args.image.read_bytes(), {})] if args.image else demos()
        for name, image, values in programs:
            print(name)
            cpu = Machine(image, profile, base=args.base, trace=args.trace)
            cpu.registers[2] = args.sp
            if cpu.wide is not None:
                for index, bits in values.items():
                    cpu.wide.registers[index] = bits
            cpu.run(max_steps=args.steps)
            print_run(cpu, len(image))
    except (Fault, OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
