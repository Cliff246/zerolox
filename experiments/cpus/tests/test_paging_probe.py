"""Standalone functional probe. Run as a script for deterministic trace counts."""
import unittest
from collections import OrderedDict

PAGE = 4096
ADDRESS_LIMIT = 1 << 20
PAGE_COUNT = ADDRESS_LIMIT // PAGE
FRAME_MASK = PAGE_COUNT - 1
class Miss(Exception): pass
class PageFault(Exception): pass

class MMU:
    def __init__(self, slots, hardware):
        self.ram = bytearray(256 * 1024)
        self.root = PAGE
        self.tlb = OrderedDict()
        self.slots = slots
        self.hardware = hardware
        self.misses = self.traps = self.reads = 0

    def map(self, vpn, frame, writable=True):
        if not (0 <= vpn < PAGE_COUNT and 0 <= frame < PAGE_COUNT):
            raise ValueError("page or frame exceeds 20-bit address space")
        offset = self.root + 2 * vpn
        pte = frame | 0x8000 | (0x4000 if writable else 0)
        self.ram[offset:offset+2] = pte.to_bytes(2, 'little')
        self.tlb.pop(vpn, None)

    def refill(self, vpn):
        offset = self.root + 2 * vpn
        pte = int.from_bytes(self.ram[offset:offset+2], 'little')
        self.reads += 1
        if not pte & 0x8000 or (pte & FRAME_MASK)*PAGE >= len(self.ram):
            raise PageFault(vpn)
        if len(self.tlb) == self.slots:
            self.tlb.popitem(last=False)
        self.tlb[vpn] = pte

    def translate(self, address, write=False):
        if not 0 <= address < ADDRESS_LIMIT:
            raise PageFault(address)
        vpn, offset = divmod(address, PAGE)
        if vpn not in self.tlb:
            self.misses += 1
            if not self.hardware:
                self.traps += 1
                raise Miss(vpn)
            self.refill(vpn)
        pte = self.tlb[vpn]
        if write and not pte & 0x4000:
            raise PageFault(address)
        return (pte & FRAME_MASK)*PAGE + offset

    def resolve(self, address, write=False):
        try:
            return self.translate(address, write)
        except Miss as exc:
            self.refill(exc.args[0])  # abstract software handler
            return self.translate(address, write)

    def store(self, address, data):
        physical = [self.resolve(address+i, True) for i in range(len(data))]
        for dest, value in zip(physical, data):
            self.ram[dest] = value

def run(slots, hardware, pages):
    cpu = MMU(slots, hardware)
    for vpn in range(2+pages):
        cpu.map(vpn, 5+vpn)
    for i in range(4096):
        for address in (2*(i%512), PAGE+4088, (2+i%pages)*PAGE):
            cpu.resolve(address)
    return cpu

class Paging(unittest.TestCase):
    def test_atomic(self):
        for hw in (True, False):
            cpu = MMU(4, hw)
            cpu.map(3, 20)
            cpu.map(4, 8, False)
            with self.assertRaises(PageFault):
                cpu.store(4*PAGE-2, b'abcd')
            self.assertEqual(cpu.ram[21*PAGE-2:21*PAGE], bytes(2))
            cpu.map(4, 8)
            cpu.store(4*PAGE-2, b'abcd')
            self.assertEqual(cpu.ram[21*PAGE-2:21*PAGE], b'ab')
            self.assertEqual(cpu.ram[8*PAGE:8*PAGE+2], b'cd')

    def test_endpoints(self):
        for hw in (True, False):
            cpu = MMU(4, hw)
            cpu.map(255, 63)
            self.assertEqual(cpu.resolve(0xfffff), len(cpu.ram)-1)
            cpu.map(0, 0)
            self.assertEqual(cpu.resolve(0), 0)
            cpu.map(1, 64)  # Representable frame, outside fitted RAM.
            for address in (-1, PAGE, 2*PAGE, ADDRESS_LIMIT):
                with self.assertRaises(PageFault):
                    cpu.resolve(address)

    def test_table_bounds(self):
        cpu = MMU(4, True)
        cpu.map(255, 63)
        self.assertEqual(cpu.ram[cpu.root+510:cpu.root+512], bytes.fromhex("3fc0"))
        for vpn, frame in ((256, 0), (-1, 0), (0, 256), (0, -1)):
            with self.assertRaises(ValueError):
                cpu.map(vpn, frame)

    def test_equivalent(self):
        for pages in (4,12):
            for slots in (4,8,16):
                a,b = (run(slots,h,pages) for h in (False,True))
                self.assertEqual((a.reads,a.traps),(b.reads,b.misses))
                self.assertEqual(b.traps,0)

if __name__ == '__main__':
    for pages in (4,12):
        for slots in (4,8,16):
            cpu = run(slots,True,pages)
            print(pages,slots,cpu.misses)

