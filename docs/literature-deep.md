# What the scans let us test

Run `make literature-deep-report` with the usual local [ROM sources](literature.md).
The six studies run offline. Open `build/literature/deep.md` for the
comparison counts, JSON records and the search log. The native functional
model and the edge-level C circuit model start independently with 4 KiB.
They compare keyboard waits, execution digests, output and RAM. Agreement
checks the implementations against one another. Only original evidence
can establish the contents of a missing ROM or program.

## П7 output at $20E8

The [programming manual](media.md#evidence-and-limits) §5.12.10 describes
ВЫВОД М. Selection 13 chooses its destination. Selection 3 governs
ПЕЧАТЬ, so the two statements can use different devices.

* `make p7-output-probe` checks the guard and three private overlays.
* `make p7-output-search` tries all 65,536 pairs on the functional model.
  The [runner](../cosim/output_search.c) snapshots the machine immediately
  before the first fetch at $20E8. It changes only $20E8–20E9 and the two
  validity flags in memory. All other guards remain active.
* `make p7-output-diff` repeats the search and replays the matching cases
  from cold starts on both models. It also checks the unchanged image.
  None of these targets exports an overlay to DAC.

The first test requires two eight-character fields, the next statement's
`END`, line terminators, the colon and an armed keyboard wait. Of 65,536
pairs, 56,514 differ in output, 5,136 fail execution, 1,518 stop short,
471 hit a guard and 1,886 remain inconclusive after 30,000 instructions.
All 11 matches are among the 8,192 CALL13 encodings.

Selecting device 12 and requesting `ВЫВОДМ(64,43,33,СА00,2)` must print
`CDEFGH123` from `ABCDEFGH12345678`. Only **17 58, 17 59 and 17 5A**
pass. They agree on the tested count, start and end restrictions, final
RAM, error 37 for an unreachable delimiter and error 43 for an absent
device. After F07 and ВВОД М they also send all 512 bytes of the synthetic
ADC ramp in order. The paper capture is a byte sink for that test.

**17 59 is the strongest structural candidate.** In the
[media routine](../firmware/p7/36_media.asm) input adds $10 at $3757.
Entry at $3759 skips that addition and stores A1 before the direction tests
at $3788 and $37EA. Entry at $3758 executes the operand as an opcode.
Entry at $375A skips the store too. The different paths agree on these
outputs. An independent A6 acquisition or an execution trace distinguishing
the entry points is still required. The shipped guard stays in place.

## Cassette grammar

`make cassette-grammar-test` uses ROM-written zones. The default test suite
runs the native subset. The full check includes a timed П12 write and cold
reload, comparing both simulated flux streams. The damage cases use the
instantaneous tape interface. See [the fixtures](../tools/cassette_grammar.py)
for the expected position, offset, status, read and write flags.

| Input or condition | Observed on this image |
|---|---|
| 249-Ф §3.1 literal `ВВОДП("Д4")` | Error 1. Adding the comma before the closing parenthesis loads Д4. Explicit zero in that position also gives error 1. |
| Empty quoted name | Error 32. An omitted name selects the next file. |
| Named lookup | Searches forward, consumes the first matching duplicate and stops at EOF with error 46. F04(2) rewinds. F04(1) allows a byte-exact append. |
| Unnamed array read at a program record | Returns program text as fields. Supply the intended name on mixed media. |
| Zero field count | Error 23. On input the search has already consumed the first zone of the named record. |
| Missing closing zone | Error 46. The earlier program still runs and earlier array fields can still be printed. |
| Replaced $17 markers | Error 52. Replacing the $1F separators instead exhausts the 250,000-step test budget. |

## НОРД-4

`make nord4-operator-test` uses [249-Ф §§3.1–3.6](literature.md#норд-4).
The synthetic listing accepts keyboard fields at index 0 and reads one
named ИК fixture at indices 1 and 255. It prints the selected index and
T, F, S, K values 2, 0.75, 3, 6 on device 12. The two nonzero selections
share a record because the original packing is unknown.

Raw contacts $68, $5C and $5B enter П14, П02 and П01. The first uses the
printed key **number** 14 despite the ambiguous parenthesis on p. 21.
The operator clears И09, supplies 5 and 25, and chooses manual or automatic
repeat. Only manual positioning waits for ПУСК via НС. The fixture
simulates the recovery entry without driving a motor or generating an
instrument fault. A separate 80-statement program shows that two
`СЧЕТ 80` commands skip setup and retain А01. The original statement 80
remains unknown.

`make nord4-analysis` compares the [table 4 transcription](../examples/nord4/table4.csv)
with three hypotheses. For 17 reflections, rounding KJ/1982 to the nearest
tenth matches 11, truncation matches seven and treating both intensities
as gross counts in §2.6 matches none. Gross subtraction gives a negative
standard of 1982 − 608 × 4 = −450.

| Row | Printed % | KJ/1982 before final rounding |
|---|---:|---:|
| 5 | 11.1 | 11.23 |
| 6 | 21.2 | 59.07 |
| 7 | 2.0 | 0.72 |
| 13 | 1.9 | 1.65 |
| 15 | 0.1 | 0.24 |
| 17 | 1.8 | 1.85 |

For printed concentration C, a shared positive denominator must exceed
KJ/(C + 0.05) and be at most KJ/(C − 0.05). Row 6 needs over 5509 while
row 7 allows less than 734. Even averaging repeated standards cannot
resolve this conflict with the other columns fixed. The printed mineral
summary averages four pairs, uses row 12 alone for баритоцелестин, and
omits row 13. Rounding each mineral half up gives 85.3%. The discussion
on p. 11 describes overlap and line selection. It supplies no numerical
correction that explains these rows.

Equation (8) accepts a rise of 29 over a background of 100 at S = 3.
The prose accepts 31. Neither strict test accepts 30. For equation (10),
with θ = 20°, step 0.05° and samples 10, 20, 15, the printed expression
gives 40°. A three-point quadratic fit gives about 20.008333°. Both
formulas run on П7 with mirrored, symmetric and flat controls. The flat
case gives division error 25. Keep both readings separate until the
listing or original spectra are available.

## Trainer and host link

`make trainer-defect-search` checks a fixed [FORTRAN and ALGOL corpus](../tools/trainer_defects.py)
under RUN and D-RUN plus selected [Dushanbe controls](fortran-1986.md).
The short F8.3 case retains the 789.601 versus 789.602 difference for
789.6016 without the caption. Both languages show the single-precision
SIN discrepancy. Both parse chained powers to the left. Descending DO
with a literal or variable negative stride gives a diagnostic. The
additional rank, branch, COMMON, subroutine, input, format and correction
controls establish reproducible behavior. Sverdlov supplied no failing
source that would identify a particular translator defect.

`make rostov-bus-test` interprets the [host window](literature.md#rostov)
as 128 even addresses, octal 164000–164376. The last two slots are status
and data. A host read takes data from Iskra output, a host write supplies
Iskra input. The fixture polls before each byte, rejects unready accesses
and exercises delay, timeout, disconnection, short input and resumption.
A program and a string array survive a round trip and cold reload.
Cassette framing, read-only status, readiness rules and retry policy are
test choices. No physical timing, status bits or historical disk protocol
are inferred.
