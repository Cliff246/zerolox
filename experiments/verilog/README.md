# Zerolox-1 RTL

`zlx1` is a synthesizable Verilog-2005 core for the integer instructions
executed by the C emulator. It keeps the emulator's 32-bit registers and
arithmetic. Register zero is hardwired, and the accumulator has a dedicated read
path. One general register read and one register write can occur per cycle.

| Stage | Work |
| --- | --- |
| Fetch | Assemble one, two, or three 16-bit parcels into a single instruction buffer. Fetch may overlap an older instruction's execution. |
| Decode | Extract operands and control from the assembled instruction. Hold the buffer while execute is busy. |
| Execute | Read operands, run the shared ALU or memory sequencer, and retire in order. Serialize the writes of fused instructions, stack operations, and calls. The next instruction can enter execute on a retiring instruction's last cycle. |

General register dependencies resolve by keeping one instruction in execute
until its final write. A fused accumulator move supplies the new value to
either ALU operand that reads the move destination. Taken branches redirect
fetch. Stores preserve prefetched instructions. Software must keep executable
bytes unchanged while the core is running. The single fetch buffer and shared
bus can leave cycles between retirements, even on a zero-wait-state bus.

## Interface

Reset is synchronous and active high. After reset deasserts, the core spends
30 clocks clearing the general register file through its write port. It then
fetches from byte address zero. Instruction addresses must be even. An odd
indirect jump or return target faults before the instruction changes state.
Relative branches, sequential PC advances, and generated link addresses
clamp to the architectural range `0x00000000–0xfffffffe`. Fetches outside
the mapped bus window still fault.

A bus transfer occurs on a rising edge with both `bus_valid` and `bus_ready`
high. The core holds the request stable while it waits. `bus_addr[19:0]` is the
aligned byte address of a word in the 1 MiB address space. Byte-enable bit 0
selects bits 7:0 at that address. Bit 1 selects bits 15:8 at the next byte
address. Supply read data on the acceptance edge. The top-level read and write
ports represent the two directions of the same 16-bit bus.

`bus_fetch` identifies speculative instruction reads. Execute gives data
accesses priority after any pending fetch transfer completes. The core splits
32-bit and unaligned accesses into 16-bit or byte transfers. Memory follows
the emulator's little-endian layout, zero-extended loads, and bounds checks.

Sample `retire_pc` and `retire_next_pc` on a rising edge with `retire_valid`
high. The edge completes the instruction. Illegal opcodes, conflicting writes,
and out-of-range accesses stop execution and assert sticky `fault`. In that
state `retire_pc` holds the faulting instruction's address. Reset restarts the
core. The emulator defines no interrupt delivery, cache, or external bus
error behavior.

## Verification

Run from the repository root with Python 3, Icarus Verilog, and a C compiler
with GNU-compatible linker wrapping.

```sh
python3 experiments/verilog/tests/differential.py
```

On the native R64 experiment branch, set `ZLX_RTL_C_REFERENCE_ROOT` to a
checkout of the R32 `master` to test this 32-bit RTL against the matching
C emulator.

The suite compares every possible first-parcel length, then matches each
retirement, all 32 registers, each written byte, and terminal fault states
against the C emulator. It runs with immediate memory responses and two
repeatable wait-state patterns. It also checks request stability while stalled.
The PC limit test exercises the upper architectural bound directly.

### PC saturation verification

The published revisions `db82a45` (`master`) and `c4660e4`
(`experiments/r64-local`) matched the R32 C reference on all 65,536
first-parcel length checks and all 34 programs. Each run matched 1,077
instruction retirements per bus timing profile across three profiles.
The checks include a backward branch from zero and a direct RTL test
at the top of the PC range.

At `db82a45`, the Python R32 model also matched the C emulator on
2,784 single-instruction cases across 87 opcode forms.

## Transistor budget

Yosys 0.52 and ABC map the core outside the register file to 5,230 combinational
cells and 362 flip-flops. A rough static-CMOS model assigns 2 transistors to an
inverter, 4 to NAND/NOR, 6 or 8 to AOI/OAI, 10 to an inverted mux, 12 to a mux
or XOR/XNOR, and 24 to a flip-flop. This gives about **37,200 transistors**
before the register file. Thirty 32-bit words with 8-transistor bit cells
would add 7,680 and leave about **5,100** for register-file periphery and
other overhead within the 50k budget. The actual layout, timing, clock tree,
and pads need physical implementation. The supplied flip-flop register-file
model yields about **78,100 transistors** in the same model.

To reproduce the core-only cell count from the repository root:

```sh
yosys -Q -p '
    read_verilog -I experiments/verilog/rtl experiments/verilog/rtl/*.v
    blackbox zlx1_register_file
    synth -flatten -top zlx1 -noabc
    dffunmap
    abc -g cmos
    clean
    check -assert
    stat
'
```

Remove the `blackbox` command to map the supplied register file alongside the
core. A custom register file must provide the same asynchronous-read and
synchronous-write interface as `zlx1_register_file`.
