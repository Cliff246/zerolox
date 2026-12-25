/* Hand-selected x86 instructions for the same register-resident value contracts. */
#include <immintrin.h>
#include <stdint.h>
#define N __attribute__((noinline,noclone))
N __m128i tile_row_sum(__m128i a) {
    return _mm_dpbusd_epi32(_mm_setzero_si128(), a, _mm_set1_epi8(1));
}
N __m128i tile_row_sad(__m128i a, __m128i b) {
    __m128i d = _mm_sub_epi8(_mm_max_epu8(a,b), _mm_min_epu8(a,b));
    return _mm_dpbusd_epi32(_mm_setzero_si128(), d, _mm_set1_epi8(1));
}
N uint32_t byte_set_membership(__m128i a, __m128i b) {
    /* Explicit lengths include embedded zero bytes; equal-any membership. */
    return (uint32_t)_mm_cvtsi128_si32(_mm_cmpestrm(b,16,a,16,_SIDD_UBYTE_OPS|_SIDD_CMP_EQUAL_ANY|_SIDD_BIT_MASK));
}
N __m128i duplicate_dependencies4(__m128i a) {
    return _mm_conflict_epi32(a);
}
N uint32_t nonfinite_fp32_mask(__m128i a) {
    return _mm_fpclass_ps_mask(_mm_castsi128_ps(a),0x99);
}
#define WRAPV1(n) void check_##n(void *out, const void *a) { _mm_storeu_si128(out,n(_mm_loadu_si128(a))); }
#define WRAPV2(n) void check_##n(void *out, const void *a, const void *b) { _mm_storeu_si128(out,n(_mm_loadu_si128(a),_mm_loadu_si128(b))); }
WRAPV1(tile_row_sum)
WRAPV2(tile_row_sad)
WRAPV1(duplicate_dependencies4)
void check_byte_set_membership(uint32_t *out,const void *a,const void *b) { *out=byte_set_membership(_mm_loadu_si128(a),_mm_loadu_si128(b)); }
void check_nonfinite_fp32_mask(uint32_t *out,const void *a) { *out=nonfinite_fp32_mask(_mm_loadu_si128(a)); }
