"""Combined, provisional ZLX-3 opcode inventory: inherited R plus W/C/U.

Run from the repository root with python -m experiments.tobe.wide.isa_inventory.
Class patterns count once, regardless of their encoded magnitude/operand.
"""
from collections import Counter
from experiments.cpus.frontends.zerolox import MAJOR
from experiments.tobe.assembler.opcodes import MINOR, MAJOR_CLASS
from .encoding import WIDE_OPS, TRANSFERS
from .encoding_v2 import FORMS, RESERVED_FP_2008

R_MAJOR = {i: name for i, name in enumerate(MAJOR) if name not in ('pushp','popp','reserved')}
R_MINOR = {code: name for name, code in MINOR.items() if code not in TRANSFERS}
R_CLASS = {code: name for name, code in MAJOR_CLASS.items()}
W_MAJOR = {**WIDE_OPS, **{f.opcode: (name, f.parcels) for name, f in FORMS.items()}}
assert len(W_MAJOR) == len(WIDE_OPS) + len(FORMS)
assert R_MAJOR.keys().isdisjoint(W_MAJOR)
assert R_MINOR.keys().isdisjoint(TRANSFERS)
assert W_MAJOR.keys().isdisjoint(RESERVED_FP_2008)
assert all(code >> 5 not in R_CLASS for code in W_MAJOR)

def render():
    r = len(R_MAJOR) + len(R_MINOR) + len(R_CLASS)
    w = len(W_MAJOR) + len(TRANSFERS)
    lines = [
        '# ZLX-3 provisional combined ISA inventory', '',
        'Zerolox is one evolving ISA. ZLX-3 inherits ZLX-1 R32 instructions',
        'and adds W64/C/U forms; it does not replace R. ZLX-2 is the intended',
        'intermediate baseline, but its additional instructions are not yet',
        'merged or counted here. All W opcode assignments remain provisional.', '',
        'R encodings follow [master wire forms](../wire-forms.md); see the',
        '[W/C field layouts](zerolox-w-v2.md) for the added forms.', '',
        '| Family | Active wire forms |', '|---|---:|',
        f'| R ordinary majors | {len(R_MAJOR)} |',
        f'| R one-parcel major classes | {len(R_CLASS)} |',
        f'| R minors | {len(R_MINOR)} |',
        f'| R subtotal | {r} |',
        f'| W/C/U majors | {len(W_MAJOR)} |',
        f'| W transfer minors | {len(TRANSFERS)} |',
        f'| W/C/U subtotal | {w} |',
        f'| **Combined** | **{r+w}** |', '',
        'Each major/class/minor counts once; type selectors, FP aliases, and',
        'operand-dependent mnemonic aliases do not add encoded forms.',
        'Reserved/retired slots and the fourteen future FP majors are excluded.', '',
    ]
    for title, mapping, bits in (
        ('Inherited R ordinary majors', R_MAJOR, 10),
        ('Inherited R major classes', R_CLASS, 5),
        ('Inherited R minors', R_MINOR, 5),
        ('W transfer minors', TRANSFERS, 5),
    ):
        lines += [f'## {title}', '',
                  f'| {bits}-bit opcode | Operation |', '|---|---|']
        lines += [f'| 0x{code:02x} | {name} |' for code,name in sorted(mapping.items())]
        lines += ['']
    lines += ['## W/C/U ordinary majors', '',
              '| 10-bit opcode | Operation | Parcels |', '|---|---|---:|']
    lines += [f'| 0x{code:03x} | {name} | {n} |' for code,(name,n) in sorted(W_MAJOR.items())]
    lines += ['']
    return '\n'.join(lines)

if __name__ == '__main__':
    print(render())
