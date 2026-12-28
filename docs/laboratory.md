# Replaying laboratory measurements on П7

[Русская версия](laboratory-ru.md) · [Publication guide](literature.md) · [Open the laboratory](https://ddanila.github.io/dac/iskra-1256.html#literature)

The [programs](../tools/international.py) are modern reconstructions
(© LLM, Danila Sukharev, 2026). No original program was recovered from
these publications. Each run types a program and numbers on a cold 4 KiB
machine. The instrument models supply keyboard inputs. They do not measure
the response time of original equipment.

## Two published datasets

* **[Germanium](https://ddanila.github.io/dac/iskra-1256.html?program=history-germanium).**
  In [lab 33](literature.md#two-laboratory-manuals-with-full-text), figure 6
  has ten pairs from 21 °C and 1220 Ω to 65 °C and 160 Ω. The live reading
  of 71 °C and 120 Ω sits above the table. Including it changes the fit.
  Use the measured temperatures even though the set point starts at 20 °C.
  Fit ln R against 1000/(t + 273.15) − 3. Centering reduces cancellation
  in the sums. Equation 2.1 gives the gap in eV as the slope times
  0.1724 using the manual's Boltzmann constant. П7 returns **0.7990006 eV**.
  Compare this with a line drawn through two points in the museum.
  The manual gives no numeric acceptance interval for this example.
* **[Water content](https://ddanila.github.io/dac/iskra-1256.html?program=history-moisture).**
  [Ivashov et al., table 1, p. 153](https://digicomst.ie/wp-content/uploads/2020/05/1987_03_16.pdf#page=3)
  report water content from 68.78% on day 1 to 64.65% on day 20.
  An unweighted line through the ten means gives **−0.2188363 percentage
  points per day**. The individual measurements for the authors' factorial
  analysis are unavailable.

## Simulated instruments

| Replay | What to check |
|---|---|
| [Scanner](https://ddanila.github.io/dac/iskra-1256.html?program=history-scanner) | Subtract two counts of drift from nine readings and scale by 10 mV per count. The mean is 427.7778 mV. A three-point average at the centre gives 866.6667 mV. Select 1 mV per count for a tenfold change. |
| [Calibration](https://ddanila.github.io/dac/iskra-1256.html?program=history-wedge) | Use the [Crimean paper](literature.md#a-64-kb-machine-at-the-crimean-astrophysical-observatory), p. 227, density spacing 0.012. At index 5 the synthetic cubic with coefficients 1, 2, 3, 4 gives 1.131664. The original wedge measurements are missing. |
| [Solar prominence](https://ddanila.github.io/dac/iskra-1256.html?program=history-prominence) | Subtract scattered light and divide by the corrected peak as in the [Czech profile plot](literature.md#basic-f-at-the-crimean-observatory). The three sample ratios precede the logarithm. The filtering at Ondřejov belongs to the EC 1040. |
| [Antenna](https://ddanila.github.io/dac/iskra-1256.html?program=history-aperture) | Use trigger order to locate three complex field samples as in the [antenna lab](literature.md#two-laboratory-manuals-with-full-text). The first magnitude is 5, phase 0.9272952 radians. Sum with phase steps 0 and π for two far-field magnitudes. Equal spacing, weights and trigger times are assumptions. Keep the first real component positive for the single-quadrant arctangent. |
| [Rate constant](https://ddanila.github.io/dac/iskra-1256.html?program=history-kinetics) | [Tartu, p. 242](literature.md#exhibitions-classrooms-and-calculations), equation 3. Take logs of successive positive density differences at interval midpoints. The differences halve every two time units, so the negative slope is ln(2)/2. |
| [Two channels](https://ddanila.github.io/dac/iskra-1256.html?program=history-event) | A synthetic cue at 100 ms and two threshold events give delays of 25 and 60 ms. Subtract two supplied levels. The [report and related book](literature.md#real-time-analog-recording) supply the two-channel and timer concepts only. No human measurements, stimulation or physiological inference are involved. |

The scanner fixture uses one sample every 4 µm. We allow 150 µs per step
for a possible range change and conversion. The actual polling period is
unknown. The [converter model](conversion.md) explains the timing assumptions.
The host aligns a second synthetic trace by maximizing Pearson correlation
over shifts of −1, 0 and +1 sample on the same seven central points. The
best shift is +1. Average only the eight overlapping pairs. The publication
does not specify its correlation window. The short П7 calculation also
runs at 64 KiB on the functional model. It does not establish how the
observatory packed a full scan.

## Cloud crossings from the IL-14

[Камышанова and Синькевич, Труды ГГО 534 (1991), pp. 18–19](https://mgmtmo.ru/edumat/MGO/Works_MGO_534.pdf#page=19)
describe the aircraft program in *Экспериментальное исследование
неоднородностей слоистообразных облаков*. The 1256 polled at 1.8 Hz,
buffered the pass in RAM and started analysis at the observer's command.
The ИТ-3 channel defined regions where the absolute temperature departure
from the pass mean **exceeded** 0.1 °C. For each region the program located
extrema in the other channels, including maximum liquid water content.
The crew recorded results on tape and printed them after flight.

[Replay the pass](https://ddanila.github.io/dac/iskra-1256.html?program=history-clouds)
with eight synthetic temperatures in hundredths of a degree and eight
water levels in arbitrary units. The mean is 2 °C. Readings 1 and 4
lie exactly on the threshold. Only readings 2–3 and 6–7 qualify.
The largest selected water value is 7, even though reading 4 reaches 9.
П7 returns the mean, region count and overall selected maximum. The host
reference keeps the first tied temperature peak and individual maxima.
At 1.8 Hz adjacent ticks are 5/9 second apart. No flight speed is assumed.

## What the sources establish

The [Slovak article](literature.md#basic-f-at-the-crimean-observatory)
names BASIC-F. [Sverdlov](literature.md#side-2) describes a tape loader,
and [Фундамент](engineering.md#фундамент-and-fund) names BASIC without
a dialect. No shared loader, token table or listing identifies these
as one interpreter. The classroom FORTRAN IV account supplies no ROM
revision. Leipzig establishes an exhibition date.

[Havana and the IL-14](literature.md#other-full-papers-in-english) identify
acquisition roles. The Havana paper gives the network design for the later
Astrodata system. Belan's reference 6 points to А. А. Синькевич's 1992
dissertation abstract on airborne instruments. Neither account specifies
the 1256 channel map or recording format. These remain documentary entries.

## Reproduce

Run `make international-test` for native checks and
`make literature-extra-report` for the circuit comparison. Inspect
`build/literature/international.json` for contacts and measured results.
Python checks the regression with an independent linear fit and the antenna
with complex sums. Invalid logarithm, division by zero and disconnected
device 32 produce errors 28, 25 and 43 respectively.

[Source records](international.json) distinguish archived editions from
links. `make international-fetch international-verify` downloads and checks
pinned PDFs under `build/literature/`. The two web snapshots are optional
local copies. The Urals and antenna manuals, the Ukrainian history and the IL-14 study
have page references without local originals. The linked ГГО volume was
readable in the search index. The original host may return 404.

The fetcher uses the [matching release copy](literature.md#real-time-analog-recording)
for LN169-93. If a host is unavailable, the other downloads still run.
For the observatory volume, place the pinned PDF at
`build/literature/crimea72.pdf` and rerun `make international-verify`.
Tests use the transcribed data
and run offline. The Tashkent titles remain [catalogue records](literature.md#programming-books-to-locate).
