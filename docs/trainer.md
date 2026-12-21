# The Искра-1256 programming trainer

The П10 and П9 dumps boot as a single 16 KiB image in the functional core.
With 4 KiB RAM the firmware translates and runs FORTRAN and ALGOL examples. In the
[DAC exhibit](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer)
select Trainer, choose a listing and press Restart & run. Switching back
to Standard cold-starts the П7 calculator. Each configuration has its own
keyboard and program library.

See [the coverage guide](trainer-coverage.md) for paired language exercises,
FORTRAN program units, D-RUN precision and circuit replay.

See the [1986 FORTRAN guide](fortran-1986.md) for historical listings, operator checks and documented differences.

## Try it

After `make sources`, run `make trainer`. The firmware echoes the source
and prints `!0003 RUN`, `45756.0` and `!0017 STOP`. The input is
[372 × 123](../examples/trainer/product.txt). Try these after that build.

```sh
python3 -m tools.trainer examples/trainer/assignment.txt
python3 -m tools.trainer examples/trainer/sum.txt
python3 -m tools.trainer examples/trainer/double.txt
python3 -m tools.trainer examples/trainer/boiler.txt
python3 -m tools.trainer examples/trainer/dryer.txt
python3 -m tools.trainer examples/trainer/calibration1.txt --keys '<DISPLAY>4 1 2 3 4 12 14 17 18 2 14 16 '
python3 -m tools.trainer examples/trainer/calibration1.txt --keys '<DISPLAY>4 1 2 3 4 2 4 6 9 2 4 6 '
python3 -m tools.trainer examples/trainer/calibration2.txt --keys '<DISPLAY>4 1 2 3 4 2 4 6 9 2 4 6 '
```

