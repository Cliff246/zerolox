#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#define MY_FAULT(...) do {fprintf(stderr,__VA_ARGS__);fprintf(stderr,"\n");abort();}while(0);
#define MY_TODO do {fprintf(stderr,"TODO[stub]\n");abort();}while(0)
static inline uint64_t MY_cap_to_bytes(uint64_t x,unsigned n){return n>=8?x:x & ((1ull<<(n*8))-1);}
static inline int32_t MY_sign_extend32(uint32_t x,unsigned n){return (int32_t)(x<<(32-n))>>(32-n);}
static inline char *MY_read_file(const char *path, uint64_t *size){FILE*f=fopen(path,"rb");if(!f)return NULL;fseek(f,0,SEEK_END);*size=ftell(f);rewind(f);char*p=malloc(*size);if(!p||fread(p,1,*size,f)!=*size){free(p);p=NULL;}fclose(f);return p;}
