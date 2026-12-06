/* Independent scalar references. x/y hold register bits; FFT uses interleaved
   complex data. Fused operations and rounding points are explicit. */
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <limits.h>

typedef uint64_t U;
static double d(U u) { double v; memcpy(&v,&u,8); return v; }
static float f(U u) { uint32_t t=(uint32_t)u; float v; memcpy(&v,&t,4); return v; }
static U db(double v) { U u; memcpy(&u,&v,8); return u; }
static U fb(float v) { uint32_t u; memcpy(&u,&v,4); return u; }
static int pcm(U u) { unsigned t=u&65535; return t>=32768 ? (int)t-65536 : (int)t; }
static int qmul(int a,int b) {
    long rounded=lrint((double)a*b/32768.0);
    return rounded>32767 ? 32767 : (int)rounded;
}
void discriminant(U*x,U*y) { y[0]=db(fma(-4*d(x[0]),d(x[2]),d(x[1])*d(x[1]))); }
void horner(U*x,U*y) { y[0]=db(fma(fma(d(x[0]),d(x[3]),d(x[1])),d(x[3]),d(x[2]))); }
void monic_roots(U*x,U*y) {
    double b=d(x[0]), disc=b*b-4*d(x[1]);
    unsigned root=disc<0?0:(unsigned)sqrt(disc);
    y[0]=(disc>=0 && root*root==disc);
    y[1]=y[0]?(U)(int64_t)(-b-root):0;
    y[2]=y[0]?(U)(int64_t)(-b+root):0;
}
void positive_bus(U*x,U*y) {float z=f(x[0])+f(x[1]); y[0]=fb(z<0?0:z);}
void limited_gain(U*x,U*y) {float z=f(x[0])*f(x[1]); y[0]=fb(z>f(x[2])?f(x[2]):z);}
void feedback(U*x,U*y) { y[0]=db(fma((double)f(x[0]),(double)f(x[1]),d(x[2]))); }
void biquad(U*x,U*y) {
    float z=fmaf(f(x[0]),f(x[1]),f(x[6]));
    y[0]=fb(z); y[1]=fb(fmaf(-f(x[4]),z,fmaf(f(x[2]),f(x[0]),f(x[7]))));
    y[2]=fb(fmaf(-f(x[5]),z,f(x[3])*f(x[0])));
}
void fir8(U*x,U*y) {int sum=0;for(int i=0;i<8;i++)sum+=qmul(pcm(x[i]),pcm(x[i+8]));y[0]=(U)(int64_t)sum;}
void mid_side(U*x,U*y) { y[0]=fb((f(x[0])+f(x[1]))*0.5f);y[1]=fb((f(x[0])-f(x[1]))*0.5f); }
void magnitude2(U*x,U*y) { y[0]=db(fma(d(x[0]),d(x[0]),d(x[1])*d(x[1]))); }
void pcm_normalize(U*x,U*y) { y[0]=fb((float)pcm(x[0])/32768.0f); }
void direct_dft(const double *in,double*out,int n) {
    for(int k=0;k<n;k++) {
        long double rr=0,ii=0;
        for(int j=0;j<n;j++) {
            long double a=-2*acosl(-1.L)*k*j/n, c=cosl(a),s=sinl(a);
            rr+=in[2*j]*c-in[2*j+1]*s;ii+=in[2*j]*s+in[2*j+1]*c;
        }
        out[2*k]=(double)rr;out[2*k+1]=(double)ii;
    }
}
/* Event-driven controller: sample changes only on enable. On accepted updates
   return a second alarm output as well. A skipped update retains the sample
   and leaves the per-tick alarm clear. All results represent signed PCM16. */
#define CONTROL(name,expr) void name(U*x,U*y){int a=pcm(x[0]),b=pcm(x[1]); \
    int v=x[2]?pcm((U)(expr)):pcm(x[3]); y[0]=(unsigned)v&65535; y[1]=!!x[2] && v<0;}
CONTROL(integrate,a+b)
CONTROL(remove_bias,a-b)
CONTROL(reverse_phase,-a)
CONTROL(rectify,a<0?-a:a)
#define GATE(name,expr) void name(U*x,U*y){int a=pcm(x[0]),b=pcm(x[1]); \
    y[0]=(x[2]?(U)(expr):x[3])&65535;}
