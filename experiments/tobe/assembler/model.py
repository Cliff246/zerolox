"""Shared types and register definitions."""

SOURCE_SYNTAX = 'zerolox-source-v1'
CURRENT_ISA = 'zerolox1-emu-v7'
V6_ISA = 'zerolox1-emu-v6'
V5_ISA = 'zerolox1-emu-v5'
V4_ISA = 'zerolox1-emu-v4'
V3_ISA = 'zerolox1-emu-v3'
LEGACY_ISA = 'zerolox1-legacy-emu-v1'

def legacy_encoding(target):
    return target in (LEGACY_ISA, 'zerolox1')

REGISTERS = {'z0': 0, 'ac': 1, 'sp': 2, 'rp': 3, 'ix': 4, 'iy': 5, 'cx': 6, 'cy': 7}
REGISTERS.update({f't{i}': 8+i for i in range(6)})
REGISTERS.update({f's{i}': 14+i for i in range(10)})
REGISTERS.update({f'a{i}': 24+i for i in range(8)})
# rN is a prototype alias for a physical register number.
REGISTERS.update({f'r{i}': i for i in range(32)})

class Error(Exception): pass

def mnemonic(record):
    """Render the operation and explicit form constraint for selection."""
    return (record['form'] + '.' if record['form'] else '') + record['operation'] + ('.' + record['width'] if record['width'] else '')


