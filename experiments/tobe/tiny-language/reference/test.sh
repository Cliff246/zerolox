#!/bin/sh
set -eu
cd "$(dirname "$0")"
repo=$(cd "${1:?usage: ./test.sh /path/to/zerolox}" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
cc -std=c11 -Os -Wall -Wextra -Werror bootstrap.c -o "$tmp/host"
for runner in compiler program; do
    cc -O2 -I"$repo/src/zerolox/commons" -I"$repo/src/zerolox/emulator" -I"$repo/src/mylibrary" "run_${runner}.c" \
       "$repo/src/zerolox/emulator/EMU__CPU.c" "$repo/src/zerolox/commons/isa/ISA_zerolox.c" "$repo/src/mylibrary/MY_commons.c" -o "$tmp/run_$runner"
done
"$tmp/host" compiler.tiny "$tmp/bootstrap.bin" >"$tmp/layout.txt"
cmp bootstrap.bin "$tmp/bootstrap.bin"
head -n 1 "$tmp/layout.txt"
"$tmp/run_compiler" "$tmp/bootstrap.bin" compiler.tiny "$tmp/stage2.bin"
cmp compiler.bin "$tmp/stage2.bin"
"$tmp/run_compiler" "$tmp/stage2.bin" compiler.tiny "$tmp/stage3.bin"
cmp "$tmp/stage2.bin" "$tmp/stage3.bin"
echo 'PASS native compiler reproduces itself byte-for-byte'
"$tmp/run_compiler" "$tmp/stage2.bin" example.tiny "$tmp/example.bin"
"$tmp/run_program" "$tmp/example.bin" 0:2:285 2:4:591751049 6:1:101 8:2:65531 10:2:285
"$tmp/run_compiler" "$tmp/stage2.bin" edge.tiny "$tmp/edge.bin"
"$tmp/run_program" "$tmp/edge.bin" 0:2:100 6:2:65528 12:4:1 16:4:2147483646 20:2:720 22:2:7 24:1:255 26:2:65535 28:2:9 30:2:65528 32:4:305419896 36:1:0
"$tmp/run_compiler" "$tmp/stage2.bin" signed.tiny "$tmp/signed.bin"
"$tmp/run_program" "$tmp/signed.bin" 0:2:65532 2:2:65535 4:2:65532 6:2:4 8:2:65535 10:4:2147483648 14:4:4294967294
"$tmp/run_compiler" "$tmp/stage2.bin" division.tiny "$tmp/division.bin"
# Trusted fixture of offset:width:value assertions.
set -- $(cat division.expected)
"$tmp/run_program" "$tmp/division.bin" "$@"
echo 'PASS 32 unsigned division/remainder cases (64 asserted values)'
tr '\n\t' '  ' <example.tiny >"$tmp/one-line.tiny"
"$tmp/run_compiler" "$tmp/stage2.bin" "$tmp/one-line.tiny" "$tmp/one-line.bin"
cmp "$tmp/example.bin" "$tmp/one-line.bin"
echo 'PASS one-line source byte-identical'
bad()
{
    printf '%s\n' "$1" >"$tmp/bad.tiny"
    if "$tmp/run_compiler" "$tmp/stage2.bin" "$tmp/bad.tiny" "$tmp/bad.bin" >"$tmp/bad.log" 2>&1; then
        echo "Unexpected successful compilation: $1" >&2; exit 1
    fi
    grep -q 'Native status' "$tmp/bad.log"
    echo "PASS rejected: $1"
}
bad 'proc void main local u16 x arg u16 y end'
bad 'proc void main 1 drop local u16 x end'
bad 'proc void main 1 if then end end'
bad 'struct x local void y end proc void main end'
bad 'struct x local x self end proc void main end'
bad 'proc void main local u8 a[2] 1 @a[2] end'
bad 'proc void main call unknown end'
bad 'proc void main 1 ret end'
bad 'proc u16 main ret end'
bad 'proc void main local u16 x while $x 3 < do end'
bad 'proc void main "unterminated'
bad 'proc void f arg u32 x end proc void main 1 call f end'
echo 'global u16 answer proc void main 2 1 + @answer ret end' >"$tmp/small.tiny"
"$tmp/run_compiler" "$tmp/stage2.bin" "$tmp/small.tiny" "$tmp/small.bin"
"$tmp/run_program" "$tmp/small.bin" 0:2:3
len=$(wc -c <"$tmp/small.bin")
cap=0
while [ "$cap" -lt "$len" ]; do
    if "$tmp/run_compiler" "$tmp/stage2.bin" "$tmp/small.tiny" "$tmp/cap.bin" "$cap" >"$tmp/cap.log" 2>&1; then
        echo "Unexpected successful capacity $cap" >&2; exit 1
    fi
    grep -q 'Native status 1' "$tmp/cap.log"
    cap=$((cap+1))
done
"$tmp/run_compiler" "$tmp/stage2.bin" "$tmp/small.tiny" "$tmp/cap.bin" "$len"
cmp "$tmp/small.bin" "$tmp/cap.bin"
echo "PASS all $len insufficient output capacities and exact capacity $len"
