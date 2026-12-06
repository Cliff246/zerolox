"""Check candidate W assembly before comparing it with a hand-written baseline."""
import argparse
import json
from pathlib import Path

from . import CATALOG, HandKernel, PROFILE_CASES, vectors


def measure(name, kernel):
    instructions = 0
    arity = CATALOG[name]['input_count']
    rows = vectors()[name]
    for i, row in enumerate(rows):
        (got,), retired = kernel.execute(row[:arity])
        if got != row[2]:
            raise ValueError(f'{name} case {i}: got {got:#010x}, expected {row[2]:#010x}')
        if i < PROFILE_CASES:
            instructions += retired
    return dict(code_bytes=kernel.bytes, constant_bytes=sum(map(len, kernel.blobs.values())),
                mean_retired=instructions/PROFILE_CASES, profile_inputs=PROFILE_CASES,
                correctness_inputs=len(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', choices=[name for name, spec in CATALOG.items() if 'data' in spec])
    parser.add_argument('assembly', type=Path)
    parser.add_argument('--data', type=Path, help='JSON mapping decimal addresses to hex bytes')
    args = parser.parse_args()
    data = json.loads(args.data.read_text()) if args.data else {}
    reference = HandKernel(args.name)
    candidate = HandKernel(args.name, assembly=args.assembly, data=data)
    print(json.dumps({'function': args.name, 'candidate': measure(args.name, candidate),
                      'hand': measure(args.name, reference)}, indent=2))


if __name__ == '__main__':
    main()
