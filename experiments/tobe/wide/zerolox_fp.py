"""FP32/FP64 arithmetic for the W bench, using exact rational intermediates."""
from dataclasses import dataclass
from enum import IntFlag
from fractions import Fraction


class Status(IntFlag):
    LESS = 1 << 0
    EQUAL = 1 << 1
    GREATER = 1 << 2
    UNORDERED = 1 << 3
    NAN = 1 << 4
    INF = 1 << 5
    ZERO = 1 << 6
    NEGATIVE = 1 << 7
    SUBNORMAL = 1 << 8
    INVALID = 1 << 9
    DIVZERO = 1 << 10
    OVERFLOW = 1 << 11
    UNDERFLOW = 1 << 12
    INEXACT = 1 << 13
    CARRY = 1 << 14
    SIGNED_OVERFLOW = 1 << 15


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

    def round_finite(self, sign, value):
        if not value:
            return self.pack(sign), Status(0)
        exponent = value.numerator.bit_length() - value.denominator.bit_length()
        if value < scale(1, exponent):
            exponent -= 1
        quantum = max(1 - self.bias, exponent) - self.fraction_bits
        scaled = value / scale(1, quantum)
        significand, remainder = divmod(scaled.numerator, scaled.denominator)
        twice = 2 * remainder
        if twice > scaled.denominator or twice == scaled.denominator and significand & 1:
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
            return self.pack(sign, self.exponent_mask), Status.OVERFLOW | Status.INEXACT
        return self.pack(sign, exponent + self.bias, significand - implicit), flags


def scale(value, exponent):
    if exponent >= 0:
        return Fraction(value << exponent)
    return Fraction(value, 1 << -exponent)


FORMATS = (BinaryFormat(32, 8, 23), BinaryFormat(64, 11, 52))


def classify(fmt, bits):
    sign, kind, _ = fmt.unpack(bits)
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


def arithmetic(op, left, right, formats):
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
        bits = dest_format.pack(False, dest_format.exponent_mask,
                                1 << (dest_format.fraction_bits - 1))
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
            sign = value < 0 or (not value and left_sign and right_sign)
        bits, flags = dest_format.round_finite(sign, abs(value))
    return bits, classify(dest_format, bits) | flags
