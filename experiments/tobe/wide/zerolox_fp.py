"""FP32/FP64 arithmetic for the W bench, using exact rational intermediates."""
from dataclasses import dataclass
from enum import IntFlag
from fractions import Fraction
from math import inf, isqrt


def round_up(quotient, remainder, divisor, sign, mode):
    if not remainder:
        return False
    if mode == 0:
        twice = 2 * remainder
        return twice > divisor or (twice == divisor and bool(quotient & 1))
    return (mode == 2 and sign) or (mode == 3 and not sign)


class Status(IntFlag):
    LESS = 1 << 0
    EQUAL = 1 << 1
    GREATER = 1 << 2
    UNORDERED = 1 << 3
    ZERO = 1 << 4
    NEGATIVE = 1 << 5
    CARRY = 1 << 6
    SIGNED_OVERFLOW = 1 << 7
    NAN = 1 << 8
    INF = 1 << 9
    SUBNORMAL = 1 << 10
    INEXACT = 1 << 11
    INVALID = 1 << 12
    DIVZERO = 1 << 13
    OVERFLOW = 1 << 14
    UNDERFLOW = 1 << 15


FP_RELATION = Status.LESS | Status.EQUAL | Status.GREATER | Status.UNORDERED


def relation(left, right):
    return Status.LESS if left < right else Status.GREATER if left > right else Status.EQUAL


@dataclass(frozen=True)
class BinaryFormat:
    bits: int
    exponent_bits: int
    fraction_bits: int

    @property
    def bias(self):
        return (1 << (self.exponent_bits - 1)) - 1

    @property
    def exponent_mask(self):
        return (1 << self.exponent_bits) - 1

    def pack(self, sign, exponent=0, fraction=0):
        return (int(sign) << (self.bits - 1)) | (exponent << self.fraction_bits) | fraction

    def unpack(self, bits):
        exponent = (bits >> self.fraction_bits) & self.exponent_mask
        fraction = bits & ((1 << self.fraction_bits) - 1)
        sign = bool(bits & (1 << (self.bits - 1)))
        if exponent == self.exponent_mask:
            if not fraction:
                return sign, 'inf', None
            quiet = fraction >> (self.fraction_bits - 1)
            return sign, 'qnan' if quiet else 'snan', None
        if not exponent and not fraction:
            return sign, 'zero', Fraction(0)
        significand = fraction | ((1 << self.fraction_bits) if exponent else 0)
        power = max(1, exponent) - self.bias - self.fraction_bits
        return sign, 'normal' if exponent else 'subnormal', scale(significand, power)

    def round_finite(self, sign, value, rounding=0):
        if not value:
            return self.pack(sign), Status(0)
        exponent = value.numerator.bit_length() - value.denominator.bit_length()
        if value < scale(1, exponent):
            exponent -= 1
        quantum = max(1 - self.bias, exponent) - self.fraction_bits
        scaled = value / scale(1, quantum)
        significand, remainder = divmod(scaled.numerator, scaled.denominator)
        if round_up(significand, remainder, scaled.denominator, sign, rounding):
            significand += 1
        flags = Status.INEXACT if remainder else Status(0)
        implicit = 1 << self.fraction_bits
        if significand < implicit:
            if remainder:
                flags |= Status.UNDERFLOW  # Tininess after rounding.
            return self.pack(sign, fraction=significand), flags
        exponent = quantum + self.fraction_bits
        if significand == 2 * implicit:
            significand >>= 1
            exponent += 1
        if exponent > self.bias:
            to_inf = rounding == 0 or (rounding == 2 and sign) or (rounding == 3 and not sign)
            bits = (self.pack(sign, self.exponent_mask) if to_inf else
                    self.pack(sign, self.exponent_mask - 1, implicit - 1))
            return bits, Status.OVERFLOW | Status.INEXACT
        return self.pack(sign, exponent + self.bias, significand - implicit), flags


def scale(value, exponent):
    if exponent >= 0:
        return Fraction(value << exponent)
    return Fraction(value, 1 << -exponent)


FORMATS = (BinaryFormat(32, 8, 23), BinaryFormat(64, 11, 52))


def classify(fmt, bits):
    sign, kind, _ = fmt.unpack(bits)
    return classification(sign, kind)


def classification(sign, kind):
    if kind in ('qnan', 'snan'):
        return Status.NAN | Status.UNORDERED
    if kind == 'zero':
        flags = Status.ZERO | Status.EQUAL
    else:
        flags = Status.LESS if sign else Status.GREATER
    if kind == 'inf':
        flags |= Status.INF
    if kind == 'subnormal':
        flags |= Status.SUBNORMAL
    return flags | (Status.NEGATIVE if sign else Status(0))


def compare_float(left, right, left_format, right_format):
    left_sign, left_kind, a = FORMATS[left_format].unpack(left)
    right_sign, right_kind, b = FORMATS[right_format].unpack(right)
    flags = classification(left_sign, left_kind) | classification(right_sign, right_kind)
    flags &= ~FP_RELATION

    if flags & Status.NAN:
        if 'snan' in (left_kind, right_kind):
            flags |= Status.INVALID
        return flags | Status.UNORDERED

    if left_kind == 'inf':
        a = inf
    if right_kind == 'inf':
        b = inf
    return flags | relation(-a if left_sign else a, -b if right_sign else b)


