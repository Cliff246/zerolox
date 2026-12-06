# Applied W64 kernel review

Use Python 3.10+, a C11 compiler named cc and libm on Linux. From the repository root:

    python -m experiments.tobe.wide.workloads_v2 --cases 1024 --json > original.json
    python -m experiments.tobe.wide.applied.run --cases 4096 --fft-cases 256 --out applied.json
    python -m experiments.tobe.wide.applied.report original.json applied.json review

The native reference in kernels.c and the ZLX programs in programs.py are
separate implementations. All image bytes pass through the provisional W
assembler. Tests compare exact scalar register results, all 64 audio outputs
and both final filter states bit-for-bit. Complete forward complex transforms
are checked against a long-double direct DFT, with maximum per-component
absolute error bounded by N times 3e-7 (FP32) or 2e-15 (FP64). FFT input
reordering, twiddle loads, butterfly operations and output stores are in
the measured image. Forward twiddles are precomputed; transforms are
unrolled. The block filter also performs its input loads and output stores.

Scalar cases use seeded input registers, initial zero destinations and the
literals documented in run.py. Byte counts exclude ABI, constant-pool setup
and input preloading unless these appear in the actual assembly. Tests use
finite FP inputs except designated classification/meter kernels. Native
tests compare the outputs returned by each kernel; the meter explicitly
observes accrued exceptions. This is neither an exhaustive FP validation
nor an execution-time model. The scalar quadratic root solver accepts monic
integral polynomials within its stated coefficient range and returns twice
the roots for perfect-square discriminants, plus a success flag.

Retirement counts include conditional instructions reached on a false guard.
The guard execute/skip columns count the arithmetic separately. The four
single-operation controllers also have a short-guard version producing
descriptive status and selecting on its sign. Sparse and dense updates use
the same code and four channels, with enable true 1/16 and 15/16 of the time.
The callback models a caller with a live condition and a helper reusing C1;
its alternative saves the condition in a spare C register. Count it as ABI
coverage, separately from arithmetic demand. The controller and bit-mask
microkernels deliberately probe candidates. Kernel occurrence in this suite
is not an estimate of frequency in compiled production code.
