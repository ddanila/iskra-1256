# Exercising the ALGOL 60 and FORTRAN IV trainer

[Open the trainer in DAC](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&program=fortran-common)
and expand the coverage panel. Select an address to see how a program reached
it. Both languages run on the same unmodified П10 + П9 image. Every test
starts at power-on and enters through keyboard contacts.

## What the tests reach

| Observation | Previous 37 sessions | Extended 604 sessions |
| --- | ---: | ---: |
| Instruction starts | 5,059 | 6,708 |
| Operand addresses | 2,894 | 4,048 |
| Table bytes read | 2,383 | 3,870 |
| Distinct ROM bytes touched | 10,336 | 14,626 |
| Bytes with no observed role | 6,048 | 1,758 |
| Visited conditional sites with two observed successors | 274 / 488 | 500 / 665 |
| Dispatch selections | 442 | 644 |

**89.27% of the 16 KiB image has an observed role.** Roles can overlap.
The ALGOL sessions retire 5,807 distinct instruction addresses and FORTRAN
5,880, both including startup. Their union includes shared translation,
arithmetic, editor and I/O paths. The original 37 sessions remain the
baseline for the museum's CPU comparison.

Of 855 candidate entries (695 from the original analysis plus newly
observed destinations), 847 executed. The remaining addresses are
`0100 07AA 0808 0DF6 1F6E 2DB1 31F6 33D3`. Some may overlap other
instructions or data. No claim of complete reachable coverage is possible
until the unseen ranges and unvisited branch outcomes have been classified.
A passing diagnostic checks the first reported error. It contributes
separately from successful computations.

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

## Open discrepancy at $3A9D

See [the power and W2 investigation](w2.md) for the extended grid and circuit evidence.

594 sessions match the circuit replay checks. Ten negative-exponent tests
first diverge at [BW2 after XORI $80](../firmware/trainer/32_expressions.asm).
The fast core continues at $3A9F and the edge model branches to $3AAE.
Nine end with identical screen text. FORTRAN `0**(-1)` reports
`!0115 ERROR` on the fast core and prints `0.0` followed by `!0017 STOP`
on the edge model. Section 1.6 leaves W2 unspecified after logical operations.
The comparison checks the affected cases and first divergent transfer,
and rejects new differences. Neither engine has been changed to force
agreement. Hardware evidence for the flag or a real trainer run of this
expression would help decide the rule.
