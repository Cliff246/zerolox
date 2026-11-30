#!/usr/bin/env python3
"""Compare Zerolox-1 RTL bus and retirement traces with the C emulator."""
import difflib
from itertools import product
import os
from pathlib import Path
import random
import shlex
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[3]
TEST = ROOT / "experiments/verilog/tests"
RTL = ROOT / "experiments/verilog/rtl"
REFERENCE_ROOT = Path(os.getenv("ZLX_RTL_C_REFERENCE_ROOT", str(ROOT))).resolve()
EMU = REFERENCE_ROOT / "src/zerolox/emulator"
ISA = REFERENCE_ROOT / "src/zerolox/commons"
MY = REFERENCE_ROOT / "src/mylibrary"


def run(*args, **kwargs):
    return subprocess.run(args, check=True, cwd=ROOT, text=True, **kwargs)


def major(op, reg=0):
    return (op << 6) | (reg << 1)


def minor(op, payload=0):
    return (op << 11) | ((payload & 1023) << 1) | 1


def compact(op, reg, amount):
    return (op << 11) | ((amount & 31) << 6) | (reg << 1)


def imm_word(value, reg):
    return (((value & 2047) >> 1) << 6) | (reg << 1) | (value & 1)


def wide_get(reg, value):
    return [major(11, reg), (value >> 16) & 65535, value & 65535]


def mem_word(offset, reg, width):
    offset &= 511
    return ((offset >> 4) << 11) | (width << 9) | (((offset >> 1) & 7) << 6) | (reg << 1) | (offset & 1)


def triplet_word(widths, reg2, reg3):
    packed = sum(width << (2 * i) for i, width in enumerate(widths))
    return ((packed >> 1) << 11) | (reg3 << 6) | (reg2 << 1) | (packed & 1)


def image(*words):
    return struct.pack(f"<{len(words)}H", *words)


STOP = major(5)  # Retired pointer stack opcode.
NOP = minor(0)


def instruction_mix():
    rng = random.Random(182)
    words = []
    for reg in range(1, 32):
        words += wide_get(reg, rng.getrandbits(32))
    words += [minor(4, -512), minor(5, (3 << 8) | 255), major(10, 23), 0xffff]

    for op in (0, 1, 2, 3):
        words.append(minor(op, (11 << 5) | 10))
    for op in range(2, 9):
        words.extend(compact(op, 8 + op, n) for n in ((0, 1, 31) if op not in (4, 5, 6) else (1, 17, 31)))
    for op in (38, 39, 40, 41, 42, 43, 56):
        words.append(major(op, 8))

    # Both move directions, destinations aliasing ALU inputs, and writes to z0.
    for op in (*range(23, 31), *range(44, 50), 51):
        for index in range(36):
            left, right, dst, mov = rng.choices(range(32), k=4)
            direction = index & 1
            move_dst = 1 if direction else mov
            if index % 3 == 0:
                left = move_dst
            if index % 3 == 1:
                right = move_dst
            if dst == move_dst:
                dst = 0
            words += [major(op, left), (dst << 11) | (mov << 6) | (right << 1) | direction]
    for op in (12, *range(31, 38), 52):
        values = range(1, 33) if op == 37 else range(32) if op == 52 else (-1024, -1, 0, 1, 31, 32, 1023)
        for value in values:
            words += [major(op, 8), imm_word(value, 9)]

    for op in range(13, 19):
        for left, right in ((0, 0), (23, 0), (0, 23)):
            words += [major(op, left), imm_word(3, right), minor(4, 77)]
    for op in (6, 7, 8):
        for ac in (0, -1):
            words += [minor(4, ac), minor(op, 2), minor(4, 88)]
    for op in (17, 18, 19, 20, 21):
        for select in range(4):
            words += [minor(op, (select << 8) | 2), minor(4, -111)]

    # Exercise old-vs-new iterator comparisons and a signed backward branch.
    words += [compact(7, 4, 1), compact(7, 6, 3),
              minor(21, 0), minor(4, 3), minor(5, 3), minor(18, 2), STOP]
    words += [minor(4, 2), compact(3, 1, 1), minor(8, -1)]

    words += wide_get(2, 0x6001) + wide_get(8, 0x6101) + wide_get(9, 0x9234fed0)
    for width in range(3):
        for offset in (-256, -1, 0, 1, 255):
            words += [major(1, 8), mem_word(offset, 9, width),
                      major(0, 8), mem_word(offset, 10, width)]
        words += [minor(0, (1 << 5) | 9),
                  minor(11, (width << 8) | (3 << 5) | 8),
                  minor(9, (width << 8) | (3 << 5) | 8),
                  minor(13, (width << 8) | 5), minor(14, (width << 8) | 5),
                  minor(0, (1 << 5) | 8),
                  minor(12, (width << 8) | (1 << 5) | 9),
                  minor(10, (width << 8) | (1 << 5) | 10)]
        for step in range(8):
            words += [minor(16, (width << 8) | (step << 5) | 8),
                      minor(15, (width << 8) | (step << 5) | 8)]
        words += [major(2 + width, 9), major(6 + width, 10)]
    for widths in product(range(3), repeat=3):
        words += [major(57, 2), triplet_word(widths, 8, 9),
                  major(58, 10), triplet_word(widths, 11, 12),
                  major(57, 0), triplet_word(widths, 1, 3),
                  major(58, 0), triplet_word(widths, 0, 0)]

    # Each near/far stack call lands on a jret and resumes at the following branch.
    for call in ([minor(26, 2)], [major(53), 3]):
        words += call + [minor(6, 2), major(22, 13)]
    for link in ([minor(25, 2)], [major(54), 3]):
        words += link + [minor(6, 2), major(50, 3)]
    for op in (19, 21):
        target = 2 * (len(words) + 5)
        words += wide_get(14, target)
        words += [major(op, 14), minor(6, 2), major(22 if op == 21 else 50, 13 if op == 21 else 3)]
    words += [major(55), 3, STOP, STOP]
    return image(*words)


