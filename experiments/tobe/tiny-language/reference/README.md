# Zerolox language v1 — self-hosted native bootstrap

## Result

The C prototype from the previous step now compiles a compiler written in the new language itself. The resulting native image compiles its own source on ZLX-1. That second generation also compiles itself, and the third-generation ROM is byte-for-byte identical to generation two.

| Artifact | Measured bytes |
|---|---:|
| compiler.tiny (compiler source) | 25,547 |
| bootstrap.bin (C-compiled stage 1) | 21,220 |
| compiler.bin (ZLX-compiled stage 2/3) | 20,610 |
| Compiler global workspace | 4,058 |
| Observed max compiler evaluation stack, self-compilation | 12 |
| Observed max compiler frame storage, self-compilation | 106 |

The 4 KiB ROM goal **is not met**. This is an intentionally straightforward high-level self-hosting bootstrap, not the eventual hand-written native assembly compiler. It is uncompressed, and no host translator processes input programs after the native compiler has been loaded. The 20,610-byte executable ROM must not be confused with program output size. No changes were made to ZLX-1 or the upstream repository.

A compact handwritten implementation should replace this compiler's frequent frame-based helper calls, repeated keyword-string comparisons and RAM-state movement with register-resident assembler routines, fixed opcode templates and the existing compact symbol/branch machinery. This compiler is a differential-test baseline for that rewrite, not a claim that it will fit under 4 KiB.

## Language

```
struct list
    local u16 size
    local ptr.u8 array
end

global u16 answer

proc u16 square
    arg u16 x
    $x $x * ret
end

proc void main
    local list items
    local u8 buffer[60]
    local u16 i

    0 @i
    while $i 60 < do
        255 @buffer[i]
        $i 1 + @i
    end
    12 call square @answer
    &buffer @items.array
    60 @items.size
    ret
end
```

The syntax is a whitespace-separated token stream (no mandatory newlines, braces, colons, or semicolons); line comments begin with #. Struct names appear immediately after struct. Procedures declare arguments, then locals, then code. Fields reuse local. Postfix expressions support 8/16/32-bit signed/unsigned integers, pointer casts, named storage, mixed-width cached stack, typed pointer member access, constant or named array indexes, strings, conditionals, loops, recursion, immediate calls to previously defined procedures, arithmetic, bitwise operators, comparisons, dup/drop/swap/over, ld8/16/32 and st8/16/32.

This is a prototype, not a strongly type-safe language or a production compiler. It supports its own source and the included tests, not a formal equivalence proof with the C reference. It uses bounded shared symbol/argument/control tables (144 symbols including types, 64 types including primitives, 256 argument entries, 64 evaluation entries, 32 control blocks). No forward calls, aggregate-by-value, computed subscript expressions, heap, dynamic bounds checks, or filesystem. The source buffer must be valid and NUL terminated. Error checking is not exhaustive. Signed/unsigned division requires matching signedness; casts can be explicit. Literal strings are read-only in the generated image by convention.

## Native compiler loader contract

Load bootstrap.bin or compiler.bin at an even address and initialize:
- RP: return address, SP: valid descending evaluation stack.
- S7: a disjoint zero-initialized 4,058-byte compiler global memory block.
- S8: valid ascending frame-storage base, S9: caller frame base (zero is fine).
- Write the compiler interface fields at offsets below within S7. Source and output must be disjoint from each other, the compiler image, globals, and stacks.

| Offset | Width (bytes) | Input/output |
|---|---:|---|
| 0 | 4 | NUL-terminated source pointer |
| 4 | 4 | output pointer |
| 8 | 2 | output capacity (0..65534) |
| 10 | 2 | output bytes written (0 on failure) |
| 12 | 2 | status (0 success, 1 capacity/limits, 2 syntax, 3 symbol/type, 4 stack, 5 block/phase, 6 unsupported) |
| 14 | 2 | required global bytes for emitted program |
| 16 | 2 | diagnostic evaluation-depth estimate |

The target program uses the same private ABI for S7/S8/S9/SP/RP. This native backend also initializes S6 to 65535 on entry for narrow arithmetic normalization. Generated programs must have their own disjoint globals and stacks. Initialize globals externally, locals are uninitialized. Physical timing and executable-cache synchronization are not tested.

## Rebuild and execute

The only external development dependency is a checkout of the existing Zerolox C emulator/decoder. Verified at Cliff246/zerolox commit c0ba3f09dd7e9752a169bfd492b001dc860cdbd1.

```sh
./test.sh /path/to/zerolox
```

The included bootstrap.c is the previous C prototype; it is used only to construct stage 1. run_compiler.c loads the native compiler into the upstream CPU model, sets input/output pointers in its globals and executes actual decoded instructions. It does not parse or compile the input. run_program.c executes the resulting binary on the same CPU model and checks selected globals and stack restoration.

The tests reproduce both shipped ROMs, prove a byte-identical self-bootstrap fixed point, execute mixed-width arrays, structures, pointers, recursion, signed arithmetic and 32 unsigned quotient/remainder cases, verify one-line and formatted source emit identical bytes, reject 12 malformed examples, check all 44 insufficient output capacities for the small test and its exact capacity, and check ROM/source integrity and global/output canaries. The larger example emits 352 bytes and runs in 793 emulated instructions with an 8-byte peak evaluation stack, 42-byte frame high water. See test-results.txt for actual execution results; instruction counts are not cycle counts.
