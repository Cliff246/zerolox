# R32 views in an R64 thread

The native C emulator uses one CPU, one 64-bit R register file, and one RAM
backing. An R64 thread can enter different R32 views in sequence. While a
view is active, the same decoder and execution handlers apply R32 operand,
address, PC, and stack rules.

## Loader entry and return

The loader initializes the input registers, including the local R32 stack
pointer, and calls ZLX_EMU_enter_r32_Machine with an aligned local entry,
an aligned native continuation, and the view's mappings. This is an
emulator API. A hardware entry instruction and an OS ABI are still open.

Entry validates the mappings and the initial fetch and stack slot. It saves
the native continuation in CPU control state, narrows the live general
registers, pushes the previous low-word link on the R32 stack, and installs
an odd link. In R32, a register write copies bit 31 into bits 32–63. Code
that needs live native register values after entry must save them in
memory before entering and restore them explicitly after returning.

An odd indirect target in R32 resumes the saved native continuation. The
value of the odd target supplies no bits to the native PC. An odd jret
commits its R32 pop and register effects before returning. Odd j, jlink,
and jcall wake R64 without a guest-side link write or push. An odd
indirect target in native R64 still faults.

## Memory views

The loader supplies sparse ranges mapping local 32-bit addresses to the
machine's existing RAM, with read, write, and execute permissions. Code,
data and stack can use disjoint ranges. Two successive views can map the
same backing bytes and observe each other's committed writes. A native
access to those bytes sees the same data, with no handoff copy.

A data access forms its effective address at R32 width before translation.
The full access is checked before any bytes are transferred, including
across adjacent ranges. Local ranges may not overlap and executable
backing in the active view may not also have a writable alias in that
view. The C emulator still uses its existing fatal process fault behavior.
The probe does not define a syscall or sercall ABI.

## Run

Run from the R64 checkout root. The native probe needs only the rebuilt
R64 library. The optional stock R32 build is a comparison oracle for the
single-instruction differential test.

```sh
build_dir=$(mktemp -d)

build_emulator() (
    cd "$1" || exit
    cc -shared -fPIC -O2 -fsanitize=undefined -fno-sanitize-recover=undefined \
        -Isrc/mylibrary -Isrc/zerolox/commons \
        src/mylibrary/MY_commons.c src/zerolox/commons/isa/ISA_zerolox.c \
        src/zerolox/emulator/EMU__CPU.c src/zerolox/emulator/EMU_Machine.c \
        src/zerolox/emulator/EMU_Memory.c -o "$2"
)

build_emulator . "$build_dir/r64.so" &&
python3 -m experiments.tobe.boundary.probe "$build_dir/r64.so"
```

To compare R32 execution against the stock C emulator, continue in the
same shell:

```sh
mkdir "$build_dir/r32"
git archive 4a4d372 | tar -x -C "$build_dir/r32"
build_emulator "$build_dir/r32" "$build_dir/r32.so" &&
python3 -m experiments.tobe.boundary.probe "$build_dir/r64.so" \
    --r32-reference "$build_dir/r32.so"
```
