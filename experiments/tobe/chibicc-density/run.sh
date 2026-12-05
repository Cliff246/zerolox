#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
src=../../../src/zerolox
trap 'rm -f emu.so' EXIT
gcc -std=gnu23 -O2 -shared -fPIC -I. -I"$src/commons" -I"$src/emulator" "$src/commons/isa/ISA_zerolox.c" "$src/emulator/EMU_Machine.c" "$src/emulator/EMU_Memory.c" "$src/emulator/EMU__CPU.c" -o emu.so
python3 validate.py
