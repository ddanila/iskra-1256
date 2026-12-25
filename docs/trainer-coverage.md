# Exercising the ALGOL 60 and FORTRAN IV trainer

Which trainer instructions do the test programs reach, and do both CPU
models agree on them? [Open the trainer in DAC](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&program=fortran-common)
and expand the coverage panel to see how a program reached an address, or
build the [reports](#reproduce-the-evidence). Both languages run on the
same unmodified П10 + П9 image. Every test starts at power-on and enters
through keyboard contacts.

## What the tests reach

Both languages share startup, translation, arithmetic, editor and I/O
paths. Count a shared address once when combining workloads. A byte may
serve several roles. A passing diagnostic checks the first reported error
and is counted separately from successful computations.

The panel keeps its original workload. The later [audit](firmware-audit.md)
confirms $0808 via ENTIER(−1.01), $0DF6, $2DB1 and $31F6 through typed I/O,
$07AA in the power scale, $1F6E through LABEL, $33D3 in the short array
call and $0100 after [keyboard Reset](../firmware/trainer-startup.md#keyboard-reset-after-a-run).

## Try the programs

Try these [trainer adaptations](../examples/trainer/) of published algorithms.

* [Euler](../examples/trainer/euler.txt) specializes the
  [Revised Report on ALGOL 60, §5.4.4](https://cseweb.ucsd.edu/~goguen/courses/130/algol60.html)
  to the alternating harmonic series. Thirteen fixed terms approximate ln 2.
* [Triangle](../examples/trainer/triangle.txt) adapts
  [Gordon College's FORTRAN IV CMPVAL](https://www.math-cs.gordon.edu/courses/cs323/FORTRAN/fortran.html)
  with real arguments and numeric comparison flags.

The [period Iskra examples](trainer.md) are separately attributed. Original paired exercises compare sorting, prime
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
The last target uses the [restored inputs](../README.md#native-firmware-research).

```sh
make trainer-test
make trainer-diff
make trainer-search TRAINER_SEED=1256 TRAINER_COUNT=768
make trainer-diff TRAINER_CORPUS=build/trainer-coverage/search.json
make trainer-report RESTORED=1
```

[Cases](../tools/trainer_cases.py) specify results, printer text, status
markers or expected diagnostics. [The runner](../tools/trainer_coverage.py)
checks numeric output between RUN and STOP. Relative and absolute tolerances
are 1.2e−5 and 1e−7, tightened to 1e−10 and 1e−12 for D-RUN.
Review a new search witness before adding it to the fixed suite.
Results go to `build/trainer-coverage/`, where `gaps.md` suggests programs
to vary for one-sided branches. Raw disagreement traces stay under
`build/circuit/library/trainer-*.txt`.

## Agreement at $3A9D

Both engines branch to $3AAE on the FORTRAN `0**(-1)` probe, print `0.0`
and stop normally. Clearing W2 after logic would diverge on negative
exponents and could change the display. See [the flag and diagnostic
study](w2.md) for the evidence and remaining uncertainty.
