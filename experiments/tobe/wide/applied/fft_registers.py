"""FFT8 schedule with live values assigned W registers between stages."""
def fft8_registers(w):
    stride=w//8
    lines=[]
    free=list(reversed(range(32)))
    def load(base,number):
        reg=free.pop()
        lines.append(f'ldw.{w} w{reg},[{base},{number*stride}]')
        return reg
    def op(name,a,b):
        dest=free.pop()
        lines.append(f'f{name}.f{w} w{dest},w{a},w{b},c0')
        return dest
    values=[]
    for j in range(8):
        rev=int(f'{j:03b}'[::-1],2)
        values.append((load('t0',2*rev),load('t0',2*rev+1)))
    tw={}
    for span in (2,4,8):
        for start in range(0,8,span):
            for k in range(span//2):
                a,b=start+k,start+k+span//2
                ar,ai=values[a]
                br,bi=values[b]
                if k:
                    index=k*8//span
                    if index not in tw:tw[index]=(load('t2',2*index),load('t2',2*index+1))
                    tr,ti=tw[index]
                    products=[op('mul',x,y) for x,y in ((br,tr),(bi,ti),(br,ti),(bi,tr))]
                    free.extend((br,bi))
                    br=op('sub',products[0],products[1])
                    bi=op('add',products[2],products[3])
                    free.extend(products)
                values[a]=(op('add',ar,br),op('add',ai,bi))
                values[b]=(op('sub',ar,br),op('sub',ai,bi))
                free.extend((ar,ai,br,bi))
    for j,pair in enumerate(values):
        for h,r in enumerate(pair):
            lines.append(f'stw.{w} w{r},[t1,{(2*j+h)*stride}]')
    return '\n'.join(lines)
