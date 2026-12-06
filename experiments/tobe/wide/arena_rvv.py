"""Matched, optimistic cycle model. No target hardware timings.
One shared active command stream. RVV uses an unrolled static-length body,
one initial vsetvli, four commands per tile, another vsetvli for a tail.
Both machines may buffer eight pairs of 128-byte pulls and chain per group.
One SRAM port issues one aligned 128-byte transaction every port_gap cycles.
Short tails consume a whole transaction. Arithmetic is pipelined, latency 1.
"""
from math import ceil


def simulate(n, vlen, issue_gap=1, port_gap=1):
    lanes, block, latency = 8, 32, 6
    # 32 uint32 per physical pull. All benchmark vector lengths are multiples of 32.
    tile = vlen // 32 if vlen else None
    if tile:
        assert tile % block == 0
    reads = [[None, None] for _ in range(ceil(n / block))]
    output = [None] * n
    source_a = [0xfffffffe - i for i in range(n)]
    source_b = [3*i for i in range(n)]
    next_group = next_store = t = 0
    commands = ceil(n / lanes) if not tile else 1 + 4*ceil(n/tile) + int(n > tile and n % tile != 0)
    while next_store < len(reads):
        start = next_store * block
        end = min(n, start + block)
        def issued(index, op):
            if not tile:
                return (index // lanes)*issue_gap if op == 2 else 0
            return (1 + 4*(index//tile) + op + int(index >= tile and n-index//tile*tile < tile))*issue_gap
        # Write back a complete block at least one cycle after last add.
        if t % port_gap == 0:
            if next_group >= end and t >= issued(start, 3):
                next_store += 1
            else:
                pulled = False
                for b in range(next_group//block, min(len(reads), next_group//block+8)):
                    for src in range(2):
                        if reads[b][src] is None and t >= issued(b*block, src):
                            reads[b][src] = t + latency
                            pulled = True
                            break
                    if pulled:
                        break
        if next_group < n and t >= issued(next_group, 2):
            ready = reads[next_group//block]
            if all(x is not None and x <= t for x in ready):
                stop = min(n,next_group+lanes)
                for i in range(next_group,stop):
                    output[i] = (source_a[i]+source_b[i]) & 0xffffffff
                next_group = stop
        t += 1
    assert output == [(a+b)&0xffffffff for a,b in zip(source_a,source_b)]
    return commands,t


if __name__ == '__main__':
    for n in (1,31,33,1003,16384):
        for v in (0,1024,4096,16384):
            runs = [simulate(n,v,g,p) for g,p in ((1,1),(2,1),(1,2))]
            print(n,v,runs[0][0],*(r[1] for r in runs))
