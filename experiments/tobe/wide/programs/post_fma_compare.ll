; Scalar result kernels. Old destination/fallback is an explicit input.
declare { i64, i1 } @llvm.sadd.with.overflow.i64(i64, i64)
declare { i64, i1 } @llvm.usub.with.overflow.i64(i64, i64)
declare float @llvm.fma.f32(float, float, float)
declare double @llvm.fma.f64(double, double, double)

define i64 @add_keep(i64 %a, i64 %b, i64 %old) {
  %pair = call { i64, i1 } @llvm.sadd.with.overflow.i64(i64 %a, i64 %b)
  %sum = extractvalue { i64, i1 } %pair, 0
  %overflow = extractvalue { i64, i1 } %pair, 1
  %out = select i1 %overflow, i64 %old, i64 %sum
  ret i64 %out
}
define i64 @sub_keep(i64 %a, i64 %b, i64 %old) {
  %pair = call { i64, i1 } @llvm.usub.with.overflow.i64(i64 %a, i64 %b)
  %diff = extractvalue { i64, i1 } %pair, 0
  %borrow = extractvalue { i64, i1 } %pair, 1
  %out = select i1 %borrow, i64 %old, i64 %diff
  ret i64 %out
}
define i64 @mixed_add(i64 %a, i64 %b, i64 %fallback) {
  %byte = and i64 %b, 255
  %pair = call { i64, i1 } @llvm.sadd.with.overflow.i64(i64 %a, i64 %byte)
  %sum = extractvalue { i64, i1 } %pair, 0
  %overflow = extractvalue { i64, i1 } %pair, 1
  %out = select i1 %overflow, i64 %fallback, i64 %sum
  ret i64 %out
}
define float @fma32(float %a, float %b, float %e) {
  %out = call float @llvm.fma.f32(float %a, float %b, float %e)
  ret float %out
}
define double @fma64(double %a, double %b, double %e) {
  %out = call double @llvm.fma.f64(double %a, double %b, double %e)
  ret double %out
}
define double @mixed_fma(float %a, float %b, double %e) {
  %aw = fpext float %a to double
  %bw = fpext float %b to double
  %out = call double @llvm.fma.f64(double %aw, double %bw, double %e)
  ret double %out
}
declare { i64, i1 } @llvm.ssub.with.overflow.i64(i64, i64)
define i64 @mixed_sub(i64 %a, i64 %b, i64 %fallback) {
  %byte = and i64 %b, 255
  %pair = call { i64, i1 } @llvm.ssub.with.overflow.i64(i64 %a, i64 %byte)
  %diff = extractvalue { i64, i1 } %pair, 0
  %overflow = extractvalue { i64, i1 } %pair, 1
  %out = select i1 %overflow, i64 %fallback, i64 %diff
  ret i64 %out
}