def canonical_nan(fmt):
    return fmt.pack(False, fmt.exponent_mask, 1 << (fmt.fraction_bits - 1))


def convert_float(bits, source, dest, rounding):
    sign, kind, value = FORMATS[source].unpack(bits)
    fmt = FORMATS[dest]
    if kind in ('qnan', 'snan'):
        return canonical_nan(fmt), Status.INVALID if kind == 'snan' else Status(0)
    if kind == 'inf':
        return fmt.pack(sign, fmt.exponent_mask), Status(0)
    return fmt.round_finite(sign, value, rounding)


def float_to_integer(bits, source, signed, rounding):
    sign, kind, value = FORMATS[source].unpack(bits)
    low, high = (-(1 << 31), (1 << 31) - 1) if signed else (0, (1 << 32) - 1)
    if kind in ('qnan', 'snan'):
        return high, Status.INVALID
    if kind == 'inf':
        return (low if sign else high), Status.INVALID
    magnitude, remainder = divmod(value.numerator, value.denominator)
    magnitude += round_up(magnitude, remainder, value.denominator, sign, rounding)
    result = -magnitude if sign else magnitude
    if not low <= result <= high:
        return min(high, max(low, result)), Status.INVALID
    return result, Status.INEXACT if remainder else Status(0)


def arithmetic(op, left, right, formats, rounding=0):
    left_format, right_format, dest_format = (FORMATS[index] for index in formats)
    left_sign, left_kind, left_value = left_format.unpack(left)
    right_sign, right_kind, right_value = right_format.unpack(right)
    if op == 'fsub':
        right_sign = not right_sign
    multiply = op == 'fmul'
    kinds = {left_kind, right_kind}
    invalid = ('snan' in kinds or
               (multiply and kinds == {'zero', 'inf'}) or
               (not multiply and left_kind == right_kind == 'inf'
                and left_sign != right_sign))
    flags = Status.INVALID if invalid else Status(0)
    if invalid or 'qnan' in kinds:
        bits = canonical_nan(dest_format)
    elif 'inf' in kinds:
        if multiply:
            sign = left_sign != right_sign
        else:
            sign = left_sign if left_kind == 'inf' else right_sign
        bits = dest_format.pack(sign, dest_format.exponent_mask)
    else:
        if multiply:
            value = left_value * right_value
            sign = left_sign != right_sign
        else:
            value = (-left_value if left_sign else left_value)
            value += -right_value if right_sign else right_value
            zero_sign = left_sign if left_sign == right_sign else rounding == 2
            sign = value < 0 or (not value and zero_sign)
        bits, flags = dest_format.round_finite(sign, abs(value), rounding)
    return bits, classify(dest_format, bits) | flags


def fused_multiply_add(left, right, addend, formats, rounding=0):
    """Compute a*b+e with one rounding, including exact cancellation."""
    af, bf, ef, df = (FORMATS[i] for i in formats)
    sa, ka, a = af.unpack(left)
    sb, kb, b = bf.unpack(right)
    se, ke, e = ef.unpack(addend)
    product_sign = sa != sb
    kinds = (ka, kb, ke)
    product_inf = 'inf' in (ka, kb) and not any(k.endswith('nan') for k in (ka, kb))
    invalid = ('snan' in kinds or {ka, kb} == {'zero', 'inf'}
               or (product_inf and ke == 'inf' and product_sign != se))
    flags = Status.INVALID if invalid else Status(0)
    if invalid or 'qnan' in kinds:
        bits = canonical_nan(df)
    elif product_inf or ke == 'inf':
        bits = df.pack(product_sign if product_inf else se, df.exponent_mask)
    else:
        product = a * b
        exact = (-product if product_sign else product) + (-e if se else e)
        zero_sign = product_sign if product_sign == se else rounding == 2
        bits, flags = df.round_finite(exact < 0 if exact else zero_sign, abs(exact), rounding)
    return bits, classify(df, bits) | flags


def divide(left, right, fmt_index, rounding):
    return divide_mixed(left, right, (fmt_index,) * 3, rounding)


def divide_mixed(left, right, formats, rounding):
    af, bf, fmt = (FORMATS[index] for index in formats)
    sa, ka, a = af.unpack(left)
    sb, kb, b = bf.unpack(right)
    sign = sa != sb
    flags = Status(0)
    if ka.endswith('nan') or kb.endswith('nan'):
        bits = canonical_nan(fmt)
        if 'snan' in (ka, kb):
            flags = Status.INVALID
    elif ka == kb and ka in ('zero', 'inf'):
        bits, flags = canonical_nan(fmt), Status.INVALID
    elif ka == 'inf' or kb == 'zero':
        bits = fmt.pack(sign, fmt.exponent_mask)
        if kb == 'zero' and ka != 'inf':
            flags = Status.DIVZERO
    elif kb == 'inf':
        bits = fmt.pack(sign)
    else:
        bits, flags = fmt.round_finite(sign, a / b, rounding)
    return bits, classify(fmt, bits) | flags


