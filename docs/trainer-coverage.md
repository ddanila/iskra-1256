# Exercising the ALGOL 60 and FORTRAN IV trainer

[Open the trainer in DAC](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&program=fortran-common)
and expand the coverage panel. Select an address to see how a program reached
it. Both languages run on the same unmodified П10 + П9 image. Every test
starts at power-on and enters through keyboard contacts.

## What the tests reach

| Observation | Previous 37 sessions | Extended 604 sessions |
| --- | ---: | ---: |
| Instruction starts | 5,059 | 6,718 |
| Operand addresses | 2,894 | 4,056 |
| Table bytes read | 2,383 | 3,870 |
| Distinct ROM bytes touched | 10,336 | 14,644 |
| Bytes with no observed role | 6,048 | 1,740 |
| Visited conditional sites with two observed successors | 274 / 488 | 503 / 667 |
| Dispatch selections | 442 | 644 |

**89.38% of the 16 KiB image has an observed role.** Roles can overlap.
The ALGOL sessions retire 5,812 distinct instruction addresses and FORTRAN
5,890, both including startup. Their union includes shared translation,
arithmetic, editor and I/O paths. The original 37 sessions remain the
baseline for the museum's CPU comparison.

Of 855 candidate entries (695 from the original analysis plus newly
observed destinations), 847 executed. The remaining addresses are
`0100 07AA 0808 0DF6 1F6E 2DB1 31F6 33D3`. Some may overlap other
instructions or data. No claim of complete reachable coverage is possible
until the unseen ranges and unvisited branch outcomes have been classified.
The later [audit](firmware-audit.md) confirms $0808 via ENTIER(−1.01),
$0DF6, $2DB1 and $31F6 through typed I/O, $07AA in the power scale,
$1F6E through LABEL, $33D3 in the short array call and $0100 after
[keyboard Reset](firmware-audit.md#keyboard-reset-after-a-run). The table above
retains the original 604-session comparison.
A passing diagnostic checks the first reported error. It contributes
separately from successful computations.

The [extended disassembly](../firmware/reading-guide.md#follow-the-newly-recovered-paths)
connects each newly recovered instruction and table to an example run.
Use `make firmware-expanded RESTORED=1` for the integrated check.
The optional `recovery` section of the coverage export contains address
lists and incoming edges. Its addresses index the same role maps and
workload witnesses as the coverage panel.

## Try the programs

The [examples](../examples/trainer/) include ten additional runnable
exercises. Two adapt published algorithms to the trainer dialect.

* [Euler](../examples/trainer/euler.txt) specializes the
  [Revised Report on ALGOL 60, §5.4.4](https://cseweb.ucsd.edu/~goguen/courses/130/algol60.html)
  to the alternating harmonic series. Thirteen fixed terms approximate ln 2.
* [Triangle](../examples/trainer/triangle.txt) adapts
  [Gordon College's FORTRAN IV CMPVAL](https://www.math-cs.gordon.edu/courses/cs323/FORTRAN/fortran.html)
  with real arguments and numeric comparison flags.

These are adaptations. The [period Iskra examples](trainer.md) remain
separately attributed. Original paired exercises compare sorting, prime
sieves and procedure calls. FORTRAN COMMON shares a three-element array
with a subroutine. Each of the two units ends in one dollar sign.
The ALGOL precision exercise enters D-RUN before DISPLAY.

```sh
make trainer
python3 -m tools.trainer examples/trainer/fortran-common.txt
python3 -m tools.trainer examples/trainer/algol-precision.txt
python3 -m tools.trainer examples/trainer/algol-precision.txt --keys '<D-RUN><DISPLAY>'
```

COMMON prints 6.00. For SIN(48−3/9), ordinary precision gives −0.516544,
D-RUN gives −0.516515745727 and the host reference is about −0.516515745698.
Keep the ordinary precision discrepancy visible when reviewing generated
cases. Rounding before range reduction can affect the final digits.

## Reproduce the evidence

After `make sources`, run the following from the repository root.
The last target also needs the browser build's WASI compiler.

```sh
make trainer-test
make trainer-diff
make trainer-search TRAINER_SEED=1256 TRAINER_COUNT=768
make trainer-diff TRAINER_CORPUS=build/trainer-coverage/search.json
make trainer-report RESTORED=1 WASI_CC=build/sdk/bin/wasm32-wasip1-clang
```

[Cases](../tools/trainer_cases.py) specify results, printer text, status
markers or expected diagnostics. [The runner](../tools/trainer_coverage.py)
checks numeric output between RUN and STOP. Relative and absolute tolerances
are 1.2e−5 and 1e−7, tightened to 1e−10 and 1e−12 for D-RUN.
Search keeps a reduced set of successful programs adding trace events and
records rejected cases separately for review. Review a new witness before
adding it to the fixed suite.

Under `build/trainer-coverage/`, inspect `search.json`, `comparison.json`,
`coverage.json` and `gaps.md`. The latter suggests programs to vary for
one-sided branches. The combined DAC artifact is `trainer-coverage.json`.
Raw disagreement traces stay under `build/circuit/library/trainer-*.txt`.

## Agreement at $3A9D

All 604 sessions pass the same replay checks. The old clear rule
diverged on ten negative exponent cases, including one visible change.
Both engines now branch to $3AAE on the FORTRAN `0**(-1)` probe, print
`0.0` and stop normally. See [the flag and diagnostic study](w2.md)
for the previous traces, independent checks and remaining uncertainty.
The scheduled search replays its minimized corpus on both engines.
