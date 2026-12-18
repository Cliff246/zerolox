#!/usr/bin/env python3
"""A raw-frame peer for the Zerolox localhost virtual Ethernet cable."""

import argparse
import socket


def show(frame):
    if len(frame) < 14:
        print("Truncated Ethernet frame:", frame.hex(" "))
        return
    print(f"{len(frame)} bytes | dst={frame[:6].hex(':')} "
          f"src={frame[6:12].hex(':')} type=0x{frame[12:14].hex()}", flush=True)
    print(frame.hex(" "), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=int, default=42001)
    parser.add_argument("--peer", type=int, default=42000)
    parser.add_argument("--send", help="one optional Ethernet frame as hexadecimal bytes")
    args = parser.parse_args()

    frame = bytes.fromhex(args.send) if args.send is not None else None
    if frame is not None and not 14 <= len(frame) <= 1518:
        parser.error("Ethernet frame must contain 14-1518 bytes")

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("127.0.0.1", args.local))
        sock.connect(("127.0.0.1", args.peer))
        print(f"Virtual cable: localhost:{args.local} <-> localhost:{args.peer}", flush=True)

        if frame is not None:
            sock.send(frame)
            print("Sent:", flush=True)
            show(frame)

        try:
            while True:
                show(sock.recv(65535))
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