def cases():
    yield "instruction-mix", instruction_mix()
    yield "data-store-keeps-prefetch", image(major(10, 8), 0x100, compact(7, 1, 19),
                                            major(1, 8), mem_word(0, 1, 1),
                                            compact(2, 1, 1), STOP)
    # An odd RP must fault at jret before restoring the stack or jumping.
    yield "odd-return", image(major(10, 2), 0x80, major(10, 3), 13, major(22), STOP)
    # A three-parcel instruction may cross a 4 KiB boundary.
    entry = image(major(10, 8), 0x0ffe, major(50, 8))
    yield "fetch-crosses-boundary", entry.ljust(0x0ffe, b"\0") + image(*wide_get(9, 0x12345678), STOP)
    yield "last-parcel", image(*wide_get(8, 0xffffe), major(50, 8)).ljust(0xffffe, b"\0") + image(NOP)
    yield "truncated-get32", image(*wide_get(8, 0xffffe), major(50, 8)).ljust(0xffffe, b"\0") + image(major(11, 9))
    yield "long-negative-branch", image(major(10, 8), 8, major(50, 8), STOP,
                                        major(55, 31), 0xffff)  # displacement -1 parcel
    yield "relative-target-underflow", image(minor(6, -2))
    yield "top-of-stack", image(*wide_get(2, 0x100000), major(4, 2), major(8, 9), STOP)
    yield "last-byte", image(*wide_get(8, 0xfffff), major(1, 8), mem_word(0, 8, 0),
                             major(0, 8), mem_word(0, 9, 0), STOP)
    bad = {
        "retired-popp": [major(9)],
        "reserved-major": [major(20)],
        "reserved-minor": [minor(22)],
        "unknown-minor": [minor(31)],
        "unknown-class": [compact(9, 0, 0)],
        "compact-shift-zero": [compact(4, 8, 0)],
        "memory-width-64": [major(0), mem_word(0, 8, 3)],
        "minor-width-64": [minor(9, (3 << 8))],
        "invalid-sext": [major(37), imm_word(33, 8)],
        "invalid-extb": [major(52), imm_word(32, 8)],
        "move-conflict": [major(23), (8 << 11) | (8 << 6)],
        "post-load-conflict": [minor(15, 1)],
        "pop-to-sp": [major(6, 2)],
        "pop3-conflict": [major(58, 8), triplet_word((0, 1, 2), 8, 0)],
        "pop3-to-sp": [major(58, 2), triplet_word((0, 1, 2), 8, 0)],
        "push3-underflow": [compact(7, 2, 1), major(57), triplet_word((0, 0, 2), 1, 2)],
        "pop3-overflow": [*wide_get(2, 0xfffff), major(58, 8), triplet_word((0, 1, 2), 9, 10)],
        "push3-bad-width": [compact(7, 2, 8), major(57), triplet_word((0, 0, 3), 1, 2)],
        "push-underflow": [major(2)],
        "jret-conflict": [major(22, 3)],
        "jcall-odd": [compact(7, 8, 1), major(21, 8)],
        "absolute-jump-odd": [compact(7, 8, 1), major(50, 8)],
        "high-address": [*wide_get(8, 0x100000), major(0, 8), mem_word(0, 9, 0)],
        "store-crosses-limit": [*wide_get(8, 0xffffe), major(1, 8), mem_word(0, 8, 2)],
    }
    for name, words in bad.items():
        yield name, image(*words)


