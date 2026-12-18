"""Current wire codes come from the C family decoder, not decoded enum IDs."""
from pathlib import Path
import re


def read_enum(header, prefix):
    body = re.search(rf'typedef\s+enum\s+{prefix}\s*\{{([^}}]+)\}}', header).group(1)
    operations = {}
    value = 0
    for entry in body.split(','):
        entry = entry.strip()
        if entry in ('', prefix + '_count'):
            continue
        match = re.fullmatch(rf'{prefix}_(\w+)(?:\s*=\s*(0[xX][0-9a-fA-F]+|\d+))?', entry)
        if not match:
            raise ValueError(f'Unsupported opcode enum entry: {entry}')
        name, assigned = match.groups()
        if assigned is not None:
            value = int(assigned, 0)
        operations[name] = value
        value += 1
    return operations


root = Path(__file__).resolve().parent / 'isa'
if not root.is_dir():
    root = Path(__file__).resolve().parents[3] / 'src/zerolox/commons/isa'
header = (root / 'ISA_zerolox.h').read_text()
header = re.sub(r'/\*.*?\*/|//[^\n]*', '', header, flags=re.S)
MINOR = read_enum(header, 'ZLX_ISA_minor_operation')
# Both old source spellings retain their unchanged minor wire codes.
MINOR['move'] = MINOR['mv']
MINOR['b'] = MINOR['b10']
families = read_enum(header, 'ZLX_ISA_major_family')
family_aliases = {'inc': 'inc', 'dec': 'dec', 'shift_left': 'shl',
                  'shift_right': 'shr', 'shift_arith': 'sha',
                  'get_pos': 'get5p', 'get_neg': 'get5n'}
MAJOR_CLASS = {name: families[actual] for name, actual in family_aliases.items()}
decoder = (root / 'ISA_zerolox.c').read_text().split('#define ZLX_ISA_MAJOR_ORDINARY(X)', 1)[1].split('\n\n', 1)[0]
MAJOR = {}
for family, slot, name in re.findall(r'X\((\w+),\s*(\d+),\s*(\w+)\)', decoder):
    wire = families[family] * 32 + int(slot)
    if name in MAJOR or wire in MAJOR.values():
        raise ValueError(f'Duplicate major allocation: {name}')
    MAJOR[name] = wire
if not MAJOR:
    raise ValueError('No ordinary major allocations found')
for old, new in {'sll':'shll', 'srl':'shrl', 'sra':'shra',
                 'slli':'shlli', 'srli':'shrli', 'srai':'shrai'}.items():
    MAJOR[old] = MAJOR[new]

# Historic v3-v6 ordinary wire values, including the retired holes.
PRE_FAMILY_MAJOR = {name: code for code, name in enumerate(
    'ld st push8 push16 push32 pushp pop8 pop16 pop32 popp get16 get32 '
    'addi bneq beq blt bge bltu bgeu jlink reserved_ret jcall jret add sub '
    'sll srl sra xor or and slli srli srai xori andi ori sext anda xora ora '
    'aand axor aor clt cge cltu cgeu ceq cneq j andn extb bcall21 blink21 b21 '
    'addpc push3 pop3'.split())}
PRE_FAMILY_CLASS = {name: code for code, name in enumerate(family_aliases, 2)}
V3_MINOR = {name: code for name, code in MINOR.items() if name not in ('mvw', 'wmv')}
V3_MINOR['calli'] = 26
V3_MINOR.update(addi=22, slli=23, srli=24, srai=25, get5=27)


# These encoding numbers belong to existing legacy JSON objects.
LEGACY_MAJOR = {name: code for code, name in enumerate(
    'ld st push8 push16 push32 pushp pop8 pop16 pop32 popp get16 get32 '
    'reg_group imm_group inc dec addi bneq beq blt bge bltu bgeu call ret callp retp'.split())}
LEGACY_MINOR = {name: code for code, name in enumerate(
    'move add adda sub geta get8 b baeqz baneqz lda ald sta ast stsa ldsa ld_plus '
    'st_plus bieqc bteqa btneqa'.split())}
LEGACY_REG_SELECTOR = {name: n for n, name in enumerate('add sub sll srl sra xor or and'.split())}
LEGACY_IMM_SELECTOR = {name: n for n, name in enumerate('slli srli srai xori andi ori'.split())}