GATE(gated_mix,a+b)
GATE(gated_delta,a-b)
GATE(polarity,-a)
GATE(gated_peak,a<0?-a:a)
void release_floor(U*x,U*y){int v=pcm((U)(pcm(x[0])-pcm(x[1])));y[0]=v<0?0:v;}
void ceiling_mix(U*x,U*y){int v=pcm((U)(pcm(x[0])+pcm(x[1])));y[0]=(v>pcm(x[2])?x[2]:(U)v)&65535;}
void inverted_ceiling(U*x,U*y){int v=pcm((U)-pcm(x[0]));y[0]=(v>pcm(x[2])?x[2]:(U)v)&65535;}
void bounded_peak(U*x,U*y){int v=pcm(x[0]);v=pcm((U)(v<0?-v:v));y[0]=(v>pcm(x[2])?x[2]:(U)v)&65535;}
void checked_cursor(U*x,U*y){U z=x[0]+x[1];y[0]=z<x[0]?x[3]:z;}
void checked_debit(U*x,U*y){y[0]=x[0]<x[1]?x[3]:x[0]-x[1];}
void narrow_mix(U*x,U*y){int v=pcm(x[0])+pcm(x[1]);y[0]=(v< -128||v>127?x[2]:(U)v)&255;}
void narrow_delta(U*x,U*y){int v=pcm(x[0])-pcm(x[1]);y[0]=(v< -128||v>127?x[2]:(U)v)&255;}
void first_channel(U*x,U*y){y[0]=x[0]?__builtin_ctzll(x[0]):64;}
void redundant_sign(U*x,U*y){U a=x[0]>>63?~x[0]:x[0];y[0]=a?__builtin_clzll(a)-1:63;}
void agreement(U*x,U*y){y[0]=~(x[0]^x[1]);}
void active_low(U*x,U*y){y[0]=~x[0];}
void permitted(U*x,U*y){y[0]=x[0]|~x[1];}
void sensor_interval(U*x,U*y) {
    double raw=d(x[0]);y[0]=(isfinite(raw)&&raw>=d(x[1])&&raw<=d(x[2]))?x[0]:x[3];
}
void peak_hold(U*x,U*y){int a=pcm(x[0]); unsigned mag=(a<0?-a:a);
    y[0]=mag>(x[1]&65535)?mag:(x[1]&65535);}
void packed_invert(U*x,U*y){
    unsigned hi=(unsigned)(x[0]>>16)&65535;
    y[0]=(x[0]&~(UINT64_C(65535)<<16))|((U)((-hi)&65535)<<16);
}
void choose_pcm(U*x,U*y){y[0]=pcm(x[0])>pcm(x[1]>>16)?x[0]:x[1];}
void rounded_bus(U*x,U*y){y[0]=fb((float)((double)f(x[0])+d(x[1])));}
void rounded_residual(U*x,U*y){y[0]=fb((float)(d(x[0])-(double)f(x[1])));}
void rounded_gain(U*x,U*y){y[0]=fb((float)(d(x[0])*(double)f(x[1])));}
void probability_band(U*x,U*y){
    /* State 2 means both lower/upper checks passed; keep previous otherwise. */
    y[0]=(d(x[0])<=d(x[1]) && d(x[1])<d(x[2]))?2:x[3];
}
void fp_meter(U*x,U*y) {
    /* Exact FP32 max*2 sets overflow and inexact; finite small products are exact. */
    float a=f(x[0]),z=a*2.0f;
    y[0]=isfinite(z)?fb(z):0;
    y[1]=isinf(z)&&isfinite(a)?(UINT64_C(1)<<14 | UINT64_C(1)<<11):0;
}
void quad_update(U*x,U*y){
    for(int i=0;i<4;i++) y[i]=x[2]?(x[4+i]+x[1])&65535:x[4+i];
}
void phase_wrap_tick(U*x,U*y){
    U increment=x[1], phase=x[0];
    int tick=phase+increment<phase;
    int z=tick?pcm((U)(pcm(x[4])-(int)(x[5]&255))):pcm(x[3]);
    y[0]=(unsigned)z&65535;y[1]=tick && z<0;
}
void sample_callback(U*x,U*y) {
    /* Export comparison codes for a present sample; absent sample has no report. */
    int a=pcm(x[0]),b=pcm(x[1]);
    y[0]=x[2]?(a<b?16:a==b?32:64):0;
    y[1]=a<0?x[3]:0;
}
void filter_block(const float *x, float *y, unsigned n, float *state) {
    for(unsigned i=0;i<n;i++) {
        float out=fmaf(.25f,x[i],state[0]);
        state[0]=fmaf(.75f,out,fmaf(.125f,x[i],state[1]));
        state[1]=fmaf(-.25f,out,.0625f*x[i]);
        y[i]=out;
    }
}
