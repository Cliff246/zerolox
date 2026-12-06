#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

int main(void)
{
    uint32_t input[3];
    size_t bytes;
    while ((bytes = fread(input, 1, sizeof(input), stdin)) == sizeof(input))
    {
        float x, y, result;
        memcpy(&x, &input[1], sizeof(x));
        memcpy(&y, &input[2], sizeof(y));
        switch (input[0])
        {
            case 0: result = asinf(x); break;
            case 1: result = acosf(x); break;
            case 2: result = atanf(x); break;
            case 3: result = atan2f(x, y); break;
            case 4: result = powf(x, y); break;
            case 5: result = sinf(x); break;
            case 6: result = cosf(x); break;
            case 7: result = tanf(x); break;
            case 8: result = expf(x); break;
            case 9: result = exp2f(x); break;
            case 10: result = expm1f(x); break;
            case 11: result = logf(x); break;
            case 12: result = log2f(x); break;
            case 13: result = log1pf(x); break;
            case 14: result = sqrtf(x); break;
            case 15: result = cbrtf(x); break;
            case 16: result = hypotf(x, y); break;
            case 17: result = sinhf(x); break;
            case 18: result = coshf(x); break;
            case 19: result = tanhf(x); break;
            case 20: result = asinhf(x); break;
            case 21: result = acoshf(x); break;
            case 22: result = atanhf(x); break;
            case 23: result = erff(x); break;
            case 24: result = erfcf(x); break;
            case 25: result = fabsf(x); break;
            case 26: result = copysignf(x, y); break;
            case 27: result = fdimf(x, y); break;
            default: return 3;
        }
        if (fwrite(&result, sizeof(result), 1, stdout) != 1)
            return 4;
    }
    return bytes != 0 || ferror(stdin) || fflush(stdout);
}
