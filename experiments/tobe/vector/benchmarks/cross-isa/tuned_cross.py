"""Target-native group operations; cross-assembled, not cross-executed.
Same unsigned 16-byte input -> four exact unsigned i32 sums.
"""
from llvmlite import ir
from operation_sequences import P,V
from compare_workloads import compile_target,write_csv
def src(target):
    m=ir.Module('tuned')
    def call(b,name,t,args):
        if name not in m.globals:ir.Function(m,ir.FunctionType(t,[x.type for x in args]),name=name)
        return b.call(m.globals[name],args)
    for sad in (False,True):
        name='tile_row_sad' if sad else 'tile_row_sum';fn=ir.Function(m,ir.FunctionType(V(32),[V(8)]*(2 if sad else 1)),name=name);b=ir.IRBuilder(fn.append_basic_block('entry'))
        x=fn.args[0]
        if target in ('neon','sve2'):
            if sad:x=call(b,'llvm.aarch64.neon.uabd.v16i8',V(8),list(fn.args))
            r=call(b,'llvm.aarch64.neon.uaddlp.v8i16.v16i8',V(16),[x])
            r=call(b,'llvm.aarch64.neon.uaddlp.v4i32.v8i16',V(32),[r])
        elif target in ('altivec','vsx'):
            if sad:
                mx=call(b,'llvm.ppc.altivec.vmaxub',V(8),list(fn.args))
                mn=call(b,'llvm.ppc.altivec.vminub',V(8),list(fn.args))
                x=b.sub(mx,mn)
            r=call(b,'llvm.ppc.altivec.vsum4ubs',V(32),[x,ir.Constant(V(32),None)])
        elif target=='msa':
            if sad:x=call(b,'llvm.mips.asub.u.b',V(8),list(fn.args))
            r=call(b,'llvm.mips.hadd.u.h',V(16),[x,x])
            r=call(b,'llvm.mips.hadd.u.w',V(32),[r,r])
        else:raise ValueError(target)
        b.ret(r)
    return str(m)
def main():
    out=P/'tuned-cross';out.mkdir(exist_ok=True);rows=[]
    for t in ('neon','sve2','altivec','vsx','msa'):
        r=compile_target(t,src(t),['tile_row_sad','tile_row_sum'],out);rows+=r
    write_csv(P/'tuned-cross-counts.csv',rows)
    for r in rows:print(r)
if __name__=='__main__':main()
