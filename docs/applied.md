# Seven applied studies

[Try the applications](https://ddanila.github.io/dac/iskra-1256.html#literature)
or see the [source index with hashes and page locators](applied.json).
The [six public originals](literature-extra.md) and the privately supplied
textbook stay outside Git. To check local copies, put them under
`build/literature/extra/` with the indexed filenames, retain the HTML image
directory and run `make literature-extra-verify`. No downloads are needed
for the experiments once the usual machine sources are available.

Run `make literature-extra-test` for all native checks or choose
`metallurgy-test`, `configurations-test`, `tallinn-test`, `industrial-test`,
`wood-test` or `vnimi-test`. The first target is part of `make test`.
`make literature-extra-diff` adds circuit comparisons at 4 KiB.
`make literature-extra-report` also writes applied.md, applied.json and
per-study observations under build/literature. The [full export](literature.md)
adds the earlier five sources. ROM agreement checks execution. It cannot
establish which program an author used or validate a physical installation.

## Ingot

Александров, Голод, Лунев, Федотов, *Математическое моделирование
металлургических процессов*, ЛПИ, 1988, §2.5, printed pp. 29–34
(PDF 31–36). The explicit Искра listing is on p. 33. The
[transcription](../examples/trainer/history-ingot-print.txt) keeps
the compact initialization, normalized keyboard spacing and both suspect
tests. It ends the first unit at the diagnostic so the next keys cannot
erase it. The [adaptation](../examples/trainer/history-ingot-heat.txt)
uses [synthetic values](../examples/trainer/history-ingot-heat.in).

| Variant | Observation |
|---|---|
| Printed | NP is set to 20. Testing NO gives 0076 before input. |
| K < NP only | T > TK stops heating at time 1, temperature 10. |
| Also loop while T < TK | Time 20 gives 87.842, time 22 gives 90.152. |
| Separate initialization statements | Same output as the two-edit version. |

Figure 2.3 sends the affirmative branch of the lower-than-target test
to final output. The heating adaptation follows the physical target.
It prints twice if the target is reached on a reporting step. The independent
Euler calculation for (2.15) uses the old temperature and advanced time
in the coefficient. Trials include nonzero B1, B2 and C1, equality, a
twentieth-step crossing, zero heat capacity (0115) and a half step.
At time 10 the half-step RUN gives 64.152 and D-RUN gives 64.151.
The report compares steps 1, ½ and ¼ at time 20 against
100(1 − exp(−2)) and gives the first-order Runge coarse error estimate
2(T₁ − T½). The reference limits integration to 1000 steps. The original
loop has no such guard. Use positive coefficients for capacity, small
positive steps and T0 < TK < TP.

The later distributed heating, regression, optimization and process-control
material offers candidate numerical exercises. We found no further explicit
1256 listing there. The [LPI accounts](literature.md) place Starostin's
September 1986 account, Политехник №29 (5 November, p. 2, classroom use)
and February 1987 teaching material before this textbook. No assignment
linking that classroom to this listing has surfaced.

## Equipment

[Грубов et al.](configurations.json), pp. 262–265. A digit in a row
selects a system execution. Keyboard version (1), interface version (2),
installed RAM and trainer executions 8/9 are separate designations.
Ratings are per device. Included power belongs to the host, null means
unreported. Prices follow execution order. Performance figures, display
formats, tape capacity and the six direct and seven expander connections
are handbook specifications. Museum support labels are our assessment.
Partial covers only selected functions such as printer output or virtual
input. No electrical compatibility is implied.

[Passport, 1982, table 5, scan 6](https://retro-computer.ru/Lists/DocumentList/Attachments/1/ISKRA-1256(1982)_Passport.pdf#page=6)
provides the five cable numbers and an independent membership check.
It also lists coupling 3.055.183 for execution 5. Retain the handbook
alternative ПДП4-002 and 015-12 (1) with 4.853.531 replacing 4.853.530.
The passport lists 4.853.532 for Н-306. This mismatch remains open.
[ТУ §1.2.2, 015-93-П and Э3](museum.md) support a 4096-byte base
module. П7 reports 2912 free at 4 KiB and 31584 at 32 KiB. The handbook
16 KiB ROM rating describes the system, independent of recovered image
layout. IDs 5–7 document keyboard legends and printer and plotter interfaces.
The 015-40 exercise uses П7 to compute mean, population variance, lag-one
covariance divided by population variance (denominator N) and a two-bin
histogram. Its cassette and conventions remain unknown.

## Instruments

Tallinn №582, PDF 51–56, figures 1–2. Select a generator and counter,
validate limits and step, set, wait, read, interrupt for correction,
repeat and output. The deterministic counter uses 2x + 2. The П7
arithmetic runs at 4 and 32 KiB. Only the functional model covers
the documented 32 KiB here. The circuit harness supports 4 and 8.
A separate П7 probe polls a virtual interface with F07/F08. IEC 625
command bytes and physical delays remain unknown.

Р 50-54-98-88 appendix 7, figure 27 pairs an acquisition machine
(execution 6) with a loading machine. Appendix 6 describes Д3-28.
The [virtual controllers](../tools/instruments.py) share a trigger,
two load channels, dwell ticks and up to 150 levels. The test clock,
four-tick timeout, byte ordering and values are synthetic. Checks
cover delayed trigger, disconnection, cancellation, short input and
the level boundary. П7 reconstructs four words and a separate probe
reads two bytes through ВВОДМ. Both absent probes give error 43.
These are independent workflow and ROM checks. No machine drives equipment.

## Particles

Гнатышин, Сташкив and Любов, 1988, printed p. 20, tables 1–2.
[Transcribed data](../examples/wood.csv) use ascending openings d in µm.
Sum retained percentages from each sieve through the largest to form R.
Fit ln(ln(100/R)) against ln(d). П7 uses raw sums and the host uses
centered sums. The plot is reconstructed from the sieve data.

| Sample | Printed n, 1000b | Recomputed n, 1000b |
|---|---|---|
| ДШП 1 | 1.976, 0.05 | 1.97602, 0.05112 |
| ДШП 2 | 1.683, 0.172 | 1.68616, 0.17029 |
| Plywood | 1.719, 0.143 | 1.71980, 0.14328 |
| Sawdust | 1.342, 0.158 | 1.37035, 0.13663 |

The report retains signed residuals, nearest and truncated values at
printed precision and a separate fit using individual residues. Rounding
alone cannot explain the sawdust difference. Original replicate data
and the actual plotter program remain missing.

## Survey

ВНИМИ §§5.3–5.8 (PDF 32–34), equations 1–3 and 7–9. PDF 37 and 113
point to Искра-1Ш and Искра-2Ш. The reconstruction takes two epochs
of three elevations and two corrected horizontal distances in metres.
It returns downward settlement, slopes, curvature, end displacement
toward a fixed first marker and tensile-positive strain. For curvature
we follow the stated half-sum of adjacent lengths. The displayed
half-difference would fail on equal spacing. Synthetic tests include
unequal spacing, rigid stability and uniform uplift gradient.
