"""Provisional ZLX-3 v2 wire inventory (not a published ISA allocation).

Payload fields are listed in source order, packed from the first parcel F
slot, then F/S/T/X in each later parcel. Unused payload bits must be zero.
"""
from dataclasses import dataclass
from .encoding import WIDE_OPS, field

@dataclass(frozen=True)
class Form:
    opcode: int
    parcels: int
    fields: tuple

    def __post_init__(self):
        assert sum(n for _, n in self.fields) <= 16*self.parcels-11

# Provisional 2008 W128 allocations. Paired forms retain the original
# layout with fmt=0 for binary16 and fmt=1 for binary128.
RESERVED_FP_2008 = {
    0x191: 'fadd.f16/f128',
    0x193: 'fsub.f16/f128',
    0x195: 'fmul.f16/f128',
    0x197: 'fma.f16/f128',
    0x198: 'fdiv.f16/f128',
    0x199: 'fsqrt.f16/f128',
    0x19a: 'faddpos.f16/f128',
    0x19b: 'fmulpost.f16/f128',
    0x19c: 'pcmp4f.f16/f128',
    0x19d: 'pchainf.f16/f128',
    0x19e: 'itof.f16/f128',
    0x19f: 'ftoi.f16/f128',
    0x1a3: 'funary.f16/f128',
    0x1a4: 'fbinary.f16/f128',
}
assert RESERVED_FP_2008.keys().isdisjoint(WIDE_OPS)

FORMS = {}
def form(name, opcode, parcels, **fields):
    assert opcode not in RESERVED_FP_2008
    assert opcode not in WIDE_OPS and opcode not in {f.opcode for f in FORMS.values()}
    FORMS[name] = Form(opcode, parcels, tuple(fields.items()))

for i, name in enumerate(('addw', 'subw', 'negw', 'absw', 'cmpw')):
    form(name+'u', 0x142+i, 2, a=5, b=5, d=5, width=2, signed=1, c=3)

form('pcmpw', 0x147, 2, a=5,b=5,c=3,width=2,signed=1,rel=3)
form('pcmpf', 0x148, 2, a=5,b=5,c=3,af=1,bf=1,rel=4)
form('pcmpwx',0x149,3,a=5,b=5,c=3,ad=4,bd=4,rel=3)
form('pcmp3w',0x14a,3,a=5,b=5,e=5,c=3,width=3,signed=1,r1=3,r2=3,truth=4,adjacent=1)
form('pcmp3f',0x14b,3,a=5,b=5,e=5,c=3,af=1,bf=1,ef=1,r1=4,r2=4,truth=4,adjacent=1)
form('pcmp4w',0x14c,3,a=5,b=5,e=5,f=5,c=3,width=3,signed=1,r1=3,r2=3,truth=4)
form('pcmp4f',0x14d,3,a=5,b=5,e=5,f=5,c=3,fmt=1,r1=4,r2=4,truth=4)
form('pcmpcw',0x14e,3,a=5,b=5,cs=3,c=3,ad=4,bd=4,rel=3,sel=6,truth=4)
form('pcmpcf',0x14f,3,a=5,b=5,cs=3,c=3,af=1,bf=1,rel=4,sel=6,truth=4)
form('pbool3',0x150,3,a=3,ai=4,b=3,bi=4,e=3,ei=4,c=3,truth=8)
form('pbool2m',0x151,3,a=3,ai=6,b=3,bi=6,c=3,truth=4)
form('selp',0x152,2,a=5,b=5,d=5,c=3,bit=2,invert=1)
form('selm',0x153,3,a=5,b=5,d=5,c=3,sel=6,invert=1)
form('selpat',0x154,3,a=5,b=5,d=5,c=3,care=4,expected=4,invert=1)
form('bcmg',0x155,3,c=3,sel=6,invert=1,disp=16)
form('bcpat',0x156,3,c=3,care=4,expected=4,invert=1,disp=16)

# Constrained four-source chain: three adjacent tests, shared relation, AND.
form('pchainw',0x157,3,a=5,b=5,e=5,f=5,c=3,width=3,signed=1,rel=3)
form('pchainf',0x158,3,a=5,b=5,e=5,f=5,c=3,fmt=1,rel=4)

