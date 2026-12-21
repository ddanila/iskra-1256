# Three engineering sources for Искра-1256

[Open the museum](https://ddanila.github.io/dac/iskra-1256.html#literature).
The [fixtures](../examples/engineering.json) and
[П7 replays](../tools/engineering.py) distinguish a printed comparison,
a reconstruction with supplied measurements and a simulated instrument.
These historical examples are unsuitable for engineering design.

## Фундамент and FUND

[Швецов, ed., Основания и фундаменты (1991)](https://dwg.ru/dnl/4798),
table 3.8, p. 78, lists **Фундамент** in BASIC with keyboard input on
Электроника Д3-38 and Искра-1256. It sizes footings of different shapes.
The developers were И. М. Васильев, К. К. Гребнев and В. А. Мельников
at ЛПИ. This independent BASIC reference does not identify a dialect,
loader, cassette or execution. It cannot authenticate the
[Side 2 recordings](literature.md).

On p. 79, **FUND** is a separate АлтПИ FORTRAN program for Электроника
Д3-28. Example 3.1 explicitly credits FUND with table 3.9 (p. 83).
We transcribed all nine rows. Enter the nine costs in order of increasing
depth, 1.4–2.2 m in 0.1 m steps. The new П7 comparison returns 1.8 m
and 82 rubles, the book's minimum. That row gives a 1.32 m square
and 259 kPa. Tests change the minimum to the last row and check the
first-row tie convention. The comparison evaluates published costs.
It does not calculate bearing capacity or reproduce either original program.

## Намыв

[П 31-86/ВНИИГ (1987), appendix 3](https://meganorm.ru/mega_doc/norm_update_01042026/klassifikaciya/0/p_31-86_vniig_rekomendatsii_po_proektirovaniyu_namyvnykh.html#Par2304)
and §§4.13–4.15 describe a native-language tape kept at ВНИИГ.
The authors report about 4 KB of RAM and 25 minutes for a control case.
The case inputs and the tape were unavailable. Do not calibrate CPU speed
against that time.

Keyboard prompts collect slope length and wall spacing in metres,
water and solids rates in kg/s, non-eroding velocity in m/s and the
quarry distribution. Zero spacing selects free spreading. The manual
specifies 2–15 classes in descending sieve order and at least 3% in the
first quarry class. Merge undersized leading classes before entry.
The stated fine material limit is approximately 10–15%.

The workflow goes from flow parameters through fraction dispersion to
the distribution at each section. The first pass uses quarry d50 at the
dispersion centres. The second uses the first pass results. The printer
reports percentages and d50 for each approximation. We supply synthetic
distributions at 10 and 50 m for both passes. Neither the dispersion
curves nor the second distribution are inferred from the first.

* The host accepts 2–15 bins and checks total mass and diameter order.
  The П7 example uses four bins bounded by 4, 2, 1, 0.5 and 0.25 mm.
  It subtracts shares from 50 starting at the coarse end. A separate
  reference adds from the fine end. Linear interpolation within the
  crossing bin is our assumption. Shares 10, 20, 40, 30 give 0.75 mm.
  We test both CRT and device 12 with the two sets of section data.
* The **separate** empirical method in §§4.17–4.19 gives five washout
  equations. The П7 comparison uses the five finest intervals, splitting
  the combined fraction below 0.01 mm at 0.005 mm. The coarser remainder
  has zero weight. For 20, 10, 5, 2 and 1 percent the five results are
  12.8, 11, 11.3, 5.7 and 15.5 percent. The comparison evaluates all
  equations side by side. Table 7 determines applicability in the manual.

## ДРОН-УМ1

[Сулима, Шулов and Ягодкин (1988)](https://djvu.online/file/r3C591cF1j9kt),
printed p. 65, scan 66, figure 2.13. The figure groups recorder block 7
and drive control 8 with chart recorder 9 and punch 10 in КУ-1 (6).
The connection is drawn between 6 and the Искра system (11), containing
the interpreting processor (12) and digital printer (13). Items 1–5
identify the supply, tube, specimen stage, photon counter and goniometer.
The figure establishes control and primary processing. It provides
no register map, electrical protocol, specific printer type or software name.

For a reproducible cross-check, the separate [НОРД-4 study](literature.md#норд-4)
supplies the sampling convention. A synthetic three-degree scan contains
two peaks at 6 and 6.85 degrees. The П7 program sums nine counts and
subtracts nine times the per-point background. Net counts 192 and 96
on the CRT and printer give the reference ratio 0.5 for unit coefficient.
No real motor or radiation equipment is controlled.

## Reproduce

Run `make engineering-test` for native replays. Use
`python3 -m tools.applied engineering --circuit` after that target for
an isolated comparison or `make literature-extra-report` for the whole
set. The detailed runs are in `build/literature/engineering.json`.
`make test` needs no scans. `make literature-extra-verify` checks the
[local originals](applied.json), including a SHA-256 over the concatenated
binary SHA-256 digests of the 225 ВНИИГ images in filename order.

The local archive under `build/literature/extra/` contains the original
DjVu files (386 and 241 scans), `namyv.html` and its images. For reading,
use `shvetsov-1256.pdf` (pp. 76–83), `sulima-1256.pdf` (scans 65–66)
and `namyv-offline.html` with styles and images embedded. Keep scans
and extracts out of Git.
