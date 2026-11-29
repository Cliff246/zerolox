"""Raw parcel encoders for the experimental Zerolox W bench."""
from experiments.cpus.frontends.zerolox import minor, raw
from experiments.tobe.wide.encoding import (
    C_MOVE_BANKS, C_STATE_OPS, FP_COMPARES, FP_CONVERSIONS, FP_FORMS, INTEGER_OPS,
    ROUNDED_MIX, TRANSFERS, WIDTHS, field,
)


def head(opcode, operand):
    return (opcode << 6) | (field(operand, 5) << 1)


def operands(right, dest):
    return (field(dest, 5) << 6) | (field(right, 5) << 1)


def encode_fp(op, dest, left, right, *, formats=(32, 32, 32), condition=None, rounding=None):
    """Independent source1/source2/result formats. Explicit C selects uniform form."""
    codes = tuple((32, 64).index(width) for width in formats)
    left_format, right_format, dest_format = codes
    if condition is None and rounding is None:
        opcode = 0x120 + FP_FORMS.index((op, 'mixed'))
        mode = left_format | (right_format << 2) | (dest_format << 4)
    elif condition is None:
        opcode = ROUNDED_MIX[op]
        mode = left_format | (right_format << 1) | (dest_format << 2) | (field(rounding, 2) << 3)
    else:
        if left_format != right_format or left_format != dest_format:
            raise ValueError('C output requires uniform FP formats')
        opcode = 0x120 + FP_FORMS.index((op, left_format))
        mode = field(condition, 3) | (field(rounding or 0, 2) << 3)
    return raw(head(opcode, left), operands(right, dest) | ((mode >> 1) << 11) | (mode & 1))


def encode_conversion(op, dest, source, *, width, option, rounding=0):
    mode = (32, 64).index(width) | (field(option, 1) << 1) | (field(rounding, 2) << 2)
    second = operands(0, dest) | ((mode >> 1) << 11) | (mode & 1)
    return raw(head(FP_CONVERSIONS[op], source), second)


def encode_fp_compare(op, left, right, condition, *, formats, option):
    left_fmt, right_fmt = ((32, 64).index(width) for width in formats)
    opcode, length = FP_COMPARES[op]
    second = ((field(condition, 3) << 9) | (field(right, 5) << 4) |
              (right_fmt << 2) | left_fmt)
    if length == 3:
        return raw(head(opcode, left), second, field(option, 16))
    return raw(head(opcode, left), second | (field(option, 4) << 12))


def chunk(width, high=False):
    """Encode a sized integer operand such as chunk(8, high=True)."""
    return WIDTHS.index(width) | (int(bool(high)) << 3)


def encode_integer(op, dest, left, right=0, *, sizes=(0, 0, 0), condition=0,
                   signed=False, saturating=False, carry_in=0):
    first, second, result = (field(size, 4) for size in sizes)
    modes = (first | (second << 4) | (result << 8) |
             (int(bool(signed)) << 12) | (int(bool(saturating)) << 13) |
             (field(carry_in, 3) << 14))
    opcode = 0x129 + INTEGER_OPS.index(op)
    return raw(head(opcode, left), operands(right, dest) |
               (field(condition, 3) << 11) | ((modes >> 16) & 1), modes & 0xffff)


def encode_branch(condition, bit, byte_displacement, *, invert=False):
    if byte_displacement & 1 or not -2048 <= byte_displacement <= 2046:
        raise ValueError('branch requires an aligned signed 11-bit parcel displacement')
    return raw(head(0x130, field(condition, 3)),
               (field(bit, 4) << 12) | (int(bool(invert)) << 11) |
               ((byte_displacement // 2) & 0x7ff))


def encode_mask_branch(condition, mask, byte_displacement, *, invert=False):
    if byte_displacement & 1 or not -65536 <= byte_displacement <= 65534:
        raise ValueError('branch requires an aligned signed 16-bit parcel displacement')
    operand = (field(condition, 3) << 2) | (int(bool(invert)) << 1)
    return raw(head(0x134, operand), field(mask, 16),
               (byte_displacement // 2) & 0xffff)


def encode_c_state(op, condition):
    """Clear, push, or pop one condition register."""
    return raw(head(C_STATE_OPS[op], field(condition, 3)))


def encode_c_move(dest, source, *, dest_bank='c', source_bank='c'):
    mode = C_MOVE_BANKS.index((dest_bank, source_bank))
    source = field(source, 3 if source_bank == 'c' else 5)
    dest = field(dest, 3 if dest_bank == 'c' else 5)
    return raw(head(0x138, source), (mode << 6) | (dest << 1))


def encode_exception_read(dest):
    """Bench form for reading the accrued exception field in U."""
    return raw(head(0x139, dest))


def encode_select(dest, if_true, if_false, condition, test):
    mode = field(condition, 3) | (field(test, 3) << 3)
    return raw(head(0x131, if_true),
               operands(if_false, dest) | ((mode >> 1) << 11) | (mode & 1))


def encode_memory(op, register, base, offset, width=64):
    if not -256 <= offset <= 255:
        raise ValueError('offset must fit in signed 9 bits')
    opcode = {'ldw': 0x132, 'stw': 0x133}[op]
    offset &= 0x1ff
    other = (((offset >> 4) << 11) | (WIDTHS.index(width) << 9) |
             (((offset >> 1) & 7) << 6) | (field(register, 5) << 1) |
             (offset & 1))
    return raw(head(opcode, base), other)


def encode_transfer(op, dest, source):
    opcode = next(code for code, name in TRANSFERS.items() if name == op)
    return raw(minor(opcode, field(dest, 5), field(source, 5)))
