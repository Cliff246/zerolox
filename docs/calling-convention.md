# Zerolox calling convention

This is the provisional scalar convention. It covers values that fit in one
R register.

## Registers

| Registers | Role |
| --- | --- |
| `a0–a7` | Caller-saved argument registers. `a0` is also the canonical scalar return register. |
| `t0–t5`, `ac` | Caller-saved temporaries. |
| `s0–s9`, `ix`, `cx`, `iy`, `cy` | Callee-saved registers. |
| `sp` | Stack pointer. The callee unwinds its own frame before returning. |
| `rp` | Return pointer. A stack call saves the caller's `rp` and installs the new return address. `jret` restores the saved `rp`. |

A function that uses a frame pointer keeps it in `s9` and preserves the
caller's `s9`. A frameless function can use `s9` as an ordinary callee-saved
register.

## Arguments and returns

The first eight single-register arguments go in `a0–a7` in order. On entry,
argument zero is in `a0`. `ac` may mirror it when the caller and callee can
establish that equality. A general callee can assume any value in `ac`
and may overwrite it immediately. The caller saves any live `ac` value
that must survive a call.

A scalar result is returned in `a0`. Native returns also mirror it in `ac`.
`jret a0` copies a result from `ac` into `a0` as part of the return.
Callers use `a0` when the mirror is unknown. When a caller knows the mirror
holds, it can consume `ac` immediately or forward the result as argument
zero without a copy, provided the relevant register still holds it.

## Stack arguments

Stack arguments sit above the saved `rp` for each convention. On entry
from a stack call, the saved `rp` begins at `[sp]` and the stack argument
area begins at `[sp + pointer_size]`. The saved slot is four bytes on
Zerolox-1 and would be eight bytes for a 64-bit pointer convention.
The slot size follows the convention's pointer width.
See the [wire forms](wire-forms.md) for the Zerolox-1 call and return
instructions.

The layout of individual stack arguments, call-boundary alignment, outgoing
argument cleanup, the frame-pointer anchor, and varargs remain open.
Conventions for 64-bit R registers, 128-bit wide registers, and vector
registers will specify their argument and result assignments, preservation
rules, and any padding in the stack argument area.