# Reviewed bit-manipulation candidates, scalar only.
BIT_NAMES = ('andw','orw','xorw','notw','andnw','ornw','xnorw','shlw',
 'shrw','sarw','rolw','rorw','clzw','ctzw','popcntw','clsw','revbitw','revbytew',
 'bsetw','bclrw','btogw','bgetw','btstw','masktstw','bfextw','bfinsw','fshw',
 'log3w','clmullow','clmulhiw','bdepositw','bcompressw')
UNARY = frozenset(('notw','clzw','ctzw','popcntw','clsw','revbitw','revbytew'))
TESTS = frozenset(('btstw','masktstw'))
for i, name in enumerate(BIT_NAMES):
    code = 0x160+i
    if name in UNARY:
        form(name,code,2,a=5,d=5,width=3,c=3)
    elif name == 'btstw':
        form(name,code,2,a=5,b=5,width=3,c=3)
    elif name == 'masktstw':
        form(name,code,2,a=5,b=5,width=3,c=3,test=2)
    elif name == 'bfextw':
        form(name,code,3,a=5,d=5,width=3,c=3,start=7,length=8,signed=1)
    elif name == 'bfinsw':
        form(name,code,3,a=5,b=5,d=5,width=3,c=3,start=7,length=8)
    elif name == 'fshw':
        form(name,code,3,a=5,b=5,e=5,d=5,width=3,c=3,direction=1)
    elif name == 'log3w':
        form(name,code,3,a=5,b=5,e=5,d=5,width=3,c=3,truth=8)
    else:
        form(name,code,2,a=5,b=5,d=5,width=3,c=3)

# Guarded binary bit forms: select a register-count binary operation,
# skip on a C group hit, optionally report the executed result to C.
GUARD_OPS = tuple(n for n in BIT_NAMES if n not in UNARY|TESTS
                  and n not in ('bfextw','bfinsw','fshw','log3w'))
form('bitguardw',0x159,3,a=5,b=5,d=5,width=3,c=3,cs=3,sel=6,op=5)

# Fixed corrections. Compact forms preserve the old destination on range failure.
for name, code in (('addkeepw', 0x15a), ('subkeepw', 0x15b)):
    form(name, code, 2, a=5, b=5, d=5, width=2, signed=1, c=3)
for name, code in (('addpostx', 0x15c), ('subpostx', 0x15d)):
    form(name, code, 3, a=5, b=5, e=5, d=5, ad=4, bd=4, dd=4, c=3)
form('fma', 0x15e, 2, a=5, b=5, e=5, d=5, fmt=1)
form('fmamix', 0x15f, 4, a=5, b=5, e=5, d=5, af=4, bf=4, ef=4, df=4,
     rounding=2, c=3)

# The major opcode fixes operation and length. Unary b/bd fields are reserved zero.
DRAFT_INTEGER = {}
for i, operation in enumerate(('add', 'sub', 'neg', 'abs')):
    for family, base, length, fields in (
        ('gp', 0x180, 3, dict(a=5,b=5,d=5,ad=4,bd=4,dd=4,cs=3,bit=2,invert=1,c=3,sat=1)),
        ('gc', 0x184, 4, dict(a=5,b=5,d=5,ad=4,bd=4,dd=4,cs=3,sel=6,invert=1,c=3,outsel=6,sat=1)),
        ('postcmp', 0x188, 3, dict(a=5,b=5,e=5,f=5,d=5,width=2,signed=1,c=3,rel=4,action=2)),
    ):
        name = operation + family
        form(name, base+i, length, **fields)
        DRAFT_INTEGER[name] = (operation, family)
