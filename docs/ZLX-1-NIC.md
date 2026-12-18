# ZLX-1 experimental network interface

This is a polling-only Ethernet-frame adapter. There are no interrupts, DMA,
descriptor rings, TCP/IP implementation, or cycle-accurate device timings.
Each machine instruction runs the device update callbacks after CPU state is
committed. RAM and NIC use the same device table and byte-wide bus callbacks.

The MMIO range is 0xffff0000 through 0xffff1fff. All addresses below are offsets
from 0xffff0000. Registers are little-endian. Ethernet fields remain in their
original on-wire byte order; do not write a host-endian integer directly into
an Ethernet header unless you explicitly account for byte order.

| Offset | Width | Access | Meaning |
|---|---:|---|---|
| 0x0000 | 1 byte | read | Status |
| 0x0001 | 1 byte | write | Command |
| 0x0002 | 2 bytes | read | RX frame length |
| 0x0004 | 2 bytes | read/write | TX frame length |
| 0x0800 | 1518 bytes | read/write | TX frame buffer |
| 0x1000 | 1518 bytes | read | RX frame buffer |

Status bits: bit 0 = backend open (not evidence the remote peer exists),
bit 1 = RX ready, bit 2 = TX busy, bit 3 = sticky I/O error.
Command bits: bit 0 = submit TX, bit 1 = release RX, bit 2 = clear error.
Write commands with byte stores; a multi-byte store touching unrelated
registers is not an atomic operation.

TX: wait for TX busy to clear, write an Ethernet frame into the TX buffer,
store its length, and issue command 1. Do not modify TX while busy.
The update callback attempts to transfer one complete frame to the backend.
RX: poll RX ready, read the RX length and bytes, then issue command 2.
The adapter does not overwrite an occupied RX buffer; backend queue overflow
can still drop frames.

Frames are 14-1518 bytes including the Ethernet header, without the preamble
or FCS. The NIC does not pad short frames, calculate checksums, filter MAC
addresses, or supply a MAC address. Guest software is responsible for frame
contents (use a locally administered unicast MAC for the first lab). This is
a virtual NIC, not a physical Ethernet transceiver.

## macOS and Linux: portable virtual wire

The first backend transfers one complete Ethernet frame inside each UDP
datagram over IPv4 loopback. The UDP/IP headers are host-only transport
details, never visible inside the ZLX buffers. It needs no elevated privileges
and never sends to addresses outside localhost.

A normal CMake build also stages the experimental R assembler at
`build/pyasm/` and the peer at `build/networking/peer.py`.
Running `python3 pyasm csv.asm` writes `csv.bin` by default. On Windows,
`py pyasm csv.asm` is equivalent. C test executables are under
`build/testing/`; run them with `ctest` from the build root.
The Python assembler reads the copied C ISA definitions, so its opcodes match
the emulator build. It is independent of the official C assembler.
For example, from the build directory:

```sh
python3 pyasm pyasm/example.zlx -o image.bin
```

Start a Python peer in one terminal (from the repository root):

```sh
python3 experiments/networking/peer.py
```

Run the emulator in another, with a guest network program as its image:

```sh
./ZLX_emu image.bin 1000000 udp:42000:42001
```

The third positional argument is `udp:local_port:peer_port`. To connect two emulators,
reverse the ports on the second one instead of opening the Python peer.

For host-side debugging, export the guest RAM after a finite run:

```sh
./ZLX_emu image.bin 1000 udp:42000:42001 --dump-memory ram.bin
xxd ram.bin
```

The optional flag writes the full 1 MiB RAM image to the given file (replacing
it if it already exists). Guest RAM starts zero-filled before loading the
program image. The dump contains neither CPU registers nor MMIO devices and
does not perform bus accesses. It is written after the instruction limit is
reached normally, not when a guest fault aborts execution.

The peer prints complete frames and decodes the two MAC addresses and
EtherType. Its optional `--send` argument injects one hex-encoded raw frame
when it starts; start the receiving emulator before sending. This backend
connects a host application to the virtual NIC, not the native macOS IP stack.
A subsequent vmnet or user-space network backend can connect the same guest
interface to a real host network.

## Linux: native Ethernet interface (optional)

```sh
sudo ip tuntap add dev zlx0 mode tap user "$USER"
sudo ip addr add 192.168.77.1/24 dev zlx0
sudo ip link set zlx0 up
./ZLX_emu image.bin 1000000 tap:zlx0
```

This attaches to a Linux TAP interface with packet-information headers
disabled. Configure the guest with a locally administered Ethernet address
and, later, 192.168.77.2/24. No bridging, IP forwarding, or internet access is
configured by these commands. Remove the temporary interface after the lab:

```sh
sudo ip tuntap del dev zlx0 mode tap
```

The default backend (`none` or no argument) remains disconnected to preserve
the existing CLI. Windows builds can use the disconnected adapter; a live
Windows backend has not been implemented.

## First networking lab

1. Send an experimental EtherType (0x88b5) frame to the local peer.
2. Receive a frame from a second emulator or the Python peer.
3. Implement ARP for IPv4 address resolution on a Linux TAP link.
4. Build IPv4 and ICMP, followed by UDP and then TCP.

The MMIO interface stays unchanged when the host transport changes.

## Debug display

A separate byte-wide, write-through text display is mapped at 0xffff2000.
Store an ASCII byte at 0xffff2000 to print it immediately on the emulator's
standard error stream (so the existing register dump on standard output
is unchanged). Reading 0xffff2001 returns 1 if the output stream has no
recorded error, 0 otherwise. There is no framebuffer, font, scrolling
hardware, DMA or interrupt. Use a newline to finish a diagnostic line.

For example:

```asm
get t0, 0xffff2000
get t1, 72
st t1, [t0]
get t1, 105
st t1, [t0]
get t1, 10
st t1, [t0]
```

This prints `Hi` followed by a newline. The sample is also staged as
`asm/display.asm` in the build directory:

```sh
python3 pyasm asm/display.asm
./ZLX_emu asm/display.bin 7
```
