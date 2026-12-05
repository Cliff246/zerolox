# Chibicc density experiment

Provisional R32 stack masks and native-width stack load; hand-allocated
accumulator and temporary-register live ranges. The original and optimized
listings are retained for comparison.

Run `bash experiments/tobe/chibicc-density/run.sh` from the repository root
with GCC (GNU C23) and Python 3.

| Metric | Baseline | Optimized |
|---|---:|---:|
| Instruction bytes (includes 14 external return stubs) | 2962 | 2594 |
| Static instructions | 1167 | 995 |
| Full flat image bytes (includes data/alignment) | 3792 | 3424 |
| Steps across 90 differential inputs | 693365 | 583507 |

The harness uses the actual C emulator, with host callbacks at missing
C-library function labels. It compares return status and generated assembly
format strings/arguments, not native execution of the generated x86 code.
Four smoke inputs and 90 extended inputs passed. The stack test exercises
all 16384 masks at each of 8, 16 and 32 bits (49152 round trips).
The frame padding removal assumes the R32 ABI has no stronger stack alignment
requirement than the existing emulator. Counts are instructions, not cycles.
The density pass shortens branches, reuses nearby call relays, and shares
identical epilogues and tail sequences. The optimized listing uses 2,566
instruction bytes when the 14 return stubs are excluded. A separate Clang
19 RV32IC + Zcb + Zcmp build used 2,600 instruction bytes with its stubs
excluded. This harness does not reproduce that RISC-V build.