form('faddpos', 0x18c, 2, a=5,b=5,d=5,fmt=1,rounding=2,c=3)
# The original fmulpost encoding leaves its final two action bits zero (replace).
FP_POST_FIELDS = dict(a=5,b=5,e=5,f=5,d=5,fmt=1,rounding=2,c=3,rel=4,action=2)
form('fmulpost', 0x18d, 3, **FP_POST_FIELDS)
form('faddpost', 0x1a5, 3, **FP_POST_FIELDS)
form('qmul15post', 0x1a6, 2, a=5,b=5,d=5,c=3,action=2)
# Uniform integer product halves use the same layout as addwu/subwu.
form('mullowu', 0x1a7, 2, a=5,b=5,d=5,width=2,signed=1,c=3)
form('mulhiwu', 0x1a8, 2, a=5,b=5,d=5,width=2,signed=1,c=3)
form('divwu', 0x1a9, 2, a=5,b=5,d=5,width=2,signed=1,c=3)
form('remwu', 0x1aa, 2, a=5,b=5,d=5,width=2,signed=1,c=3)

# Extend the existing mixed guard layouts, without adding format selectors.
for i, operation in enumerate(('mullo', 'mulhi', 'div', 'rem')):
    for family, base, template in (('gp', 0x1ab, 'addgp'),
                                   ('gc', 0x1af, 'addgc')):
        name = operation + family
        layout = FORMS[template]
        form(name, base+i, layout.parcels, **dict(layout.fields))
        DRAFT_INTEGER[name] = (operation, family)

form('qmul15', 0x18e, 2, a=5,b=5,d=5,c=3)
Q15_TYPE = (1 << 6) | 15


def q_width_fraction(descriptor):
    if not 0 <= descriptor < 256:
        raise ValueError('reserved Q descriptor')
    width, fraction = 8 << (descriptor >> 6), descriptor & 63
    if width > 32 or fraction >= width:
        raise ValueError('reserved Q width or fraction')
    return width, fraction


form('qcmpw', 0x1b3, 2, a=5,b=5,c=3,type=8)

# Both inputs and D share the eight-bit Q descriptor. Rounding and
# saturation are explicit, with rm=4 selecting U.rm.
Q_GUARDS = {}
for i, operation in enumerate(('qmul','qdiv')):
    for family, base, parcels, fields in (
        ('gp', 0x1c5, 3, dict(a=5,b=5,d=5,type=8,rm=3,cs=3,bit=2,invert=1,c=3,sat=1)),
        ('gc', 0x1c7, 4, dict(a=5,b=5,d=5,type=8,rm=3,cs=3,sel=6,invert=1,c=3,outsel=6,sat=1)),
    ):
        name = operation + family
        form(name, base+i, parcels, **fields)
        Q_GUARDS[name] = operation, family


# MOV-POST shares one layout across numeric contexts. Mode 0 compares A
# with E; mode 1 tests fresh descriptive flags, with E reserved zero.
MOV_POST = ('movpostw', 'fmovpost', 'qmovpost')
for i, name in enumerate(MOV_POST):
    # Q's 8-bit descriptor uses all 37 payload bits. Its status mode
    # repurposes E[2:0] to hold selector[5:3]; E[4:3] must be zero.
    q = name == 'qmovpost'
    form(name, 0x1c2+i, 3, a=5,e=5,f=5,d=5,type=8 if q else 4,
         c=3,mode=1,sel=3 if q else 6,action=2)


# Same operand/control layout for all seven operations. Unary forms reserve
# B and BF as zero. Formats 0/1 are FP32/64; 2/3 reserved for W128.
FP_GUARDS = {}
for i, operation in enumerate(('fadd', 'fsub', 'fmul', 'fdiv', 'fsqrt', 'frecip', 'frsqrt')):
    for family, base, parcels, fields in (
        ('gp', 0x1b4, 3, dict(a=5,b=5,d=5,af=2,bf=2,df=2,rm=3,cs=3,bit=2,invert=1,c=3)),
        ('gc', 0x1bb, 4, dict(a=5,b=5,d=5,af=2,bf=2,df=2,rm=3,cs=3,sel=6,invert=1,c=3,outsel=6)),
    ):
        name = operation + family
        form(name, base+i, parcels, **fields)
        FP_GUARDS[name] = operation, family


