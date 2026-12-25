"""Experimental C v2 and additional scalar W execution semantics."""
from enum import IntFlag
from experiments.cpus.base import sx, MASK
from .encoding import WIDTHS
from .encoding_v2 import BINARY_FP, UNARY_FP, DRAFT_INTEGER, FORMS, WIDTHS_EXT, GUARD_OPS, FP_GUARDS, Q_GUARDS, MOV_POST, q_width_fraction, decode
from .zerolox_fp import unary_fp, binary_fp, divide, square_root, Status, arithmetic, compare_float, fused_multiply_add, relation, divide_mixed, square_root_mixed, reciprocal_mixed, FORMATS, classify, round_up
from .zerolox_wide import WideState, FP_EXCEPTIONS, integer_result

class Condition(IntFlag):
    P0=1; P1=2; P2=4; P3=8
    LESS=16; EQUAL=32; GREATER=64; UNORDERED=128
    ZERO=256; NEGATIVE=512; CARRY=1024; SIGNED_OVERFLOW=2048
    NAN=4096; INF=8192; SUBNORMAL=16384; INEXACT=32768
    # Contextual aliases are restricted to the descriptive upper 12 bits.
    # All four predicate bits have a common meaning in every context.
    FP_INVALID=ZERO; FP_DIVZERO=NEGATIVE
    FP_OVERFLOW=CARRY; FP_UNDERFLOW=SIGNED_OVERFLOW
    Q_OVERFLOW=SIGNED_OVERFLOW; Q_SATURATED=Q_OVERFLOW; Q_INEXACT=INEXACT


def fp_condition(flags):
    common = flags & (Status.LESS | Status.EQUAL | Status.GREATER |
                      Status.UNORDERED | Status.NAN | Status.INF | Status.SUBNORMAL | Status.INEXACT)
    result = Condition(int(common) << 4)
    for src, dst in ((Status.INVALID, Condition.FP_INVALID),
                     (Status.DIVZERO, Condition.FP_DIVZERO),
                     (Status.OVERFLOW, Condition.FP_OVERFLOW),
                     (Status.UNDERFLOW, Condition.FP_UNDERFLOW)):
        if flags & src:
            result |= dst
    return result

def group_hit(flags, selector):
    return bool((flags >> (4*(selector>>4))) & (selector & 15))

def pattern(flags, care, expected):
    return (flags & care) == (expected & care)

def truth(table, *bits):
    return bool(table & (1 << sum(int(b)<<i for i,b in enumerate(bits))))

