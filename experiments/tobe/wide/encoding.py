"""Shared opcode assignments for the experimental W decoder and encoders."""

FP_OPS = ('fadd', 'fsub', 'fmul')
INTEGER_OPS = ('addw', 'subw', 'negw', 'absw', 'cmpw', 'adcw', 'sbbw')
FP_FORMS = tuple((op, form) for op in FP_OPS for form in ('mixed', 0, 1))
ROUNDED_MIX = {op: 0x13a + i for i, op in enumerate(FP_OPS)}
FP_CONVERSIONS = {'itof': 0x13d, 'ftoi': 0x13e, 'fcvt': 0x13f}
FP_COMPARES = {'fcmp': (0x140, 2), 'fcmpm': (0x141, 3)}
ROUNDING = ('rne', 'rtz', 'rdn', 'rup')
C_STATE_OPS = {'cclr': 0x135, 'cpush': 0x136, 'cpop': 0x137}
C_MOVE_BANKS = (('c', 'c'), ('r', 'c'), ('c', 'r'))  # Destination, source.
C_MASK = (1 << 16) - 1
WIDE_OPS = {
    **{0x120 + i: (op, 2) for i, (op, _) in enumerate(FP_FORMS)},
    **{0x129 + i: (op, 3) for i, op in enumerate(INTEGER_OPS)},
    0x130: ('bc', 2), 0x131: ('selw', 2),
    0x132: ('ldw', 2), 0x133: ('stw', 2),
    0x134: ('bcm', 3),
    **{opcode: (op, 1) for op, opcode in C_STATE_OPS.items()},
    0x138: ('cmov', 2), 0x139: ('rdexc', 1),
    **{opcode: (op, 2) for op, opcode in ROUNDED_MIX.items()},
    **{opcode: (op, 2) for op, opcode in FP_CONVERSIONS.items()},
    **{opcode: (op, length) for op, (opcode, length) in FP_COMPARES.items()},
}
TRANSFERS = {0x16: 'movew', 0x17: 'movez', 0x18: 'movein'}
WIDTHS = (8, 16, 32, 64)


def field(value, bits):
    if not 0 <= value < (1 << bits):
        raise ValueError(f'{value} does not fit in {bits} bits')
    return value
