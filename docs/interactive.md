# Programming the Iskra from its keyboard

The Iskra can run an editable integer language with the original CPU,
4 KiB RAM and a replacement 16 KiB ROM. The processor fetches native
instructions from ROM. Those instructions read a second program from RAM
as data. Changing that program needs no ROM rebuild or executable RAM.
The results here come from simulation.

For an interactive system I would use the **hybrid** interpreter, which
combines register operands, a copy of the dispatch loop in each handler,
and instructions for common pairs of operations. The **fused** engine is a
useful option if a larger editor needs the space. On the balanced workload
it takes about 12% longer and saves 3,840 populated ROM bytes. For a fixed
application, [native FAST](fast.md) still gives much better throughput.

## Try it

Follow the [checkout instructions](../README.md#reproduce). Build the
observation harness and type a program through the trainer keyboard map.

```sh
make interpreter-tools
python3 -m tools.interactive keys <<'KEYS'
1X=0
2FORI=1UNTIL20
3X=X+I
4END
5WRITE(X)
<LIST><RUN>2FORI=1UNTIL30
<RUN>
KEYS
```

The ROM lists five lines, prints 210, then prints 465. The host converts
the transcript to key contacts. Guest code stores the lines, translates
them on each RUN, executes bytecode, converts the result to decimal and
writes to device 5. The first run starts with zeroed RAM. Both runs use
the same ROM and RAM session.

This small editor tests the entire path from key to result. Each line
starts with a digit from 1 through 9. Retype a line to replace it, or
submit its number alone to delete it. Each line holds up to 15 contacts
after the number. Keywords occupy one contact. Omit spaces.

* Assign a one or two digit number to X or Y. Both unsigned words start
  at zero and wrap at 65536.
* Add X, Y or I to X or Y using forms such as `Y=Y+X`.
* `FORI=1UNTILn` runs through n inclusive, with n from 1 through 99.
  Close it with `END`. Loops can follow one another. Nesting is rejected.
* End with `WRITE(X)` or `WRITE(Y)`. The abbreviated listing uses F for
  FOR, U for UNTIL, E for END and W for the WRITE opening key.
* `<ERASE>` clears the program. STOP cancels an unfinished line. A key
  interrupt at a loop boundary ends the run and prints `!`. In a
  transcript, `<RUN>STOP` schedules STOP at the first loop check.
  Invalid input prints `?`. The stored lines remain editable.

Use `make interpreter-demo` to build the editor ROM and replay the session
on both the functional and circuit models. The editor occupies part of
the upper bank. Keep the generated validity mask with the ROM.

## Compare the engines

```sh
python3 -m tools.interactive run examples/fast/gcd.fast --arg 119 --arg 34
make interpreter-test
make interpreter-report
```

The first command returns 17. Pass `--engine stack` to compare another
layout. This route uses the [FAST parser](../tools/fast/syntax.py) on the
host. It accepts a wider language than the keyboard editor. Each engine
has a fixed ROM assembled with the existing Iskra assembler. Only the RAM
image changes across workloads. The [observer](../cosim/interactive.c)
counts retired native instructions, profiles ROM addresses and supplies
key contacts. Bytecode executes entirely on the simulated processor.

Open `build/interactive/report.md` for the timings and `results.json` for
the inputs, model revision, timing boundaries and profiles. The case
directories hold source, bytecode, initial RAM and listings with source
lines. The report also regenerates the [native controls](fast.md).
The trainer comparisons require the original trainer dumps.

The following measurements use the core at `acf53d8d096d` and the
[benchmark cases](../tools/interactive/bench.py). Times are nominal CPU
microseconds. The instruction model counts 100 ns ticks. Physical device
latency, typing and host translation are outside these times.

| Workload | Assembly | FAST O2 | Hybrid | П7 | ALGOL | FORTRAN |
|---|---:|---:|---:|---:|---:|---:|
| Sum through 20 | 270.8 | 274.8 | 2,820 | 120,303 | 324,962.2 | 297,783.9 |
| Fibonacci 12 | 185.3 | 185.3 | 3,606.4 | 99,250.2 | 316,163.1 | 278,336.4 |
| GCD of 119 and 34 | 103.6 | 103.6 | 1,007.2 | 24,857.3 | 125,345.3 | 103,813.8 |
| Copy 256 bytes | 6,044.9 | 6,044.9 | 38,065.5 | — | — | — |
| Sieve through 50 | 2,677.3 | 2,709.7 | 25,413.3 | — | 3,463,953 | 3,563,828.7 |

The hybrid engine took **8.75 times the assembly time** on the balanced
selection workload. On the 12 matched П7 inputs the geometric mean speedup
was **25 times**. Five additional inputs gave a less favorable result
against assembly, about 11.8 times the assembly time. The selection workload gives
equal weight to arithmetic, control flow and arrays. Within each family
we take geometric means over inputs first, then over kernels. Within 5%
of the best score we prefer smaller mean bytecode, then smaller ROM.
Additional inputs never enter selection.

| Design | Balanced time / assembly | Populated ROM bytes |
|---|---:|---:|
| Register | 13.99 | 2,862 |
| Stack with cached top | 25.36 | 2,734 |
| Threaded register | 12.46 | 5,883 |
| Fused register | 9.78 | 3,050 |
| Fused stack | 11.49 | 2,922 |
| Hybrid | 8.75 | 6,890 |

The stack designs use push, pop and a cached top for byte expressions.
Control, array access and wide arithmetic use explicit operands across
designs. Threading duplicates the token fetch and dispatch at the end of
each handler. All designs still use one-byte tokens. Fusion combines
compare and branch, counted loop updates, in-place arithmetic, indexed
sums and copies, and multiply-accumulate. No handler recognizes a benchmark.

For example, adding one byte variable to another takes 180.8 µs with the
stack, 64.6 µs with register operands and 47.6 µs with the hybrid.
The last figure includes 8 µs to fetch the token and 8 µs for dispatch.
The [microbenchmarks](../tools/interactive/micro.py) repeat the operation
and subtract an empty program. Reducing operand traffic is the next
optimization to test, especially for Fibonacci.

## What the controls measure

* The VM includes entry through HALT. Its RAM already contains the input
  and bytecode. Native controls use the same arguments and seeded arrays.
  The editor has a separate end-to-end replay, including translation,
  keyboard service, loop interruption checks and display.
* П7 uses the FAST harness with two print markers around the computation.
  The trainer controls start at the first execution token at RAM $00A8,
  observed at ROM $2908, and stop before the first output token ($E7 for
  ALGOL and $E6 for FORTRAN). This includes declarations and setup. The
  harness checks the printed answer and STOP. Only a screen clear may
  precede the output token during the timed interval. The historical
  languages have different number representations and runtime services.
  The ratios compare working programs and cover only matched cases.
* The [numeric probes](../tools/interactive/numeric.py) include native
  packed BCD addition and subtraction with operand transfers. Each takes
  398.6 µs on the hybrid versus 188.6 µs in assembly. The Mandelbrot test
  takes 60.34 s versus 24.34 s in assembly and 27.46 s in FAST. It runs two
  strips with Q4.12 multiply and a squared-radius comparison in ROM. The
  iteration, updates, coordinate loops and pixel stores run in bytecode.
  All 512 escape counts match the integer oracle. Floating point remains
  outside this experiment.

## Limits and checks

Page zero holds native registers and scratch. RAM page one holds 160
bytecode bytes, 64 scalar bytes and 32 stack bytes. Each ordinary scalar,
literal or link uses two bytes. A packed decimal uses eight. Global byte
arrays each occupy one of pages 2 through 15. The separate editor uses
page 15 for the line buffer and saved tokens. Its language has no arrays.

The host subset supports byte, word and Boolean expressions, global byte
arrays, nonrecursive procedures with static frames, conditions, counted
loops, while and repeat. Decimal support covers binary addition and
subtraction into a decimal destination. The experimental word primitives
`qmul`, `norm` and `slt` operate on signed bit patterns. Division uses
repeated subtraction and can be slow. The VM has no general FAST library,
floating point or persistent program storage.

The host checks instruction lengths, slots, branch boundaries and stack
balance, then compares named results and arrays against the unfused
operations. Variable array bounds are checked in that reference run.
The ROM trusts generated bytecode. The tests replay a sum through five on
all six circuit images and compare the complete keyboard session, including
retirements, display bytes and final RAM. These checks cover representative
paths. They establish neither physical timing nor an absolute speed limit.