form('fdiv', 0x18f, 2, a=5, b=5, d=5, fmt=1, rounding=2, c=3)
form('fsqrt', 0x190, 2, a=5, d=5, fmt=1, rounding=2, c=3)

FUSED_NAMES = ('fmadd', 'fmsub', 'fnmsub', 'fnmadd')
UNARY_FP = ('frecip', 'frsqrt', 'fround', 'fneg', 'fabs')
BINARY_FP = ('frem', 'fmod', 'fmin', 'fmax')
form('ffused', 0x1a0, 3, a=5, b=5, e=5, d=5, af=2, bf=2, ef=2, df=2,
     signs=2, c=3, rm=3)
form('funary', 0x1a1, 2, a=5, d=5, fmt=1, action=3, c=3, rm=3)
form('fbinary', 0x1a2, 2, a=5, b=5, d=5, fmt=1, action=2, c=3)

# Typed moves and R-addressed W memory. Signed loads extend to all of W.
form('movwt', 0x1c9, 2, a=5,d=5,ad=4,dd=4,c=3)
form('ldsw', 0x1ca, 2, base=5,d=5,width=2,disp=9)
form('ldwx', 0x1cb, 3, base=5,d=5,width=3,signed=1,disp=16)
form('stwx', 0x1cc, 3, base=5,a=5,width=3,disp=16)

V2_OPS = {f.opcode:(name,f.parcels) for name,f in FORMS.items()}
WIDTHS_EXT = (8,16,24,32,48,64,96,128)

def encode(name, **values):
    f = FORMS[name]
    if name == 'qcmpw':
        values.setdefault('type', Q15_TYPE)
    if name == 'qmovpost' and values.get('mode') == 1:
        if values.get('e') != 0 or not 0 <= values.get('sel', -1) < 64:
            raise ValueError('Q status POST requires E=w0 and a six-bit selector')
        values['e'], values['sel'] = values['sel'] >> 3, values['sel'] & 7
    if name == 'fmulpost':
        values.setdefault('action', 0)
    if 'sat' in dict(f.fields):
        values.setdefault('sat', 0)
    if values.keys() != dict(f.fields).keys():
        raise ValueError(f'{name} requires fields {tuple(dict(f.fields))}')
    payload = offset = 0
    for key, n in f.fields:
        payload |= field(values[key],n) << offset
        offset += n
    if name == 'ldsw':
        # Same 5_529 memory layout as inherited LD and W LDW/STW.
        off = values['disp']
        first = (f.opcode << 6) | (values['base'] << 1)
        second = ((off >> 4) << 11) | (values['width'] << 9) | (((off >> 1) & 7) << 6) | (values['d'] << 1) | (off & 1)
        return first.to_bytes(2, 'little') + second.to_bytes(2, 'little')
    first = (f.opcode<<6) | ((payload & 31)<<1)
    words=[first]
    payload >>= 5
    for _ in range(f.parcels-1):
        part=payload & 0xffff
        words.append(((part & 0x7fff)<<1) | (part>>15))
        payload >>= 16
    return b''.join(word.to_bytes(2,'little') for word in words)

def decode(name, parcels):
    f = FORMS[name]
    if len(parcels)!=f.parcels or parcels[0]>>6!=f.opcode or parcels[0]&1:
        raise ValueError('invalid v2 form')
    if name == 'ldsw':
        first, second = parcels
        return dict(base=(first >> 1) & 31,d=(second >> 1) & 31,
                    width=(second >> 9) & 3,
                    disp=((second >> 11) << 4) | (((second >> 6) & 7) << 1) | (second & 1))
    payload = ((parcels[0]>>1)&31) | sum(((p>>1)|((p&1)<<15))<<(5+16*i) for i,p in enumerate(parcels[1:]))
    values = {}
    for key,n in f.fields:
        values[key] = payload & ((1<<n)-1)
        payload >>= n
    if payload:
        raise ValueError('reserved v2 payload bits')
    if name == 'qmovpost' and values['mode'] == 1:
        if values['e'] > 7:
            raise ValueError('reserved Q status POST E bits')
        values['sel'] |= values['e'] << 3
        values['e'] = 0
    return values
