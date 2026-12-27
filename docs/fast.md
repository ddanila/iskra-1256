# FAST v0.1 for the Iskra-1256

FAST compiles structured programs to native code for a replacement 16 KiB
ROM. The target is the original processor. A program owns the machine from
power-on, including page zero and the peripherals. There is no П7 runtime
in the generated image.

From the repository root with the [checkout prerequisites](../README.md#reproduce),
try the greatest common divisor of 119 and 34.

```sh
python3 -m tools.fast run examples/fast/gcd.fast --arg 119 --arg 34
python3 -m tools.fast compile examples/fast/gcd.fast -O2 -o build/fast/gcd
python3 -m tools.fast dump-ir examples/fast/gcd.fast
```

The result is 17. The runner preloads arguments into the cells assigned to
`main`. Its JSON includes the result, retired instructions, nominal 100 ns
ticks and raw device 5 output in hexadecimal. The run stops before the
`done` self-jump. A 200 million step budget bounds runaway programs.

Open [the examples](../examples/fast) to compare each program with its
handwritten control. The compiler emits readable assembly, a listing, a
ROM image and validity mask, the assembler symbol map and a `.fast.json`
file mapping ROM addresses to source lines and variables to RAM cells.
Line zero denotes startup. Keep the validity mask with the image. The
intermediate listing groups instructions by source line before page layout.

## Language

```text
byte values[256]

proc checksum(p: page): byte
    byte sum = 0
    for i = 255 downto 0
        sum += p[i]
    end
    return sum
end

proc main(): byte
    values[0] = 9
    values[255] = 3
    return checksum(values)
end
```

The runner supplies zero-filled RAM before loading the arguments. On
hardware initialize every cell you read, including the remaining 254
elements in this example. The compiler clears ACC at entry. It leaves
uninitialized variables and arrays alone so the loader can supply data.

* Use one statement per line, case-sensitive names, `//` comments, decimal
  or `0x` literals and `const limit = 12`. Globals precede procedures.
  Local names have procedure scope. Initializers run at their declaration.
* `byte` and little-endian `word` are unsigned, wrapping at 256 and 65536.
  An operation uses the wider operand and widens to its immediate assignment
  or return destination. Nested expressions use their own widths. Widen
  before arithmetic with `word(x)` and narrow explicitly with `byte(x)`.
  Comparisons produce `bool`. Conditions also accept nonzero integers.
* From low to high precedence use `or`, `xor`, `and`, comparisons
  (`= <> < > <= >=`), `shl shr`, `+ -`, `* / mod`, then unary `not` or
  minus. Operators within a binary group associate left. Logic is bitwise
  and evaluates both sides. Integer division truncates. Zero divisors
  cause a compile error when known or a jump to `trap` at runtime.
* Assign with `=`, `+=`, `-=`, `*=` or `/=`. A byte array occupies one
  aligned RAM page and accepts 1–256 elements. A `page` argument carries
  the page number by value. Index with a byte. Only constant array indices
  get bounds checks. Use `--kib` for 4, 8, 16, 32, 48 or 64 KiB.
* Close `if` with optional `else`, `while`, `for` and `proc` with `end`.
  Close `repeat` with `until condition`. Both `to` and `downto` include
  the last value. The compiler supplies a byte index if absent. Bounds
  are evaluated on entry. Leave the loop variable to the compiler.
* Call procedures with parentheses. Omit the result type for a procedure
  without a value. Arguments are passed by value. Frames are static,
  siblings share storage and the maximum call depth is 16. Recursion
  is rejected. Use `main` without arguments for standalone ROMs unless
  a loader supplies the argument cells.
* `peek(address)` reads a byte and `poke(address, value)` writes one.
  `io(command)`, `xchg(output)` and `poll()` expose device status, input
  and request state. Raw memory and assembly can overwrite compiler cells.
  Inspect the map before using them. For example, `asm ADDI 23 | ST B0`
  writes 23 into B0. A sequence starts and ends with ACC clear. The
  compiler forgets PAGE after inline assembly. Only straight-line arithmetic,
  logic, stores, PAGE, decimal and device instructions are accepted.

## Code generation

The [compiler](../tools/fast/compiler.py) allocates A0–A5 for indices
where possible, B0–BF for hot variables and the rest of page zero from
0030 for spills. A6 stages indirect addresses and A7 handles discarded
results and spilled subtraction. The first 24 bytes stay available for
decimal operations. The linker packs groups that end with ACC clear.
Cross-page jumps use a single-entry DISPATCH vector. Calls across the
8 KiB boundary use BANK. A return restores the calling bank.

`-O0` materializes arithmetic results in temporary cells. `-O1` folds
constants, removes unreachable procedures and simplifies assignments.
The default `-O2` also uses retained-address stores, carries for loop
tests, constant PAGE hoisting, short inlining, direct indexed operands
and selected constant-multiply tables. An ascending sum from zero can
run backwards. These are local optimizations. Division uses repeated
subtraction and variable bit operations can be expensive.

The [checksum](../examples/fast/checksum.fast) uses this seven-byte loop.

```asm
again:
    ADD B0
    ADD [A0]
    ST B0
    ADD A0
    SUBK.ST 1
    BW2 again
```

The final subtraction wraps zero to 255 and clears W2. The loop costs
14.8 nominal microseconds per byte. The full 256-byte run includes setup,
restoring the loop index and moving the result to the return cell.

## Reproduce the comparison

```sh
make fast-test
make fast-bench
```

The [tests](../tests/test_fast.py) exercise every pair of byte operands,
word boundaries, calls, branches across ROM halves and both circuit
runners on short generated programs. The [benchmark](../tools/fast/bench.py)
writes the complete table to `build/fast/bench/report.md` and raw counts,
revision, firmware digests and results to `results.json` alongside the
generated assembly and keyboard listings. Values are from the
[functional timing model](functional.md), with the partly reconstructed
П7 image. They do not measure physical hardware.

The initial run with emulator revision `0d2cb79` gave these nominal
microseconds on the 4 KiB model. Each row uses the larger input where
two sizes were tested.

| Kernel | Hand assembly | FAST O0 | FAST O2 | П7 |
|---|---:|---:|---:|---:|
| Sum through 20 | 270.8 | 544.4 | 280.8 | 120303.0 |
| Fibonacci 12 | 185.3 | 470.6 | 270.5 | 99250.2 |
| GCD of 119 and 34 | 103.6 | 147.2 | 122.8 | 24857.3 |
| Prime count through 16 | 4917.1 | 6440.7 | 5045.4 | 1367392.8 |
| Sort 8 bytes | 1158.5 | 2110.5 | 1337.3 | 319990.4 |
| Multiply 15 by 16 | 110.8 | 118.8 | 110.8 | 3289.0 |
| Checksum | 3796.7 | 9118.9 | 3804.0 | — |
| Copy one page | 6044.9 | 8984.9 | 6048.2 | — |
| Sieve through 127 | 7397.5 | 11249.6 | 8339.5 | — |

The geometric mean of FAST O2 time divided by assembly time was 1.125
across all 16 input cases. The unrolled multiply matches assembly.
Fibonacci has the largest gap. The handwritten loop alternates destination
registers while FAST copies both values each iteration. GCD tests equality
and order separately. Sorting retains two elements for a potential swap.
The sieve saves the upper bound and materializes each flag. Prime counting
uses trial subtraction and a separate divisor test. The sum and page
operations pay mostly for entry and result handling.

### Timing boundaries and inputs

Native code runs from the first instruction of `main` or the hand kernel
to the address of `done`. The runner supplies identical inputs before the
timer starts. Sorting, copying and checksumming use a pseudorandom page
with seed 1256. Check the entire output range for sorting and copying.
The sieve needs a cleared page and a limit at most 127 so the marking
index cannot wrap. GCD expects positive arguments. The Python oracle
checks every output before publishing a report.

For П7 the runner types a stored program, initializes inputs and brackets
the work with two ПЕЧАТЬ statements. After the first entry at 20ED,
measurement starts at the next statement boundary at 21E5. The runner
keeps the last 21E5 snapshot preceding the second 20ED entry. This
excludes both prints, boot, editing and translation. The second print
supplies the result. See the [firmware listing](../firmware/p7.asm).
The measured speedups include interpreter and numeric representation
costs. П7 uses И variables for integer work and indexed А variables for
sorting. Page-level kernels have no matching П7 control here.
