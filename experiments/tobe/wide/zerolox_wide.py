"""Provisional W wire forms and execution semantics."""
from experiments.cpus.base import MASK, sx

from .encoding import (
    C_MASK, C_MOVE_BANKS, C_STATE_OPS, FP_FORMS, FP_OPS, TRANSFERS, WIDTHS, field,
)
from .zerolox_fp import Status, arithmetic, relation


FP_EXCEPTIONS = Status.INVALID | Status.DIVZERO | Status.OVERFLOW | Status.UNDERFLOW | Status.INEXACT
SELECT_TESTS = (
    (Status.EQUAL, False), (Status.EQUAL, True),
    (Status.LESS, False), (Status.GREATER, False),
    (Status.UNORDERED, False), (Status.CARRY, False),
    (Status.SIGNED_OVERFLOW, False), (Status.OVERFLOW, False),
)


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

    def read_chunk(self, reg, descriptor, signed):
        width, shift = self.span(descriptor)
        value = (self.registers[reg] >> shift) & ((1 << width) - 1)
        return sx(value, width) if signed else value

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
                return (machine.pc + 2 * sx(parcels[2], 16)) & MASK
            return None
        if op == 'cmov':
            self.condition_move(machine, left, second)
            return None

        right = (second >> 1) & 31
        dest = (second >> 6) & 31
        mode = ((second >> 11) << 1) | (second & 1)
        if op in FP_OPS:
            _, form = FP_FORMS[(first >> 6) - 0x120]
            if form == 'mixed':
                formats = (mode & 3, (mode >> 2) & 3, (mode >> 4) & 3)
                if max(formats) > 1:
                    raise ValueError('reserved FP format')
                condition = 0
            else:
                if mode >> 3:
                    raise ValueError('reserved uniform FP bits')
                formats = (form,) * 3
                condition = mode
            bits, flags = arithmetic(op, self.registers[left],
                                     self.registers[right], formats)
            self.registers[dest] = bits
            self.write_c(condition, flags)
            machine._u_exceptions |= int(flags & FP_EXCEPTIONS)
        elif op == 'bc':
            if left > 7:
                raise ValueError('reserved C branch bits')
            condition = bool(self.read_c(left) & (1 << (second >> 12)))
            if condition != bool(second & 0x800):
                return (machine.pc + 2 * sx(second, 11)) & MASK
        elif op == 'selw':
            test, invert = SELECT_TESTS[mode >> 3]
            condition = bool(self.read_c(mode & 7) & test) != invert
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
        a = self.read_chunk(left, a_size, signed)
        b = 0 if op in ('negw', 'absw') else self.read_chunk(right, b_size, signed)
        if op == 'cmpw':
            if dest or d_size or saturating:
                raise ValueError('reserved compare result')
            self.write_c(condition, relation(a, b))
            return

        carry = int(bool(self.read_c(carry_in) & Status.CARRY))
        if op in ('addw', 'adcw'):
            exact = a + b + carry
        elif op in ('subw', 'sbbw'):
            exact = a - b - carry
        elif op == 'negw':
            exact = -a
        else:
            exact = abs(a)
        width, shift = self.span(d_size)
        mask = (1 << width) - 1
        low, high = (-(1 << (width - 1)), (1 << (width - 1)) - 1) if signed else (0, mask)
        flags = Status(0)
        if not low <= exact <= high:
            flags = Status.SIGNED_OVERFLOW if signed else Status.CARRY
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
        self.write_c(condition, flags)