The CLI automatically sends DISPLAY and the matching .in sample when present.
An explicit --keys overrides both. Keep the final space to submit the last
reading. The ALGOL loop prints 55 and the input example doubles 21 to 42
using the shifted ВВОД( and ВЫВОД( keys. For the calibration examples,
use the following input order.
Enter N, all X values, all Y values, M and then the M unknown-sample
readings. Use a space or carriage return between numbers. A comma in
numeric input produces `!0111 ERROR`.

The [replay tool](../tools/trainer.py) handles the subset of key names in
these examples. It matches keywords greedily, including the opening
parenthesis of WRITE, READ and FORMAT. It appends two shifted S21 contacts
(`$$`, code 94 hex) after END. The firmware announces RUN and waits for
DISPLAY (S84, code 53 hex). Pressing RUN instead of entering the two
delimiters gives `!0016 BUST`. With a longer display transcript the
firmware can pause for another DISPLAY. The script expects a complete
session ending in STOP. It sends contacts only. The ROM handles translation,
numeric input, computation and formatting.

## Engineering examples from 1987

[К. Ф. Павлов, П. Г. Романков, А. А. Носков, Примеры и задачи по курсу
процессов и аппаратов химической технологии](https://djvu.online/file/cdkbW1J2zGWmd).
Use the printed page numbers. The viewer's scans 241, 457 and 458
correspond to pages 243, 459 and 460. Both adaptations run in 4 KiB.
They illustrate period software and have unresolved numerical differences.
Do not use the results for engineering design.

### Steam-heated boiler

[Listing](../examples/trainer/boiler.txt) · [sample](../examples/trainer/boiler.in)
· [open in DAC](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&program=boiler)

Example 4.IV, pp. 237–243. The program iterates the steam and liquid
heat fluxes until the relative difference is within EPS. The printed
DT1 update lacks a closing parenthesis. The resistance equation and
iteration on p. 239 give (T1−T2)/R/AL1. We removed COMMENT lines,
changed output unit 6 to 7, condensed the formats and shortened the
film-boiling warning. The separate warning branch is tested with a
deliberately small latent heat.

The sample follows the three READ statements in SI units with temperatures
in °C. For the steam side we approximated R1, L1, RO1 and MU1 as
2.21 million, 0.684, 947 and 0.000245. We rounded the reciprocal fouling
coefficients and used the book's initial 1.79 and tolerance 0.05.
The report gives AL1 and AL2, Q1 and Q2, TS1 and TS2, then DELTA,
K, area F and critical flux QKR. The ROM stops at a relative difference
of 0.0406, K = 861.6 and F = 48.5 m². The graphical construction on
p. 240 gives 848 and about 50 m² before the design allowance. These
are different solutions within the stated iteration tolerance.

### Drying gases

[Listing](../examples/trainer/dryer.txt) · [sample](../examples/trainer/dryer.in)
· [open in DAC](https://ddanila.github.io/dac/iskra-1256.html?mode=trainer&program=dryer)

Partial restoration, pp. 456–460. The inputs are M-100 fuel fractions
(C, H, N, S, O and water), a trial 1600 °C furnace temperature and
three temperatures from the example, five molecular masses, W, Q, AL,
then table 10.4 in column order with the powers of ten applied.
We joined wrapped expressions and shortened FORMAT 8 to five numeric rows.

* Page 459 identifies water as X(6). Both X(7) references use X(6).
  We supplied missing punctuation in the nested READ and V0 assignment.
  The trailing multiplier on QRN is entered as 1.E5 for fractional inputs
  and joules, corresponding to the printed 10E4.
* The two-dimensional heat-capacity loop uses C(I,K). The furnace sum
  runs over the five gas components in V, leaving column six for air.
* The printed V(2) update divides by B before it is assigned. We calculate
  B after updating S3 and S4, then update V(2) before the Y loop.
  We retain the printed expressions for SV, Y and X1.

The five rows show QRN, then V0 / VA / T1 / VSM, five Y values,
B / X1 / L1, and L2 / RO1 / RO2. The ROM gives 37.42 MJ/kg, 9.9271,
12.4089, 1668.01 °C and 17.9462, matching p. 460 at its displayed
precision. Fuel flow is 0.07366 kg/s against 0.0737. L2 is 3.55315
against 3.555. X1 is 2.59062 against 0.6168. Neither the published
Y values nor the replayed values sum to one. The printed SV update does
not include the added W/B. Dividing by the pre-mixing volume instead
brings the ratios closer to the book, but does not explain the humidity.
We have no verified correction for these fields.

## Calibration examples

И. П. Калинкин and Н. В. Серова, appendix to *Физико-химические методы
анализа. Практическое руководство*, Химия, Leningrad, 1988, ISBN
5-7245-0013-2. The introduction and flowchart start on printed p. 358.
The СМ-1420 listing runs into p. 368 above the separate Искра heading.
The two Искра programs share a limit of 12 calibration points and use
95% tables. They are distinct from the 1993 workbook examples.

* [Program 1](../examples/trainer/calibration1.txt), pp. 368–369, fits
  y = a + bx. The compact report prints F, its critical value, a, b,
  estimated concentration and its confidence interval half-width.
  When the intercept is insignificant it prints only the first two fields.
* [Program 2](../examples/trainer/calibration2.txt), pp. 369–371, fits
  y = bx through the origin. Its fields are F, critical F, b, estimated
  concentration and half-width. Run it separately after the short report.

These are working adaptations. We kept both input loops, the lookup tables
and the arithmetic, removed the two introductory WRITE/FORMAT pairs, and
shortened the final reports to selected numeric fields. We joined wrapped
expressions, read slashed zeros as 0, used decimal points in the tables
(including 2.45), and read the printed pair of currency marks as the two
terminator contacts. The trainer accepts REAL N,M and implied loops in
READ. The full Russian headings, all output fields and pagination remain
untested. No memory extension or printer is required for these runs.

### Correction to Program 2

On p. 369 TS has ten entries. On p. 370 the program uses TS(N−1), so
N = 12 requires an eleventh. With the printed declaration the ROM reports
`!0105 ERROR`. We extended only Program 2 to TS(11) and appended 2.20,
the two-decimal value for 11 degrees of freedom in the 0.975 column of
[the NIST Student t table](https://www.itl.nist.gov/div898/handbook/eda/section3/eda3672.htm).
Program 1 uses TS(N−2) and keeps ten entries. The regression test replays
both versions of Program 2 with the same 12 points. The corrected run
reports x = 2.4923 ± 0.2336 and stops normally.

### Cross-checks

Both synthetic examples use X = 1, 2, 3, 4. We checked the fits separately
using sums of squared residuals. With four points the F ratio is twice
the increase in residual sum when forcing a zero intercept, divided by the
free fit's residual sum. The table threshold is 18.51.

| Y and sample readings | Firmware | Independent calculation |
|---|---|---|
| 12, 14, 17, 18 and 14, 16 | F 190.4770, a 10, b 2.1, x 2.3810 ± 1.0511 | F 190.47619, a 10, b 2.1, x 2.38095 ± 1.05107 |
| 2, 4, 6, 9 and 4, 6 | F 1.1133, then b 2.1333, x 2.3438 ± 0.4860 | F 1.11111, b 2.13333, x 2.34375 ± 0.48591 |

The branch decisions agree. The differences in F exceed final display
rounding. Intermediate precision is a possible cause. We lack a physical
machine transcript to distinguish firmware arithmetic from a core issue.

## Hardware evidence and limits

* The [factory specifications](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=153)
  (scans 253 and 318) describe subsets of ALGOL 60 and FORTRAN IV.
  The [007-30 manual](https://retro-computer.ru/Lists/DocumentList/DispForm.aspx?ID=5)
  §2.2 pairs keyboard 3.040.259-02 with processor 3.050.187-02.
  Appendix I, pp. 16–19, gives the execution 3 key codes. This does
  not establish the processor revision of the dumped machine.
* The [pinned dumps](https://github.com/radioegor146/iskra-1256/tree/52d078d813daf6ea7eeca99f5899d697561a1a84/p-rom-dumper-firmware/software/dumps)
  agree between R3 and R4 on each board. The tool checks both reads and
  maps reader 4000–5FFF (П10) followed by 6000–7FFF (П9) to CPU 0000–3FFF.
  Generated files stay in build/trainer. No П7 patches enter this image.
  [Physical bank selection](p6.md) remains open.
* With ISKRA_TRAINER set, the terminal distinguishes a poll between
  instructions from an idle wait by observing the five-instruction loop
  at 0F10, 0F11, 0F13, 0F15 and 0F16. It resumes the host poll detector
  until that loop repeats. The default П7 path is unchanged. This is a
  firmware-specific scheduling heuristic. The tests cover the observed
  sessions only.

See the [CPU coverage comparison](isa-profile.md) for the additional instructions exercised by these sessions.