class WideStateV2(WideState):
    def __init__(self, bits):
        super().__init__(bits)
        self.conditions = [Condition(0)]*8

    def read_c(self, index):
        return Condition(self.conditions[index] & 0xffff) if index else Condition(0)

    def write_c(self, index, flags):
        if index:
            self.conditions[index] = Condition(flags & 0xffff)

    def write_status(self, index, flags):
        # A descriptive writer replaces condition groups, clearing predicates.
        self.write_c(index, (int(flags) & 0xff)<<4)

    def write_fp_status(self, index, flags):
        self.write_c(index, fp_condition(flags))

    def write_q_status(self, index, flags):
        # Q shares the integer condition positions, plus fractional inexact.
        # Overflow means the rounded value does not fit, independently of sat.
        self.write_c(index, (int(flags) & 0x8ff) << 4)

    def read_status(self, index):
        return Status(int(self.read_c(index))>>4)

    def compare_status(self, condition, flags, option, mask, full=False):
        # fcmpm masks architectural v2 C bits; U still receives original flags.
        if full:
            self.write_c(condition, fp_condition(flags) & mask)
        else:
            self.write_fp_status(condition, flags & (mask | FP_EXCEPTIONS))

    def predicates(self, c, primary, *extras):
        value = int(primary) | sum(int(b)<<(i+1) for i,b in enumerate(extras))
        self.write_c(c, (int(self.read_c(c)) & 0xfff0) | value)

    def width(self, code):
        width=WIDTHS_EXT[code]
        if width > self.bits:
            raise ValueError('width outside W register')
        return width

    def integer_value(self, reg, width, signed):
        val=self.registers[reg] & ((1<<width)-1)
        return sx(val,width) if signed else val

    def descriptor(self, reg, desc):
        return self.integer_value(reg,self.width(desc&7),desc>>3)

    def compare(self, machine, a,b, af,bf, mask, floating):
        if floating:
            flags=compare_float(self.registers[a],self.registers[b],af,bf)
            machine._u_exceptions |= int(flags & FP_EXCEPTIONS)
        else:
            flags=relation(a,b)
        return bool(flags & mask)

    def execute(self,machine,op,parcels):
        if op not in FORMS:
            if op=='selw' and (parcels[1]>>13)==7:
                # Selector 7 explicitly interprets the producer as FP.
                a = parcels[0] >> 1 & 31
                b = parcels[1] >> 1 & 31
                d = parcels[1] >> 6 & 31
                c = ((parcels[1] >> 11) << 1 | (parcels[1] & 1)) & 7
                self.registers[d] = self.registers[a if self.read_c(c) & Condition.FP_OVERFLOW else b]
                return None
            return super().execute(machine,op,parcels)
        v=decode(op,parcels)
        if op == 'movwt':
            aw, dw = (self.width(v[k] & 7) for k in ('ad', 'dd'))
            src = self.integer_value(v['a'], aw, False)
            signed_src = sx(src, aw)
            mask = (1 << dw) - 1
            raw = (signed_src if v['ad'] & 8 else src) & mask
            result = sx(raw, dw) if v['dd'] & 8 else raw
            flags = relation(result, 0)
            if result == 0:
                flags |= Status.ZERO
            if result < 0:
                flags |= Status.NEGATIVE
            if src > mask:
                flags |= Status.CARRY
            if not -(1 << (dw-1)) <= signed_src < (1 << (dw-1)):
                flags |= Status.SIGNED_OVERFLOW
            self.write_result(v['d'], raw, mask)
            self.write_status(v['c'], flags)
            return
        if op in ('ldsw', 'ldwx', 'stwx'):
            width = WIDTHS[v['width']] if op == 'ldsw' else self.width(v['width'])
            size = width // 8
            address = (machine.read_r(v['base']) + sx(v['disp'], 9 if op == 'ldsw' else 16)) & MASK
            if op == 'stwx':
                machine.check_mem(address, size)
                raw = self.registers[v['a']] & ((1 << width) - 1)
                machine.memory[address:address+size] = raw.to_bytes(size, 'little')
            else:
                raw = machine.read_mem(address, size)
                if op == 'ldsw' or v['signed']:
                    raw = sx(raw, width)
                self.registers[v['d']] = raw & self.mask
            return
        if op in ('funary', 'fbinary'):
            if op == 'funary':
                if v['action'] >= len(UNARY_FP) or v['rm'] > 4:
                    raise ValueError('reserved unary FP control')
                name = UNARY_FP[v['action']]
                if name == 'fround' and v['rm'] == 4:
                    raise ValueError('fround requires explicit rounding')
                rounding = machine.u_rounding if v['rm'] == 4 else v['rm']
                bits, flags = unary_fp(name, self.registers[v['a']], v['fmt'], rounding)
            else:
                bits, flags = binary_fp(BINARY_FP[v['action']], self.registers[v['a']],
                                        self.registers[v['b']], v['fmt'])
            self.registers[v['d']] = bits
            self.write_fp_status(v['c'], flags)
            machine._u_exceptions |= int(flags & FP_EXCEPTIONS)
            return
        if op in ('fdiv', 'fsqrt'):
            operand = self.registers[v['a']]
            if op == 'fdiv':
                bits, flags = divide(operand, self.registers[v['b']], v['fmt'], v['rounding'])
            else:
                if parcels[1] & 0xf001:
                    raise ValueError('reserved fsqrt payload bits')
                bits, flags = square_root(operand, v['fmt'], v['rounding'])
            self.registers[v['d']] = bits
            self.write_fp_status(v['c'], flags)
            machine._u_exceptions |= int(flags & FP_EXCEPTIONS)
            return
        if op in MOV_POST:
            self.mov_post(machine, op, v)
            return
        if op in Q_GUARDS:
            self.q_guard(machine, v, *Q_GUARDS[op])
            return
        if op in FP_GUARDS:
            self.fp_guard(machine, v, *FP_GUARDS[op])
            return
        if op in DRAFT_INTEGER:
            self.draft_integer(v, *DRAFT_INTEGER[op])
            return
        if op in ('faddpos', 'fmulpost', 'faddpost'):
            fmt = v['fmt']
            a, b = (self.registers[v[k]] for k in ('a', 'b'))
            kind = 'fmul' if op == 'fmulpost' else 'fadd'
            raw, flags = arithmetic(kind, a, b, (fmt, fmt, fmt), v['rounding'])
            bound = 0 if op == 'faddpos' else self.registers[v['e']]
            cmp_flags = compare_float(raw, bound, fmt, fmt)
            hit = bool(cmp_flags & v.get('rel', Status.LESS))
            replacement = 0 if op == 'faddpos' else self.registers[v['f']]
            action = v.get('action', 0)
            if action == 3:
                raise ValueError('reserved FP POST action')
            if action == 1:
                replacement = raw ^ (1 << ((32 << fmt) - 1))
            # KEEP is a true no-write result, never an old-D merge.
            if not (hit and action == 2):
                self.registers[v['d']] = (replacement if hit else raw) & ((1 << (32 << fmt)) - 1)
            self.write_c(v['c'], fp_condition(flags | (cmp_flags & FP_EXCEPTIONS)) | int(hit))
            machine._u_exceptions |= int((flags | cmp_flags) & FP_EXCEPTIONS)
            return
        if op == 'qcmpw':
            # Uniform signed Q values share a binary point, so ordering
            # compares raw signed integers at the selected storage width.
            width, _ = q_width_fraction(v['type'])
            a, b = (self.integer_value(v[k], width, True) for k in ('a', 'b'))
            self.write_q_status(v['c'], relation(a, b))
            return
        if op in ('qmul15', 'qmul15post'):
            product = self.integer_value(v['a'], 16, True) * self.integer_value(v['b'], 16, True)
            whole, rem = divmod(product, 1 << 15)
            rounded = whole + int(rem > 16384 or (rem == 16384 and whole & 1))
            result = min(32767, max(-32768, rounded))
            flags = relation(result, 0)
            if result <= 0:
                flags |= Status.ZERO if result == 0 else Status.NEGATIVE
            if result != rounded:
                flags |= Status.SIGNED_OVERFLOW
            if rem:
                flags |= Status.INEXACT
            # Apply corrections to the already rounded and saturated Q15 result.
            action = v.get('action')
            if action == 0:  # Widen signed Q15 to a whole W register.
                self.registers[v['d']] = result & self.mask
            else:
                if action == 1:
                    result = min(32767, abs(result))
                elif action == 2:
                    result = max(0, result)
                # Saturation KEEP leaves the entire old register untouched.
                if not (action == 3 and result != rounded):
                    self.write_result(v['d'], result, 65535)
            self.write_q_status(v['c'], flags)
            return
        if op in ('fma', 'fmamix', 'ffused'):
            formats = ((v['fmt'],) * 4 if op == 'fma' else
                       tuple(v[key] for key in ('af', 'bf', 'ef', 'df')))
            if any(fmt > 1 for fmt in formats):
                raise ValueError('reserved FMA format')
            a, b, e = (self.registers[v[key]] for key in ('a', 'b', 'e'))
            signs = v.get('signs', 0)
            if signs & 2:
                a ^= 1 << ((32 << formats[0]) - 1)
            if signs & 1:
                e ^= 1 << ((32 << formats[2]) - 1)
            rm = v.get('rm', v.get('rounding', 4))
            if rm > 4:
                raise ValueError('reserved fused rounding mode')
            rounding = machine.u_rounding if rm == 4 else rm
            bits, flags = fused_multiply_add(a, b, e, formats, rounding)
            self.registers[v['d']] = bits
            self.write_fp_status(v.get('c', 0), flags)
            machine._u_exceptions |= int(flags & FP_EXCEPTIONS)
            return
        c=v['c']
        if op in ('addkeepw', 'subkeepw', 'addpostx', 'subpostx'):
            self.integer_post(op, v)
        elif op in ('mullowu','mulhiwu','divwu','remwu'):
            operation = op[:-2]
            raw, mask, flags = self.product_division_result(
                v, operation, [WIDTHS[v['width']]] * 3, [v['signed']] * 3)
            if raw is not None:
                self.write_result(v['d'], raw, mask)
            self.write_status(c, flags)
        elif op in ('addwu','subwu','negwu','abswu','cmpwu'):
            short=op[:-1]
            a,b,d,w,s=(v[k] for k in ('a','b','d','width','signed'))
            unary=short in ('negw','absw')
            if unary and b or short=='cmpw' and d:
                raise ValueError('reserved uniform operand')
            mode=w | ((0 if unary else w)<<4) | ((0 if short=='cmpw' else w)<<8) | (s<<12)
            self.integer(short,a,b,d,c,mode)
        elif op in ('pchainw','pchainf'):
            regs=[v[k] for k in ('a','b','e','f')]
            if op=='pchainw':
                width=self.width(v['width'])
                vals=[self.integer_value(r,width,v['signed']) for r in regs]
                bits=[bool(relation(a,b)&v['rel']) for a,b in zip(vals,vals[1:])]
            else:
                bits=[self.compare(machine,a,b,v['fmt'],v['fmt'],v['rel'],True)
                      for a,b in zip(regs,regs[1:])]
            self.predicates(c,all(bits),*bits)
        elif op.startswith('pcmp'):
            floating=op.endswith('f')
            a,b=v['a'],v['b']
            pairs=[(a,b)]
            if 'e' in v:
                pairs.append((v['e'],v['f']) if 'f' in v else
                             (b if v['adjacent'] else a,v['e']))
            if floating:
                # Format belongs to operand position, not register identity.
                fa=v.get('af',v.get('fmt')); fb=v.get('bf',v.get('fmt'))
                first=self.compare(machine,a,b,fa,fb,v.get('r1',v.get('rel')),True)
                if 'e' in v:
                    second=self.compare(machine,*pairs[1],
                        fb if v.get('adjacent') else fa if 'f' not in v else v['fmt'],
                        v.get('ef',v.get('fmt')),v['r2'],True)
            else:
                if 'ad' in v:
                    ia,ib=self.descriptor(a,v['ad']),self.descriptor(b,v['bd'])
                    first=bool(relation(ia,ib)&v['rel'])
                else:
                    width=(WIDTHS[v['width']] if op=='pcmpw' else self.width(v['width']))
                    def val(r):return self.integer_value(r,width,v['signed'])
                    first=bool(relation(val(a),val(b))&v.get('r1',v.get('rel')))
                    if 'e' in v:
                        second=bool(relation(*(val(r) for r in pairs[1]))&v['r2'])
            if 'cs' in v:
                second=group_hit(self.read_c(v['cs']),v['sel'])
                self.predicates(c,truth(v['truth'],first,second),first,second)
            elif 'e' in v:
                self.predicates(c,truth(v['truth'],first,second),first,second)
            else:
                self.predicates(c,first)
        elif op=='pbool3':
            bits=[bool(self.read_c(v[k]) & (1<<v[k+'i'])) for k in ('a','b','e')]
            self.predicates(c,truth(v['truth'],*bits),*bits)
        elif op=='pbool2m':
            bits=[group_hit(self.read_c(v[k]),v[k+'i']) for k in ('a','b')]
            self.predicates(c,truth(v['truth'],*bits),*bits)
        elif op in ('selp','selm','selpat','bcmg','bcpat'):
            flags=self.read_c(c)
            if 'bit' in v:
                hit=bool(flags & (1<<v['bit']))
            elif 'sel' in v:
                hit=group_hit(flags,v['sel'])
            else:
                hit=pattern(flags,v['care'],v['expected'])
            hit=hit != bool(v['invert'])
            if 'disp' in v:
                if hit:return machine.pc+2*sx(v['disp'],16)
            else:
                self.registers[v['d']]=self.registers[v['a'] if hit else v['b']] & self.mask
        elif op=='bitguardw':
            if v['op']>=len(GUARD_OPS):
                raise ValueError('reserved guarded operation')
            self.width(v['width'])  # malformed width faults even when skipped
            if not group_hit(self.read_c(v['cs']),v['sel']):
                self.bitop(GUARD_OPS[v['op']],v)
        else:
            self.bitop(op,v)

    def mov_post(self, machine, op, v):
        mode, selector, action, kind = (v[k] for k in ('mode','sel','action','type'))
        if action == 3 or (mode == 0 and selector > 15) or (mode == 1 and v['e']):
            raise ValueError('reserved MOV-POST control')
        a, e, f = (self.registers[v[k]] for k in ('a','e','f'))
        if op == 'fmovpost':
            if kind > 1:
                raise ValueError('reserved FP MOV-POST format')
            fmt = FORMATS[kind]
            mask = (1 << fmt.bits)-1
            raw = a & mask
            flags = classify(fmt, raw)
            compared = compare_float(raw, e, kind, kind) if mode == 0 else Status(0)
            # A raw move or sign flip is not an arithmetic exception;
            # an actual comparison may signal invalid for a signaling NaN.
            flags |= compared & FP_EXCEPTIONS
            status = fp_condition(flags)
            negative = raw ^ (1 << (fmt.bits-1))
        else:
            if op == 'qmovpost':
                width, _ = q_width_fraction(kind)
                signed = True
            else:
                width, signed = self.width(kind & 7), bool(kind & 8)
            mask = (1 << width)-1
            raw = a & mask
            value = sx(raw,width) if signed else raw
            bound = sx(e & mask,width) if signed else e & mask
            compared = relation(value,bound) if mode == 0 else Status(0)
            flags = relation(value,0)
            if value == 0:
                flags |= Status.ZERO
            if value < 0:
                flags |= Status.NEGATIVE
            status = Condition(int(flags) << 4)
            negative = -value
            if op == 'qmovpost':
                # Follow the existing saturating Q arithmetic policy.
                limit = 1 << (width-1)
                negative = min(limit-1, max(-limit, negative))
        hit = group_hit(status,selector) if mode else bool(compared & selector)
        if not (hit and action == 2):
            result = (f if action == 0 else negative) if hit else raw
            if op == 'fmovpost':
                self.registers[v['d']] = result & mask
            else:
                self.write_result(v['d'],result,mask)
        self.write_c(v['c'],status | int(hit))
        if op == 'fmovpost':
            machine._u_exceptions |= int(flags & FP_EXCEPTIONS)

    def q_guard(self, machine, v, operation, family):
        width, frac = q_width_fraction(v['type'])
        if v['rm'] > 4:
            raise ValueError('reserved Q rounding mode')
        source = self.read_c(v['cs'])
        hit = (bool(source & (1 << v['bit'])) if family == 'gp'
               else group_hit(source, v['sel']))
        if hit == bool(v['invert']):
            return
        a, b = (self.integer_value(v[k], width, True) for k in ('a','b'))
        if operation == 'qdiv' and b == 0:
            # Like integer division, there is no numerical result.
            status = Condition.UNORDERED
        else:
            rm = machine.u_rounding if v['rm'] == 4 else v['rm']
            numerator, denominator = ((a*b, 1 << frac) if operation == 'qmul'
                                      else (a << frac, b))
            negative = (numerator < 0) != (denominator < 0)
            q, r = divmod(abs(numerator), abs(denominator))
            magnitude = q + int(round_up(q, r, abs(denominator), negative, rm))
            exact = -magnitude if negative else magnitude
            mask = (1 << width)-1
            limit = 1 << (width-1)
            raw = self.narrow_integer(exact, width, True, v['sat'])
            value = sx(raw,width)
            flags = relation(value,0)
            if value == 0:
                flags |= Status.ZERO
            if value < 0:
                flags |= Status.NEGATIVE
            if not -limit <= exact < limit:
                flags |= Status.SIGNED_OVERFLOW
            if r:
                flags |= Status.INEXACT
            # There is no independent unsigned carry in these signed-only
            # rescaled operations. Q arithmetic never changes sticky FP U.
            status = Condition(int(flags) << 4)
            self.write_result(v['d'],raw,mask)
        if family == 'gc':
            status |= int(group_hit(status,v['outsel']))
        self.write_c(v['c'],status)

    def fp_guard(self, machine, v, operation, family):
        # Validate the encoding even if the runtime guard would skip.
        unary = operation in ('fsqrt', 'frecip', 'frsqrt')
        if any(v[k] > 1 for k in ('af','bf','df')) or v['rm'] > 4:
            raise ValueError('reserved FP guard format or rounding mode')
        if unary and (v['b'] or v['bf']):
            raise ValueError('reserved unary FP guard operand')
        old = self.read_c(v['cs'])
        hit = (bool(old & (1 << v['bit'])) if family == 'gp'
               else group_hit(old, v['sel']))
        if hit == bool(v['invert']):
            return
        a, b = (self.registers[v[k]] for k in ('a','b'))
        af, bf, df = (v[k] for k in ('af','bf','df'))
        rm = machine.u_rounding if v['rm'] == 4 else v['rm']
        if operation == 'fdiv':
            bits, flags = divide_mixed(a, b, (af,bf,df), rm)
        elif operation == 'frecip':
            bits, flags = reciprocal_mixed(a, af, df, rm)
        elif operation in ('fsqrt','frsqrt'):
            bits, flags = square_root_mixed(a, af, df, rm, reciprocal=operation == 'frsqrt')
        else:
            bits, flags = arithmetic(operation, a, b, (af,bf,df), rm)
        status = fp_condition(flags)
        if family == 'gc':
            status |= int(group_hit(status, v['outsel']))
        self.registers[v['d']] = bits
        self.write_c(v['c'], status)
        machine._u_exceptions |= int(flags & FP_EXCEPTIONS)

    def product_division_result(self, v, operation, widths, signs):
        aw, bw, dw = widths
        a = self.integer_value(v['a'], aw, False)
        b = self.integer_value(v['b'], bw, False)
        sa, sb = sx(a, aw), sx(b, bw)
        mask = (1 << dw) - 1
        limit = 1 << (dw - 1)
        if operation in ('div', 'rem') and b == 0:
            # No numerical result: preserve D and report UNORDERED in C.
            return None, mask, Status.UNORDERED

        def calc(x, y):
            if operation in ('mullo', 'mulhi'):
                return x * y
            # Integer-only truncation toward zero, even for 128-bit operands.
            q = abs(x) // abs(y)
            if (x < 0) != (y < 0):
                q = -q
            return q if operation == 'div' else x - q*y

        unsigned = calc(a, b)
        signed = calc(sa, sb)
        exact = calc(sa if signs[0] else a, sb if signs[1] else b)
        # A mixed product is partitioned at the destination chunk width.
        selected = exact >> (dw if operation == 'mulhi' else 0)
        raw = self.narrow_integer(selected, dw, signs[2], v.get('sat', 0))
        value = sx(raw, dw) if signs[2] else raw
        flags = relation(value, 0)
        if value == 0:
            flags |= Status.ZERO
        if value < 0:
            flags |= Status.NEGATIVE
        if not 0 <= unsigned <= mask:
            flags |= Status.CARRY
        if not -limit <= signed < limit:
            flags |= Status.SIGNED_OVERFLOW
        return raw, mask, flags

    def integer_post(self, op, v):
        if 'width' in v:
            widths = [WIDTHS[v['width']]] * 3
            signs = [v['signed']] * 3
        else:
            descriptors = [v[key] for key in ('ad', 'bd', 'dd')]
            widths = [self.width(desc & 7) for desc in descriptors]
            signs = [desc >> 3 for desc in descriptors]
        operation = 'sub' if op.startswith('sub') else 'add'
        wrapped, mask, flags, hit = self.typed_result(v, operation, widths, signs)
        dest = v['d']
        # Compact KEEP on range failure is an actual no-write. A mixed
        # replacement explicitly consumes the selected-width bits of E.
        if not hit or 'e' in v:
            chosen = self.registers[v['e']] if hit else wrapped
            self.write_result(dest, chosen, mask)
        self.write_c(v['c'], (int(flags) << 4) | int(hit))

    def write_result(self, dest, value, mask):
        """Commit a full register; the narrow result is zero-extended."""
        self.registers[dest] = value & mask & self.mask

    @staticmethod
    def narrow_integer(exact, width, signed, saturating):
        mask = (1 << width) - 1
        if saturating:
            low, high = (-(1 << (width-1)), (1 << (width-1))-1) if signed else (0, mask)
            exact = min(high, max(low, exact))
        return exact & mask

    def typed_result(self, v, operation, widths, signs):
        aw, bw, dw = widths
        a = self.integer_value(v['a'], aw, False)
        b = self.integer_value(v['b'], bw, False)
        signed_a, signed_b = sx(a, aw), sx(b, bw)
        def combine(left, right):
            return integer_result(operation + 'w', left, right, 0)
        exact = combine(signed_a if signs[0] else a, signed_b if signs[1] else b)
        mask = (1 << dw) - 1
        limit = 1 << (dw - 1)
        low, high = (-limit, limit - 1) if signs[2] else (0, mask)
        hit = not low <= exact <= high
        wrapped = self.narrow_integer(exact, dw, signs[2], v.get('sat', 0))
        value = sx(wrapped, dw) if signs[2] else wrapped
        flags = relation(value, 0)
        if value == 0:
            flags |= Status.ZERO
        if value < 0:
            flags |= Status.NEGATIVE
        if not 0 <= combine(a, b) <= mask:
            flags |= Status.CARRY
        if not -limit <= combine(signed_a, signed_b) < limit:
            flags |= Status.SIGNED_OVERFLOW
        return wrapped, mask, flags, hit

    def draft_integer(self, v, operation, family):
        if operation in ('neg', 'abs') and (v['b'] or v.get('bd', 0)):
            raise ValueError('reserved unary operand')
        if family == 'postcmp':
            if v['action'] == 3:
                raise ValueError('reserved POST action')
            widths = [WIDTHS[v['width']]] * 3
            signs = [v['signed']] * 3
        else:
            desc = [v[k] for k in ('ad','bd','dd')]
            widths = [self.width(n & 7) for n in desc]
            signs = [n >> 3 for n in desc]
            source = self.read_c(v['cs'])
            test = (bool(source & (1 << v['bit'])) if family == 'gp'
                    else group_hit(source, v['sel']))
            if test == bool(v['invert']):
                return
        if operation in ('mullo', 'mulhi', 'div', 'rem'):
            raw, mask, flags = self.product_division_result(v, operation, widths, signs)
        else:
            raw, mask, flags, _ = self.typed_result(v, operation, widths, signs)
        status = int(flags) << 4
        hit = False
        if family == 'postcmp':
            value = sx(raw, widths[2]) if signs[2] else raw
            bound = self.integer_value(v['e'], widths[2], signs[2])
            hit = bool(relation(value, bound) & v['rel'])
            if hit:
                # The correction itself is still destination-width. KEEP
                # writes no W bits; C flags still describe the candidate.
                if v['action'] == 0:
                    raw = self.registers[v['f']]
                elif v['action'] == 1:
                    raw = -raw
                else:
                    raw = None
        elif family == 'gc':
            hit = group_hit(status, v['outsel'])
        if raw is not None:
            self.write_result(v['d'], raw, mask)
        self.write_c(v['c'], status | int(hit))

    def bitop(self,op,v):
        w=self.width(v['width']); m=(1<<w)-1
        a=self.registers[v['a']] & m
        # Counts are unsigned full-register values, not truncated to width.
        raw_b=self.registers[v['b']] & self.mask if 'b' in v else 0
        b=raw_b&m
        c=v['c']
        if op=='btstw':
            self.predicates(c,raw_b<w and bool(a & (1<<raw_b)))
            return
        if op=='masktstw':
            if v['test']==3:raise ValueError('reserved mask test')
            self.predicates(c,(bool(a&b),(a&b)==b,not(a&b))[v['test']])
            return
        if op=='andw':r=a&b
        elif op=='orw':r=a|b
        elif op=='xorw':r=a^b
        elif op=='notw':r=~a
        elif op=='andnw':r=a&~b
        elif op=='ornw':r=a|~b
        elif op=='xnorw':r=~(a^b)
        elif op=='shlw':r=a<<raw_b if raw_b<w else 0
        elif op=='shrw':r=a>>raw_b if raw_b<w else 0
        elif op=='sarw':r=sx(a,w)>>min(raw_b,w)
        elif op in ('rolw','rorw'):
            n=raw_b%w if op=='rolw' else (-raw_b)%w
            r=(a<<n)|(a>>(w-n))
        elif op=='clzw':r=w-a.bit_length()
        elif op=='ctzw':r=(a&-a).bit_length()-1 if a else w
        elif op=='popcntw':r=a.bit_count()
        elif op=='clsw':r=w-(a^(m if a>>(w-1) else 0)).bit_length()-1
        elif op=='revbitw':r=int(f'{a:0{w}b}'[::-1],2)
        elif op=='revbytew':r=int.from_bytes(a.to_bytes(w//8,'little'),'big')
        elif op in ('bsetw','bclrw','btogw','bgetw'):
            bit=1<<raw_b if raw_b<w else 0
            r={'bsetw':a|bit,'bclrw':a&~bit,'btogw':a^bit,'bgetw':int(bool(a&bit))}[op]
        elif op in ('bfextw','bfinsw'):
            start=v['start']; n=max(0,min(v['length'],w-start)); mask=(1<<n)-1
            if op=='bfextw':
                r=(a>>start)&mask
                if n and v['signed']:r=sx(r,n)
            else:r=(a&~(mask<<start))|((b&mask)<<start)
        elif op=='fshw':
            count=self.registers[v['e']] & self.mask
            n=count%w
            if v['direction']:r=(a>>n)|(b<<(w-n))
            else:r=(a<<n)|(b>>(w-n))
        elif op=='log3w':
            e=self.registers[v['e']]&m
            r=sum(int(truth(v['truth'],a>>i&1,b>>i&1,e>>i&1))<<i for i in range(w))
        elif op in ('clmullow','clmulhiw'):
            r=0
            for i in range(w):
                if b>>i&1:r^=a<<i
            if op=='clmulhiw':r>>=w
        elif op in ('bdepositw','bcompressw'):
            r=0;j=0
            for i in range(w):
                if b>>i&1:
                    r|=((a>>j&1)<<i) if op=='bdepositw' else ((a>>i&1)<<j)
                    j+=1
        else:raise ValueError('unknown bit operation')
        r &= m
        d=v['d']
        self.write_result(d,r,m)
        flags=Status.ZERO if not r else Status.NEGATIVE if r>>(w-1) else Status(0)
        flags |= relation(sx(r,w),0)
        self.write_status(c,flags)
