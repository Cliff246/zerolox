"""Check a compiled driver against both native reference targets' saved results."""
import struct
import subprocess
import sys
from . import CATALOG, canonical, vectors


def main(command):
    if not command:
        raise SystemExit('usage: python -m experiments.tobe.wide.libm EXECUTABLE [ARGS...]')
    request = bytearray()
    expected = []
    for name, entry in CATALOG.items():
        for x, y, answer in vectors()[name]:
            request.extend(struct.pack('<III', entry['id'], x, y))
            expected.append((name, x, y, answer))
    result = subprocess.run(command, input=request, stdout=subprocess.PIPE, check=True)
    if len(result.stdout) != 4*len(expected):
        raise ValueError('driver returned the wrong number of results')
    for (actual,), (name, x, y, answer) in zip(struct.iter_unpack('<I', result.stdout), expected):
        if canonical(actual) != answer:
            raise ValueError(f'{name}({x:#010x},{y:#010x}): got {actual:#010x}, expected {answer:#010x}')
    print(f'{len(CATALOG)} functions, {len(expected)} reference values passed')


if __name__ == '__main__':
    main(sys.argv[1:])
