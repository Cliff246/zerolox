#!/bin/sh
set -eu
cd "$(dirname "$0")"
repo=$(cd "${1:?usage: ./test.sh /path/to/zerolox [reference directory]}" && pwd)
ref="${2:-../reference}"
if [ ! -d "$ref" ]; then ref=../zlx-language-native; fi
ref=$(cd "$ref" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
python3 build.py "$repo" "$ref" >"$tmp/layout"
head -n 1 "$tmp/layout"; tail -n 1 "$tmp/layout"
for runner in compiler program; do
    cc -O2 -I"$repo/src/zerolox/commons" -I"$repo/src/zerolox/emulator" -I"$repo/src/mylibrary" "$ref/run_${runner}.c" \
        "$repo/src/zerolox/emulator/EMU__CPU.c" "$repo/src/zerolox/commons/isa/ISA_zerolox.c" "$repo/src/mylibrary/MY_commons.c" -o "$tmp/run_$runner"
done
for name in example edge signed division compiler; do
    "$tmp/run_compiler" "$ref/compiler.bin" "$ref/$name.tiny" "$tmp/$name.ref"
    "$tmp/run_compiler" compiler-handcoded.bin "$ref/$name.tiny" "$tmp/$name.bin"
    cmp "$tmp/$name.ref" "$tmp/$name.bin"
    echo "PASS byte-identical to reference: $name"
done
cmp "$tmp/compiler.bin" "$ref/compiler.bin"
echo 'PASS hybrid rebuilds the preserved self-hosting fixed point'
"$tmp/run_program" "$tmp/example.bin" 0:2:285 2:4:591751049 6:1:101 8:2:65531 10:2:285
"$tmp/run_program" "$tmp/edge.bin" 0:2:100 6:2:65528 12:4:1 16:4:2147483646 20:2:720 22:2:7 24:1:255 26:2:65535 28:2:9 30:2:65528 32:4:305419896 36:1:0
"$tmp/run_program" "$tmp/signed.bin" 0:2:65532 2:2:65535 4:2:65532 6:2:4 8:2:65535 10:4:2147483648 14:4:4294967294
set -- $(cat "$ref/division.expected")
"$tmp/run_program" "$tmp/division.bin" "$@"
tr '\n\t' '  ' <"$ref/example.tiny" >"$tmp/one-line.tiny"
"$tmp/run_compiler" compiler-handcoded.bin "$tmp/one-line.tiny" "$tmp/one-line.bin"
cmp "$tmp/example.bin" "$tmp/one-line.bin"
echo 'PASS one-line source byte-identical'
bad()
{
    printf '%s\n' "$1" >"$tmp/bad.tiny"
    for rom in "$ref/compiler.bin" compiler-handcoded.bin; do
        if "$tmp/run_compiler" "$rom" "$tmp/bad.tiny" "$tmp/bad.bin" >"$tmp/bad.log" 2>&1; then
            echo "Unexpected successful compilation: $1" >&2; exit 1
        fi
        grep -q 'Native status' "$tmp/bad.log"
    done
    echo "PASS both reject: $1"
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
bad 'proc void main 4294967296 drop end'
bad 'proc void main 0x100000000 drop end'
bad 'proc void main -2147483649 drop end'
bad 'proc void main 0x drop end'
printf '%s\n' 'global u16 answer proc void main 2 1 + @answer ret end' >"$tmp/small.tiny"
"$tmp/run_compiler" compiler-handcoded.bin "$tmp/small.tiny" "$tmp/small.bin"
"$tmp/run_program" "$tmp/small.bin" 0:2:3
len=$(wc -c <"$tmp/small.bin")
cap=0
while [ "$cap" -lt "$len" ]; do
    if "$tmp/run_compiler" compiler-handcoded.bin "$tmp/small.tiny" "$tmp/cap.bin" "$cap" >"$tmp/cap.log" 2>&1; then
        echo "Unexpected successful capacity $cap" >&2; exit 1
    fi
    grep -q 'Native status 1' "$tmp/cap.log"
    cap=$((cap+1))
done
"$tmp/run_compiler" compiler-handcoded.bin "$tmp/small.tiny" "$tmp/cap.bin" "$len"
cmp "$tmp/small.bin" "$tmp/cap.bin"
echo "PASS all $len insufficient output capacities and exact capacity $len"