def compare(name, expected, actual):
    # Icarus versions differ in whether $finish adds a diagnostic line.
    actual = [line for line in actual.splitlines() if "$finish called" not in line]
    expected = expected.splitlines()
    if actual != expected:
        diff = difflib.unified_diff(expected, actual, fromfile="emulator", tofile="RTL", n=1)
        sys.exit(f"{name} diverged\n" + "\n".join(list(diff)[:22]))


def main():
    with TemporaryDirectory(prefix="zlx1-") as directory:
        directory = Path(directory)
        reference, simulation, program = (str(directory / file) for file in ("reference", "simulation", "program.bin"))
        run(*shlex.split(os.getenv("CC", "cc")), "-std=c11", "-O2",
            f"-I{MY}", f"-I{ISA}", f"-I{EMU}", TEST / "zlx1_reference.c",
            MY / "MY_commons.c", ISA / "isa/ISA_zerolox.c", EMU / "EMU__CPU.c",
            EMU / "EMU_Machine.c", EMU / "EMU_Memory.c",
            *(f"-Wl,--wrap=ZLX_EMU_write_{width}_Memory" for width in (8, 16, 32)),
            "-Wl,--wrap=MY_fault", "-Wl,--wrap=MY_todo", "-o", reference)
        run(*shlex.split(os.getenv("IVERILOG", "iverilog")), "-g2005", f"-I{RTL}",
            "-s", "zlx1_tb", "-o", simulation, *sorted(RTL.glob("*.v")), TEST / "zlx1_tb.v")
        vvp = shlex.split(os.getenv("VVP", "vvp"))
        compare("first-parcel lengths", run(reference, "lengths", "0", capture_output=True).stdout,
                run(*vvp, simulation, f"+image={program}", "+steps=0", "+wait_seed=0",
                    "+lengths", capture_output=True).stdout)
        run(*vvp, simulation, f"+image={program}", "+steps=0", "+wait_seed=0", "+pc_limits")
        programs = list(cases())
        retired = 0
        for name, binary in programs:
            Path(program).write_bytes(binary)
            if name == "relative-target-underflow":
                steps = "4"
            else:
                steps = "3000" if name == "instruction-mix" else "32"
            expected = run(reference, program, steps, capture_output=True).stdout
            if name == "relative-target-underflow":
                traces = expected.splitlines()
                if len(traces) != int(steps) or any(not line.startswith("R 00000000 00000000 ") for line in traces):
                    sys.exit("Backward branch at zero did not stay at zero")
            elif not expected.splitlines()[-1].startswith("F "):
                sys.exit(f"{name} did not reach its expected fault marker")
            retired += sum(line.startswith("R ") for line in expected.splitlines())
            for seed in (0, 97, 385):
                result = run(*vvp, simulation, f"+image={program}", f"+steps={steps}",
                             f"+wait_seed={seed}", stdout=subprocess.PIPE)
                compare(f"{name} (wait seed {seed})", expected, result.stdout)
        print(f"Matched 65,536 parcel lengths and {len(programs)} programs "
              f"({retired} retirements per bus timing profile).")


if __name__ == "__main__":
    main()
