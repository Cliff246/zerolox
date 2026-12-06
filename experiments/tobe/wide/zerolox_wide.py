"""Provisional W wire forms and execution semantics."""
from experiments.cpus.base import MASK, sx

from .encoding import (
    C_MASK, C_MOVE_BANKS, C_STATE_OPS, FP_COMPARES, FP_CONVERSIONS, FP_FORMS, FP_OPS,
    ROUNDED_MIX, TRANSFERS, WIDTHS, field,
)
from .zerolox_fp import (
    FORMATS, FP_RELATION, Status, arithmetic, compare_float, convert_float,
    float_to_integer, relation, scale,
)


FP_EXCEPTIONS = Status.INVALID | Status.DIVZERO | Status.OVERFLOW | Status.UNDERFLOW | Status.INEXACT
SELECT_TESTS = (
    (Status.EQUAL, False), (Status.EQUAL, True),
    (Status.LESS, False), (Status.GREATER, False),
    (Status.UNORDERED, False), (Status.CARRY, False),
    (Status.SIGNED_OVERFLOW, False), (Status.OVERFLOW, False),
)


def integer_result(op, left, right, carry):
    if op in ('addw', 'adcw'):
        return left + right + carry
    if op in ('subw', 'sbbw'):
        return left - right - carry
    if op == 'negw':
        return -left
    return abs(left)


