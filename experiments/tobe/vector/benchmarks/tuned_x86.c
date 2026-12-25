#include <immintrin.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#define LOAD(p) _mm_loadu_si128((const __m128i*)(p))
#define SAVE(p,x) _mm_storeu_si128((__m128i*)(p),(x))
__attribute__((noinline)) void tuned_sad(uint64_t *d,const uint8_t *a,const uint8_t *b) {
    __m128i r=_mm_sad_epu8(LOAD(a),LOAD(b));
    *d=(uint64_t)_mm_cvtsi128_si64(_mm_add_epi64(r,_mm_srli_si128(r,8)));
}
__attribute__((noinline)) void tuned_q15_dot(int64_t *d,const int16_t *a,const int16_t *b) {
    /* PMADDWD has a single wrap case: each pair is (-32768*-32768) twice.
       INT32_MIN cannot be the true mathematical sum of two signed-16 products.
       Correct wrapping +2147483648 by adding 2^32 for each such pair. */
    __m128i p=_mm_madd_epi16(LOAD(a),LOAD(b));
    __m128i lo=_mm_cvtepi32_epi64(p),hi=_mm_cvtepi32_epi64(_mm_srli_si128(p,8));
    __m128i z=_mm_add_epi64(lo,hi);
    uint64_t wrapped=(uint64_t)_mm_cvtsi128_si64(_mm_add_epi64(z,_mm_srli_si128(z,8)));
    int m=_mm_movemask_ps(_mm_castsi128_ps(_mm_cmpeq_epi32(p,_mm_set1_epi32(INT32_MIN))));
    *d=(int64_t)(wrapped+((uint64_t)__builtin_popcount((unsigned)m)<<32));
}
__attribute__((noinline)) void tuned_byte_search(uint32_t *d,const uint8_t *a,uint8_t key) {
    unsigned mask=(unsigned)_mm_movemask_epi8(_mm_cmpeq_epi8(LOAD(a),_mm_set1_epi8(key)));
    *d=__builtin_ctz(mask|65536u);
}
__attribute__((noinline)) void tuned_newline_count(uint32_t *d,const uint8_t *a) {
    *d=__builtin_popcount((unsigned)_mm_movemask_epi8(_mm_cmpeq_epi8(LOAD(a),_mm_set1_epi8(10))));
}
__attribute__((noinline)) void tuned_lookup(uint8_t *d,const uint8_t *table,const uint8_t *idx) {
    __m128i i=LOAD(idx),r=_mm_shuffle_epi8(LOAD(table),i);
    /* pshufb alone wraps indices 16..127; V semantics zero all out-of-range. */
    __m128i valid=_mm_cmpeq_epi8(_mm_min_epu8(i,_mm_set1_epi8(15)),i);
    SAVE(d,_mm_and_si128(r,valid));
}
__attribute__((noinline)) void tuned_rgba(uint8_t *d,const uint8_t *a) {
    const __m128i idx=_mm_setr_epi8(2,1,0,3,6,5,4,7,10,9,8,11,14,13,12,15);
    SAVE(d,_mm_shuffle_epi8(LOAD(a),idx));
}
__attribute__((noinline)) void tuned_png_average(uint8_t *d,const uint8_t *prev,const uint8_t *cur,const uint8_t *above) {
    __m128i x=LOAD(cur),a=_mm_alignr_epi8(x,LOAD(prev),12),b=LOAD(above);
    __m128i avg=_mm_sub_epi8(_mm_avg_epu8(a,b),_mm_and_si128(_mm_xor_si128(a,b),_mm_set1_epi8(1)));
    SAVE(d,_mm_sub_epi8(x,avg));
}
__attribute__((noinline)) void tuned_aabb(uint32_t *d,const float *amin,const float *amax,const float *bmin,const float *bmax) {
    *d=(unsigned)_mm_movemask_ps(_mm_and_ps(_mm_cmple_ps(_mm_loadu_ps(amin),_mm_loadu_ps(bmax)),_mm_cmple_ps(_mm_loadu_ps(bmin),_mm_loadu_ps(amax))));
}
__attribute__((noinline)) void tuned_hamming(uint64_t *d,const uint8_t *a,const uint8_t *b) {
    __m128i x=_mm_xor_si128(LOAD(a),LOAD(b));
    uint64_t p=(uint64_t)_mm_cvtsi128_si64(x),q=(uint64_t)_mm_extract_epi64(x,1);
    *d=__builtin_popcountll(p)+__builtin_popcountll(q);
}