def square_root(operand, fmt_index, rounding, *, reciprocal=False):
    return square_root_mixed(operand, fmt_index, fmt_index, rounding, reciprocal=reciprocal)


def square_root_mixed(operand, af, df, rounding, *, reciprocal=False):
    fmt = FORMATS[df]
    sign, kind, value = FORMATS[af].unpack(operand)
    flags = Status(0)
    if kind == 'zero':
        bits = fmt.pack(sign, fmt.exponent_mask if reciprocal else 0)
        if reciprocal:
            flags = Status.DIVZERO
    elif kind.endswith('nan') or sign:
        bits = canonical_nan(fmt)
        if kind == 'snan' or (sign and kind != 'qnan'):
            flags = Status.INVALID
    elif kind == 'inf':
        bits = fmt.pack(False, 0 if reciprocal else fmt.exponent_mask)
    else:
        # Round the exact square root (or reciprocal square root) directly
        # to the destination quantum. Mixed narrowing may be subnormal or
        # overflow; no intermediate FP rounding is performed.
        if reciprocal:
            value = 1 / value
        exponent = value.numerator.bit_length() - value.denominator.bit_length()
        if value < scale(1, exponent):
            exponent -= 1
        quantum = max(1 - fmt.bias, exponent // 2) - fmt.fraction_bits
        squared = value / scale(1, 2 * quantum)
        n, d = squared.numerator, squared.denominator
        root = isqrt(n // d)
        if root * root * d != n:
            flags = Status.INEXACT
            midpoint = (2 * root + 1)**2 * d
            if rounding == 3 or (rounding == 0 and
                    (4*n > midpoint or (4*n == midpoint and root % 2))):
                root += 1
        bits, final_flags = fmt.round_finite(False, scale(root, quantum), rounding)
        flags |= final_flags
        if flags & Status.INEXACT and classify(fmt, bits) & (Status.ZERO | Status.SUBNORMAL):
            flags |= Status.UNDERFLOW
    return bits, classify(fmt, bits) | flags


def reciprocal_mixed(operand, af, df, rounding):
    source = FORMATS[af]
    return divide_mixed(source.pack(False, source.bias), operand, (af, af, df), rounding)


def unary_fp(op, operand, index, rounding):
    fmt = FORMATS[index]
    sign_bit = 1 << (fmt.bits - 1)
    operand &= (1 << fmt.bits) - 1
    if op == 'frecip':
        return divide(fmt.pack(False, fmt.bias), operand, index, rounding)
    if op == 'frsqrt':
        return square_root(operand, index, rounding, reciprocal=True)
    flags = Status(0)
    if op == 'fneg':
        bits = operand ^ sign_bit
    elif op == 'fabs':
        bits = operand & ~sign_bit
    elif op == 'fround':
        sign, kind, value = fmt.unpack(operand)
        bits = operand
        if kind.endswith('nan'):
            bits = canonical_nan(fmt)
            if kind == 'snan':
                flags = Status.INVALID
        elif value is not None and value.denominator != 1:
            magnitude, rem = divmod(value.numerator, value.denominator)
            magnitude += round_up(magnitude, rem, value.denominator, sign, rounding)
            bits, _ = fmt.round_finite(sign, Fraction(magnitude))
            flags = Status.INEXACT
    else:
        raise ValueError('unknown unary FP operation')
    return bits, classify(fmt, bits) | flags


def binary_fp(op, left, right, index):
    fmt = FORMATS[index]
    mask = (1 << fmt.bits) - 1
    left, right = left & mask, right & mask
    sa, ka, a = fmt.unpack(left)
    sb, kb, b = fmt.unpack(right)
    flags = Status.INVALID if 'snan' in (ka, kb) else Status(0)
    if ka.endswith('nan') or kb.endswith('nan'):
        bits = canonical_nan(fmt)
        if op in ('fmin', 'fmax') and ka.endswith('nan') != kb.endswith('nan'):
            bits = right if ka.endswith('nan') else left
    elif op in ('fmin', 'fmax'):
        # Magnitude encodings are ordered for all non-NaNs. Complementing
        # negatives places -0 immediately below +0.
        key_a = ~left if sa else left
        key_b = ~right if sb else right
        take_left = key_a <= key_b if op == 'fmin' else key_a >= key_b
        bits = left if take_left else right
    elif ka == 'inf' or kb == 'zero':
        bits, flags = canonical_nan(fmt), Status.INVALID
    elif kb == 'inf' or ka == 'zero':
        bits = left
    else:
        quotient = a / b
        integer = round(quotient) if op == 'frem' else int(quotient)
        residual = a - integer * b
        bits, _ = fmt.round_finite(sa ^ (residual < 0), abs(residual))
    return bits, classify(fmt, bits) | flags
