"""Core-triggered, SRAM-backed vector add experiment. Run with python3 arena_step.py."""
from collections import deque
from dataclasses import dataclass
import random


@dataclass
class Group:
    start: int
    count: int
    read_bytes: int = 0
    write_bytes: int = 0
    ready: int = 0
    values: tuple = ()


class Arena:
    """Three disjoint contiguous SRAM regions: A, B, and destination C."""
    def __init__(self, a, b, lanes=8, bandwidth=32, latency=6, window=4):
        assert len(a) == len(b) and min(lanes, bandwidth, window) > 0 and latency >= 0
        self.n = len(a)
        self.mem = list(a) + list(b) + [None] * self.n
        self.lanes, self.bandwidth = lanes, bandwidth
        self.latency, self.window = latency, window
        self.input, self.output = deque(), deque()
        self.fetched = self.accepted = self.committed = self.clock = 0
        self.bytes_read = self.bytes_written = 0

    def tick(self, trigger):
        """Writes get first use of one shared SRAM bus. At most one step accepted."""
        budget = self.bandwidth
        while self.output and self.output[0].ready <= self.clock and budget:
            g = self.output[0]
            size = min(budget, 4 * g.count - g.write_bytes)
            g.write_bytes += size
            self.bytes_written += size
            budget -= size
            if g.write_bytes == 4 * g.count:
                pos = 2 * self.n + g.start
                self.mem[pos:pos + g.count] = g.values
                self.committed += g.count
                self.output.popleft()

        while self.fetched < self.n and len(self.input) < self.window:
            count = min(self.lanes, self.n - self.fetched)
            self.input.append(Group(self.fetched, count))
            self.fetched += count

        for g in self.input:
            remaining = 8 * g.count - g.read_bytes
            if remaining and budget:
                size = min(budget, remaining)
                g.read_bytes += size
                self.bytes_read += size
                budget -= size
                if size == remaining:
                    g.ready = self.clock + self.latency

        did_step = False
        if trigger and self.input:
            g = self.input[0]
            if g.read_bytes == 8 * g.count and g.ready <= self.clock:
                self.input.popleft()
                g.values = tuple((self.mem[i] + self.mem[self.n + i]) & 0xffffffff
                                 for i in range(g.start, g.start + g.count))
                g.ready = self.clock + 1
                self.output.append(g)
                self.accepted += g.count
                did_step = True
        self.clock += 1
        return did_step


def run(n, bw, window, shared=False):
    a = list(range(n))
    m = Arena(a, a, bandwidth=bw, window=window)
    # Independent core work: 100 register-resident V256 adds. Shared issue
    # sensitivity gives each accepted trigger priority over that cycle's V add.
    vec = [0] * 8
    remaining = 100
    steps = 0
    while m.committed < n or remaining:
        issued = m.tick(m.accepted < n)
        steps += issued
        if remaining and (not shared or not issued):
            vec = [x + 1 for x in vec]
            remaining -= 1
    assert vec == [100] * 8 and m.mem[2*n:] == [2*x for x in a]
    assert steps == (n + 7)//8 and (m.bytes_read, m.bytes_written) == (8*n, 4*n)
    return m.clock


def check():
    rng = random.Random(17)
    for n in (0, 1, 7, 8, 9, 100, 1025):
        for lanes in (2, 4, 8, 16):
            a, b = ([rng.getrandbits(32) for _ in range(n)] for _ in range(2))
            m = Arena(a, b, lanes, bandwidth=17)
            expected = [(x + y) & 0xffffffff for x, y in zip(a, b)]
            for _ in range(50):
                m.tick(False)
            assert m.accepted == m.committed == 0
            while m.accepted < min(n, 3*lanes):
                m.tick(True)
            boundary = m.accepted
            for _ in range(100):
                m.tick(False)
            assert m.committed == m.accepted == boundary
            assert m.mem[2*n:] == expected[:boundary] + [None]*(n-boundary)
            while m.committed < n:
                m.tick(True)
            assert m.mem[2*n:] == expected


if __name__ == '__main__':
    check()
    print('28 pause/resume, tail and arithmetic cases passed')
    print('bytes/cycle  lookahead  independent issue  shared issue')
    for bandwidth in (32, 64, 96):
        for window in (1, 4, 8):
            print(bandwidth, window, run(800, bandwidth, window),
                  run(800, bandwidth, window, shared=True))