class WideState:
    def __init__(self, bits):
        self.bits = bits
        self.mask = (1 << bits) - 1
        self.registers = [0] * 32
        self.conditions = [Status(0)] * 8

    def read_c(self, index):
        return Status(self.conditions[index] & C_MASK) if index else Status(0)

    def write_c(self, index, flags):
        if index:
            self.conditions[index] = Status(flags & C_MASK)

    def write_status(self, index, flags):
        self.write_c(index, flags)

    def read_status(self, index):
        return self.read_c(index)

    def compare_status(self, condition, flags, option, mask, full=False):
        self.write_status(condition, flags & mask)

    def condition_state(self, machine, op, condition):
        field(condition, 3)
        if op == 'cclr':
            self.write_c(condition, 0)
            return

        sp = machine.read_r(2)
        if op == 'cpush':
            address = (sp - 2) & MASK
            machine.check_mem(address, 2)
            machine.memory[address:address + 2] = self.read_c(condition).to_bytes(2, 'little')
            machine.registers[2] = address
        else:
            value = machine.read_mem(sp, 2)
            self.write_c(condition, value)
            machine.registers[2] = (sp + 2) & MASK

    def condition_move(self, machine, source, second):
        if second & ~0x00fe:
            raise ValueError('reserved C move bits')
        mode = second >> 6
        if mode >= len(C_MOVE_BANKS):
            raise ValueError('reserved C move direction')
        dest = (second >> 1) & 31
        dest_bank, source_bank = C_MOVE_BANKS[mode]
        if source_bank == 'c':
            value = self.read_c(field(source, 3))
        else:
            value = machine.read_r(source)
        if dest_bank == 'c':
            self.write_c(field(dest, 3), value)
        elif dest:
            machine.registers[dest] = int(value)

    def span(self, descriptor):
        code = descriptor & 7
        if code >= len(WIDTHS):
            raise ValueError('reserved chunk size')
        width = WIDTHS[code]
        shift = width if descriptor & 8 else 0
        if width + shift > self.bits:
            raise ValueError('chunk outside W register')
        return width, shift

    def read_chunk(self, reg, descriptor):
        width, shift = self.span(descriptor)
        value = (self.registers[reg] >> shift) & ((1 << width) - 1)
        return value, width

    def execute(self, machine, op, parcels):
        first = parcels[0]
        left = (first >> 1) & 31
        if op in TRANSFERS.values():
            dest = (first >> 6) & 31
            if op == 'movez':
                if dest:
                    machine.registers[dest] = self.registers[left] & MASK
            else:
                value = machine.read_r(left) if op == 'movein' else self.registers[left]
                self.registers[dest] = value & self.mask
            return None

        if op in C_STATE_OPS:
            self.condition_state(machine, op, left)
            return None
        if op == 'rdexc':
            if left:
                machine.registers[left] = machine._u_exceptions
            return None

        second = parcels[1]
        if op == 'bcm':
            if left & 1:
                raise ValueError('reserved C mask branch bit')
            matches = bool(self.read_c(left >> 2) & second)
            if matches != bool(left & 2):
                return machine.pc + 2 * sx(parcels[2], 16)
            return None
        if op == 'cmov':
            self.condition_move(machine, left, second)
            return None
        if op in FP_COMPARES:
            left_fmt, right_fmt = second & 3, (second >> 2) & 3
            if max(left_fmt, right_fmt) >= len(FORMATS):
                raise ValueError('reserved FP compare format')
            right, condition, option = (second >> 4) & 31, (second >> 9) & 7, second >> 12
            if op == 'fcmpm' and option:
                raise ValueError('reserved masked FP compare bits')
            flags = compare_float(self.registers[left], self.registers[right], left_fmt, right_fmt)
            mask = parcels[2] if op == 'fcmpm' else (C_MASK ^ int(FP_RELATION)) | option
            self.compare_status(condition, flags, option, mask, op == 'fcmpm')
            machine._u_exceptions |= int(flags & FP_EXCEPTIONS)
            return None

        right = (second >> 1) & 31
        dest = (second >> 6) & 31
        mode = ((second >> 11) << 1) | (second & 1)
        if op in FP_OPS:
            opcode = first >> 6
            rounding = (mode >> 3) & 3
            form = 'rounded' if opcode == ROUNDED_MIX[op] else FP_FORMS[opcode - 0x120][1]
            if form != 'mixed' and mode & 32:
                raise ValueError('reserved FP mode bit')
            if form == 'mixed':
                formats = (mode & 3, (mode >> 2) & 3, (mode >> 4) & 3)
                if max(formats) > 1:
                    raise ValueError('reserved FP format')
                condition = 0
                rounding = 0
            elif form == 'rounded':
                formats = (mode & 1, (mode >> 1) & 1, (mode >> 2) & 1)
                condition = 0
            else:
                formats = (form,) * 3
                condition = mode & 7
            bits, flags = arithmetic(op, self.registers[left],
                                     self.registers[right], formats, rounding)
            self.registers[dest] = bits
            self.write_status(condition, flags)
            machine._u_exceptions |= int(flags & FP_EXCEPTIONS)
        elif op in FP_CONVERSIONS:
            if right or mode >> 4:
                raise ValueError('reserved FP conversion bits')
            fmt, option, rounding = mode & 1, (mode >> 1) & 1, (mode >> 2) & 3
            if op == 'itof':
                value = machine.read_r(left)
                value = sx(value, 32) if option else value
                bits, flags = FORMATS[fmt].round_finite(value < 0, scale(abs(value), 0), rounding)
            elif op == 'ftoi':
                bits, flags = float_to_integer(self.registers[left], fmt, bool(option), rounding)
            else:
                bits, flags = convert_float(self.registers[left], fmt, option, rounding)
            if op == 'ftoi':
                if dest:
                    machine.registers[dest] = bits & MASK
            else:
                self.registers[dest] = bits
            machine._u_exceptions |= int(flags & FP_EXCEPTIONS)
        elif op == 'bc':
            if left > 7:
                raise ValueError('reserved C branch bits')
            condition = bool(self.read_c(left) & (1 << (second >> 12)))
            if condition != bool(second & 0x800):
                return machine.pc + 2 * sx(second, 11)
        elif op == 'selw':
            test, invert = SELECT_TESTS[mode >> 3]
            condition = bool(self.read_status(mode & 7) & test) != invert
            self.registers[dest] = self.registers[left if condition else right]
        elif op in ('ldw', 'stw'):
            size = 1 << ((second >> 9) & 3)
            offset = ((second >> 11) << 4) | (((second >> 6) & 7) << 1) | (second & 1)
            address = (machine.read_r(left) + sx(offset, 9)) & MASK
            if op == 'ldw':
                self.registers[right] = machine.read_mem(address, size)
            else:
                machine.check_mem(address, size)
                value = self.registers[right] & ((1 << (8 * size)) - 1)
                machine.memory[address:address + size] = value.to_bytes(size, 'little')
        else:
            if second & 0xc000:
                raise ValueError('reserved integer bits')
            self.integer(op, left, right, dest, (second >> 11) & 7,
                         parcels[2] | ((second & 1) << 16))
        return None

    def integer(self, op, left, right, dest, condition, mode):
        a_size, b_size, d_size = (mode & 15, (mode >> 4) & 15, (mode >> 8) & 15)
        signed, saturating, carry_in = bool(mode & 0x1000), bool(mode & 0x2000), mode >> 14
        if carry_in and op not in ('adcw', 'sbbw'):
            raise ValueError('reserved carry input')
        if op in ('negw', 'absw') and (right or b_size):
            raise ValueError('reserved unary operand')
        a, a_width = self.read_chunk(left, a_size)
        b, b_width = (0, 1) if op in ('negw', 'absw') else self.read_chunk(right, b_size)
        signed_a, signed_b = sx(a, a_width), sx(b, b_width)
        if op == 'cmpw':
            if dest or d_size or saturating:
                raise ValueError('reserved compare result')
            self.write_status(condition, relation(signed_a, signed_b) if signed else relation(a, b))
            return

        carry = int(bool(self.read_status(carry_in) & Status.CARRY))
        unsigned_result = integer_result(op, a, b, carry)
        signed_result = integer_result(op, signed_a, signed_b, carry)
        width, shift = self.span(d_size)
        mask = (1 << width) - 1
        signed_low, signed_high = -(1 << (width - 1)), (1 << (width - 1)) - 1
        flags = Status(0)
        if not 0 <= unsigned_result <= mask:
            flags |= Status.CARRY
        if not signed_low <= signed_result <= signed_high:
            flags |= Status.SIGNED_OVERFLOW
        exact = signed_result if signed else unsigned_result
        low, high = (signed_low, signed_high) if signed else (0, mask)
        result = min(high, max(low, exact)) if saturating else exact
        bits = result & mask
        final = sx(bits, width) if signed else bits
        flags |= relation(final, 0)
        if final == 0:
            flags |= Status.ZERO
        if final < 0:
            flags |= Status.NEGATIVE
        old = self.registers[dest] & self.mask
        self.registers[dest] = (old & ~(mask << shift)) | (bits << shift)
        self.write_status(condition, flags)
