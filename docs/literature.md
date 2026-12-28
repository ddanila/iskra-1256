# Contemporary accounts of the Искра-1256

## Where to find sources

| What you are looking for | Where to start |
|---|---|
| Factory manuals and photographs | [1982 museum archive](museum.md) and [programming manual](media.md#evidence-and-limits) |
| Books and articles with program listings | [Software survey](compatibility.md#results-and-sources), [1986 FORTRAN manual](fortran-1986.md) and [credits for originals and adaptations](attribution.md#works) |
| Publications used for reconstructions | [Applied studies](applied.md), [engineering studies](engineering.md) and [scan locations and checksums](literature-extra.md) |
| Reports of installations and software | [English publications and abstracts](#english-sources-for-the-iskra-in-use), [analog recording](#real-time-analog-recording) and [обзор на русском языке](literature-ru.md) |
| Earlier machines and language design | [Iskra 125 handbook and programs](iskra125.md) · [Сравнение языков](iskra125-ru.md) |

## Replaying published examples

[Try the applications](https://ddanila.github.io/dac/iskra-1256.html#literature)
or start with `make sources literature-test`. The examples use keyboard
contacts, the existing ROM images and 4 KiB RAM. Reconstructed examples
are modern implementations. The two Dushanbe programs have separate
[printed sources and adaptations](fortran-1986.md).

- `make literature-fetch literature-verify` downloads and checks the
  [pinned editions](literature.json).
- `make nord4-test rostov-test` runs the native checks without PDFs.
  `make literature-diff` repeats them on the edge model.
- `make cassette-fetch cassette-analyze basic-identify` rebuilds the
  Side 2 evidence from [audio](../captures/cassettes/recovered/).
- `make literature-report` combines comparisons and source claims in
  `build/literature/report.md`. The [deeper studies](literature-deep.md)
  have their own target.
- `make literature-export` prepares `build/browser/literature.json` for
  DAC's `src/iskra-literature.json`. Run it after
  [firmware-export](firmware-audit.md#publish-to-dac) on the same
  committed revision.

The reports label each claim. **Documented** describes a publication.
**Observed** means a specified experiment produced the result.
**Reconstructed** marks supplied software, data or interpretation.
A **contradicted** reading fails a stated test.
**Unresolved** identifies the missing evidence. Matching CPU implementations
can share an incorrect assumption about a peripheral or run the same faulty ROM.

## Side 2

[Sverdlov, Микропроцессорные средства и системы, 1988 № 2, printed p. 21](https://www.netvalley.com/library/book2004_w051411/mpss_pdf/1988/mpss-1988-02.pdf#page=12)
distinguishes the native ROM interpreter, the ALGOL 60 and FORTRAN trainers
on executions 8 and 9, and his Vologda team's cassette BASIC. The latter
occupied about 14 KB and accepted the Д3-28 interpreter's input language.
That footprint exceeds the 4 KiB base RAM. Keyword keys, syntax checks at
line entry, cursor placement on an error, line recall and Russian runtime
messages describe that software. The [007-30 keyboard variants](museum.md)
do not establish its key assignments. The [trainer](trainer.md) runs both
languages. Its keyboard execution number identifies a keyboard, not a system
execution. The author's warning about FORTRAN translator defects names no
failing program. Our formatting and array-rank differences remain independent
observations.

The material before 531.5 seconds has an alternative explanation.
A [Поиск-1 recording report](https://phantom.sannata.org/viewtopic.php?start=44&t=10641)
gives the same type 80 hex and 0060:081E address. Read the A5 header's
length, segment and offset at bytes 10, 12 and 14 as little-endian words.
Each complete 256-byte block carries the big-endian complement of CRC-16
with polynomial 1021 hex and initial FFFF. The check includes padding,
the headers and the repaired block of `dop`. The short tail of `nomer9`
has no such check. Its incomplete line stays outside the listing.

Subtract the offset from each next-line pointer. Require a zero before the
next line, increasing line numbers and a null final link. Preserve the final
extra byte. Compare [PC-BASIC token values](https://github.com/robhagemans/pcbasic/blob/master/pcbasic/basic/base/tokens.py)
and [numeric operand widths](https://chebucto.ns.ca/~af380/GW-BASIC-tokens.html).
The resulting WIDTH, SCREEN, COLOR, CLS and KEY OFF sequence reads coherently.
The Cyrillic range B0–EF is rendered using the ISO-8859-5 mapping as a
reading aid. The raw bytes, unknown operands and offsets remain in `basic.json`.

The [Д3-28 archive, p. 44](https://d3-28.ru/wp-content/uploads/2018/11/imitator_D3-28_rukovodstvo_11-11-2018.pdf#page=44)
distinguishes several BASIC versions, including a loader with 256-byte blocks.
Block length alone cannot establish compatibility. Sverdlov describes source
syntax, leaving the cassette representation unspecified. The evidence supports
PC cassette BASIC compatibility. No identified Iskra BASIC interpreter or
recording machine follows from it. Keep these files read-only.

## НОРД-4

[ВИМС 249-Ф, printed pp. 8–10 and appendix pp. 15–21](https://files.stroyinf.ru/Data2/1/4293753/4293753384.pdf#page=10)
describes the ДРОН-УМ1, 4 KB Iskra and Robotron 1154. The appendix offers
listings separately. The experiment reconstructs Д4 in stages. Д1–Д3,
the physical instrument and motor control are outside this model.

* **Acquisition.** The fixture supplies the calibrated position. The
  historical array contains d, coefficient K, mode, point count and start
  angle for mode 2. Enter array zero for keyboard setup or select tape
  arrays 1–255. Enter the internal standard, up to 25 reflections in
  descending d, and a zero terminator. The model uses inclusive degree
  intervals, a minimum of three degrees, 5° through 79.95° and a 0.05°
  step. The example scans 5–7, skips 8–10 and repeats the standard in
  11–13. §3.5 describes П2, manual or automatic positioning, and П1 to
  finish. Repeated standard readings are averaged.
  A [synthetic listing](literature-deep.md#норд-4) tests СЧЕТ 80 in §3.6.
  The original restart code remains missing.
* **Background.** The Decimal reference chooses the earliest minimum
  five-sample window wholly inside each degree. It applies the signed
  slope test (3) with F = 0.75 and retains the smallest rejected slope
  at the end if necessary. The first point seeds the fit. Linear
  interpolation uses the left angle as origin in §2.6. Ties and edge
  handling are reconstruction choices.
* **Peaks.** Compare both neighbours at a maximum, follow both slopes,
  retain crests, and require width greater than six. Equation (8)
  prints a less-than sign where the prose discusses exceeding a threshold.
  Report both decisions with S = 3. The synthetic acquisition uses the
  exceeding interpretation. Positions stay on the sample grid pending
  resolution of the multiplier in (10). Mode 0 subtracts half the two
  endpoint counts from the sum per (9). Mode 1 sums the n strongest
  points. Mode 2 includes every sample even without a peak. The test
  window has nine points. The host chooses windows and samples. П7
  performs the arithmetic stages, including the repeated-standard ratio.
* **Concentration.** Compute K × (J − Φn) / (Jstd − Φstd nstd).
  A zero denominator gives П7 error 25. For the [table 4 transcription](../examples/nord4/table4.csv)
  also test the hypothesis that J already has the background removed.
  Quartz gives 28.72 × 415 / 1982 ≈ 6.01352, printed as 6.0.
  The blanket hypothesis is contradicted by row 6, where 40 × 2927 / 1982
  gives about 59.07 against 21.2. Preserve each printed number, including
  disagreements. The report uses half a printed tenth for the paper and
  one final displayed unit for the ROM's eight-place output, counting
  the zero before the decimal point. The paired mineral means are checked
  before rounding.
* **Media.** On this П7 image the literal §3.4 command
  `ВЫВОД("ИК",СА00,2)` returns error 1. Adding А after ВЫВОД lets
  two synthetic fields survive a cold reload with ВВОДА. This verifies
  the fields, leaving the original packing open. Device 12 receives a
  concentration. Printer glyph shapes remain a [separate question](open-questions.md).

## Rostov

[Оптика атмосферы, 1988 № 3, pp. 125–126](https://ao.iao.ru/ru/content/text?issue=03&num=20&vol=1)
places the disk on Электроника-60. Octal 164374 and 164376 are local
bus status and data registers on the controller. They are outside the
Iskra CPU address map. КМН-87 has separate hardware.

| П7 probe | Observed location | Boundary |
|---|---|---|
| F07 / F08 | 1F26 / 1F35 | Send / receive. Device 32 disconnected gives error 43. |
| ВВОД П / ВЫВОД П | 3F00 / 3F7E | Error 43 without media. Save and cold-load a real program through the cassette model. |
| ВВОД М | 3757 | Error 43 disconnected. With the synthetic ADC selected, read channel zero and recover the second sample, 2. |
| ВЫВОД М | 20E8 | Both models stop before executing the missing byte. |

The auxiliary link moves a complete cassette image and a synthetic array
between host endpoints. It logs the two addresses with logical busy,
absent and ready states. A bounded poll and a short payload exercise failure
handling. These events are a test convention. The DAC demonstration
uses the existing 015-11 surrogate. It cannot establish the historical protocol.

The paper omits the controller wiring, status encodings, timing and file
framing. The author's [1987 host programs](../captures/rostov/README.md) supply
the ready test, the end-of-transfer timeout and the disk format. The wiring
and the Искра side of the exchange remain unknown.

## Leningrad classroom

[И. Старостин, 17 September 1986, p. 3](https://elib.spbstu.ru/dl/2/ed-1713_130012_0000704181pn_23.pdf/download#page=3)
describes sixteen machines, FORTRAN IV and six labs done alone or in pairs.
The article gives topics without a numbered syllabus. We chose expression
evaluation, a branch, a summation loop, a free-fall calculation, a table of
squares and a text triangle. The trainer checks the output through STOP.
For printer routing see the Dushanbe channel 6 checks.

[В. Пальмов and Л. Петухов, 18 February 1987, p. 2](https://elib.spbstu.ru/dl/2/ed-1733_130012_0000704180pn_05.pdf/download#page=2)
report published programming instructions and prepared computational
mathematics instructions. Their statement about error detection while typing
does not specify when validation runs. Bisection and Simpson integration
come from Dushanbe. The LPI originals remain unidentified.

Bibliographic leads include the departmental teaching indexes for
[1985–86](https://elib.spbstu.ru/dl/2/ed-3811_100012_0000891865bx.pdf/info),
[1987, entry 223, С. И. Репин](https://elib.spbstu.ru/dl/2/ed-3810_100012_0000891834bx.pdf/info)
and [1988](https://elib.spbstu.ru/dl/2/ed-3809_100012_0000891837bx.pdf/info).
An index mention alone does not identify a lab sheet.

## English sources for the Iskra in use

[Англоязычные источники в русском изложении](literature-ru.md#англоязычные-источники-о-применении-искры)

### A 64 KB machine at the Crimean Astrophysical Observatory

K. K. Chuvaev reports that an Iskra-1256 connected to a microphotometer
processed spectra of the galaxy NGC 5548 taken in 1985
([IAU proceedings, 1987, p. 204](https://doi.org/10.1017/S0074180900155135)).
The observatory also published an [English abstract and Russian technical
paper](https://jncrao.ru/index.php/izvcrao/issue/download/61/64#page=226)
by V. P. Malanushenko, A. G. Shcherbakov and V. I. Shuteyev
([vol. 72, 1985](https://jncrao.ru/index.php/izvcrao/issue/download/61/63#page=2),
pp. 226–231, dated November 1983). Their instrument used a GII
microphotometer. The two papers establish the same application at the
same observatory. They do not identify a common machine by serial number.

**Page 228 is the place to start.** Figure 1 connects the scanner to the
converter on the common bus of a [64 KB system](ram64.md). Figure 2
follows the program from dark current measurement through a choice
of density or calibrated intensity to output. Pages 229–230 describe
printing, plotting on an Н-306 and saving arrays on cassette. A separate
package could align spectra by cross-correlation and average them.

Page 227 gives three useful checks on a reconstruction.

* The 32-channel converter had nine magnitude bits and a sign bit.
  Software could switch from ±5 V at 10 mV per step to ±0.5 V at
  1 mV per step for weak signals. A spare channel supplied a zero
  reading that the program subtracted to correct drift.
* The reported 50 µs is conversion time. The scan step was 4 µm,
  set by polling and carriage speed. The [015-11 manual](supplement.md)
  gives matching ranges and allows 100 µs on a channel change at ±0.5 V.
  The paper leaves the module number and polling interval unspecified.
* At 23,000 samples the authors report 92 mm of travel. At two bytes
  per sample the array would take 46,000 bytes. Three would require
  69,000 bytes, exceeding 64 KiB before the program itself. The actual
  packing remains unknown.

### Other full papers in English

| Source | Evidence for the 1256 |
|---|---|
| [Fernández et al., IFAC 2002, §1](https://skoge.folk.ntnu.no/prost/proceedings/ifac2002/data/content/00698/698.pdf#page=1) | Havana used multiple 1256s for solar radio data collection in the early 1980s. The authors cite the programming language and difficulty of upgrades as limitations. The PC network described later belongs to the replacement system. |
| [B. D. Belan, Atmospheric and Oceanic Optics 6, 1993, p. 15](https://ao.iao.ru/en/content/text?issue=01&num=1&vol=6#page=15) | An IL-14 operated by the Main Geophysical Observatory carried a 1256 for recording measurements. The review distinguishes it from the Estonian IL-14 equipped with a Д3-28. |
| [Ivashov et al., 1987, p. 151](https://digicomst.ie/wp-content/uploads/2020/05/1987_03_16.pdf#page=1) | A study of chilled hides used the machine for statistical calculations. It does not claim that the computer controlled refrigeration. |

### English abstracts and equipment descriptions

V. V. Bulatnikov’s [greenhouse control abstract](https://deals.eurekamag.com/research/002/060/002060266.php)
(1991, no. 10, pp. 8–10) gives four software search terms. **Korund**
controlled humidity, **Sarych** ventilation, **Svet-1** shading screens
and **Svet-2** lighting. An [Omsk compressor test bench](https://eurekamag.com/research/105/890/105890453.php)
(1986, no. 9, pp. 7–9) combined digital meters with a 1256 and
program-controlled graphing. [PubMed](https://pubmed.ncbi.nlm.nih.gov/3631936/)
identifies two laboratory systems, LICS-10 and LICS-11. These records
identify software without providing listings.

For the earlier [1250](iskra125.md#which-machines-used-the-125-language), an
[English hardware catalogue](https://www.mirebs.com/fozu/en/book.html)
describes two 4096-byte core rope units per calculator and the diode
decoder. That is a lead for locating original firmware hardware.
The catalogue gives no ROM image for comparison with П7.

## Real-time analog recording

The [CIA Reading Room copy of LN169-93](https://www.cia.gov/readingroom/docs/CIA-RDP96-00792R000500560007-5.pdf#page=13)
identifies Igor Smirnov as the source of the report. Printed p. 12
([scan 13 of 27](https://documents2.theblackvault.com/documents/cia/stargate/STARGATE%20%232%20174/Part0002/CIA-RDP96-00792R000500560007-5.pdf#page=13)) describes an Iskra-1256
presenting words on a display or through an audio tape recorder while
analyzing two channels of physiological signals in real time. The account
does not identify the [analog converter](conversion.md), its sampling
rate or the program language.

A handwritten “Missing” beside the references to Appendix 1 (source
code) and Appendix 2 (sample protocol) on scan 13 matches the contents
of the release. Neither is present. The diagram in Appendix 7 (scan 19)
lists equipment for a separate procedure without identifying an Iskra.

The [1988 two-channel acquisition listing](compatibility.md#two-channel-acquisition-1988)
is a separate publication. No evidence connects it to Smirnov’s system.

In [Психотехнологии](https://ru.scribd.com/document/1067625626/%D0%98-%D0%A1%D0%BC%D0%B8%D1%80%D0%BD%D0%BE%D0%B2-%D0%91%D0%B5%D0%B7%D0%BD%D0%BE%D1%81%D1%8E%D0%BA-%D0%9F%D1%81%D0%B8%D1%85%D0%BE%D1%82%D0%B5%D1%85%D0%BD%D0%BE%D0%BB%D0%BE%D0%B3%D0%B8%D0%B8),
Смирнов, Безносюк and Журавлёв describe a related installation in the
passage introducing figure 7 (search for `Искра-125б`). It used analog
I/O, digital control outputs, a response timer and a display with a
100 Hz vertical scan. The book does not identify that display as either
[terminal modeled here](scanout.md#two-sweep-candidates). The authors
date their display experiments to 1983. The date of the two-channel
program remains unknown.

## Did the 1256 inherit the 125 language?

See the [language comparison and runnable examples](iskra125.md)
or the [Russian edition](iskra125-ru.md).
